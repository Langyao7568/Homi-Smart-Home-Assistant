"""Funktionsprüfungen ohne laufende Synthese, Lastprozess oder Netzwerk."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

import numpy as np

from messen import ANTWORTEN, TEMP, kurze_referenz, plan, server, kerne
from prototyp import Satzspeicher, VARIANTEN, einrichten, startpause
from profil import ALT, aus_log
from ruhe import differenz, warten
from spielraum import grenze
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.tts import Synthesize


class Pruefung(unittest.TestCase):
    def test_warten(self):
        with tempfile.TemporaryDirectory(dir=TEMP) as d, patch("ruhe.ROOT", Path(d)), \
                patch("ruhe.pruefen", side_effect=[dict(cpu=v, fremd=v, gpu=1, top={}) for v in (6,5,4.9)]), \
                patch("ruhe.time.sleep") as sleep, patch("builtins.print"):
            self.assertEqual(warten("test")["cpu"], 4.9)
            self.assertEqual(sleep.call_count, 2)
            sleep.assert_called_with(120)

    def test_abbruch(self):
        with tempfile.TemporaryDirectory(dir=TEMP) as d, patch("ruhe.ROOT", Path(d)), \
                patch("ruhe.pruefen", return_value=dict(cpu=30, fremd=30, gpu=1, top={})), \
                patch("ruhe.time.monotonic", side_effect=[0, 5300]), patch("builtins.print"):
            with self.assertRaises(TimeoutError):
                warten("test")

    def test_fremdlast(self):
        from types import SimpleNamespace
        a = (1, SimpleNamespace(idle=0), {1:(5,"test",20), 2:(1,"x",30)})
        b = (11, SimpleNamespace(idle=240), {1:(5,"test",60), 2:(1,"x",65), 3:(2,"x",5)})
        with patch("ruhe.N", 32):
            d = differenz(a,b,[1])
        self.assertEqual((d["cpu"], d["fremd"], d["top"]), (25,12.5,{"x":12.5}))

    def test_puffer(self):
        self.assertAlmostEqual(startpause(.8, 2400, 910), .11)
        self.assertEqual(startpause(.98, 2400, 910), 0)
        self.assertEqual(startpause(.4, 19200, 910), 0)
        self.assertAlmostEqual(grenze(dict(zeiten_s=[1.,1.5], samples=[4800,9600], rate=24000, stille_ms=30)),1.33)

    def test_cache(self):
        cache = Satzspeicher([("Hallo.",)])
        cache.speichere("a", ("Hallo.",), b"12")
        cache.speichere("a", ("individuell",), b"34")
        self.assertEqual(cache.hole("a", ("Hallo.",)), b"12")
        self.assertIsNone(cache.hole("b", ("Hallo.",)))
        self.assertIsNone(cache.hole("a", ("Hallo?",)))
        self.assertIsNone(cache.hole("a", ("individuell",)))

    def test_aufbau(self):
        self.assertEqual(len(list(plan(kerne()))), 5)
        self.assertEqual(len(ANTWORTEN), 18)
        with wave.open(str(kurze_referenz()[0]), "rb") as wav:
            self.assertEqual(wav.getnframes(), 74400)
        for v in VARIANTEN.values():
            self.assertTrue(all(f.exists() for f in v.dateien()))

    def test_profil(self):
        text = (ALT/".laufzeit/konsole.log").read_text("utf-8-sig")
        rows = aus_log(text)
        self.assertEqual(len(rows), 486)
        self.assertEqual(sum(r["frames"] for i,r in enumerate(rows) if i % 27), 6*2397)

    def test_pegelkopien(self):
        from qualitaet import AUSWAHL, lesen
        self.assertEqual(AUSWAHL,(0,3,6,7,14,16))
        for i in AUSWAHL:
            samples, rate = lesen(Path("vergleich")/f"satz{i:02}-Basis.wav")
            self.assertEqual(rate,44100)
            self.assertAlmostEqual(20*np.log10(np.sqrt(np.mean(samples**2))),-23,delta=.001)


class Wiedergabe(unittest.IsolatedAsyncioTestCase):
    async def test_wyoming_cache(self):
        # Dieselben zwei Sätze mit anderem Paketformat. Quelle sind kurze Testsignale.
        with tempfile.TemporaryDirectory(dir=TEMP) as d, patch.dict(os.environ), \
                patch.multiple(server, HomiHandler=server.HomiHandler, Qwen06Engine=server.Qwen06Engine,
                               TrimStart=server.TrimStart, start_delay=lambda *_: 0), ThreadPoolExecutor(1) as pool:
            einrichten(VARIANTEN["cache"],Path(d),4)

            class Dummy(server.Qwen06Engine):
                def __init__(self):
                    self.zaehler = 0
                    self.buffer_ms = 0

                def synthesize(self, sentence, receive):
                    self.zaehler += 1
                    receive(np.full(24000, self.zaehler/8, dtype=np.float32))

            engine = Dummy()
            h = server.HomiHandler(None, None, engine=engine, rate=24000, gpu_lock=asyncio.Lock(), executor=pool)
            events = []

            async def write(event):
                events.append(event)

            h.write_event = write

            async def abruf(text, version):
                events.clear()
                h._info = server.make_info(server._ATTRIBUTION, version)
                await h._handle(Synthesize(text=text).event())
                self.assertTrue(AudioStart.is_type(events[0].type))
                self.assertTrue(AudioStop.is_type(events[-1].type))
                chunks = [AudioChunk.from_event(event) for event in events[1:-1]]
                self.assertEqual([x.timestamp for x in chunks], list(range(0,len(chunks)*1000,1000)))
                return b"".join(x.audio for x in chunks)

            erste = await abruf(ANTWORTEN[0],"a")
            self.assertEqual(erste, await abruf(ANTWORTEN[0],"a"))
            self.assertEqual(engine.zaehler,2)
            self.assertNotEqual(erste, await abruf(ANTWORTEN[0],"b"))
            self.assertEqual(engine.zaehler,4)
            self.assertNotEqual(await abruf(ANTWORTEN[7],"b"), await abruf(ANTWORTEN[7],"b"))
            self.assertEqual(engine.zaehler,6)
            logs = [json.loads(s) for s in (Path(d)/"profil.jsonl").read_text("utf8").splitlines()]
            self.assertEqual(sum(r["art"]=="treffer" for r in logs),1)
