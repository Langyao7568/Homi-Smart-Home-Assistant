"""Abnahme "Hey Homi" auf den echten, zurueckgehaltenen Tablet-Aufnahmen (nie im Training).

- Trefferquote: Rufe aus echt/HELDOUT_echt.txt (20 %), gesamt, je Person und je Abstand;
  einmal wie aufgenommen und einmal mit Fernseh-Hintergrund (Abnahmeteil von neg_tv, SNR 10 dB) gemischt.
- Fehlausloesungen pro Stunde: durchgehende Abnahme-Spuren echt/test_negativ/*.wav (letzte 20 % je
  Hintergrundaufnahme + Homis Piper-Stimme), je Quelle und gesamt.

Aufruf (WSL): python abnahme_echt.py --echt <echt-ordner> v1=export_v1/hey_homi.tflite v2=... v5=... [--aus ABNAHME.md]
"""
import argparse
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf
from numpy.lib.stride_tricks import sliding_window_view

from microwakeword.audio.audio_utils import generate_features_for_clip
from microwakeword.inference import Model
from microwakeword.test import compute_false_accepts_per_hour

CUTOFFS = np.round(np.arange(0.50, 1.0, 0.01), 2)
ZEIGEN = (0.85, 0.90, 0.93, 0.95, 0.97, 0.98)
FENSTER, STRIDE, COOLDOWN = 5, 3, 25
RATE = 16000


def pcm(x: np.ndarray) -> np.ndarray:
    return (np.clip(x, -1, 1) * 32767).astype(np.int16)


def lies(p: Path) -> np.ndarray:
    a, r = sf.read(str(p), dtype="float32")
    assert r == RATE, p
    return a


def wahrsch(model: Model, spek) -> np.ndarray:
    model.model.reset_all_variables()
    p = np.asarray(model.predict_spectrogram(spek), dtype=np.float32)
    if len(p) < FENSTER:
        return p
    return sliding_window_view(p, FENSTER).mean(axis=-1)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--echt", type=Path, required=True)
    a.add_argument("modelle", nargs="+")
    a.add_argument("--aus", type=Path)
    args = a.parse_args()

    namen = [z.strip() for z in (args.echt / "HELDOUT_echt.txt").read_text(encoding="utf-8").split() if z.strip()]
    rufe = {n: lies(args.echt / "positiv" / n) for n in namen}
    spuren = {p.stem: lies(p) for p in sorted((args.echt / "test_negativ").glob("*.wav"))}
    tv = next((v for k, v in spuren.items() if "_tv" in k), None)
    stille = np.zeros(int(0.75 * RATE), dtype=np.float32)

    def mit_tv(x: np.ndarray, i: int) -> np.ndarray:
        if tv is None or len(tv) < len(x) + 1:
            return x
        start = (i * 7919) % (len(tv) - len(x) - 1)
        stueck = tv[start:start + len(x)]
        gain = np.sqrt(np.mean(x ** 2) / max(np.mean(stueck ** 2), 1e-9)) / (10 ** (10 / 20))
        return x + stueck * gain

    feat_rein = {n: generate_features_for_clip(pcm(np.concatenate([stille, x, stille])), step_ms=10) for n, x in rufe.items()}
    feat_tv = {n: generate_features_for_clip(pcm(mit_tv(np.concatenate([stille, x, stille]), i)), step_ms=10)
               for i, (n, x) in enumerate(rufe.items())}
    feat_spur = {k: generate_features_for_clip(pcm(v), step_ms=10) for k, v in spuren.items()}

    def gruppe(n: str) -> tuple[str, str]:
        m = re.match(r"echt_([a-z0-9]+)_(nah|mittel|weit)", n)
        return (m.group(1), m.group(2)) if m else ("?", "?")

    personen = sorted({gruppe(n)[0] for n in namen}); abstaende = [x for x in ("nah", "mittel", "weit") if any(gruppe(n)[1] == x for n in namen)]
    stunden = {k: len(v) / RATE / 3600 for k, v in spuren.items()}
    zeilen = [f"# Abnahme auf echten Aufnahmen", "",
              f"{len(namen)} zurückgehaltene Rufe ({', '.join(personen)}); Hintergrund: "
              + ", ".join(f"{k} {h * 60:.0f} min" for k, h in stunden.items()), ""]
    for eintrag in args.modelle:
        name, pfad = eintrag.split("=", 1)
        m = Model(pfad, stride=STRIDE)
        pmax = {n: float(wahrsch(m, f).max(initial=0)) for n, f in feat_rein.items()}
        ptv = {n: float(wahrsch(m, f).max(initial=0)) for n, f in feat_tv.items()}
        faph = {k: compute_false_accepts_per_hour([wahrsch(m, f)], CUTOFFS, COOLDOWN, stride=STRIDE, step_s=0.01)
                for k, f in feat_spur.items()}
        ges_h = sum(stunden.values())
        zeilen += [f"## {name}  ({pfad})", "",
                   "| Cutoff | Treffer | mit TV 10 dB | " + " | ".join(personen + abstaende) + " | "
                   + " | ".join(f"Fehl/h {k}" for k in spuren) + " | Fehl/h gesamt |",
                   "|" + "---|" * (4 + len(personen) + len(abstaende) + len(spuren))]
        for c in ZEIGEN:
            k = int(np.where(CUTOFFS == c)[0][0])
            je = [np.mean([v > c for n, v in pmax.items() if gruppe(n)[0] == p]) for p in personen]
            je += [np.mean([v > c for n, v in pmax.items() if gruppe(n)[1] == x]) for x in abstaende]
            fa = [faph[s][k] for s in spuren]
            fa_ges = sum(faph[s][k] * stunden[s] for s in spuren) / ges_h if ges_h else 0
            zeilen.append(f"| {c:.2f} | {np.mean([v > c for v in pmax.values()]):.0%} | {np.mean([v > c for v in ptv.values()]):.0%} | "
                          + " | ".join(f"{x:.0%}" for x in je) + " | " + " | ".join(f"{x:.1f}" for x in fa)
                          + f" | {fa_ges:.2f} |")
        zeilen.append("")
        print("\n".join(zeilen[-(len(ZEIGEN) + 4):]), flush=True)
    text = "\n".join(zeilen) + "\n"
    if args.aus:
        args.aus.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
