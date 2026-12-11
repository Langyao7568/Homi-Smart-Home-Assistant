"""Fehlerstellen im DIO-f0 (wie in F-world benutzt) finden, als Zeitspannen."""
import sys, json
import numpy as np, soundfile as sf, pyworld as pw
SRC = sys.argv[1]
res = {}
for i in range(3):
    y, sr = sf.read(f"{SRC}/0-s{i}.wav", dtype="float64")
    f0, t = pw.dio(y, sr, f0_floor=70, f0_ceil=800, frame_period=5.0)
    f0 = pw.stonemask(y, f0, t, sr)
    v = f0 > 0; med = np.median(f0[v])
    bad = np.zeros_like(v)
    r = np.zeros_like(f0); r[v] = np.log2(f0[v] / med)
    bad |= v & (np.abs(r) > 0.75)                      # ~Oktave daneben
    for k in range(1, len(f0)):                         # Sprung > 4 HT zwischen Nachbarn
        if v[k] and v[k-1] and abs(12 * np.log2(f0[k] / f0[k-1])) > 4:
            bad[k] = bad[k-1] = True
    # V/UV-Flattern: stimmhafte oder stimmlose Inseln <= 20 ms zwischen anderem Zustand
    edges = np.flatnonzero(np.diff(v.astype(int))) + 1
    runs = np.split(np.arange(len(v)), edges)
    flutter = [ (run[0], run[-1]) for j, run in enumerate(runs) if 0 < j < len(runs)-1 and len(run) <= 4 ]
    for a, b in flutter: bad[a:b+1] = True
    spans, k = [], 0
    idx = np.flatnonzero(bad)
    for k in idx:
        if spans and t[k] - spans[-1][1] <= 0.05: spans[-1][1] = t[k]
        else: spans.append([t[k], t[k]])
    res[i] = [(round(a, 3), round(b + 0.005, 3)) for a, b in spans]
    print(f"s{i}: median {med:.0f} Hz, Oktavframes {int((v & (np.abs(r) > 0.75)).sum())}, Flatterinseln {len(flutter)}, Spannen {len(spans)}")
json.dump(res, open(f"{SRC}/fehler.json", "w"))
