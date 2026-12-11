"""Whisper-Abgleich für den G3-Korpus: schreibt korpus/whisper.tsv (nr, treffer, erkannt)."""
import difflib
import re
import sys
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parent
KORPUS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "korpus"
MODELL = r"F:/EZ Tech & Solutions/virtueller-prototyp/voice/models/faster-whisper-small"


def norm(s: str) -> list[str]:
    return re.sub(r"[^\wäöüß ]", " ", s.lower()).split()


def main():
    m = WhisperModel(MODELL, device="cpu", compute_type="int8", cpu_threads=16)
    zeilen = [z.split("\t") for z in (KORPUS / "erzeugt.tsv").read_text(encoding="utf-8").splitlines()]
    fertig = set()
    ziel = KORPUS / "whisper.tsv"
    if ziel.exists():
        fertig = {z.split("\t")[0] for z in ziel.read_text(encoding="utf-8").splitlines()}
    with open(ziel, "a", encoding="utf-8") as out:
        for nr, _, text in zeilen:
            if nr in fertig:
                continue
            with wave.open(str(KORPUS / "wav" / f"{nr}.wav")) as w:
                sr = w.getframerate()
                y = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
            y = np.interp(np.arange(0, len(y), sr / 16000), np.arange(len(y)), y).astype(np.float32)
            segs, _ = m.transcribe(y, language="de", beam_size=1)
            erkannt = " ".join(s.text.strip() for s in segs)
            treffer = difflib.SequenceMatcher(None, norm(text), norm(erkannt)).ratio()
            out.write(f"{nr}\t{treffer:.3f}\t{erkannt}\n")
            out.flush()


main()
