"""Welche harten Negative loesen aus? Je Text (erste Proben, laut manifest.csv) bzw. je Piper-Quelle.

Aufruf: python analyse_neg.py cutoff name=pfad.tflite [...]
"""
import csv
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from vergleich import ARBEIT, STRIDE, maxwert, quelle  # noqa: E402
from microwakeword.inference import Model  # noqa: E402

cutoff = float(sys.argv[1])
texte = {}
with open("/mnt/c/Homi/aktivierungswort/daten/manifest.csv", encoding="utf-8") as f:
    for z in csv.DictReader(f):
        texte[Path(z["datei"]).name] = z["text"]
neg = pickle.loads((ARBEIT / "vergleich_cache/negativ.pkl").read_bytes())
for eintrag in sys.argv[2:]:
    name, pfad = eintrag.split("=", 1)
    m = Model(pfad, stride=STRIDE)
    gruppen = defaultdict(lambda: [0, 0])
    for datei, spek in neg:
        q = quelle(datei)
        g = f"erste: {texte.get(datei, '?')}" if q == "erste_proben" else f"piper: {q}"
        gruppen[g][1] += 1
        gruppen[g][0] += maxwert(m, spek) > cutoff
    print(f"\n## {name}, Cutoff {cutoff}: ausgeloest / Anzahl")
    for g, (a, n) in sorted(gruppen.items(), key=lambda x: -x[1][0] / x[1][1]):
        if a:
            print(f"{a:4d} / {n:4d}  {a / n:6.1%}  {g}")
    rest = [(g, n) for g, (a, n) in gruppen.items() if a == 0]
    print(f"ohne Ausloesung: {len(rest)} Gruppen, {sum(n for _, n in rest)} Clips")
