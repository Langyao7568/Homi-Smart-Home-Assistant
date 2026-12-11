"""Tests für den Ton-Start-Webhook (pytest oder python -m unittest)."""

import asyncio
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from ton_webhook import TonStartWebhook


class _Recorder(BaseHTTPRequestHandler):
    bodies: list = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        type(self).bodies.append(json.loads(self.rfile.read(length)))
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


class WebhookTest(unittest.TestCase):
    def setUp(self):
        _Recorder.bodies = []
        self.server = HTTPServer(("127.0.0.1", 0), _Recorder)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/api/webhook/test"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def test_post_mit_ereignis(self):
        TonStartWebhook(self.url).fire().join(2)
        self.assertEqual(_Recorder.bodies, [{"ereignis": "ton_start"}])

    def test_synthese_start_body(self):
        TonStartWebhook(self.url, ereignis="synthese_start").fire().join(2)
        self.assertEqual(_Recorder.bodies, [{"ereignis": "synthese_start"}])

    def test_nicht_erreichbar_blockiert_nicht(self):
        hook = TonStartWebhook("http://127.0.0.1:9/nirgends", timeout=0.5)
        start = time.perf_counter()
        with self.assertLogs("homi-stimme", level="WARNING"):
            thread = hook.fire()
            self.assertLess(time.perf_counter() - start, 0.05)
            thread.join(2)


class AudioResponseTest(unittest.TestCase):
    """Ein POST pro Antwort, auch über mehrere Sätze; Füll-Stille löst keinen aus."""

    @classmethod
    def setUpClass(cls):
        try:
            from server import AudioResponse
        except ImportError as error:  # regex/wyoming fehlen außerhalb der Dienst-venv
            raise unittest.SkipTest(f"server.py nicht importierbar: {error}") from error
        cls.AudioResponse = AudioResponse

    class _Handler:
        def __init__(self):
            self.events = []

        async def write_event(self, event):
            self.events.append(event.type)

    class _Hook:
        def __init__(self, handler):
            self.handler, self.calls = handler, []

        def fire(self):
            # Merkt sich, wie viele Events beim Auslösen schon geschrieben waren.
            self.calls.append(list(self.handler.events))

    def run_response(self, sentences):
        handler = self._Handler()
        hook = self._Hook(handler)
        response = self.AudioResponse(handler, 24000, hook)

        async def go():
            for audio in sentences:
                await response.send(audio)
            await response.finish()

        asyncio.run(go())
        return handler, hook

    def test_ein_aufruf_pro_antwort_nach_erstem_chunk(self):
        handler, hook = self.run_response([bytes(48000 * 3), bytes(4800)])
        self.assertEqual(len(hook.calls), 1)
        self.assertEqual(hook.calls[0], ["audio-start", "audio-chunk"])
        self.assertEqual(handler.events[-1], "audio-stop")

    def test_leere_antwort_meldet_keinen_ton(self):
        _, hook = self.run_response([])
        self.assertEqual(hook.calls, [])

    def test_ohne_webhook_unveraendert(self):
        handler = self._Handler()
        response = self.AudioResponse(handler, 24000)
        asyncio.run(response.send(bytes(4800)))
        self.assertEqual(handler.events, ["audio-start", "audio-chunk"])


class SyntheseStartTest(unittest.TestCase):
    """synthese_start kommt beim Eingang der Anfrage, vor dem ersten Audio-Event."""

    @classmethod
    def setUpClass(cls):
        try:
            import server
            from wyoming.tts import Synthesize, SynthesizeStart, SynthesizeChunk, SynthesizeStop
        except ImportError as error:
            raise unittest.SkipTest(f"server.py nicht importierbar: {error}") from error
        cls.server = server
        cls.Synthesize, cls.SynthesizeStart = Synthesize, SynthesizeStart
        cls.SynthesizeChunk, cls.SynthesizeStop = SynthesizeChunk, SynthesizeStop

    class _Engine:
        def generate(self, sentence):
            return bytes(4800), 24000

        def after_answer(self):
            pass

    def make_handler(self):
        from concurrent.futures import ThreadPoolExecutor

        handler = object.__new__(self.server.HomiHandler)
        handler._engine, handler._rate = self._Engine(), 24000
        handler._executor = ThreadPoolExecutor(1)
        handler._webhook, handler._split_first = None, False
        handler._stream_task = handler._stream_queue = None
        handler.log = []

        class Hook:
            def fire(_self):
                handler.log.append("synthese_start")

        handler._synthesis_webhook = Hook()

        async def write_event(event):
            handler.log.append(event.type)

        handler.write_event = write_event
        return handler

    def test_synthesize_meldet_vor_audio(self):
        handler = self.make_handler()

        async def go():
            handler._gpu_lock = asyncio.Lock()
            await handler._handle(self.Synthesize(text="Das Licht ist jetzt aus.").event())

        asyncio.run(go())
        self.assertEqual(handler.log[0], "synthese_start")
        self.assertEqual(handler.log.count("synthese_start"), 1)
        self.assertIn("audio-start", handler.log)

    def test_streaming_meldet_einmal(self):
        handler = self.make_handler()

        async def go():
            handler._gpu_lock = asyncio.Lock()
            await handler._handle(self.SynthesizeStart().event())
            await handler._handle(self.SynthesizeChunk(text="Das Licht ist jetzt aus. ").event())
            await handler._handle(self.Synthesize(text="Das Licht ist jetzt aus.").event())
            await handler._handle(self.SynthesizeStop().event())
            await handler._stream_task

        asyncio.run(go())
        self.assertEqual(handler.log[0], "synthese_start")
        self.assertEqual(handler.log.count("synthese_start"), 1)


if __name__ == "__main__":
    unittest.main()
