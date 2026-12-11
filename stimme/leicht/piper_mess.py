"""Piper auf dem Prozessor: Zeit pro Satz, Echtzeitfaktor, RAM. Mini-PC-Näherung über die Thread-Zahl.

Aufruf: python piper_mess.py <modell.onnx> <threads> <ausgabeordner> <kennung>
"""
import os
import sys
import time
import wave
from pathlib import Path

import onnxruntime
import psutil
from piper import PiperVoice

ROOT = Path(__file__).resolve().parent
modell, threads, ordner, kennung = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
ordner.mkdir(parents=True, exist_ok=True)

rss0 = psutil.Process().memory_info().rss
t = time.perf_counter()
voice = PiperVoice.load(modell)
opts = onnxruntime.SessionOptions()
opts.intra_op_num_threads = threads
opts.inter_op_num_threads = 1
voice.session = onnxruntime.InferenceSession(str(modell), sess_options=opts, providers=["CPUExecutionProvider"])
laden = time.perf_counter() - t

saetze = (ROOT / "vergleich.txt").read_text(encoding="utf-8").splitlines()
voice.synthesize_wav("Hallo.", wave.open(os.devnull, "wb"))  # Aufwärmen
print(f"{kennung}: {threads} Threads, Laden {laden:.2f}s")
for i, text in enumerate(saetze):
    start = time.perf_counter()
    erster = None
    rate, daten = None, bytearray()
    for chunk in voice.synthesize(text):
        if erster is None:
            erster = time.perf_counter() - start
        rate = chunk.sample_rate
        daten.extend(chunk.audio_int16_bytes)
    dt = time.perf_counter() - start
    dauer = len(daten) / 2 / rate
    with wave.open(str(ordner / f"{kennung}-satz{i}.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate), w.writeframes(bytes(daten))
    print(f"  satz{i}: {dauer:5.2f}s Audio, erster Ton {erster:.3f}s, gesamt {dt:.3f}s, RTF {dt / dauer:.3f}")
print(f"  RAM-Zuwachs {(psutil.Process().memory_info().rss - rss0) / 2**20:.0f} MB")
