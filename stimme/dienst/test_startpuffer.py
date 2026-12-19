"""Startpuffer mit simulierten Codec-Blöcken, ohne Modell oder Netzwerk."""

import asyncio
import os
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock, patch

import server
from qwen06 import RATE, Qwen06Engine, StartBuffer
from test_qwen06_engine import block
from wyoming.audio import AudioChunk
from wyoming.tts import Synthesize, SynthesizeChunk, SynthesizeStart, SynthesizeStop


class StartBufferTest(unittest.TestCase):
    def test_lueckenlos_bei_rtf_1_2(self):
        buffer = StartBuffer()
        buffer.extend(["a" * 36])
        audio = 0.0
        start = None
        for ms in (80, 160, 320, 640, 640, 320, 80):
            arrival = 1.2 * (audio + ms / 1000)
            if start is None:
                if buffer.ready(arrival, ms * RATE // 1000, 0, complete=True):
                    start = arrival
            else:
                self.assertLessEqual(arrival, start + audio)
            audio += ms / 1000
        self.assertAlmostEqual(start, 1.44)
        self.assertAlmostEqual(buffer.rtf, 1.2)

    def test_folgesatz_braucht_mehr_vorrat(self):
        for complete in (False, True):
            for count in (1, 2):
                buffer = StartBuffer()
                buffer.extend(["a" * 36] * count)
                self.assertFalse(buffer.ready(.672, int(.56 * RATE), 0, complete=complete))
                self.assertEqual(buffer.ready(1.44, int(.64 * RATE), 0, complete=complete), count == 1)

    def test_auto_untergrenze_bei_rechnung_und_spaetem_pcm(self):
        buffer = StartBuffer()
        buffer.extend(["Das Licht ist an."])
        self.assertFalse(buffer.ready(.1, len(block(80)), 0, complete=False))
        self.assertFalse(buffer.ready(.2, len(block(640)), 0, complete=False))
        self.assertAlmostEqual(buffer.release_at, .66)
        self.assertTrue(buffer.ready(.67, len(block(640)), 0, complete=False))

        for first, expected in ((2.2, 2.52), (2.4, 2.57), (3, 2.57)):
            buffer = StartBuffer()
            self.assertEqual(buffer.ready(first, len(block(320)), 0, complete=False),
                             first >= expected)
            self.assertAlmostEqual(buffer.release_at, expected)

    def test_folgesatz_waehrend_auto_wartezeit_erhoeht_bedarf(self):
        buffer = StartBuffer()
        buffer.extend(["Das Licht ist an."])
        buffer.ready(.1, len(block(80)), 0, complete=False)
        buffer.ready(.45, len(block(640)), 0, complete=False)
        self.assertAlmostEqual(buffer.release_at, .66)
        buffer.extend(["Die Heizung ist aus."])
        self.assertEqual(buffer.release_at, buffer.deadline)

    def test_nur_vier_intervalle_und_kein_angeschnittener_block(self):
        buffer = StartBuffer(max_ms=10000)
        buffer.extend(["Erster Satz.", "Zweiter Satz."])
        for i, t in enumerate((.1, .5, .6, .7, .8, .9)):
            self.assertFalse(buffer.ready(t, RATE // 10, 0, complete=False))
            if i == 4:
                self.assertAlmostEqual(buffer.rtf, 1.75)
        self.assertAlmostEqual(buffer.rtf, 1)
        self.assertFalse(buffer.ready(1.4, RATE // 100, 1, complete=False))
        self.assertAlmostEqual(buffer.rtf, 1)

    def test_frist_auch_ohne_textende_oder_vorheriges_pcm(self):
        buffer = StartBuffer()
        self.assertEqual(buffer.deadline, 2.25)
        self.assertFalse(buffer.ready(2.249, RATE, 0, complete=False))
        self.assertTrue(buffer.ready(2.25, RATE, 0, complete=False))
        self.assertTrue(StartBuffer().ready(3, RATE, 0, complete=True))

    def test_argumente_und_umgebung(self):
        def options(*args):
            with patch("sys.argv", ["server.py", "--engine", "qwen06", *args]), \
                    patch("logging.basicConfig"), patch.object(server, "_serve") as serve:
                self.assertEqual(server.main(), 0)
                parsed = serve.await_args.args[0]
                return parsed.qwen_start, parsed.qwen_start_max_ms

        with patch.dict(os.environ):
            os.environ.pop("HOMI_QWEN_START", None)
            os.environ.pop("HOMI_QWEN_START_MAX_MS", None)
            self.assertEqual(options(), ("adaptiv", 2250))
            os.environ.update(HOMI_QWEN_START="fest", HOMI_QWEN_START_MAX_MS="900")
            self.assertEqual(options(), ("fest", 900))
            self.assertEqual(options("--qwen-start", "adaptiv", "--qwen-start-max-ms", "0"),
                             ("adaptiv", 0))


class AusgabeTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = Mock(spec=Qwen06Engine)
        self.engine.buffer_ms = 0
        self.events = []
        self.sent = threading.Event()
        self.pool = ThreadPoolExecutor(1)
        self.addCleanup(self.pool.shutdown)
        self.handler = server.HomiHandler(
            None, None, engine=self.engine, rate=RATE, executor=self.pool,
            gpu_lock=asyncio.Lock(), webhook=Mock(),
        )
        self.addAsyncCleanup(self.handler.disconnect)

        async def write(event):
            self.events.append(event)
            if AudioChunk.is_type(event.type):
                self.sent.set()
        self.handler.write_event = write

    async def test_mehrere_saetze_vor_ausgabe_und_pcm_in_reihenfolge(self):
        def synthesize(sentence, receive):
            self.assertFalse(self.sent.is_set())
            receive(block(80, self.engine.synthesize.call_count / 10))

        self.engine.synthesize.side_effect = synthesize
        text = "Das Licht ist an. Das Fenster ist zu. Der Ofen ist aus."
        with self.assertLogs("homi-stimme", level="INFO") as log:
            await self.handler._handle(Synthesize(text=text).event())
        self.assertEqual(self.engine.synthesize.call_count, 3)
        self.assertEqual([e.type for e in self.events], ["audio-start", "audio-chunk", "audio-stop"])
        self.assertEqual(self.events[1].payload,
                         b"".join(server.samples_to_pcm(block(80, n / 10)) for n in (1, 2, 3)))
        self.assertEqual(self.events[-1].data["timestamp"], 240)
        self.handler._webhook.fire.assert_called_once()
        self.assertNotIn("Licht", str(log.output))
        self.assertRegex(log.output[-1], r"Startmodus adaptiv, Wartezeit ab Anfrage \d+ ms, "
                                         r"ab erstem Satz \d+ ms, geschätzter RTF")

    async def test_streaming_zwei_sekunden_bis_zum_ersten_chunk(self):
        async def synthesize(engine, sentence, send):
            clock.perf_counter.return_value = 12.4
            await send(server.samples_to_pcm(block(320)))
            await asyncio.sleep(0)
            clock.perf_counter.return_value = 13.04
            await send(server.samples_to_pcm(block(640)))

        with patch("server.time") as clock, patch.object(self.handler, "_stream_qwen", synthesize), \
                self.assertLogs("homi-stimme", level="INFO") as log:
            clock.perf_counter.return_value = 10
            await self.handler._handle(SynthesizeStart().event())
            clock.perf_counter.return_value = 12
            await self.handler._handle(SynthesizeChunk(text="Das Licht ist an.").event())
            self.assertTrue(await asyncio.to_thread(self.sent.wait, 1), "Freigabe vor SynthesizeStop")
            await self.handler._handle(SynthesizeStop().event())
            await self.handler._stream_task
        self.assertIn("ab Anfrage 3040 ms, ab erstem Satz 1040 ms, geschätzter RTF 1.00", log.output[-1])

    async def test_zweiter_satz_waehrend_der_ersten_synthese(self):
        first, second = "a" * 35 + ".", "b" * 35 + "."
        starts = []

        async def synthesize(engine, sentence, send):
            if sentence == first:
                clock.perf_counter.return_value = .672
                await send(server.samples_to_pcm(block(560)))
                await self.handler._handle(SynthesizeChunk(text=second).event())
                # Bei 1,44 s reicht der Vorrat nur für den ersten Satz.
                for t in (1.44, 1.64):
                    clock.perf_counter.return_value = t
                    await send(server.samples_to_pcm(block(640)))
                    await asyncio.sleep(0)
                    starts.append(self.sent.is_set())
            else:
                await send(server.samples_to_pcm(block(80)))

        with patch("server.time") as clock, patch.object(self.handler, "_stream_qwen", synthesize):
            clock.perf_counter.return_value = 0
            await self.handler._handle(SynthesizeStart().event())
            await self.handler._handle(SynthesizeChunk(text=first).event())
            self.assertTrue(await asyncio.to_thread(self.sent.wait, 1))
            await self.handler._handle(SynthesizeStop().event())
            await self.handler._stream_task
        self.assertEqual(starts, [False, True])
        self.assertEqual(self.events[-2].data["timestamp"], 1920)

    async def test_frist_zwischen_bloecken_ab_erstem_satz(self):
        def synthesize(sentence, receive):
            clock.perf_counter.return_value = 14.22
            receive(block(640))
            self.assertTrue(self.sent.wait(1), "Der Timer hat vorhandenes PCM nicht freigegeben")
            receive(block(160))

        self.engine.synthesize.side_effect = synthesize
        # Beim ersten Paket bleiben nur 30 ms von der Standardfrist übrig.
        with patch("server.time") as clock, patch("server.asyncio.timeout", wraps=asyncio.timeout) as timer:
            clock.perf_counter.return_value = 10
            await self.handler._handle(SynthesizeStart().event())
            clock.perf_counter.return_value = 11
            await self.handler._handle(SynthesizeChunk(text="Das Licht").event())
            await asyncio.sleep(0)
            self.engine.synthesize.assert_not_called()
            clock.perf_counter.return_value = 12
            await self.handler._handle(SynthesizeChunk(text=" ist an.").event())
            self.assertTrue(await asyncio.to_thread(self.sent.wait, 1))
            await self.handler._handle(SynthesizeStop().event())
            await self.handler._stream_task
        self.assertAlmostEqual(timer.call_args_list[0].args[0], .03)
        self.assertEqual([e.type for e in self.events], [
            "audio-start", "audio-chunk", "audio-chunk", "audio-stop", "synthesize-stopped",
        ])

    async def test_einzelanfrage_auto_auch_bei_fertigem_pcm_und_pcm_wie_fest(self):
        self.engine.synthesize.side_effect = lambda text, receive: receive(block(80))
        self.engine.buffer_ms = None
        outputs = []
        for mode in ("adaptiv", "fest"):
            self.handler._qwen_start = mode
            self.events.clear()
            with patch("server.time") as clock, patch("server.asyncio.sleep") as sleep:
                clock.perf_counter.return_value = 10
                await self.handler._handle(Synthesize(text="Das Licht ist an.").event())
            sleep.assert_awaited_once_with(.56)
            self.assertEqual([e.type for e in self.events], ["audio-start", "audio-chunk", "audio-stop"])
            outputs.append(self.events[1].payload)
        self.assertEqual(outputs[0], outputs[1])

    async def test_textstrom_und_kommateilung_nur_im_ersten_satz(self):
        self.handler._split_first = True
        self.engine.synthesize.side_effect = lambda text, receive: receive(block(80))
        text = "Im Wohnzimmer sind es 21 Grad, die Heizung läuft aber trotzdem noch weiter."
        for event in (SynthesizeStart(), SynthesizeChunk(text=text[:15]),
                      SynthesizeChunk(text=text[15:]), SynthesizeChunk(text=text), SynthesizeStop()):
            await self.handler._handle(event.event())
        await self.handler._stream_task
        normalized = server.normalize_text(text)
        self.assertEqual([c.args[0] for c in self.engine.synthesize.call_args_list],
                         [*server.split_long_sentence(normalized), normalized])
        self.handler._webhook.fire.assert_called_once()

    async def test_executor_fehler_verwirft_vorrat(self):
        def synthesize(sentence, receive):
            receive(block(80))
            raise RuntimeError("Codecfehler")

        self.engine.synthesize.side_effect = synthesize
        with self.assertRaisesRegex(RuntimeError, "Codecfehler"):
            await self.handler._handle(Synthesize(text="Das Licht ist an.").event())
        self.assertEqual(self.events, [])
        self.assertFalse(self.handler._gpu_lock.locked())

    async def test_schreibfehler_waehrend_folgesatz(self):
        self.handler._qwen_start_max_ms = 0
        loop = asyncio.get_running_loop()
        second = asyncio.Event()
        resume = threading.Event()

        def synthesize(sentence, receive):
            if self.engine.synthesize.call_count == 2:
                loop.call_soon_threadsafe(second.set)
                resume.wait(2)
            receive(block(80))

        async def write(event):
            await asyncio.wait_for(second.wait(), 1)
            raise BrokenPipeError("Verbindung beendet")

        self.engine.synthesize.side_effect = synthesize
        self.handler.write_event = write
        before = asyncio.all_tasks()
        try:
            with self.assertRaises(BrokenPipeError):
                await self.handler._handle(Synthesize(text="Das Licht ist an. Der Ofen ist aus.").event())
        finally:
            resume.set()
        await loop.run_in_executor(self.pool, lambda: None)
        self.assertFalse(asyncio.all_tasks() - before)
        self.assertFalse(self.handler._gpu_lock.locked())

    async def test_verbindungsabbruch_stoppt_produzenten_und_executor(self):
        running = asyncio.Event()
        loop = asyncio.get_running_loop()
        resume = threading.Event()
        stopped = threading.Event()

        def synthesize(sentence, receive):
            receive(block(80))
            loop.call_soon_threadsafe(running.set)
            if resume.wait(2):
                try:
                    receive(block(160))
                except InterruptedError:
                    stopped.set()
                    raise

        self.engine.synthesize.side_effect = synthesize
        before = asyncio.all_tasks()
        await self.handler._handle(SynthesizeStart().event())
        await self.handler._handle(SynthesizeChunk(text="Das Licht ist an.").event())
        await asyncio.wait_for(running.wait(), 1)
        try:
            await asyncio.wait_for(self.handler.disconnect(), 1)
        finally:
            resume.set()
        await loop.run_in_executor(self.pool, lambda: None)
        self.assertTrue(stopped.is_set())
        self.assertFalse(asyncio.all_tasks() - before)
        self.assertFalse(self.handler._gpu_lock.locked())
        self.assertIsNone(self.handler._stream_task)
        self.assertEqual(self.events, [])
