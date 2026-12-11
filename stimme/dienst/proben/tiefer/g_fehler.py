"""Fehlerframes: Ausgabe-f0 weicht > 2 HT vom Original-f0 * 2^(-2.5/12) ab (Praat, roh), plus rohe Sprünge > 4 HT."""
import sys
from pathlib import Path
import numpy as np, soundfile as sf, parselmouth
SRC, OLD, G = map(Path, sys.argv[1:4])
def track(path):
    x, sr = sf.read(path, dtype="float64")
    p = parselmouth.Sound(x, sampling_frequency=sr).to_pitch_ac(time_step=0.01, pitch_floor=150, pitch_ceiling=800)
    return p.xs(), p.selected_array["frequency"]
for name, pat in (("F-world-alt", OLD / "world-2.5-s{}.wav"), ("G1", G / "G1-s{}.wav"), ("G2", G / "G2-s{}.wav"), ("G3", G / "G3-s{}.wav"), ("G4", G / "G4-s{}.wav")):
    out = []
    for i in range(3):
        t0, f0 = track(SRC / f"0-s{i}.wav"); t1, f1 = track(str(pat).format(i))
        n = min(len(f0), len(f1)); f0, f1, t = f0[:n], f1[:n], t0[:n]
        both = (f0 > 0) & (f1 > 0)
        dev = np.abs(12 * np.log2(np.where(both, f1, 1) / np.where(both, f0 * 2 ** (-2.5 / 12), 1)))
        bad = both & (dev > 2)
        jumps = sum(1 for k in range(1, n) if f1[k] > 0 and f1[k-1] > 0 and abs(12 * np.log2(f1[k] / f1[k-1])) > 4)
        vuv = int(((f0 > 0) != (f1 > 0)).sum())
        times = ",".join(f"{x:.2f}" for x in t[bad][:8])
        out.append(f"s{i}: falsch {int(bad.sum())}/{int(both.sum())} spr{jumps} vuv{vuv}" + (f" [{times}]" if times else ""))
    print(name, " | ".join(out))
