"""Hörproben: tiefere Homi-Varianten, ohne den Live-Dienst anzufassen."""
import sys
from pathlib import Path
import numpy as np, soundfile as sf, librosa
from scipy.signal import butter, sosfiltfilt

ROOT = Path(r"C:\Homi\stimme")
OUT = ROOT / "pruefung" / "tiefer"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "dienst"))
from server import VoiceEngine, normalize_text, DEFAULT_REF_TEXT

SATZ = "Hallo, ich bin Homi! Im Wohnzimmer sind es 21,5 °C und es ist jetzt 20:32 Uhr. Soll ich das Licht ein bisschen dimmen?"
REF = ROOT / "ref" / "de-1.wav"

def lowpass(y, sr, hz):
    return sosfiltfilt(butter(2, hz, fs=sr, output="sos"), y).astype(np.float32)

def tape_down(y, sr, semitones):
    # Langsamer abspielen: Tonhöhe und Formanten sinken gemeinsam, keine Vocoder-Artefakte.
    return librosa.resample(y, orig_sr=sr, target_sr=int(sr * 2 ** (semitones / 12))).astype(np.float32)

y, sr = sf.read(REF, dtype="float32")
refs = {
    "ref-minus3": tape_down(y, sr, 3),
    "ref-minus4-weich": lowpass(tape_down(y, sr, 4), sr, 5000),
}
for name, data in refs.items():
    sf.write(OUT / f"{name}.wav", data, sr)

engine = VoiceEngine(ROOT / "model" / "Qwen3-TTS-12Hz-1.7B-Base", REF, DEFAULT_REF_TEXT, "bfloat16", "cuda:0", 7)
satz = normalize_text(SATZ)
print("Satz:", satz)
original_prompt = engine._prompt

def run(name, prompt=None, post=None):
    engine._prompt = prompt or original_prompt
    samples, rate = engine.generate_samples(satz)
    if post:
        samples = post(samples, rate)
    peak = np.abs(samples).max()
    if peak > 0.98:
        samples = samples * (0.95 / peak)
    sf.write(OUT / f"{name}.wav", samples, rate)
    print("geschrieben", name)

run("0-aktuell")
for name in refs:
    prompt = engine._model.create_voice_clone_prompt(ref_audio=str(OUT / f"{name}.wav"), ref_text=DEFAULT_REF_TEXT)
    run({"ref-minus3": "A-warm-minus3", "ref-minus4-weich": "B-tiefer-weich-minus4"}[name], prompt)
run("C-nachbearbeitet-minus2", post=lambda s, r: lowpass(
    librosa.effects.time_stretch(librosa.effects.pitch_shift(s, sr=r, n_steps=-2.5), rate=0.94), r, 6000))
