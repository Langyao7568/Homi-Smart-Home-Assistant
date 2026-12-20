"""Satz 06 ohne Zeitmessung. Sprachcodes vor dem Codec und PCM danach vergleichen."""
import ctypes as c
from dataclasses import replace
from pathlib import Path
import tempfile
import wave

import numpy as np
import psutil

from messen import ANTWORTEN, TEMP, server
from profil import tabelle
from prototyp import VARIANTEN, port_optionen
import qwen06


def probe(v):
    port_optionen(v)
    lib = qwen06._library(v.dateien()[0])

    @c.CFUNCTYPE(None, c.c_int, c.c_char_p, c.c_void_p)
    def log(level, msg, user):
        if level >= 3:
            print("DLL-Fehler", level)

    lib.qt_log_set.argtypes = [type(log), c.c_void_p]
    lib.qt_log_set.restype = None
    lib.qt_log_set(log, None)
    engine = qwen06.Qwen06Engine(*v.dateien(), server.DEFAULT_QWEN_REF, server.DEFAULT_QWEN_TEXT,
                                 threads=4, seed=8)
    try:
        # ABI 6 schreibt alle 16 Codes je Frame in codes-full. Nur für diesen
        # Aufruf setzen und die übrigen Debug-Tensoren sofort wieder verwerfen.
        original = engine._lib.qt_synthesize
        with tempfile.TemporaryDirectory(dir=TEMP) as d:
            def mit_codes(ctx, params, out):
                params.dump = d.encode()
                return original(ctx, params, out)

            engine._lib.qt_synthesize = mit_codes
            blocks = []
            engine.synthesize(ANTWORTEN[6], blocks.append)
            raw = (Path(d)/"codes-full.bin").read_bytes()
        folge = [x.size//1920 for x in blocks]
        assert tuple(np.frombuffer(raw, "<i4", 3)) == (2, sum(folge), 16)
        codes = np.frombuffer(raw, "<f4", offset=12).reshape(sum(folge), 16)
        trim = qwen06.TrimStart()
        pcm = server.samples_to_pcm(np.concatenate([trim.feed(x) for x in blocks]))
        return folge, codes, np.frombuffer(pcm, "<i2").astype(int)
    finally:
        engine.close()
        lib.qt_log_set(type(log)(), None)


def vergleichen():
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    daten = {}
    for name in ("basis", "nativ", "rampe-nativ", "pool", "simd", "rampe"):
        v = replace(VARIANTEN["pool"], pool=False) if name == "nativ" else VARIANTEN[name]
        daten[name] = probe(v)
        folge, codes, pcm = daten[name]
        # Kontrolle gegen Aufnahmen ohne Debug-Ausgabe.
        archiv = "basis" if name == "nativ" else name
        quelle = TEMP/("hoerprobe/rampe-nativ" if name == "rampe-nativ" else f"{archiv}-4-last-1")
        with wave.open(str(quelle/"satz06.wav")) as w:
            assert w.readframes(w.getnframes()) == pcm.astype("<i2").tobytes(), name
        print(name, folge, codes.size, pcm.size, flush=True)

    rows = []
    for a, b in (("basis", "nativ"), ("nativ", "rampe-nativ"), ("nativ", "pool"),
                 ("pool", "simd"), ("simd", "rampe")):
        fa, ca, pa = daten[a]
        fb, cb, pb = daten[b]
        n, m = min(len(ca), len(cb)), min(len(pa), len(pb))
        delta = np.abs(pa[:m] - pb[:m])
        rows.append(dict(a=a, b=b, bloecke_a="/".join(map(str, fa)), bloecke_b="/".join(map(str, fb)),
                         codes_verglichen=n*16, codes_ungleich=np.count_nonzero(ca[:n] != cb[:n]),
                         samples_a=len(pa), samples_b=len(pb), pcm_verglichen=m,
                         pcm_ungleich=np.count_nonzero(delta), max_stufen=delta.max()))
    tabelle("klang-rampe-nativ-blockprobe", rows)


if __name__ == "__main__":
    vergleichen()
