"""Test: DE 1 mit dem Qwen3-TTS-Base-Modell klonen und Tempo messen."""
import os
import time
import wave
from pathlib import Path

ROOT = Path("F:/Wuxia/neues-spiel-konzepte/audio/stimmen-lokal")
MODEL = ROOT / "models" / "Qwen3-TTS-12Hz-1.7B-Base"
OUT = Path(__file__).with_name("kandidaten")
for k, v in {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}.items():
    os.environ.setdefault(k, v)

REF = OUT / "de-1.wav"
REF_TEXT = "Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. Soll ich gute Nacht sagen?"
SAETZE = ["Okay, das Licht im Wohnzimmer ist jetzt aus.",
          "Saugi ist gerade unterwegs und putzt die Küche. Soll ich ihn danach in die Station schicken?"]


def main():
    import numpy as np
    import torch
    from qwen_tts import Qwen3TTSModel

    t = time.time()
    model = Qwen3TTSModel.from_pretrained(str(MODEL), device_map="cuda:0", dtype=torch.float32,
                                          attn_implementation="sdpa", local_files_only=True)
    print(f"Laden: {time.time() - t:.1f} s", flush=True)
    prompt = model.create_voice_clone_prompt(ref_audio=str(REF), ref_text=REF_TEXT)
    for i, s in enumerate(SAETZE * 2, start=1):
        torch.manual_seed(7)
        t = time.time()
        with torch.inference_mode():
            samples, rate = model.generate_voice_clone(text=s, language="German", voice_clone_prompt=prompt,
                                                       max_new_tokens=512)
        dauer = time.time() - t
        sig = np.asarray(samples[0], dtype=np.float32).reshape(-1)
        if i <= 2:
            with wave.open(str(OUT / f"klon-{i}.wav"), "wb") as w:
                w.setparams((1, 2, rate, 0, "NONE", "not compressed"))
                w.writeframes(np.clip(sig * 32767, -32767, 32767).astype("<i2").tobytes())
        print(f"{i}: {len(sig) / rate:.1f} s Audio in {dauer:.1f} s", flush=True)


if __name__ == "__main__":
    main()
