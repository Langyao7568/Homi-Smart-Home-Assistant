"""PC 1: Referenz-Verschiebung + Tiefpass durchprobieren; misst F0 auf Testsatz und zwei Kontrollsätzen."""
import os, sys
from pathlib import Path
import numpy as np, soundfile as sf, librosa, torch
from scipy.signal import butter, sosfiltfilt

HOMI = Path(r"F:\EZ Tech & Solutions\homi\stimme")
sys.path.insert(0, str(HOMI / "dienst"))
from zahlen_de import speak_numbers

MODEL = r"F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\models\Qwen3-TTS-12Hz-1.7B-Base"
REF = HOMI / "kandidaten" / "de-1.wav"
REF_TEXT = "Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. Soll ich gute Nacht sagen?"
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
SAETZE = [speak_numbers(s) for s in (
    "Hallo, ich bin Homi! Im Wohnzimmer sind es 21,5 °C und es ist jetzt 20:32 Uhr. Soll ich das Licht ein bisschen dimmen?",
    "Guten Morgen! Draußen sind es -2 Grad, zieh dir lieber eine warme Jacke an.",
    "Die Waschmaschine ist fertig. Soll ich dich in zehn Minuten noch einmal erinnern?",
)]
os.environ["HF_HUB_OFFLINE"] = "1"
from qwen_tts import Qwen3TTSModel
torch.backends.cudnn.enabled = False
model = Qwen3TTSModel.from_pretrained(MODEL, device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa", local_files_only=True)
y, sr = sf.read(REF, dtype="float32")

def f0(s, rate):
    s16 = librosa.resample(s, orig_sr=rate, target_sr=16000)
    f, v, _ = librosa.pyin(s16, fmin=60, fmax=600, sr=16000)
    return float(np.median(f[v & ~np.isnan(f)])), float(librosa.feature.spectral_centroid(y=s16, sr=16000).mean())

for spec in sys.argv[2:]:
    st, _, lp = spec.partition("@")
    if st.startswith("p"):  # dauererhaltend (Phase-Vocoder), Tempo bleibt
        ref = librosa.effects.pitch_shift(y, sr=sr, n_steps=-float(st[1:])).astype(np.float32)
    else:
        st = float(st)
        ref = librosa.resample(y, orig_sr=sr, target_sr=int(sr * 2 ** (st / 12))).astype(np.float32) if st else y
    if lp: ref = sosfiltfilt(butter(2, int(lp), fs=sr, output="sos"), ref).astype(np.float32)
    rp = OUT / f"ref-{spec}.wav"; sf.write(rp, ref, sr)
    with torch.inference_mode():
        prompt = model.create_voice_clone_prompt(ref_audio=str(rp), ref_text=REF_TEXT)
    werte = []
    for i, satz in enumerate(SAETZE):
        torch.manual_seed(7)
        with torch.inference_mode():
            wavs, rate = model.generate_voice_clone(text=satz, language="German", voice_clone_prompt=prompt,
                                                    max_new_tokens=min(1024, max(64, 32 + 2 * len(satz))))
        s = np.asarray(wavs[0], dtype=np.float32).reshape(-1)
        sf.write(OUT / f"{spec}-s{i}.wav", s, rate)
        hz, cent = f0(s, rate); werte.append((hz, cent, len(s) / rate))
    print(f"RESULT {spec}: test f0={werte[0][0]:.0f} cent={werte[0][1]:.0f} dauer={werte[0][2]:.2f} | "
          f"mittel f0={np.mean([w[0] for w in werte]):.0f} cent={np.mean([w[1] for w in werte]):.0f} | "
          + " ".join(f"{w[0]:.0f}" for w in werte), flush=True)
