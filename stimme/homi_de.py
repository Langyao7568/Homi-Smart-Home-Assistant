"""Runde 3: zwischen Mix D (frech) und Mix E (Roboter, digital)."""
import json
import os
import random
import sys
import wave
from pathlib import Path

ROOT = Path("F:/Wuxia/neues-spiel-konzepte/audio/stimmen-lokal")
MODEL = ROOT / "models" / "Qwen3-TTS-12Hz-1.7B-VoiceDesign"
OUT = Path(__file__).with_name("kandidaten")
for k, v in {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}.items():
    os.environ.setdefault(k, v)

TEXT = "Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. Soll ich gute Nacht sagen?"
DEUTSCH = " Native German speaker with clear standard German pronunciation (Hochdeutsch), absolutely no foreign or Russian accent."
BASIS = "A small friendly robot mascot with a bright, slightly high, childlike voice, playful and a little mischievous, quick and lively tempo, smiling while speaking."
DE = "A cheeky little robot sidekick with a high, bright voice and a light digital, slightly synthetic crispness, funny and mischievous, energetic and fast, cheerful."
VARIANTEN = [
    ("DE 1", DE, 3001),
    ("DE 2", DE, 3002),
    ("DE 3", DE, 3003),
    ("DE 4 – mehr digital", "A cheeky little robot with a high, bright voice and a clearly digital, robotic shimmer, funny and mischievous, fast and cheerful.", 3004),
    ("DE 5 – mehr frech", "A very cheeky, funny little robot sidekick, high bright voice with a subtle digital edge, quick and bouncy, grinning while speaking.", 3005),
    ("DE 6 – Mitte", "A playful little robot buddy, high and bright, cheeky and funny, with a soft digital sparkle in the voice, lively tempo.", 3006),
]

def main():
    import numpy as np
    import torch
    from qwen_tts import Qwen3TTSModel

    if not torch.cuda.is_available():
        sys.exit("Keine GPU (ROCm/CUDA) verfügbar.")
    model = Qwen3TTSModel.from_pretrained(str(MODEL), device_map="cuda:0", dtype=torch.float32,
                                          attn_implementation="sdpa", local_files_only=True)
    manifest = []
    for i, (name, desc, seed) in enumerate(VARIANTEN, start=1):
        desc = desc + DEUTSCH
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
        with torch.inference_mode():
            samples, rate = model.generate_voice_design(text=TEXT, language="German", instruct=desc, max_new_tokens=512)
        sig = np.asarray(samples[0], dtype=np.float32).reshape(-1)
        path = OUT / f"de-{i}.wav"
        with wave.open(str(path), "wb") as w:
            w.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            w.writeframes(np.clip(sig * 32767, -32767, 32767).astype("<i2").tobytes())
        manifest.append({"nummer": i, "name": name, "beschreibung": desc, "seed": seed, "datei": path.name, "text": TEXT})
        print(f"{i} {name}: {len(sig) / rate:.1f} s", flush=True)
    (OUT / "de.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
