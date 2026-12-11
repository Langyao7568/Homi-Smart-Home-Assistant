"""Stufe C: neue Referenzen aus G3-Korpus, direkt klonen (ohne Absenkung), gegen G3 heute vergleichen."""
import sys, json, time, dataclasses
from pathlib import Path
import numpy as np, soundfile as sf, torch, librosa, parselmouth
sys.path.insert(0, r"F:\EZ Tech & Solutions\homi\stimme\dienst")
from server import VoiceEngine, normalize_text, DEFAULT_REF_TEXT, DEFAULT_MODEL, DEFAULT_REF_AUDIO
from tonhoehe import lower_pitch
D = Path(sys.argv[1]); OUT = D / "vergleich"; OUT.mkdir(exist_ok=True)
meta = {e["i"]: e for e in json.load(open(D / "meta.json", encoding="utf-8"))}
SR = 24000

def concat(ids):
    gap = np.zeros(int(0.3 * SR), np.float32); parts, texts = [], []
    for i in ids:
        parts += [sf.read(D / f"g3-{i:02d}.wav", dtype="float32")[0], gap]; texts.append(meta[i]["text"])
    return np.concatenate(parts[:-1]), " ".join(texts)

R1_IDS = [2, 12, 19]
R2_IDS = [2, 12, 19, 8, 10, 23]
clean = [i for i, e in meta.items() if e["treffer"] >= 0.95 and e["spruenge"] == 0 and 260 <= e["f0"] <= 380]
print("saubere Clips fürs Mitteln:", len(clean), clean)

engine = VoiceEngine(DEFAULT_MODEL, DEFAULT_REF_AUDIO, DEFAULT_REF_TEXT, "bfloat16", "cuda:0", 7)
model = engine._model
heute = engine._prompt
def prompt(audio, text):
    return model.create_voice_clone_prompt(ref_audio=(audio, SR), ref_text=text)
a1, t1 = concat(R1_IDS); a2, t2 = concat(R2_IDS)
sf.write(OUT / "ref-R1.wav", a1, SR); sf.write(OUT / "ref-R2.wav", a2, SR)
p1, p2 = prompt(a1, t1), prompt(a2, t2)
emb = [model.create_voice_clone_prompt(ref_audio=(sf.read(D / f"g3-{i:02d}.wav", dtype="float32")[0], SR), x_vector_only_mode=True)[0].ref_spk_embedding for i in clean]
mean = torch.stack(emb).mean(0)
p3 = [dataclasses.replace(p1[0], ref_spk_embedding=mean)]
json.dump({"R1": {"ids": R1_IDS, "text": t1, "sek": len(a1)/SR}, "R2": {"ids": R2_IDS, "text": t2, "sek": len(a2)/SR}, "R3_mittel": clean},
          open(OUT / "referenzen.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

SAETZE = ["Hallo, ich bin Homi! Im Wohnzimmer sind es 21,5 °C und es ist jetzt 20:32 Uhr. Soll ich das Licht ein bisschen dimmen?",
          "Hallo, ich bin Homi!", "Okay.", "Das Licht ist aus.",
          "Guten Morgen! Draußen sind es -2 Grad, zieh dir lieber eine warme Jacke an."]
VARIANTEN = {"G3-heute": (heute, -2.5), "R1-direkt": (p1, 0), "R2-direkt": (p2, 0), "R3-direkt": (p3, 0)}

def measure(x):
    f = parselmouth.Sound(x.astype(np.float64), sampling_frequency=SR).to_pitch_ac(time_step=0.01, pitch_floor=120, pitch_ceiling=1200).selected_array["frequency"]
    v = f > 0
    jumps = int(sum(1 for k in range(1, len(f)) if v[k] and v[k-1] and abs(12*np.log2(f[k]/f[k-1])) > 4))
    s16 = librosa.resample(x, orig_sr=SR, target_sr=16000)
    return float(np.median(f[v])), float(librosa.feature.spectral_centroid(y=s16, sr=16000).mean()), jumps

for name, (pr, st) in VARIANTEN.items():
    engine._prompt = pr
    rows = []
    for k, satz in enumerate(SAETZE):
        text = normalize_text(satz)
        if torch.cuda.is_available(): torch.cuda.synchronize()
        t0 = time.perf_counter()
        s, r = engine.generate_samples(text)
        s = lower_pitch(s, r, st)
        dt = time.perf_counter() - t0
        sf.write(OUT / f"{name}-satz{k}.wav", s, r)
        hz, cent, j = measure(s)
        rows.append((hz, cent, j, dt, len(s)/r))
    print(f"RESULT {name}: " + " | ".join(f"{h:.0f}Hz br{c:.0f} spr{j} {t:.2f}s/{d:.2f}s" for h, c, j, t, d in rows), flush=True)
