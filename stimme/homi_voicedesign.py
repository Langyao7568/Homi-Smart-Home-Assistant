"""Gestaltet Homi-Stimmkandidaten mit dem lokalen Qwen3-TTS VoiceDesign (F:/Wuxia/.../stimmen-lokal).
Start: <stimmen-lokal>/.venv/Scripts/python.exe homi_voicedesign.py
"""
import json
import os
import random
import sys
import wave
from pathlib import Path

ROOT = Path("F:/Wuxia/neues-spiel-konzepte/audio/stimmen-lokal")
MODEL = ROOT / "models" / "Qwen3-TTS-12Hz-1.7B-VoiceDesign"
OUT = Path(__file__).with_name("kandidaten")
OUT.mkdir(exist_ok=True)
for k, v in {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}.items():
    os.environ.setdefault(k, v)

TEXT = "Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. Soll ich gute Nacht sagen?"
KANDIDATEN = [
    ("Kleiner Roboter", "A cheerful, bright, childlike voice of a small friendly robot mascot. Warm, curious and playful, slightly high pitch, clear articulation."),
    ("Cartoon-Figur", "A cute cartoon character with a high-pitched, bubbly and energetic voice, smiling while speaking, lively intonation."),
    ("Sanfter Junge", "A gentle, soft young boy voice, friendly and calm, warm timbre, relaxed tempo."),
    ("Fröhliches Mädchen", "A sweet young girl voice, lively and expressive, bright and happy, natural pace."),
    ("Digitaler Freund", "A small robot companion with a friendly mid-high voice and a light digital sparkle, precise and kind."),
    ("Weich und neutral", "An androgynous, youthful and warm voice, soft smile in the voice, neither clearly male nor female."),
    ("Frecher Helfer", "A playful cartoon sidekick, quick tempo, a little mischievous and funny, high energy."),
    ("Kinder-TV", "A soft and cozy voice like a children's TV host, warm, kind and reassuring, gentle melody."),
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
    for i, (name, desc) in enumerate(KANDIDATEN, start=1):
        seed = 1000 + i
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
        with torch.inference_mode():
            samples, rate = model.generate_voice_design(text=TEXT, language="German", instruct=desc, max_new_tokens=512)
        sig = np.asarray(samples[0], dtype=np.float32).reshape(-1)
        path = OUT / f"homi-{i}.wav"
        with wave.open(str(path), "wb") as w:
            w.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            w.writeframes(np.clip(sig * 32767, -32767, 32767).astype("<i2").tobytes())
        manifest.append({"nummer": i, "name": name, "beschreibung": desc, "seed": seed, "datei": path.name, "text": TEXT})
        print(f"{i} {name}: {len(sig) / rate:.1f} s", flush=True)
    (OUT / "kandidaten.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
