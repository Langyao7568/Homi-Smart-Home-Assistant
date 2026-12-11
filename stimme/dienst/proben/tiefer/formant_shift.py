"""Senkt nur den Grundton der heutigen Klon-Ausgabe, Spektralhülle bleibt (WORLD und PSOLA)."""
import sys, time
from pathlib import Path
import numpy as np, soundfile as sf, librosa, pyworld as pw, parselmouth
from parselmouth.praat import call

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)

def world(y, sr, st):
    x = y.astype(np.float64)
    f0, t = pw.dio(x, sr, f0_floor=70, f0_ceil=800, frame_period=5.0)
    f0 = pw.stonemask(x, f0, t, sr)
    sp = pw.cheaptrick(x, f0, t, sr); ap = pw.d4c(x, f0, t, sr)
    return pw.synthesize(f0 * 2 ** (st / 12), sp, ap, sr, 5.0).astype(np.float32)

def psola(y, sr, st):
    snd = parselmouth.Sound(y.astype(np.float64), sampling_frequency=sr)
    manip = call(snd, "To Manipulation", 0.01, 75, 800)
    pt = call(manip, "Extract pitch tier")
    call(pt, "Multiply frequencies", snd.xmin, snd.xmax, 2 ** (st / 12))
    call([pt, manip], "Replace pitch tier")
    return call(manip, "Get resynthesis (overlap-add)").values[0].astype(np.float32)

def measure(s, sr):
    s16 = librosa.resample(s, orig_sr=sr, target_sr=16000)
    f, v, _ = librosa.pyin(s16, fmin=60, fmax=600, sr=16000)
    return float(np.median(f[v & ~np.isnan(f)])), float(librosa.feature.spectral_centroid(y=s16, sr=16000).mean())

for name, fn in (("world", world), ("psola", psola)):
    for st in (-1.5, -2.5, -3.5):
        rows, cost = [], []
        for i in range(3):
            y, sr = sf.read(SRC / f"0-s{i}.wav", dtype="float32")
            t0 = time.perf_counter(); o = fn(y, sr, st); cost.append((time.perf_counter() - t0) / (len(y) / sr))
            peak = np.abs(o).max(); o = o * (0.95 / peak) if peak > 0.98 else o
            sf.write(OUT / f"{name}{st}-s{i}.wav", o, sr)
            rows.append((*measure(o, sr), len(o) / sr))
        print(f"RESULT {name} {st}: " + " | ".join(f"{h:.0f} Hz/{c:.0f}/{d:.2f}s" for h, c, d in rows)
              + f" | Rechenzeit {np.mean(cost)*1000:.0f} ms pro s Audio", flush=True)
y, sr = sf.read(SRC / "0-s0.wav", dtype="float32")
print("BASIS", [f"{measure(sf.read(SRC / f'0-s{i}.wav', dtype='float32')[0], sr)[1]:.0f}" for i in range(3)])
