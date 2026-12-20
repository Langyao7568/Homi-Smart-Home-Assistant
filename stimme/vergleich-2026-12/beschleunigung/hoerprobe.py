"""Ungetakteter Build-Hörtest ohne Wyoming, Lastprozess, Timer oder Ergebniseinträge."""
import argparse
import ctypes as c
import json
import os
import wave

import numpy as np
import psutil

from messen import TEMP, ANTWORTEN, server, kurze_referenz
from prototyp import RAMPE_NATIV, VARIANTEN, port_optionen
from qualitaet import KURZTEST, PROBEN
import qwen06


def render(name):
    var = VARIANTEN[name]
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    port_optionen(var)
    os.environ["OMP_NUM_THREADS"] = "4"
    dll, talker, codec = var.dateien()
    lib = qwen06._library(dll)
    prefixes = []
    pipeline = []
    blockfolgen = {}

    @c.CFUNCTYPE(None, c.c_int, c.c_char_p, c.c_void_p)
    def log(level, msg, user):
        if msg.startswith(b"[Homi] Prefix "):
            prefixes.append(int(msg.split()[-1]))
        if msg.startswith(b"[Homi] Pipeline "):
            pipeline.append(msg.decode().strip())
        if level >= 3:
            print(msg.decode("utf8", "replace"))

    lib.qt_log_set.argtypes = [type(log), c.c_void_p]
    lib.qt_log_set.restype = None
    lib.qt_log_set(log,None)
    ref = kurze_referenz() if var.referenz else (server.DEFAULT_QWEN_REF, server.DEFAULT_QWEN_TEXT)
    out = TEMP/"hoerprobe"/name
    out.mkdir(exist_ok=True, parents=True)
    engine = qwen06.Qwen06Engine(dll, talker, codec, *ref, threads=4, seed=8)
    try:
        engine.synthesize(server.WARMUP_TEXT, qwen06.TrimStart().feed)
        if var.pipeline:
            assert "[Homi] Pipeline 2+2" in pipeline, pipeline
        for i in PROBEN:
            samples = []
            blockfolgen[i] = []
            parts = server.take_sentences(ANTWORTEN[i], final=True)[0]
            if var.komma:
                parts[:1] = server.split_long_sentence(parts[0], min_length=35, min_head=12, min_tail=12)
            for part in parts:
                trim = qwen06.TrimStart()
                folge = []

                def empfangen(x):
                    if var.kurz:
                        assert x.size % 1920 == 0
                        folge.append(x.size // 1920)
                    samples.append(trim.feed(x))

                engine.synthesize(part, empfangen)
                assert trim.started
                if var.kurz:
                    assert folge[:6] == [1, 1, 1, 2, 2, 4] and max(folge) == 4, folge
                    blockfolgen[i].append(folge)
            pcm = server.samples_to_pcm(np.concatenate(samples))
            with wave.open(str(out/f"satz{i:02}.wav"),"wb") as w:
                w.setparams((1,2,24000,0,"NONE","NONE"))
                w.writeframes(pcm)
            print(name, i, "OK", flush=True)
        if var.pipeline:
            # Rückgabe false aus dem nativen Callback. Im nächsten Auftrag
            # dürfen weder ausstehende Pakete noch alter Codec-Zustand landen.
            def abbrechen(_):
                raise InterruptedError("Probe abgebrochen")

            try:
                engine.synthesize(ANTWORTEN[14], abbrechen)
            except InterruptedError:
                pass
            else:
                raise AssertionError("Abbruch nicht weitergegeben")
            trim, blocks = qwen06.TrimStart(), []
            engine.synthesize(ANTWORTEN[14], lambda x: blocks.append(trim.feed(x)))
            with wave.open(str(out/"satz14.wav"), "rb") as w:
                assert w.readframes(w.getnframes()) == server.samples_to_pcm(np.concatenate(blocks))
            print(name, "Abbruch und Folgeauftrag OK", flush=True)
    finally:
        engine.close()
    if var.kv:
        assert prefixes[0] == 0 and min(prefixes[1:]) > 0
    if var.kurz:
        (out/"bloecke.json").write_text(json.dumps(blockfolgen, indent=2), encoding="utf8")
    (out/"prefix.json").write_text(json.dumps(prefixes), encoding="utf8")
    lib.qt_log_set(type(log)(), None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("varianten", choices=(*KURZTEST, "kombi", *RAMPE_NATIV), nargs="+")
    for variante in parser.parse_args().varianten:
        render(variante)
