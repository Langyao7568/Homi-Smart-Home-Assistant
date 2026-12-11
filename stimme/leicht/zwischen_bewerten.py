"""Bewertet Hörproben eines Piper-Zwischenstands gegen G3.

Aufruf: python zwischen_bewerten.py whisper|ton <ordner> <kennung>
  whisper: braucht faster_whisper (Prototyp-venv), schreibt <ordner>/<kennung>-whisper.tsv
  ton:     braucht parselmouth (stimmen-lokal-venv), schreibt <ordner>/<kennung>-ton.tsv
Die Sätze kommen aus vergleich.txt, die Dateien heißen <kennung>-satzN.wav.
"""
import difflib
import re
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
modus, ordner, kennung = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
saetze = (ROOT / "vergleich.txt").read_text(encoding="utf-8").splitlines()


def lade(pfad: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(pfad)) as w:
        sr = w.getframerate()
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768, sr


def norm(s: str) -> list[str]:
    return re.sub(r"[^\wäöüß ]", " ", s.lower()).split()


zeilen = []
if modus == "whisper":
    from faster_whisper import WhisperModel

    m = WhisperModel(r"F:/EZ Tech & Solutions/virtueller-prototyp/voice/models/faster-whisper-small",
                     device="cpu", compute_type="int8", cpu_threads=8)
    for i, text in enumerate(saetze):
        y, sr = lade(ordner / f"{kennung}-satz{i}.wav")
        y = np.interp(np.arange(0, len(y), sr / 16000), np.arange(len(y)), y).astype(np.float32)
        segs, _ = m.transcribe(y, language="de", beam_size=1)
        erkannt = " ".join(s.text.strip() for s in segs)
        zeilen.append(f"satz{i}\t{difflib.SequenceMatcher(None, norm(text), norm(erkannt)).ratio():.3f}\t{erkannt}")
else:
    import parselmouth

    for i in range(len(saetze)):
        snd = parselmouth.Sound(str(ordner / f"{kennung}-satz{i}.wav"))
        f0 = snd.to_pitch_ac(pitch_floor=180, pitch_ceiling=1000).selected_array["frequency"]
        f0 = f0[f0 > 0]
        zeilen.append(f"satz{i}\t{float(np.median(f0)) if len(f0) else 0:.1f}")
(ordner / f"{kennung}-{modus}.tsv").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
