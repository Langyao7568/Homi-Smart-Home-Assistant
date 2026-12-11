"""Baut den Piper-Datensatz aus dem G3-Korpus: Filter nach Whisper und Tonhöhe, 22050 Hz Mono.

Ausgabe: piper-daten/wav/*.wav und piper-daten/metadata.csv (datei|text), piper-daten/aussortiert.tsv.
"""
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent
KORPUS = ROOT / "korpus"
ZIEL = ROOT / "piper-daten"
MIN_TREFFER = 0.85
TON_MIN, TON_MAX = 230.0, 420.0

texte = {z.split("\t")[0]: z.split("\t")[2] for z in (KORPUS / "erzeugt.tsv").read_text(encoding="utf-8").splitlines()}
treffer = {z.split("\t")[0]: float(z.split("\t")[1]) for z in (KORPUS / "whisper.tsv").read_text(encoding="utf-8").splitlines()}
ton = {z.split("\t")[0]: float(z.split("\t")[1]) for z in (KORPUS / "tonhoehe.tsv").read_text(encoding="utf-8").splitlines()}

(ZIEL / "wav").mkdir(parents=True, exist_ok=True)
behalten, raus, sekunden = [], [], 0.0
for nr, text in sorted(texte.items()):
    grund = []
    if treffer.get(nr, 0.0) < MIN_TREFFER:
        grund.append(f"whisper {treffer.get(nr, 0.0):.2f}")
    if not TON_MIN <= ton.get(nr, 0.0) <= TON_MAX:
        grund.append(f"ton {ton.get(nr, 0.0):.0f} Hz")
    if grund:
        raus.append(f"{nr}\t{', '.join(grund)}\t{text}")
        continue
    y, sr = sf.read(KORPUS / "wav" / f"{nr}.wav", dtype="float32")
    y = resample_poly(y, 147, 160)  # 24000 -> 22050
    y = np.clip(y, -0.99, 0.99)
    sf.write(ZIEL / "wav" / f"{nr}.wav", y, 22050, subtype="PCM_16")
    behalten.append(f"{nr}.wav|{text}")
    sekunden += len(y) / 22050

(ZIEL / "metadata.csv").write_text("\n".join(behalten) + "\n", encoding="utf-8")
(ZIEL / "aussortiert.tsv").write_text("\n".join(raus) + "\n", encoding="utf-8")
print(f"behalten {len(behalten)} ({sekunden / 3600:.2f} h), aussortiert {len(raus)}")
