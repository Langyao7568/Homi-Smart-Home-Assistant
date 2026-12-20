"""Fiktive Pakete, lokale Hörproben und archivierte Daten. Keine Zeitmessung."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

import numpy as np

from auswerten import kennzahlen
from bau import pipeline_test
from messen import ANTWORTEN, ROOT, TEMP, auswahl, server
from profil import ALT
from prototyp import FREIGABE, Startpuffer, VARIANTEN, ausgeben, einrichten, port_optionen
from qualitaet import AUSWAHL, KLANG, KURZTEST, PROBEN, lesen
from simulation import SZENARIEN, abspielen, archiv, bloecke
from wyoming.audio import AudioStart, AudioChunk, AudioStop


class Puffer(unittest.TestCase):
    def test_antwort_statt_satz(self):
        kurz = Startpuffer(["Kurzer Text."])
        lang = Startpuffer(["Kurzer Text.", "Lang " * 20, "Noch mehr."])
        langsam = Startpuffer(["Kurzer Text."])
        for p in (kurz, lang, langsam):
            self.assertFalse(p.paket(.30, 8160, 0))
        self.assertTrue(kurz.paket(.94, 15360, 0))
        self.assertFalse(lang.paket(.94, 15360, 0))
        self.assertFalse(lang.paket(1.6, 960, 1))
        self.assertEqual(len(lang.fenster), 1)
        self.assertFalse(langsam.paket(1.8, 15360, 0))
        self.assertTrue(lang.paket(FREIGABE, 1920, 1))

    def test_fenster_und_unbekannter_rest(self):
        p = Startpuffer(["Ganz kurz."], vollstaendig=False)
        for i in range(7):
            self.assertFalse(p.paket(.1*(i+1), 3840, 0))
        self.assertEqual(len(p.fenster), 4)
        p.vollstaendig = True
        self.assertTrue(p.paket(.8, 3840, 0))

    def test_archiv(self):
        self.assertEqual(list(bloecke(26)), [1920, 3840, 7680, 15360, 15360, 3840, 1920])
        daten = archiv()
        self.assertEqual(len(daten), 54)
        rtf = sum(x["ende"] for x in daten) / sum(x["audio"] for x in daten)
        for ziel, treffer in zip(SZENARIEN, (34, 54, 54, 54), strict=True):
            self.assertEqual(sum(abspielen(d, ziel/rtf) for d in daten), treffer)

    def test_abnahme(self):
        from json import loads
        runs = [loads((ALT/f"messdaten/qwen06-4-last-{w}.json").read_bytes()) for w in (1, 2, 3)]
        rows = [r for run in runs for r in run["messungen"]]
        for i, row in enumerate(rows):
            row.update(ton_s=2.5 if i < 49 else 3, luecken=0)
        self.assertEqual(kennzahlen(runs, "gesamt")["ton_und_puffer_ok"], 1)
        rows[0]["luecken"] = 1
        self.assertEqual(kennzahlen(runs, "gesamt")["ton_und_puffer_ok"], 0)
        rows[0].update(ton_s=3, luecken=0)
        self.assertEqual(kennzahlen(runs, "gesamt")["ton_und_puffer_ok"], 0)


class Antwort(unittest.IsolatedAsyncioTestCase):
    async def test_frist_ohne_naechstes_paket(self):
        frei = asyncio.Event()
        pcm = []

        class Ziel:
            async def send(self, audio):
                pcm.append(audio)
                frei.set()

        async def quelle(eingang):
            eingang.teil = 0
            await eingang.send(b"ab")
            await frei.wait()
            await eingang.send(b"cd")

        # Die Testuhr springt zwischen erstem Empfang und Timer über die Frist.
        with patch("prototyp.time") as uhr:
            uhr.perf_counter.side_effect = [10.5, 10+FREIGABE+.01, 13.]
            await asyncio.wait_for(ausgeben(Startpuffer(["Lang."]), 10, quelle, Ziel()), 3)
        self.assertEqual(pcm, [b"ab", b"cd"])

    async def test_abbruch_stoppt_produzent(self):
        beendet = asyncio.Event()

        async def quelle(eingang):
            try:
                eingang.teil = 0
                await eingang.send(b"ab")
                await asyncio.Event().wait()
            finally:
                beendet.set()

        class Ziel:
            async def send(self, audio):
                raise ConnectionError

        with patch("prototyp.time") as uhr:
            uhr.perf_counter.return_value = 10 + FREIGABE + .1
            with self.assertRaises(ConnectionError):
                await ausgeben(Startpuffer(["Text."]), 10, quelle, Ziel())
        self.assertTrue(beendet.is_set())

    async def test_wyoming_ganze_antwort_und_textstrom(self):
        for name in ("adaptiv", "kombi2", "rampe-nativ-adaptiv"):
            with self.subTest(variante=name), tempfile.TemporaryDirectory(dir=TEMP) as d, \
                    patch.dict(os.environ), ThreadPoolExecutor(1) as pool, \
                    patch.multiple(server, HomiHandler=server.HomiHandler, Qwen06Engine=server.Qwen06Engine,
                                   TrimStart=server.TrimStart, start_delay=None):
                einrichten(VARIANTEN[name], Path(d), 4)

                class Dummy(server.Qwen06Engine):
                    def __init__(self):
                        self.texte = []

                    def synthesize(self, text, receive):
                        self.texte.append(text)
                        receive(np.full(2400, len(self.texte)/8, dtype=np.float32))

                engine = Dummy()
                h = server.HomiHandler(None, None, engine=engine, rate=24000,
                                       gpu_lock=asyncio.Lock(), executor=pool)
                events = []

                async def write(event):
                    if not events:
                        # Noch während der Pufferung sind alle Folgesätze angelaufen.
                        self.assertEqual(len(engine.texte), 3)
                    events.append(event)

                h.write_event = write
                for stream in (False, True):
                    events.clear()
                    engine.texte.clear()
                    if stream:
                        await h._handle(server.SynthesizeStart().event())
                        task = h._stream_task
                        for stueck in (ANTWORTEN[17][:61], ANTWORTEN[17][61:]):
                            await h._handle(server.SynthesizeChunk(text=stueck).event())
                        await h._handle(server.SynthesizeStop().event())
                        await task
                        self.assertTrue(server.SynthesizeStopped.is_type(events.pop().type))
                        self.assertIsNone(h._stream_task)
                    else:
                        await h._handle(server.Synthesize(text=ANTWORTEN[17]).event())
                    self.assertEqual(engine.texte, server.take_sentences(ANTWORTEN[17], final=True)[0])
                    self.assertTrue(AudioStart.is_type(events[0].type))
                    self.assertEqual(AudioStop.from_event(events[-1]).timestamp, 300)
                    chunks = [AudioChunk.from_event(e) for e in events[1:-1]]
                    self.assertEqual([x.timestamp for x in chunks], [0])
                    soll = np.repeat(np.arange(1, 4)/8, 2400)
                    self.assertEqual(chunks[0].audio, server.samples_to_pcm(soll))


class Pipeline(unittest.TestCase):
    def test_ueberlappung_reihenfolge_fehler_und_abbruch(self):
        pipeline_test()

    def test_varianten(self):
        self.assertEqual(auswahl(["--alle"]).varianten, list(VARIANTEN))
        self.assertFalse(auswahl(["--alle"]).sichtung)
        self.assertEqual(auswahl(["pipeline", "adaptiv"]).varianten, ["pipeline", "adaptiv"])
        with patch.dict(os.environ):
            port_optionen(VARIANTEN["kombi2"])
            self.assertTrue(VARIANTEN["kombi2"].adaptiv)
            for key in ("HOMI_PIPELINE", "HOMI_FALTUNG", "HOMI_POOL"):
                self.assertEqual(os.environ[key], "1")
            port_optionen(VARIANTEN["basis"])
            for key in ("HOMI_PIPELINE", "HOMI_FALTUNG", "HOMI_POOL"):
                self.assertNotIn(key, os.environ)

    def test_pcm(self):
        def pcm(wav):
            with wave.open(str(wav), "rb") as f:
                self.assertEqual((f.getframerate(), f.getsampwidth(), f.getnchannels()), (24000, 2, 1))
                return f.readframes(f.getnframes())
        for i in PROBEN:
            basis = pcm(ALT/f".laufzeit/qwen06-4-last-1/satz{i:02}.wav")
            for name in ("pipeline", "kombi2"):
                self.assertEqual(basis, pcm(TEMP/f"hoerprobe/{name}/satz{i:02}.wav"), (name, i))

    def test_hoerproben(self):
        with (ROOT/"kurztest.tsv").open(encoding="utf8") as file:
            rows = {r["variante"]: r for r in csv.DictReader(file, delimiter="\t")}
        self.assertEqual(set(rows), {"Basis", *KURZTEST})
        self.assertTrue(all(int(r["signale"]) == len(PROBEN) for r in rows.values()))
        for i in AUSWAHL:
            for name in (*KLANG, "Basis"):
                x, rate = lesen(ROOT/f"vergleich/satz{i:02}-{name}.wav")
                self.assertEqual(rate, 44100)
                self.assertAlmostEqual(20*np.log10(np.sqrt(np.mean(x*x))), -23, delta=.001)
