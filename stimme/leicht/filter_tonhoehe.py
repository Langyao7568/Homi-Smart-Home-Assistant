"""Median-Tonhöhe je Korpus-Satz (Praat, 180–1000 Hz wie tonhoehe.py): korpus/tonhoehe.tsv."""
import sys
from pathlib import Path

import numpy as np
import parselmouth

ROOT = Path(__file__).resolve().parent
KORPUS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "korpus"

with open(KORPUS / "tonhoehe.tsv", "w", encoding="utf-8") as out:
    for wav in sorted((KORPUS / "wav").glob("*.wav")):
        snd = parselmouth.Sound(str(wav))
        f0 = snd.to_pitch_ac(pitch_floor=180, pitch_ceiling=1000).selected_array["frequency"]
        f0 = f0[f0 > 0]
        median = float(np.median(f0)) if len(f0) else 0.0
        out.write(f"{wav.stem}\t{median:.1f}\t{len(f0)}\n")
print("fertig")
