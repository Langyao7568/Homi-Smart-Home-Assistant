"""Dienst- und Protokolltests mit vorgetäuschten Erkennern (ohne Modell, ohne GPU)."""
import asyncio
import csv
import json
import os
import re
import sys
import threading
import time
from datetime import datetime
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
from aufnahmen import Aufnahmen
from aufnahmen_auswerten import auswerten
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


async def _transkribiere(client, rate=22050, width=2, channels=2, sekunden=1.0, pcm=None):
    await client.write_event(Transcribe(language="de").event())
    await client.write_event(AudioStart(rate=rate, width=width, channels=channels).event())
    if pcm is None:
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


# --- Private Testaufnahmen --------------------------------------------------------------------

def test_aufnahmen_standardmaessig_aus(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    d = dienst(Fake("gpu"))
    assert d.aufnahmen is None
    assert Transcript.is_type(lauf(_mit_server(d, _transkribiere)).type)
    assert not list(tmp_path.iterdir())


def test_aufnahme_genau_wie_beim_erkenner(tmp_path):
    empfangen = []

    class Merker(Fake):
        def erkenne(self, audio, sprechdauer):
            empfangen.append(audio)
            return super().erkenne(audio, sprechdauer)

    async def ablauf(client):
        stereo = np.arange(-22050, 22050, dtype=np.int16).tobytes()
        return await _transkribiere(client, pcm=stereo)

    ordner = tmp_path / "aufnahmen"
    aufnahmen = Aufnahmen(ordner, 2000, 14)
    d = dienst(Merker("gpu"), aufnahmen=aufnahmen)
    antwort = lauf(_mit_server(d, ablauf))
    aufnahmen.schliessen()
    wav, = ordner.glob("*.wav")
    assert re.fullmatch(r"\d{8}-\d{6}-\d{3}\.wav", wav.name)
    assert np.any(empfangen[0])
    np.testing.assert_array_equal(server.lese_wav(wav), empfangen[0])
    daten = json.loads(wav.with_suffix(".json").read_text(encoding="utf-8"))
    assert datetime.fromisoformat(daten["zeitstempel"]).strftime("%Y%m%d-%H%M%S-%f")[:-3] == wav.stem
    assert daten["zeit"] >= 0
    assert daten == {
        "zeitstempel": daten["zeitstempel"], "dauer": len(empfangen[0]) / 16000,
        "text": Transcript.from_event(antwort).text, "weg": "gpu", "zeit": daten["zeit"], "sprache": "de",
    }


@pytest.mark.parametrize("weg", ["cpu", "rückfall", "vad", "fehler"])
def test_aufnahme_wege(tmp_path, weg):
    aufnahmen = Aufnahmen(tmp_path, 2000, 14)
    gpu = None if weg == "cpu" else Fake("gpu", fehler=RuntimeError("Testfehler"))
    cpu = None if weg == "fehler" else Fake("cpu")
    d = dienst(gpu, cpu, vad=lambda a: 0 if weg == "vad" else 1, aufnahmen=aufnahmen)
    antwort = lauf(_mit_server(d, _transkribiere))
    aufnahmen.schliessen()
    pfad, = tmp_path.glob("*.json")
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    assert daten["weg"] == weg
    assert daten["text"] == ("" if weg in ("vad", "fehler") else cpu.text)
    erwartet = Error if weg == "fehler" else Transcript
    assert erwartet.is_type(antwort.type)


def test_antwort_vor_schreiben_und_naechste_anfrage_blockiert_nicht(tmp_path, monkeypatch):
    aufnahmen = Aufnahmen(tmp_path, 2000, 14)
    d = dienst(Fake("gpu"), aufnahmen=aufnahmen)
    reihenfolge = []
    freigabe = threading.Event()
    begonnen = threading.Event()
    senden = server.ZuhoerHandler.write_event

    async def antwort(handler, event):
        await senden(handler, event)
        reihenfolge.append("gesendet")

    def schreiben(*args):
        reihenfolge.append("schreiben")
        begonnen.set()
        if not freigabe.wait(5):
            reihenfolge.append("Zeitlimit")

    monkeypatch.setattr(server.ZuhoerHandler, "write_event", antwort)
    monkeypatch.setattr(aufnahmen, "_speichere", schreiben)

    async def ablauf(client):
        assert Transcript.is_type((await _transkribiere(client)).type)
        assert await asyncio.to_thread(begonnen.wait, 2)
        assert Transcript.is_type((await _transkribiere(client)).type)

    try:
        lauf(_mit_server(d, ablauf))
    finally:
        freigabe.set()
        aufnahmen.schliessen()
    assert reihenfolge == ["gesendet", "schreiben", "gesendet", "schreiben"]


def test_schreibfehler_stoert_nicht(tmp_path, monkeypatch, caplog):
    aufnahmen = Aufnahmen(tmp_path, 2000, 14)
    d = dienst(Fake("gpu"), aufnahmen=aufnahmen)
    original = Path.open
    voll = True

    def einmal_voll(pfad, *args, **kwargs):
        nonlocal voll
        if voll and pfad.parent == tmp_path and pfad.suffix == ".json":
            voll = False
            raise OSError("Platte voll")
        return original(pfad, *args, **kwargs)

    monkeypatch.setattr(Path, "open", einmal_voll)

    async def ablauf(client):
        for _ in range(2):
            assert Transcript.is_type((await _transkribiere(client)).type)

    lauf(_mit_server(d, ablauf))
    aufnahmen.schliessen()
    assert "Platte voll" in caplog.text
    wav, = tmp_path.glob("*.wav")
    assert list(tmp_path.glob("*.json")) == [wav.with_suffix(".json")]


def test_rotation_anzahl_und_gleiche_millisekunde(tmp_path):
    aufnahmen = Aufnahmen(tmp_path, 2, 14)
    jetzt = datetime.now().astimezone()
    for text in ("eins", "zwei", "drei"):
        aufnahmen.einreihen(b"\0\0", jetzt, text, "gpu", 0.1)
    aufnahmen.schliessen()
    daten = sorted(tmp_path.glob("*.json"))
    assert [json.loads(p.read_text(encoding="utf-8"))["text"] for p in daten] == ["zwei", "drei"]
    assert sorted(tmp_path.glob("*.wav")) == [p.with_suffix(".wav") for p in daten]


def test_rotation_alter_nur_aufnahmen(tmp_path):
    alt = time.time() - 15 * 86400
    for name in ("20200101-000000-000.wav", "20200101-000000-000.json", "fremd.wav", "fremd.json"):
        pfad = tmp_path / name
        pfad.touch()
        os.utime(pfad, (alt, alt))
    aufnahmen = Aufnahmen(tmp_path, 2000, 14)
    aufnahmen.einreihen(b"\0\0", datetime.now().astimezone(), "neu", "gpu", 0.2)
    aufnahmen.schliessen()
    assert not list(tmp_path.glob("20200101-*"))
    assert len(list(tmp_path.glob("fremd.*"))) == 2
    assert len(list(tmp_path.iterdir())) == 4


def test_auswertung(tmp_path, capsys):
    aufnahmen = Aufnahmen(tmp_path, 2000, 14)
    jetzt = datetime.now().astimezone()
    for text, zeit, samples in (("", 0.1, 16000), ("Ja.", 0.5, 8000), ("Homi, Küche!", 0.2, 24000)):
        aufnahmen.einreihen(b"\0\0" * samples, jetzt, text, "gpu", zeit)
    aufnahmen.schliessen()
    csv_pfad = auswerten(tmp_path)
    ausgabe = capsys.readouterr().out
    assert "Anzahl: 3" in ausgabe and "Gesamtdauer: 3.00 s" in ausgabe and "0.200 s" in ausgabe
    with csv_pfad.open(encoding="utf-8", newline="") as datei:
        zeilen = list(csv.DictReader(datei))
    assert [z["markierung"] for z in zeilen] == ["leer", "kurz", ""]
    assert all(z["richtig"] == "" and (tmp_path / z["datei"]).exists() for z in zeilen)
    assert zeilen[-1]["text"] == "Homi, Küche!"
    assert auswerten(tmp_path) != csv_pfad


def test_auswertung_ohne_vollstaendige_aufnahmen(tmp_path, capsys):
    (tmp_path / "20200101-000000-000.json").write_text("{}", encoding="utf-8")
    (tmp_path / "20200101-000000-001.wav").touch()
    (tmp_path / "20200101-000000-001.json").write_text("{", encoding="utf-8")
    csv_pfad = auswerten(tmp_path)
    ausgabe = capsys.readouterr()
    assert "Anzahl: 0" in ausgabe.out and ausgabe.err.count("Überspringe") == 2
    assert csv_pfad.read_text(encoding="utf-8").splitlines() == ["datei,dauer,text,weg,zeit,markierung,richtig"]
