"""Runde 3: Zwischenstufen D/E; ursprünglich Mischungen aus 'Kleiner Roboter' (1) und 'Frecher Helfer' (7), akzentfrei hochdeutsch."""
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
VARIANTEN = [
    ("DE 1", "A cheeky little robot sidekick with a bright, slightly high voice and a light digital crispness, funny and mischievous, energetic, cheerful.", 2004),
    ("DE 2", "A cheeky little robot sidekick with a bright, slightly high voice and a light digital crispness, funny and mischievous, energetic, cheerful.", 2005),
    ("DE 3", "A cheeky little robot sidekick with a bright, slightly high voice and a light digital crispness, funny and mischievous, energetic, cheerful.", 3101),
    ("DE 4", "A cute, cheeky small robot, high and bright voice with a subtle digital sparkle, playful and funny, fast and lively, cheerful.", 3102),
    ("DE 5", "A cute, cheeky small robot, high and bright voice with a subtle digital sparkle, playful and funny, fast and lively, cheerful.", 3103),
    ("DE 6", "A mischievous little robot buddy with a bright, slightly high, crisp voice, curious and witty, quick tempo, always grinning.", 3104),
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
