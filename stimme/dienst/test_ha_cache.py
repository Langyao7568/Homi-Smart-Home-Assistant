"""Stimmkennung, Wyoming-Info und Cache-Leerung ohne Modelle oder Netzwerk."""

import argparse
import asyncio
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import AsyncMock, call, patch
from urllib.error import HTTPError

import yaml

import server
from ton_webhook import notify_voice_change
from wyoming.info import Describe, Info
from wyoming.tts import Synthesize, SynthesizeVoice


class KennungTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.args = argparse.Namespace(
            engine="qwen06", tonhoehe=None, ersten_satz_teilen=False,
            qwen_talker=root / "talker.gguf", qwen_codec=root / "codec.gguf",
            qwen_ref_audio=root / "ref.wav", qwen_ref_text="Test", seed=8,
            piper_modell=root / "test.onnx", model=root / "g3",
            ref_audio=root / "ref.wav", ref_text="Test", dtype="bfloat16",
        )
        self.config = root / "test.onnx.json"
        self.tokenizer = self.args.model / "speech_tokenizer" / "model.safetensors"
        self.tokenizer.parent.mkdir(parents=True)
        for path in (self.args.piper_modell, self.config, self.args.qwen_talker,
                     self.args.qwen_codec, self.args.ref_audio, self.tokenizer,
                     self.args.model / "model.safetensors"):
            path.write_bytes(b"Modell A")

    def test_stabil_bei_umzug_und_gleicher_standardreferenz(self):
        args = self.args
        expected = server.model_id_for(args)
        args.qwen_talker = args.qwen_talker.rename(args.qwen_talker.with_name("neu.gguf"))
        with patch.object(server, "DEFAULT_QWEN_REF", args.qwen_ref_audio), \
                patch.object(server, "DEFAULT_QWEN_TEXT", args.qwen_ref_text):
            args.qwen_ref_audio = args.qwen_ref_text = None
            self.assertEqual(server.model_id_for(args), expected)

    def test_engine_und_modellinhalt_bei_gleichem_dateinamen(self):
        args = self.args
        ids = set()
        for engine, paths in [
            ("piper", [args.piper_modell, self.config]),
            ("qwen06", [args.qwen_talker, args.qwen_codec, args.qwen_ref_audio]),
            ("g3", [args.model / "model.safetensors", self.tokenizer, args.ref_audio]),
        ]:
            args.engine = engine
            original = server.model_id_for(args)
            self.assertTrue(original.startswith(engine + "-"))
            ids.add(original)
            for path in paths:
                with self.subTest(engine=engine, file=path.name):
                    path.write_bytes(b"Modell B")
                    self.assertNotEqual(server.model_id_for(args), original)
                    path.write_bytes(b"Modell A")
                    self.assertEqual(server.model_id_for(args), original)
        self.assertEqual(len(ids), 3)

    def test_qwen_start_belaesst_bisherige_kennung(self):
        # Vor Einführung des adaptiven Starts mit denselben Testdateien ermittelt.
        for mode, limit in (("adaptiv", 2250), ("fest", 0), ("adaptiv", 700)):
            with self.subTest(mode=mode, limit=limit):
                self.args.qwen_start = mode
                self.args.qwen_start_max_ms = limit
                self.assertEqual(server.model_id_for(self.args), "qwen06-183337f563976d462849")

    def test_seed_und_referenztext(self):
        original = server.model_id_for(self.args)
        self.args.seed += 1
        self.assertNotEqual(server.model_id_for(self.args), original)
        self.args.seed -= 1
        self.args.qwen_ref_text += "!"
        self.assertNotEqual(server.model_id_for(self.args), original)

    def test_grosse_datei_nur_name_groesse_und_raender(self):
        path = self.args.qwen_talker
        with patch.object(server, "_FULL_HASH_LIMIT", 6), patch.object(server, "_HASH_SAMPLE_SIZE", 2):
            def kennung(content):
                path.write_bytes(content)
                return server.model_id_for(self.args)

            self.assertNotEqual(kennung(b"ab00cd"), kennung(b"ab11cd"))
            original = kennung(b"ab000cd")
            self.assertEqual(original, kennung(b"ab111cd"))
            for content in (b"ax000cd", b"ab000xd", b"ab0000cd"):
                self.assertNotEqual(original, kennung(content))
            path.write_bytes(b"ab000cd")
            self.args.qwen_talker = path.rename(path.with_name("neu.gguf"))
            self.assertNotEqual(original, server.model_id_for(self.args))


class InfoTest(unittest.IsolatedAsyncioTestCase):
    async def test_describe_waehrend_die_startmeldung_aussteht(self):
        args = argparse.Namespace(
            uri="tcp://localhost:10210", engine="piper", ersten_satz_teilen=False,
            ha_webhook=None, ha_synthese_webhook=None, ha_stimmwechsel_webhook="http://localhost",
            stimmkennung_datei=Path("zustand"),
        )
        pending = asyncio.Event()

        async def notify(*args):
            pending.set()
            await asyncio.Future()

        fake_server = AsyncMock()
        with (
            patch.object(server.AsyncServer, "from_uri", return_value=fake_server),
            patch.object(server, "_load_and_warm_up", return_value=(None, 22050)),
            patch.object(server, "model_id_for", return_value="piper-a"),
            patch.object(server, "notify_voice_change", side_effect=notify) as send,
            ThreadPoolExecutor(1) as pool,
        ):
            task = asyncio.create_task(server._serve(args, pool))
            try:
                await asyncio.wait_for(pending.wait(), 2)
                send.assert_awaited_once_with(
                    "piper-a", args.stimmkennung_datei, args.ha_stimmwechsel_webhook
                )
                factory = fake_server.start.await_args.args[0]
                handler = factory(None, None)
                handler.write_event = AsyncMock()
                await handler._handle(Describe().event())
                info = Info.from_event(handler.write_event.await_args.args[0])
                self.assertEqual(info.tts[0].voices[0].version, "piper-a")
            finally:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            fake_server.stop.assert_awaited_once()

    async def test_describe_eine_stimme_und_alte_auswahl_bleibt_spielbar(self):
        handler = server.HomiHandler(
            None, None, engine=None, rate=24000, executor=None, gpu_lock=asyncio.Lock(),
            info=server.make_info(server._ATTRIBUTION, "qwen06-b"),
        )
        handler.write_event = AsyncMock()
        await handler._handle(Describe().event())
        program = Info.from_event(handler.write_event.await_args.args[0]).tts[0]
        self.assertEqual([v.name for v in program.voices], ["homi-de1"])
        voice = program.voices[0]
        self.assertEqual(voice.description, "DE 1")
        self.assertEqual(voice.version, "qwen06-b")
        self.assertIsNone(voice.speakers)

        handler._render = AsyncMock()
        handler._after_answer = AsyncMock()
        old = SynthesizeVoice(name="homi-de1-piper-a", speaker="piper-a")
        await handler._handle(Synthesize(text="Test", voice=old).event())
        handler._render.assert_awaited_once()


class StimmwechselTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.state = Path(root) / "zustand" / "kennung"
        self.url = "http://localhost"
        self.send = self.enterContext(patch("ton_webhook.urllib.request.urlopen"))
        self.response = self.send.return_value.__enter__.return_value
        self.response.geturl.return_value = self.url
        self.response.status = 204
        self.sleep = self.enterContext(patch("ton_webhook.asyncio.sleep", new_callable=AsyncMock))

    async def test_erster_start_gleicher_start_und_wechsel(self):
        await notify_voice_change("piper-a", self.state, self.url)
        request = self.send.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(json.loads(request.data),
                         {"ereignis": "stimmwechsel", "alt": None, "neu": "piper-a"})
        self.assertEqual(self.state.read_text().strip(), "piper-a")
        await notify_voice_change("piper-a", self.state, self.url)
        self.send.assert_called_once()
        await notify_voice_change("g3-b", self.state, self.url)
        self.assertEqual(json.loads(self.send.call_args.args[0].data),
                         {"ereignis": "stimmwechsel", "alt": "piper-a", "neu": "g3-b"})
        self.assertEqual(self.state.read_text().strip(), "g3-b")
        self.sleep.assert_not_awaited()

    async def test_fehler_beim_ersten_start_und_erneute_meldung(self):
        self.response.status = 503
        with self.assertLogs("homi-stimme", level="WARNING"):
            await notify_voice_change("piper-a", self.state, self.url)
        self.assertFalse(self.state.exists())
        self.assertEqual(self.send.call_count, 6)
        self.assertEqual(self.sleep.await_args_list, [call(30)] * 5)

        self.response.status = 200
        await notify_voice_change("piper-a", self.state, self.url)
        self.assertEqual(self.send.call_count, 7)
        self.assertEqual(self.state.read_text().strip(), "piper-a")

    async def test_ausfall_belaesst_alte_kennung_und_gibt_url_nicht_aus(self):
        self.state.parent.mkdir()
        self.state.write_text("piper-a")
        self.send.side_effect = TimeoutError(self.url)
        with self.assertLogs("homi-stimme", level="WARNING") as log:
            await notify_voice_change("g3-b", self.state, self.url)
        self.assertNotIn(self.url, str(log.output))
        self.assertEqual(self.state.read_text(), "piper-a")

    async def test_wiederholung_bis_zur_ersten_bestaetigung(self):
        self.send.side_effect = [
            HTTPError(self.url, 503, "Fehler", {}, None),
            self.send.return_value, self.send.return_value,
        ]
        self.response.geturl.side_effect = [self.url + "/login", self.url]
        with self.assertLogs("homi-stimme", level="WARNING") as log:
            await notify_voice_change("piper-a", self.state, self.url)
        self.assertNotIn(self.url, str(log.output))
        self.assertEqual(self.sleep.await_args_list, [call(30), call(30)])
        self.assertEqual(self.send.call_count, 3)
        self.assertEqual(self.state.read_text().strip(), "piper-a")

    async def test_ohne_webhook_nur_warnung(self):
        with self.assertLogs("homi-stimme", level="WARNING"):
            await notify_voice_change("piper-a", self.state, None)
        self.send.assert_not_called()
        self.sleep.assert_not_awaited()
        self.assertFalse(self.state.exists())

    async def test_schreibfehler_fuehrt_zu_erneuter_meldung_beim_naechsten_start(self):
        with patch("ton_webhook._save_voice_id", side_effect=PermissionError):
            with self.assertLogs("homi-stimme", level="WARNING"):
                await notify_voice_change("piper-a", self.state, self.url)
        self.assertFalse(self.state.exists())
        await notify_voice_change("piper-a", self.state, self.url)
        self.assertEqual(self.send.call_count, 2)
        self.assertEqual(self.state.read_text().strip(), "piper-a")


class ArgumenteTest(unittest.TestCase):
    def test_argumente_haben_vorrang_vor_umgebung(self):
        env = {"HOMI_HA_STIMMWECHSEL_WEBHOOK": "http://localhost",
               "HOMI_STIMMKENNUNG_DATEI": "aus-umgebung"}
        with (
            patch.dict("os.environ", env),
            patch("logging.basicConfig"),
            patch.object(server, "_serve") as serve,
        ):
            with patch("sys.argv", ["server.py"]):
                self.assertEqual(server.main(), 0)
            args = serve.await_args.args[0]
            self.assertEqual(args.ha_stimmwechsel_webhook, "http://localhost")
            self.assertEqual(args.stimmkennung_datei, Path("aus-umgebung"))
            with patch("sys.argv", ["server.py", "--ha-stimmwechsel-webhook=",
                                     "--stimmkennung-datei", "aus-argument"]):
                self.assertEqual(server.main(), 0)
            args = serve.await_args.args[0]
            self.assertEqual(args.ha_stimmwechsel_webhook, "")
            self.assertEqual(args.stimmkennung_datei, Path("aus-argument"))


class EntwurfTest(unittest.TestCase):
    def test_nur_lokaler_post_leert_den_cache(self):
        path = server.HERE / "ha-entwurf" / "stimmwechsel.yaml"
        draft = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.assertEqual(draft["triggers"], [{
            "trigger": "webhook", "local_only": True, "allowed_methods": ["POST"],
            "webhook_id": "PLATZHALTER_WEBHOOK_ID",
        }])
        self.assertEqual(draft["actions"], [{"action": "tts.clear_cache"}])
