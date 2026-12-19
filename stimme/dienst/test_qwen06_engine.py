"""Qwen06 ohne Modelle und ohne native Bibliothek."""

import argparse
import asyncio
import ctypes as c
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

import server
from qwen06 import Qwen06Engine, RATE, TrimStart, start_delay
from wyoming.audio import AudioChunk
from wyoming.tts import Synthesize, SynthesizeChunk, SynthesizeStart, SynthesizeStop


def block(ms, level=0.25):
    return np.full(ms * RATE // 1000, level, dtype=np.float32)


class QwenTest(unittest.TestCase):
    def test_puffer_mit_grossem_ersten_block(self):
        self.assertAlmostEqual(start_delay(len(block(40)), None), .56)
        self.assertAlmostEqual(start_delay(len(block(320)), None), .32)
        self.assertEqual(start_delay(len(block(660)), None), 0)
        self.assertEqual(start_delay(len(block(660)), 400), .4)

    def test_fehlende_bibliothek(self):
        with self.assertRaisesRegex(FileNotFoundError, "Bibliothek"):
            Qwen06Engine(Path("fehlt.dll"), Path("a"), Path("b"), Path("c"), "Text")

    def test_stillenschnitt_ueber_blockgrenze(self):
        trim = TrimStart()
        self.assertFalse(trim.feed(block(77, .009)).size)
        x = trim.feed(np.concatenate((block(13, .009), block(20, .011))))
        np.testing.assert_array_equal(x, np.concatenate((block(30, .009), block(20, .011))))
        np.testing.assert_array_equal(trim.feed(block(80, 0)), block(80, 0))

    def test_sofortiger_einsatz_bleibt_vollstaendig(self):
        np.testing.assert_array_equal(TrimStart().feed(block(80)), block(80))

    def test_aufwaermen_mit_standardreferenz_und_ohne_psola(self):
        args = argparse.Namespace(
            engine="qwen06", tonhoehe=None, qwen_ref_audio=None, qwen_ref_text=None,
            qwen_lib=None, qwen_talker=None, qwen_codec=None, qwen_threads=8,
            qwen_puffer_ms=None, seed=8,
        )
        with patch("server.Qwen06Engine") as create:
            create.return_value.synthesize.side_effect = lambda text, receive: receive(block(80))
            engine, rate = server._load_and_warm_up(args)
            self.assertEqual(rate, RATE)
            self.assertEqual(create.call_args.args[3].name, "1376.wav")
            self.assertEqual(engine.synthesize.call_args.args[0], server.WARMUP_TEXT)
            engine.after_answer.assert_called_once()
            args.tonhoehe = -.5
            with self.assertRaisesRegex(ValueError, "PSOLA"):
                server._load_and_warm_up(args)

    def test_prompt_nur_einmal_und_freigabe(self):
        lib = Mock()

        def defaults(p):
            p.abi = 6

        def extract(ctx, data, n, ref):
            ref.dim, ref.frames, ref.books = 1024, 10, 16
            return 0

        def synthesize(ctx, params, out):
            samples = block(80)
            ptr = samples.ctypes.data_as(c.POINTER(c.c_float))
            if not params.on_chunk(ptr, len(samples), None):
                return -5
            self.assertEqual(params.frames, 10)
            self.assertEqual(params.lang, b"german")
            return 0

        lib.qt_init_default_params.side_effect = defaults
        lib.qt_tts_default_params.side_effect = defaults
        lib.qt_extract_voice_ref.side_effect = extract
        lib.qt_synthesize.side_effect = synthesize
        with patch("qwen06._library", return_value=lib), patch("qwen06._reference", return_value=block(80)), \
                patch.dict("os.environ"):
            engine = Qwen06Engine(*[Path(__file__)] * 4, "Text")
            try:
                for sentence in ("Erster Satz.", "Zweiter Satz."):
                    engine.synthesize(sentence, lambda x: None)
                    engine.after_answer()
                with self.assertRaisesRegex(ValueError, "Empfang"):
                    engine.synthesize("Noch ein Satz.", Mock(side_effect=ValueError("Empfang")))
            finally:
                engine.close()
        lib.qt_extract_voice_ref.assert_called_once()
        lib.qt_voice_ref_free.assert_called_once()
        lib.qt_free.assert_called_once()


class WyomingTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.events = []
        self.ready = threading.Event()
        self.engine = Mock(spec=Qwen06Engine)
        self.engine.buffer_ms = 0
        pool = ThreadPoolExecutor(1)
        self.addCleanup(pool.shutdown)
        self.hook = Mock()
        self.handler = server.HomiHandler(
            None, None, engine=self.engine, rate=RATE, executor=pool,
            gpu_lock=asyncio.Lock(), webhook=self.hook, qwen_start="fest",
        )

        async def send(event):
            self.events.append(event)
            if AudioChunk.is_type(event.type):
                self.ready.set()
        self.handler.write_event = send

    async def test_audio_vor_satzende(self):
        def synthesize(sentence, receive):
            receive(block(80))
            # Der zweite Block entsteht erst nach Empfang des ersten.
            if not self.ready.wait(2):
                raise TimeoutError("Audio bis zum Satzende zurückgehalten")
            receive(block(160))

        self.engine.synthesize.side_effect = synthesize
        await self.handler._handle(Synthesize(text="Das Licht ist an.").event())
        self.assertEqual([e.type for e in self.events],
                         ["audio-start", "audio-chunk", "audio-chunk", "audio-stop"])
        self.assertEqual([e.data["timestamp"] for e in self.events], [0, 0, 80, 240])
        self.hook.fire.assert_called_once()
        self.engine.after_answer.assert_called_once()

    async def test_zahlen_und_startpuffer_nur_einmal(self):
        def synthesize(sentence, receive):
            receive(block(80, 0))
            receive(block(80))

        self.engine.synthesize.side_effect = synthesize
        self.engine.buffer_ms = 300
        with patch("server.asyncio.sleep") as sleep:
            for event in (SynthesizeStart(), SynthesizeChunk(text="Es ist 20:"),
                          SynthesizeChunk(text="32 Uhr. Draußen sind es 2 Grad."), SynthesizeStop()):
                await self.handler._handle(event.event())
            await self.handler._stream_task
            sleep.assert_awaited_once_with(.3)
        sentences = [c.args[0] for c in self.engine.synthesize.call_args_list]
        self.assertEqual(sentences, ["Es ist zwanzig Uhr zweiunddreißig.", "Draußen sind es zwei Grad."])
        self.assertEqual([e.type for e in self.events],
                         ["audio-start", "audio-chunk", "audio-chunk", "audio-stop", "synthesize-stopped"])
        self.assertEqual(self.events[-2].data["timestamp"], 220)
        self.hook.fire.assert_called_once()

    async def test_fehler_nach_erstem_block(self):
        def synthesize(sentence, receive):
            receive(block(80))
            raise RuntimeError("Codecfehler")

        self.engine.synthesize.side_effect = synthesize
        with self.assertRaisesRegex(RuntimeError, "Codecfehler"):
            await self.handler._handle(Synthesize(text="Das Licht ist an.").event())
        self.assertEqual([e.type for e in self.events], ["audio-start", "audio-chunk"])

    async def test_reine_stille_kein_webhook(self):
        self.engine.synthesize.side_effect = lambda text, receive: receive(block(80, 0))
        with self.assertRaisesRegex(ValueError, "kein hörbares Audio"):
            await self.handler._handle(Synthesize(text="Das Licht ist an.").event())
        self.hook.fire.assert_not_called()
        self.assertEqual(self.events, [])


if __name__ == "__main__":
    unittest.main()
