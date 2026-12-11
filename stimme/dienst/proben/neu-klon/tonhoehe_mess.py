import sys, json, numpy as np, soundfile as sf, parselmouth
D = sys.argv[1]; meta = json.load(open(f"{D}/meta.json", encoding="utf-8"))
for e in meta:
    x, sr = sf.read(f"{D}/g3-{e['i']:02d}.wav", dtype="float64")
    f = parselmouth.Sound(x, sampling_frequency=sr).to_pitch_ac(time_step=0.01, pitch_floor=120, pitch_ceiling=1200).selected_array["frequency"]
    v = f > 0
    e["f0"] = round(float(np.median(f[v])), 1)
    e["spruenge"] = int(sum(1 for k in range(1, len(f)) if v[k] and v[k-1] and abs(12*np.log2(f[k]/f[k-1])) > 4))
    e["spitze"] = round(float(np.abs(x).max()), 3)
json.dump(meta, open(f"{D}/meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for e in meta:
    print(f"{e['i']:02d} {e['dauer']:5.2f}s f0 {e['f0']:4.0f} spr {e['spruenge']} tr {e['treffer']:.2f} | {e['whisper']}")
