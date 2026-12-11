"""Vergleicht mehrere "Hey Homi"-Modelle (tflite, streaming, quantisiert) auf denselben Testdaten.

Alle Modelle sehen exakt dieselben augmentierten Merkmale (einmal berechnet, zwischengespeichert):
- Erkennung: zurueckgehaltene Positive (clips/positive/test), gesamt und je Stimmenquelle
- Harte Negative: clips/negative/test, Anteil der Clips mit Fehlausloesung
- Fehlalarme pro Stunde: dinner_party_eval/testing_ambient (wie der offizielle Test)

Aufruf: python vergleich.py name=pfad.tflite [name=pfad.tflite ...] [--aus bericht.md]
"""
import argparse
import os
import pickle
import random
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from mmap_ninja.ragged import RaggedMmap
import soundfile as sf

from microwakeword.audio.audio_utils import generate_features_for_clip
from microwakeword.audio.augmentation import Augmentation
from microwakeword.inference import Model
from microwakeword.test import compute_false_accepts_per_hour

ARBEIT = Path(os.environ.get("ARBEIT", "/root/hey_homi"))
CUTOFFS = np.round(np.arange(0.50, 1.0, 0.01), 2)
ZEIGEN = (0.80, 0.85, 0.90, 0.93, 0.95, 0.97, 0.98)
FENSTER = 5      # sliding_window_size wie im json
STRIDE = 3
COOLDOWN = 25    # Slices nach einer Ausloesung ignorieren (wie Training)


def quelle(name: str) -> str:
    m = re.match(r"p[pn]_([a-z_]+?)_(medium|low|high)_", name)
    return m.group(1) if m else "erste_proben"


def merkmale(ordner: Path, cache: Path):
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    aug = Augmentation(
        augmentation_duration_s=3.2,
        augmentation_probabilities={"SevenBandParametricEQ": 0.1, "TanhDistortion": 0.1, "PitchShift": 0.1,
                                    "BandStopFilter": 0.1, "AddColorNoise": 0.1, "AddBackgroundNoise": 0.75,
                                    "Gain": 1.0, "RIR": 0.5},
        impulse_paths=[str(ARBEIT / "mit_rirs")],
        background_paths=[str(ARBEIT / "fma_16k"), str(ARBEIT / "audioset_16k")],
        background_min_snr_db=-5, background_max_snr_db=10, min_jitter_s=0.195, max_jitter_s=0.205,
    )
    daten = []
    for i, wav in enumerate(sorted(ordner.glob("*.wav"))):
        random.seed(i); np.random.seed(i)
        audio, rate = sf.read(str(wav), dtype="float32")
        assert rate == 16000, wav
        aug_audio = aug.augment_clip(audio)
        pcm = (np.clip(aug_audio, -1, 1) * 32767).astype(np.int16)
        daten.append((wav.name, generate_features_for_clip(pcm, step_ms=10)))
    cache.write_bytes(pickle.dumps(daten))
    return daten


def maxwert(model: Model, spek) -> float:
    model.model.reset_all_variables()
    p = np.asarray(model.predict_spectrogram(spek), dtype=np.float32)
    if len(p) < FENSTER:
        return float(p.max()) if len(p) else 0.0
    return float(sliding_window_view(p, FENSTER).mean(axis=-1).max())


def ambient_faph(model: Model, spuren):
    wahrsch = []
    for spur in spuren:
        model.model.reset_all_variables()
        p = np.asarray(model.predict_spectrogram(spur), dtype=np.float32)
        wahrsch.append(sliding_window_view(p, FENSTER).mean(axis=-1))
    return compute_false_accepts_per_hour(wahrsch, CUTOFFS, COOLDOWN, stride=STRIDE, step_s=0.01)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("modelle", nargs="+")
    a.add_argument("--aus", type=Path, default=None)
    args = a.parse_args()
    cache = ARBEIT / "vergleich_cache"; cache.mkdir(exist_ok=True)
    pos = merkmale(ARBEIT / "clips/positive/test", cache / "positiv.pkl")
    neg = merkmale(ARBEIT / "clips/negative/test", cache / "negativ.pkl")
    amb = RaggedMmap(str(ARBEIT / "negative_datasets/dinner_party_eval/testing_ambient/dipco_u01_ch1_mmap"))
    spuren = [amb[i] for i in range(len(amb))]
    stunden = sum(len(s) for s in spuren) * 0.01 / 3600
    quellen = sorted({quelle(n) for n, _ in pos})
    zeilen = [f"Testdaten: {len(pos)} Positive ({', '.join(f'{q} {sum(quelle(n) == q for n, _ in pos)}' for q in quellen)}), "
              f"{len(neg)} harte Negative, {stunden:.1f} h Umgebungsgeraeusch", ""]
    for eintrag in args.modelle:
        name, pfad = eintrag.split("=", 1)
        m = Model(pfad, stride=STRIDE)
        pmax = {n: maxwert(m, s) for n, s in pos}
        nmax = np.array([maxwert(m, s) for _, s in neg])
        faph = ambient_faph(m, spuren)
        zeilen.append(f"## {name}  ({pfad})")
        kopf = "| Cutoff | Erkennung gesamt | " + " | ".join(quellen) + " | harte Negative ausgeloest | Fehlalarme/h |"
        zeilen += [kopf, "|" + "---|" * (kopf.count("|") - 1)]
        for c in ZEIGEN:
            k = int(np.where(CUTOFFS == c)[0][0])
            ges = np.mean([v > c for v in pmax.values()])
            je = [np.mean([v > c for n, v in pmax.items() if quelle(n) == q]) for q in quellen]
            zeilen.append(f"| {c:.2f} | {ges:.1%} | " + " | ".join(f"{x:.1%}" for x in je)
                          + f" | {np.mean(nmax > c):.1%} | {faph[k]:.2f} |")
        for grenze in (0.5, 1.0):
            ok = [i for i in range(len(CUTOFFS)) if faph[i] <= grenze]
            if ok:
                i = ok[0]
                zeilen.append(f"Kleinster Cutoff mit <= {grenze} Fehlalarm/h: {CUTOFFS[i]:.2f} -> Erkennung "
                              f"{np.mean([v > CUTOFFS[i] for v in pmax.values()]):.1%}, harte Negative {np.mean(nmax > CUTOFFS[i]):.1%}")
        zeilen.append("")
        print("\n".join(zeilen[-12:]), flush=True)
    text = "\n".join(zeilen)
    if args.aus:
        args.aus.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
