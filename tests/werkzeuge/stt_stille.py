# -*- coding: utf-8 -*-
"""Schickt Stille und leises Rauschen an Whisper (BUG-08 / BUG-23). Token aus HA_TOKEN, wird nie ausgegeben."""
import io, json, os, random, struct, sys, urllib.request, wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "werkzeuge"))
from lokal import lokaler_wert

HA = lokaler_wert("HA_URL").rstrip("/")
TOK = os.environ["HA_TOKEN"]


def wav(seconds, noise=0):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        rnd = random.Random(7)
        w.writeframes(b"".join(struct.pack("<h", rnd.randint(-noise, noise) if noise else 0) for _ in range(int(16000 * seconds))))
    return buf.getvalue()


def stt(data):
    req = urllib.request.Request(HA + "/api/stt/stt.faster_whisper", data=data, headers={
        "Authorization": "Bearer " + TOK,
        "X-Speech-Content": "format=wav; codec=pcm; sample_rate=16000; bit_rate=16; channel=1; language=de"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


for name, sec, noise in [("Stille 0,2 s", 0.2, 0), ("Stille 2 s", 2, 0), ("Stille 5 s", 5, 0),
                         ("Rauschen leise 3 s", 3, 200), ("Rauschen mittel 3 s", 3, 2000), ("Rauschen laut 5 s", 5, 8000)]:
    try:
        res = stt(wav(sec, noise))
        print("%-22s -> %r (%s)" % (name, res.get("text"), res.get("result")), flush=True)
    except Exception as e:  # noqa
        print("%-22s -> Fehler %s" % (name, e), flush=True)
