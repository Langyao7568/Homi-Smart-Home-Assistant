"""G4: WORLD-Resynthese mit Praat-Tonhöhenverlauf (stabilere Stimmhaft-Erkennung)."""
import sys, time
from pathlib import Path
import numpy as np, soundfile as sf, pyworld as pw, parselmouth
SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
FACTOR = 2 ** (-2.5 / 12); FP = 5.0
for i in range(3):
    x, sr = sf.read(SRC / f"0-s{i}.wav", dtype="float64")
    t0 = time.perf_counter()
    p = parselmouth.Sound(x, sampling_frequency=sr).to_pitch_ac(time_step=FP / 1000, pitch_floor=150, pitch_ceiling=800)
    pf, pt = p.selected_array["frequency"], p.xs()
    t = np.arange(0, len(x) / sr, FP / 1000)
    voiced = np.interp(t, pt, (pf > 0).astype(float)) > 0.5
    lf = np.interp(t, pt[pf > 0], np.log2(pf[pf > 0]))
    f0 = np.where(voiced, 2 ** lf, 0.0)
    f0 = pw.stonemask(x, f0, t, sr)
    sp = pw.cheaptrick(x, f0, t, sr); ap = pw.d4c(x, f0, t, sr)
    y = pw.synthesize(f0 * FACTOR, sp, ap, sr, FP)[: len(x)]
    dt = time.perf_counter() - t0
    peak = np.abs(y).max(); y = y * (0.95 / peak) if peak > 0.98 else y
    sf.write(OUT / f"G4-s{i}.wav", y.astype(np.float32), sr)
    print(f"s{i}: {dt / (len(x) / sr) * 1000:.0f} ms/s Audio")
