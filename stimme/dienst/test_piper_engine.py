"""Tests für die Piper-Engine (python -m unittest test_piper_engine).

Die Tests mit echtem Modell laufen nur, wenn piper-tts installiert ist und das Modell
gefunden wird: HOMI_PIPER_MODELL, sonst ../piper/ oder ../leicht/paket/.
"""

import argparse
import asyncio
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

try:
    import server
    from server import HomiHandler, PiperEngine, pitch_for
    from wyoming.info import Describe
    from wyoming.tts import Synthesize, SynthesizeChunk, SynthesizeStart, SynthesizeStop
except ImportError as error:  # regex/wyoming fehlen außerhalb der Dienst-venv
    raise unittest.SkipTest(f"server.py nicht importierbar: {error}") from error

HERE = Path(__file__).resolve().parent
_KANDIDATEN = [
    os.environ.get("HOMI_PIPER_MODELL", ""),
    HERE.parent / "piper" / "de_DE-homi-medium.onnx",
    HERE.parent / "leicht" / "paket" / "de_DE-homi-medium.onnx",
]
MODELL = next((Path(p) for p in _KANDIDATEN if p and Path(p).is_file()), None)
LANG = "Im Wohnzimmer sind es gerade 21 Grad, die Heizung läuft aber trotzdem noch weiter."


def _piper_da() -> bool:
    try:
        import piper  # noqa: F401
    except ImportError:
        return False
    return MODELL is not None


class OhneModellTest(unittest.TestCase):
    def test_fehlendes_modell(self):
        with self.assertRaises(FileNotFoundError):
            PiperEngine(Path("gibt-es-nicht.onnx"))

    def test_tonhoehe_standard_je_engine(self):
        self.assertEqual(pitch_for(argparse.Namespace(engine="g3", tonhoehe=None)), -2.5)
        self.assertEqual(pitch_for(argparse.Namespace(engine="piper", tonhoehe=None)), 0.0)
        self.assertEqual(pitch_for(argparse.Namespace(engine="piper", tonhoehe=-1.0)), -1.0)

    def test_standard_engine_bleibt_g3(self):
        self.assertEqual(server.DEFAULT_ENGINE, "g3")


@unittest.skipUnless(_piper_da(), "piper-tts oder Piper-Modell fehlt")
class MitModellTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = PiperEngine(MODELL, threads=4)

    def test_erzeugt_pcm(self):
        audio, rate = self.engine.generate("Das Licht im Wohnzimmer ist jetzt aus.")
        self.assertEqual(rate, 22050)
        sekunden = len(audio) / (rate * 2)
        self.assertGreater(sekunden, 1.0)
        self.assertLess(sekunden, 6.0)
        self.engine.after_answer()  # darf nichts tun und nicht scheitern

    def make_handler(self, *, split_first=False):
        handler = object.__new__(HomiHandler)
        handler.saetze, handler.log = [], []
        engine = self.engine

        class Aufzeichner:
            def generate(_self, satz):
                handler.saetze.append(satz)
                return engine.generate(satz)

            def after_answer(_self):
                engine.after_answer()

        class Hook:
            def __init__(_self, name):
                _self.name = name

            def fire(_self):
                handler.log.append(_self.name)

        handler._engine, handler._rate = Aufzeichner(), 22050
        handler._executor = ThreadPoolExecutor(1)
        handler._split_first = split_first
        handler._stream_task = handler._stream_queue = None
        handler._webhook = Hook("ton_start")
        handler._synthesis_webhook = Hook("synthese_start")
        handler._info = server.make_info(server._PIPER_ATTRIBUTION)

        async def write_event(event):
            handler.log.append(event.type)

        handler.write_event = write_event
        return handler

    def test_synthesize_webhooks_und_zahlen(self):
        handler = self.make_handler()

        async def go():
            handler._gpu_lock = asyncio.Lock()
            await handler._handle(Synthesize(text="Draußen sind es 21 Grad. Das Licht ist aus.").event())

        asyncio.run(go())
        log = handler.log
        self.assertEqual(log[0], "synthese_start")
        self.assertEqual(log.count("synthese_start"), 1)
        self.assertEqual(log.count("ton_start"), 1)
        self.assertLess(log.index("audio-start"), log.index("ton_start"))
        self.assertEqual(log[-1], "audio-stop")
        self.assertIn("einundzwanzig", handler.saetze[0])  # zahlen_de vor Piper

    def test_streaming_mit_satzteilung(self):
        handler = self.make_handler(split_first=True)

        async def go():
            handler._gpu_lock = asyncio.Lock()
            await handler._handle(SynthesizeStart().event())
            await handler._handle(SynthesizeChunk(text=LANG + " Gute Nacht!").event())
            await handler._handle(SynthesizeStop().event())
            await handler._stream_task

        asyncio.run(go())
        self.assertEqual(handler.log.count("synthese_start"), 1)
        self.assertEqual(handler.log.count("ton_start"), 1)
        self.assertEqual(len(handler.saetze), 3)  # erster Satz geteilt, zweiter nicht
        self.assertTrue(handler.saetze[0].endswith("Grad,"))

    def test_describe_meldet_piper_mit_gleichem_stimmnamen(self):
        handler = self.make_handler()
        gesendet = []

        async def write_event(event):
            gesendet.append(event)

        handler.write_event = write_event
        asyncio.run(handler._handle(Describe().event()))
        tts = gesendet[0].data["tts"][0]
        self.assertIn("Piper", tts["attribution"]["name"])
        self.assertEqual(tts["voices"][0]["name"], "homi-de1")


if __name__ == "__main__":
    unittest.main()
