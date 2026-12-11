"""Stufe A: alle Sätze in G3 (heutiger Klon + PSOLA -2,5) erzeugen; zusätzlich Roh-Ausgabe speichern."""
import sys, json, time
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, r"F:\EZ Tech & Solutions\homi\stimme\dienst")
from server import VoiceEngine, normalize_text, DEFAULT_REF_TEXT, DEFAULT_MODEL, DEFAULT_REF_AUDIO
from tonhoehe import lower_pitch
OUT = Path(sys.argv[1])
engine = VoiceEngine(DEFAULT_MODEL, DEFAULT_REF_AUDIO, DEFAULT_REF_TEXT, "bfloat16", "cuda:0", 7)
meta = []
for i, line in enumerate((OUT / "saetze.txt").read_text(encoding="utf-8").splitlines()):
    text = normalize_text(line)
    s, r = engine.generate_samples(text)
    g = lower_pitch(s, r, -2.5)
    sf.write(OUT / f"g3-{i:02d}.wav", g, r)
    meta.append({"i": i, "original": line, "text": text, "dauer": len(g) / r})
    print(i, f"{len(g)/r:.2f}s", text, flush=True)
(OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
