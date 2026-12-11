"""G1/G2/G3: -2,5 Halbtöne mit robuster f0-Erkennung; misst Hz, Brillanz, f0-Sprünge, Rechenzeit."""
import sys, time
from pathlib import Path
import numpy as np, soundfile as sf, librosa, pyworld as pw, parselmouth
from parselmouth.praat import call
from scipy.signal import medfilt

SRC, OLD, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
ST = -2.5; FACTOR = 2 ** (ST / 12); FP = 5.0; FLOOR, CEIL = 180, 650

def robust_f0(x, sr):
    f0, t = pw.harvest(x, sr, f0_floor=FLOOR, f0_ceil=CEIL, frame_period=FP)
    v = f0 > 0
    # kurze stimmlose Lücken (< 30 ms) zwischen stimmhaften Frames schließen
    idx = np.flatnonzero(v)
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= 30 / FP:
            f0[a:b + 1] = np.exp(np.linspace(np.log(f0[a]), np.log(f0[b]), b - a + 1))
    v = f0 > 0
    # Oktavfehler gegen laufenden Median korrigieren, dann Median-Glättung (nur stimmhaft)
    lf = np.log2(np.where(v, f0, 1.0))
    for seg in np.split(np.arange(len(f0)), np.flatnonzero(np.diff(v.astype(int))) + 1):
        if not v[seg[0]] or len(seg) < 3:
            continue
        s = lf[seg]
        ref = medfilt(s, min(len(s) // 2 * 2 + 1, 15))
        d = s - ref
        s = s - np.round(d) * (np.abs(d) > 0.6)          # ±1 Oktave zurückholen
        lf[seg] = medfilt(s, 5) if len(s) >= 5 else s
    f0 = np.where(v, 2 ** lf, 0.0)
    return f0, t

def world_g1(x, sr):
    f0, t = robust_f0(x, sr)
    sp = pw.cheaptrick(x, f0, t, sr); ap = pw.d4c(x, f0, t, sr)
    return pw.synthesize(f0 * FACTOR, sp, ap, sr, FP)[: len(x)], f0, t

def g1(x, sr):
    return world_g1(x, sr)[0]

def g2(x, sr):
    y, f0, t = world_g1(x, sr)
    y = np.pad(y, (0, max(0, len(x) - len(y))))
    mask = np.interp(np.arange(len(x)) / sr, t, (f0 > 0).astype(float))
    ramp = int(0.010 * sr); kernel = np.ones(ramp) / ramp          # 10 ms Überblendung
    mask = np.clip(np.convolve(mask, kernel, mode="same"), 0, 1)
    return mask * y + (1 - mask) * x

def psola(x, sr, factor):
    snd = parselmouth.Sound(x, sampling_frequency=sr)
    manip = call(snd, "To Manipulation", 0.01, FLOOR, CEIL)
    pt = call(manip, "Extract pitch tier")
    call(pt, "Multiply frequencies", snd.xmin, snd.xmax, factor)
    call([pt, manip], "Replace pitch tier")
    return call(manip, "Get resynthesis (overlap-add)").values[0][: len(x)]

def praat_median(x, sr):
    return call(parselmouth.Sound(x, sampling_frequency=sr).to_pitch(0.01, FLOOR, CEIL), "Get quantile", 0, 0, 0.5, "Hertz")

def g3(x, sr):
    # Faktor nachregeln, bis der gemessene Median real -2,5 HT unter dem Original liegt
    target = praat_median(x, sr) * FACTOR; f = FACTOR
    for _ in range(3):
        y = psola(x, sr, f)
        m = praat_median(y, sr)
        if abs(12 * np.log2(m / target)) < 0.2: break
        f *= target / m
    return y

def measure(s, sr):
    s16 = librosa.resample(s.astype(np.float32), orig_sr=sr, target_sr=16000)
    f, v, _ = librosa.pyin(s16, fmin=120, fmax=800, sr=16000, frame_length=1024, hop_length=160)
    v = v & ~np.isnan(f); med = np.median(f[v])
    jumps = sum(1 for k in range(1, len(f)) if v[k] and v[k-1] and abs(12*np.log2(f[k]/f[k-1])) > 4)
    octave = int((v & (np.abs(np.log2(np.where(v, f, med) / med)) > 0.75)).sum())
    cent = librosa.feature.spectral_centroid(y=s16, sr=16000).mean()
    return med, cent, jumps, octave

variants = {"0-heute": None, "F-world-alt": "old", "G1": g1, "G2": g2, "G3": g3}
for name, fn in variants.items():
    rows, cost = [], []
    for i in range(3):
        x, sr = sf.read(SRC / f"0-s{i}.wav", dtype="float64")
        if fn is None: y = x
        elif fn == "old": y = sf.read(OLD / f"world-2.5-s{i}.wav", dtype="float64")[0]
        else:
            t0 = time.perf_counter(); y = fn(x, sr); cost.append((time.perf_counter() - t0) / (len(x) / sr))
            peak = np.abs(y).max(); y = y * (0.95 / peak) if peak > 0.98 else y
            sf.write(OUT / f"{name}-s{i}.wav", y.astype(np.float32), sr)
        rows.append((*measure(y, sr), len(y) / sr))
    print(f"RESULT {name}: " + " | ".join(f"{h:.0f}Hz br{c:.0f} spr{j} okt{o} {d:.2f}s" for h, c, j, o, d in rows)
          + (f" | {np.mean(cost)*1000:.0f} ms/s Audio" if cost else ""), flush=True)
