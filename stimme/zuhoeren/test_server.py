"""Dienst- und Protokolltests mit vorgetäuschten Erkennern (ohne Modell, ohne GPU)."""
import asyncio
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import pytest
from wyoming.asr import Transcribe, Transcript
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncTcpClient
from wyoming.error import Error
from wyoming.info import Describe, Info
from wyoming.server import AsyncServer

import server
from schutz import Ergebnis

SEKUNDE = np.zeros(16000, np.float32)


class Fake:
    def __init__(self, name, text="Homi, wie spät ist es?", warte=0.0, fehler=None):
        self.name, self.geraet = name, name
        self.text, self.warte, self.fehler = text, warte, fehler
        self.aufrufe = 0
        self.freigabe = threading.Event()

    def erkenne(self, audio, sprechdauer):
        self.aufrufe += 1
        if self.fehler:
            raise self.fehler
        if self.warte:
            self.freigabe.wait(self.warte)  # "hängt", bis der Test aufräumt
        return Ergebnis(text=self.text, versuche=1)


def dienst(gpu=None, cpu=None, vad=lambda a: 1.0, **kw):
    return server.Dienst(gpu=gpu, lade_cpu=(lambda: cpu) if cpu else None, sprachpruefer=vad, **kw)


def lauf(coro):
    return asyncio.run(coro)


def test_gpu_normalfall():
    g, c = Fake("gpu"), Fake("cpu")
    erg, geraet = lauf(dienst(g, c).erkenne(SEKUNDE))
    assert (erg.text, geraet, g.aufrufe, c.aufrufe) == ("Homi, wie spät ist es?", "gpu", 1, 0)


def test_keine_sprache_ruft_kein_modell():
    g = Fake("gpu")
    erg, geraet = lauf(dienst(g, vad=lambda a: 0.0).erkenne(SEKUNDE))
    assert (erg.text, geraet, g.aufrufe) == ("", "vad", 0)


def test_gpu_haenger_cpu_rueckfall_und_bleibt_auf_cpu():
    g, c = Fake("gpu", warte=5), Fake("cpu", text="Ja.")
    d = dienst(g, c, zeitlimit_s=0.3)

    async def zwei():
        start = time.perf_counter()
        a = await d.erkenne(SEKUNDE)
        dauer = time.perf_counter() - start
        b = await d.erkenne(SEKUNDE)
        return a, b, dauer

    try:
        (e1, g1), (e2, g2), dauer = lauf(zwei())
    finally:
        g.freigabe.set()
    assert (e1.text, g1, e2.text, g2) == ("Ja.", "cpu", "Ja.", "cpu")
    assert dauer < 0.3 + 2 + 1  # Rückhalt-Zeitlimit greift, kein Warten auf das Ende des Hängers
    assert not d.gpu_ok and g.aufrufe == 1 and c.aufrufe == 2


def test_gpu_haenger_ohne_rueckfall_wirft():
    g = Fake("gpu", warte=5)
    d = dienst(g, None, zeitlimit_s=0.2)
    try:
        with pytest.raises(server.KeineAntwort):
            lauf(d.erkenne(SEKUNDE))
    finally:
        g.freigabe.set()
    assert not d.gpu_ok


def test_gpu_fehler_einzeln_dann_ausgefallen():
    g, c = Fake("gpu", fehler=RuntimeError("HIP error")), Fake("cpu")
    d = dienst(g, c, max_fehler=3)

    async def mehrere():
        return [await d.erkenne(SEKUNDE) for _ in range(4)]

    ergebnisse = lauf(mehrere())
    assert [x[1] for x in ergebnisse] == ["cpu"] * 4
    assert g.aufrufe == 3  # nach dem 3. Fehler wird die GPU nicht mehr gefragt
    assert not d.gpu_ok


class NeustartFake(Fake):
    """Hängt beim ersten Aufruf; neu_starten() repariert ihn."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.neustarts = 0

    def neu_starten(self):
        self.freigabe.set()
        self.warte = 0
        self.neustarts += 1


def test_gpu_haenger_neustart_dann_wieder_gpu():
    g, c = NeustartFake("gpu", warte=5), Fake("cpu", text="Ja.")
    d = dienst(g, c, zeitlimit_s=0.2)

    async def ablauf():
        erste = await d.erkenne(SEKUNDE)
        await d._neustart  # Neustart läuft im Hintergrund
        zweite = await d.erkenne(SEKUNDE)
        return erste, zweite

    try:
        (e1, g1), (e2, g2) = lauf(ablauf())
    finally:
        g.freigabe.set()
    assert (g1, e1.text) == ("cpu", "Ja.")
    assert (g2, e2.text) == ("gpu", "Homi, wie spät ist es?")
    assert g.neustarts == 1 and d.gpu_ok


def test_gpu_haenger_meldung_aus_dem_prozess():
    from gpu_prozess import GpuHaenger
    g, c = Fake("gpu", fehler=GpuHaenger("keine Antwort nach 5 s")), Fake("cpu")
    d = dienst(g, c)
    assert lauf(d.erkenne(SEKUNDE))[1] == "cpu"
    assert not d.gpu_ok and g.aufrufe == 1  # sofort ausgefallen, nicht erst nach 3 Fehlern


def test_selbstpruefung():
    assert lauf(dienst(Fake("gpu")).selbstpruefung(SEKUNDE)) is True
    assert lauf(dienst(Fake("gpu", text="Hallo")).selbstpruefung(SEKUNDE)) is False
    g = Fake("gpu", warte=5)
    d = dienst(g, zeitlimit_s=0.2)
    try:
        assert lauf(d.selbstpruefung(SEKUNDE)) is False
    finally:
        g.freigabe.set()
    assert not d.gpu_ok
    assert lauf(d.selbstpruefung(SEKUNDE)) is False  # ausgefallen: Selbstprüfung stößt Neustart an


def test_ohne_gpu_startet_auf_cpu():
    d = dienst(None, Fake("cpu"))
    assert not d.gpu_ok
    assert lauf(d.erkenne(SEKUNDE))[1] == "cpu"


# --- Wyoming-Protokoll über TCP ---------------------------------------------------------------

async def _mit_server(d, ablauf):
    srv = AsyncServer.from_uri("tcp://127.0.0.1:0")
    from functools import partial
    await srv.start(partial(server.ZuhoerHandler, dienst=d, info=server.make_info()))
    port = srv._server.sockets[0].getsockname()[1]
    try:
        async with AsyncTcpClient("127.0.0.1", port) as client:
            return await ablauf(client)
    finally:
        await srv.stop()


async def _transkribiere(client, rate=22050, width=2, channels=2, sekunden=1.0):
    await client.write_event(Transcribe(language="de").event())
    await client.write_event(AudioStart(rate=rate, width=width, channels=channels).event())
    pcm = b"\x00" * int(rate * sekunden) * width * channels
    for i in range(0, len(pcm), 4096):
        await client.write_event(AudioChunk(rate=rate, width=width, channels=channels, audio=pcm[i:i + 4096]).event())
    await client.write_event(AudioStop().event())
    return await asyncio.wait_for(client.read_event(), 5)


def test_protokoll_describe_und_transcript():
    empfangen = []

    class Merker(Fake):
        def erkenne(self, audio, sprechdauer):
            empfangen.append(len(audio))
            return super().erkenne(audio, sprechdauer)

    d = dienst(Merker("gpu"))

    async def ablauf(client):
        await client.write_event(Describe().event())
        info = Info.from_event(await asyncio.wait_for(client.read_event(), 5))
        antwort = await _transkribiere(client)
        zweite = await _transkribiere(client, rate=16000, channels=1, sekunden=0.5)  # gleiche Verbindung
        return info, antwort, zweite

    info, antwort, zweite = lauf(_mit_server(d, ablauf))
    assert info.asr[0].name == "homi-zuhoeren" and info.asr[0].models[0].languages == ["de"]
    assert Transcript.is_type(antwort.type) and Transcript.from_event(antwort).text == "Homi, wie spät ist es?"
    assert Transcript.is_type(zweite.type)
    assert abs(empfangen[0] - 16000) <= 2 and empfangen[1] == 8000  # auf 16 kHz mono gewandelt


def test_protokoll_fehler_statt_blockieren():
    g = Fake("gpu", warte=5)
    d = dienst(g, None, zeitlimit_s=0.3)
    try:
        antwort = lauf(_mit_server(d, _transkribiere))
    finally:
        g.freigabe.set()
    assert Error.is_type(antwort.type)
    assert "Spracherkennung fehlgeschlagen" in Error.from_event(antwort).text
