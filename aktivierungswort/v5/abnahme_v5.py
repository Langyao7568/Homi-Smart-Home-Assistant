"""Abnahme "Hey Homi": v2 gegen v5 auf zurueckgehaltenen Stimmen und Raeumen (nie im Training).

- Treffer: daten/test_fern/<abstand>_<pegel>_<hintergrund>/ (Raster), dazu daten/test_positiv (trocken).
- Aehnlich klingende Saetze: daten/test_hart, Anteil mit Ausloesung.
- Fehlausloesungen/h: daten/test_negativ/*.wav (Nachrichtensprache Qwen, Homis Piper-Stimme) und dinner_party_eval.
Schwelle v5: kleinster Cutoff, bei dem Nachrichten+Homi und dinner_party nicht mehr Fehlausloesungen haben als
v2 bei seinem Cutoff (Standard 0.98, wie auf dem Tablet empfohlen).
Aufruf (WSL): python abnahme_v5.py --daten <v5/daten> v2=export_v2/hey_homi.tflite v5=export_v5/hey_homi.tflite --aus ABNAHME_v5.md
"""
import argparse
import os
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf
from mmap_ninja.ragged import RaggedMmap
from numpy.lib.stride_tricks import sliding_window_view

from microwakeword.audio.audio_utils import generate_features_for_clip
from microwakeword.inference import Model
from microwakeword.test import compute_false_accepts_per_hour

ARBEIT = Path(os.environ.get("ARBEIT", "/root/hey_homi"))
CUTOFFS = np.round(np.arange(0.50, 1.0, 0.01), 2)
FENSTER, STRIDE, COOLDOWN, RATE = 5, 3, 25, 16000


def feat(x):
    return generate_features_for_clip((np.clip(x, -1, 1) * 32767).astype(np.int16), step_ms=10)


def clipfeat(pfad):
    x = sf.read(str(pfad), dtype="float32")[0]
    rand = np.zeros(int(0.5 * RATE), dtype=np.float32)
    return feat(np.concatenate([rand, x, rand]))


def kurve(model, spek):
    model.model.reset_all_variables()
    p = np.asarray(model.predict_spectrogram(spek), dtype=np.float32)
    return sliding_window_view(p, FENSTER).mean(axis=-1) if len(p) >= FENSTER else p


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--daten", type=Path, required=True)
    a.add_argument("modelle", nargs="+")
    a.add_argument("--ref-cutoff", type=float, default=0.98)
    a.add_argument("--aus", type=Path)
    args = a.parse_args()
    d = args.daten
    raster = {o.name: [clipfeat(f) for f in sorted(o.glob("*.wav"))] for o in sorted((d / "test_fern").iterdir())}
    trocken = [clipfeat(f) for f in sorted((d / "test_positiv").glob("*.wav"))]
    hart = [clipfeat(f) for f in sorted((d / "test_hart").glob("*.wav"))]
    spuren = {p.stem: feat(sf.read(str(p), dtype="float32")[0]) for p in sorted((d / "test_negativ").glob("*.wav"))}
    amb = RaggedMmap(str(ARBEIT / "negative_datasets/dinner_party_eval/testing_ambient/dipco_u01_ch1_mmap"))
    dinner = [amb[i] for i in range(len(amb))]
    minuten = {k: len(v) * 0.01 / 60 for k, v in spuren.items()}
    dinner_h = sum(len(s) for s in dinner) * 0.01 / 3600

    erg = {}
    for eintrag in args.modelle:
        name, pfad = eintrag.split("=", 1)
        m = Model(pfad, stride=STRIDE)
        mx = lambda fs: np.array([float(kurve(m, f).max(initial=0)) for f in fs])
        e = {"raster": {k: mx(v) for k, v in raster.items()}, "trocken": mx(trocken), "hart": mx(hart),
             "spur": {k: compute_false_accepts_per_hour([kurve(m, v)], CUTOFFS, COOLDOWN, stride=STRIDE, step_s=0.01)
                      for k, v in spuren.items()},
             "dinner": compute_false_accepts_per_hour([kurve(m, s) for s in dinner], CUTOFFS, COOLDOWN,
                                                      stride=STRIDE, step_s=0.01)}
        erg[name] = e
        print(name, "fertig", flush=True)

    idx = lambda c: int(np.where(CUTOFFS == round(c, 2))[0][0])
    spur_h = sum(minuten.values()) / 60

    def kennzahlen(e, c):
        k = idx(c)
        alle = np.concatenate(list(e["raster"].values()))
        fa_spur = sum(e["spur"][s][k] * minuten[s] / 60 for s in e["spur"]) / spur_h if spur_h else 0
        return {"treffer": np.mean(alle > c), "trocken": np.mean(e["trocken"] > c), "hart": np.mean(e["hart"] > c),
                "fa_spur": fa_spur, "fa_dinner": e["dinner"][k],
                **{f"spur_{s}": e["spur"][s][k] for s in e["spur"]}}

    namen = list(erg)
    ref_name = namen[0]
    ref = kennzahlen(erg[ref_name], args.ref_cutoff)
    wahl = {}
    for n in namen[1:]:
        ok = [c for c in CUTOFFS if c >= 0.80 and kennzahlen(erg[n], c)["fa_spur"] <= ref["fa_spur"] + 1e-9
              and kennzahlen(erg[n], c)["fa_dinner"] <= max(ref["fa_dinner"], 0.2) + 1e-9]
        wahl[n] = float(min(ok)) if ok else 0.99
    z = ["# Abnahme „Hey Homi“ v2 gegen v5 (synthetische Testmenge, zurückgehaltene Stimmen und Räume)", "",
         f"Testmenge: {len(trocken)} Rufe × {len(raster)} Raum-/Pegel-/Hintergrund-Bedingungen, {len(hart)} ähnlich "
         f"klingende Sätze, Spuren " + ", ".join(f"{k} {v:.0f} min" for k, v in minuten.items())
         + f", dinner_party {dinner_h:.1f} h.", "",
         f"Bezug: {ref_name} bei Cutoff {args.ref_cutoff}. Gewählter Cutoff: "
         + ", ".join(f"{n} {c:.2f}" for n, c in wahl.items()), "",
         "| Modell @ Cutoff | Treffer Raster | trocken | ähnliche Sätze lösen aus | Fehl/h Nachrichten+Homi | "
         "Fehl/h dinner_party |", "|---|---|---|---|---|---|"]
    zeilen = [(ref_name, args.ref_cutoff)] + [(ref_name, 0.97)] + [(n, wahl[n]) for n in namen[1:]] + \
             [(n, c) for n in namen[1:] for c in (0.90, 0.95, 0.98) if abs(c - wahl[n]) > 1e-9]
    for n, c in zeilen:
        k = kennzahlen(erg[n], c)
        z.append(f"| {n} @ {c:.2f} | {k['treffer']:.1%} | {k['trocken']:.1%} | {k['hart']:.1%} | "
                 f"{k['fa_spur']:.2f} | {k['fa_dinner']:.2f} |")
    z += ["", "## Treffer je Bedingung", "",
          "| Bedingung | " + " | ".join(f"{n} @ {c:.2f}" for n, c in [(ref_name, args.ref_cutoff)] + list(wahl.items())) + " |",
          "|---|" + "---|" * (1 + len(wahl))]
    gruppen = defaultdict(list)
    for b in raster:
        ab, pe, hg = b.split("_")
        for g in (f"Abstand {ab}", f"Pegel {pe}", f"Hintergrund {hg}"):
            gruppen[g].append(b)
    for g in sorted(gruppen):
        werte = [np.mean(np.concatenate([erg[n]["raster"][b] for b in gruppen[g]]) > c)
                 for n, c in [(ref_name, args.ref_cutoff)] + list(wahl.items())]
        z.append(f"| {g} | " + " | ".join(f"{w:.1%}" for w in werte) + " |")
    for b in sorted(raster):
        werte = [np.mean(erg[n]["raster"][b] > c) for n, c in [(ref_name, args.ref_cutoff)] + list(wahl.items())]
        z.append(f"| {b} | " + " | ".join(f"{w:.1%}" for w in werte) + " |")
    text = "\n".join(z) + "\n"
    if args.aus:
        args.aus.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
