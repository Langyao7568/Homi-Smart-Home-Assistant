"""Erzeugt den G3-Korpus auf PC 1 (GPU): heutiger Klon + PSOLA -2,5 HT, wie der Betriebsdienst.

Fortsetzbar: vorhandene WAVs werden übersprungen. Ausgabe korpus/wav/NNNN.wav (24 kHz) und
korpus/erzeugt.tsv (nr, dauer, text).
"""
import sys
import time
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "dienst"))
from server import VoiceEngine, normalize_text, DEFAULT_REF_TEXT, DEFAULT_MODEL, DEFAULT_REF_AUDIO  # noqa: E402
from tonhoehe import lower_pitch  # noqa: E402

LISTE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "korpus" / "saetze.txt"
WAV = LISTE.parent / "wav"
WAV.mkdir(parents=True, exist_ok=True)

engine = VoiceEngine(DEFAULT_MODEL, DEFAULT_REF_AUDIO, DEFAULT_REF_TEXT, "bfloat16", "cuda:0", 7, free_cache=True)
zeilen = LISTE.read_text(encoding="utf-8").splitlines()
start = time.perf_counter()
with open(LISTE.parent / "erzeugt.tsv", "a", encoding="utf-8") as log:
    for i, satz in enumerate(zeilen):
        ziel = WAV / f"{i:04d}.wav"
        if ziel.exists():
            continue
        s, r = engine.generate_samples(normalize_text(satz))
        g = lower_pitch(s, r, -2.5)
        sf.write(ziel, g, r)
        log.write(f"{i:04d}\t{len(g) / r:.2f}\t{satz}\n")
        log.flush()
        if i % 50 == 0:
            engine.after_answer()
            print(f"{i}/{len(zeilen)} nach {(time.perf_counter() - start) / 60:.1f} min", flush=True)
print("fertig", flush=True)
