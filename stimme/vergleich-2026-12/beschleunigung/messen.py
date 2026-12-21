"""Serielle Messung über TCP-Loopback. Je Wiederholung ein neuer, aufgewärmter Dienst."""

import argparse
import asyncio
import ctypes
import hashlib
import json
import logging
import multiprocessing as mp
import os
import socket
import struct
import sys
import threading
import time
import wave
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

ROOT = Path(__file__).resolve().parent
R3 = ROOT.parent / "runde3"
from prototyp import VARIANTEN, FEST, RAMPE_NATIV, BOX, einrichten
from ruhe import snapshot, differenz, warten, GRENZE
from dataclasses import asdict
TEMP = ROOT / ".laufzeit"
OUT = ROOT / "messdaten"
RAMPENVERGLEICH = ("basis", *RAMPE_NATIV)
TEXTE = (ROOT.parent / "runde2/saetze.txt").read_text("utf8").splitlines()
from stand import ZIEL
sys.path.insert(0, str(ZIEL))
import server
server.DEFAULT_QWEN_REF = ROOT.parents[1] / "leicht/korpus/wav/1376.wav"
from test_client import VOICE, check_description, read_event
from wyoming.audio import AudioStart, AudioChunk, AudioStop
from wyoming.client import AsyncClient
from wyoming.tts import Synthesize

ANTWORTEN = TEXTE + [
    "Im Wohnzimmer sind es 21,5 Grad. Die Heizung ist aus. Soll ich sie wieder einschalten?",
    "Der Staubsauger hat die Küche und den Flur schon gereinigt. Jetzt fährt er zurück zur Ladestation.",
    "Ich habe das große Licht im Wohnzimmer ausgeschaltet. Die kleine Lampe am Fenster bleibt an. Gute Nacht!",
]


def kerne():
    """RelationProcessorCore, Windows x64, eine Prozessorgruppe auf PC 1."""
    get_info = ctypes.windll.kernel32.GetLogicalProcessorInformationEx
    size = ctypes.c_ulong()
    get_info(0, None, ctypes.byref(size))
    buf = ctypes.create_string_buffer(size.value)
    if not get_info(0, buf, ctypes.byref(size)):
        raise ctypes.WinError()
    result = []
    offset = 0
    while offset < size.value:
        # Header, Flags, EfficiencyClass, 20 reservierte Bytes, GroupCount, GROUP_AFFINITY
        relation, length, flags, count, mask, group = struct.unpack_from("<IIB21xHQH", buf, offset)
        assert relation == group == 0 and length >= 48 and count == 1
        logical = [i for i in range(64) if mask & (1 << i)]
        assert len(logical) == 2 and flags & 1
        result.append(logical)
        offset += length
    assert len(result) == psutil.cpu_count(False) == 16
    assert sorted(sum(result, [])) == psutil.Process().cpu_affinity() == list(range(32))
    return result


def plan(pairs, box=False):
    if box:
        # 8-Kern-Mini-PC: acht physische Kerne ohne SMT-Partner, frei und mit
        # acht SHA-Threads auf denselben 16 logischen Prozessoren.
        yield 8, "8k", [pair[0] for pair in pairs[:8]]
        yield 8, "8k-last", sum(pairs[:8], [])
        yield 8, "frei", None
        yield 4, "last", None
        return
    yield 4, "last", None
    yield 4, "frei", None
    yield 4, "4k", [pair[0] for pair in pairs[:4]]
    yield 4, "2k-smt", sum(pairs[:2], [])
    yield 8, "frei", None


def dienst(args, affinity, ready, variante, path, threads):
    if affinity:
        psutil.Process().cpu_affinity(affinity)
    for key in ("HOMI_QWEN_REF_AUDIO", "HOMI_QWEN_REF_TEXT"):
        os.environ.pop(key, None)
    einrichten(variante, path, threads)

    class Startmeldung(logging.Handler):
        def emit(self, record):
            if record.msg.startswith("Lade "):
                self.start = perf_counter()
            elif record.msg.startswith("bereit auf "):
                ready.send((self.start, perf_counter()))

    logging.basicConfig(level=logging.INFO, handlers=[Startmeldung()], force=True)
    sys.argv = ["server.py", *map(str, args)]
    raise SystemExit(server.main())


def lastprofil(mode, n, affinity):
    """Anzahl und Bindung der SHA-Threads je Betriebsfall."""
    if mode == "last":
        return n // 2, None
    if mode == "8k-last":
        return len(affinity) // 2, affinity
    return 0, None


def last(n, ready, affinity=None):
    if affinity:
        psutil.Process().cpu_affinity(affinity)

    def rechnen():
        block = bytes(1024 * 1024)
        while True:
            hashlib.sha256(block).digest()
    for _ in range(n):
        threading.Thread(target=rechnen, daemon=True).start()
    ready.set()
    threading.Event().wait()


@contextmanager
def prozess(target, *args):
    child = mp.Process(target=target, args=args, daemon=True)
    child.start()
    try:
        yield psutil.Process(child.pid)
    finally:
        if child.is_alive():
            child.terminate()
        child.join(10)
        if child.is_alive():
            child.kill()
            child.join()
        child.close()


def cpu(p):
    t = p.cpu_times()
    return t.user + t.system


def signal(pcm, rate, times, lengths):
    x = np.frombuffer(pcm, "<i2").astype(float) / 32768
    starts = np.arange((len(x)*100 + rate-1)//rate)*rate//100
    energy = np.add.reduceat(x*x, starts) / np.diff(np.append(starts, len(x)))
    onset = int(starts[np.flatnonzero(energy >= 1e-4)[0]])
    play = times[0]
    gaps = []
    pos = 0
    for t, n in zip(times, lengths, strict=True):
        if t > play:
            gaps.append(t-play)
            play = t
        if pos <= onset < pos + n:
            audible = t
            sound = play + (onset-pos)/rate
        pos += n
        play += n/rate
    assert pos == len(x)
    return dict(chunk_s=audible, ton_s=sound, stille_ms=1000*onset/rate, luecken=len(gaps),
                unterlauf_s=sum(gaps), max_luecke_s=max(gaps, default=0), audio_s=pos/rate)


async def anfrage(client, p, text, file):
    times, lengths, pcm = [], [], bytearray()
    ram = [p.memory_info()]
    stop = threading.Event()

    def sample():
        while not stop.wait(.01):
            ram.append(p.memory_info())

    sampler = threading.Thread(target=sample)
    sampler.start()
    try:
        event = Synthesize(text=text, voice=VOICE).event()
        c = cpu(p)
        start = perf_counter()
        await client.write_event(event)
        first = await read_event(client, "AudioStart")
        assert AudioStart.is_type(first.type)
        rate = AudioStart.from_event(first).rate
        while True:
            event = await read_event(client, "Audio")
            t = perf_counter() - start
            if AudioStop.is_type(event.type):
                assert AudioStop.from_event(event).timestamp == len(pcm)*500//rate
                break
            assert AudioChunk.is_type(event.type)
            block = AudioChunk.from_event(event)
            assert block.timestamp == len(pcm)*500//rate
            assert (block.rate, block.channels, block.width) == (rate, 1, 2)
            assert block.audio and len(block.audio) % 2 == 0
            times.append(t)
            lengths.append(block.samples)
            pcm.extend(block.audio)
        used = cpu(p) - c
    finally:
        stop.set()
        sampler.join()
    ram.append(p.memory_info())
    with wave.open(str(file), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "NONE"))
        w.writeframes(pcm)
    return dict(gesamt_s=t, cpu_s=used, ws_bytes=max(m.rss for m in ram),
                privat_bytes=max(m.private for m in ram), ram_proben=len(ram), rate=rate,
                pcm_sha256=hashlib.sha256(pcm).hexdigest(),
                **signal(pcm, rate, times, lengths), zeiten_s=times, samples=lengths)


def kurze_referenz():
    ref = TEMP / "kurz.wav"
    with wave.open(str(server.DEFAULT_QWEN_REF), "rb") as src, wave.open(str(ref), "wb") as w:
        assert src.getframerate() == 24000 and src.getnchannels() == 1
        w.setparams(src.getparams())
        w.writeframes(src.readframes(74400))
    return ref, server.DEFAULT_QWEN_TEXT.partition(",")[0] + "."


async def serie(engine, threads, mode, affinity, wdh, pairs, name, grundlast):
    v = VARIANTEN[engine]
    path = TEMP / name
    path.mkdir(exist_ok=True, parents=True)
    with socket.socket() as sock:
        sock.bind(("localhost", 0))
        port = sock.getsockname()[1]
    with (TEMP / "ports.txt").open("a") as out:
        print(port, file=out)
    uri = f"tcp://localhost:{port}"
    dll, talker, codec = v.dateien()
    args = ["--uri", uri, "--engine", "qwen06", "--seed", 8,
            "--qwen-lib", dll, "--qwen-threads", threads, "--qwen-talker", talker, "--qwen-codec", codec]
    if v.komma:
        args.append("--ersten-satz-teilen")
    if v.referenz:
        ref, text = kurze_referenz()
        args += ["--qwen-ref-audio", ref, "--qwen-ref-text", text]
    receive, send = mp.Pipe(duplex=False)
    print("Start", name, flush=True)
    n = psutil.cpu_count()
    start_dienst = perf_counter()
    with receive, send, prozess(dienst, args, affinity, send, v, path, threads) as p:
        send.close()
        if not receive.poll(120):
            raise TimeoutError("Dienststart")
        laden, bereit = receive.recv()
        async with AsyncClient.from_uri(uri, read_timeout=10) as client:
            await check_description(client)
        actual = p.cpu_affinity()
        assert actual == (affinity or list(range(n)))
        after = p.memory_info()
        assert p.nice() == (psutil.ABOVE_NORMAL_PRIORITY_CLASS if v.prioritaet else psutil.NORMAL_PRIORITY_CLASS)
        if v.cache:
            async with AsyncClient.from_uri(uri, read_timeout=90) as client:
                for i, t in enumerate(FEST):
                    await anfrage(client, p, t, path / f"fest{i}.wav")
        last_n, last_affinitaet = lastprofil(mode, n, affinity)
        with nebenlast(last_n, last_affinitaet) as load:
            rows = []
            async with AsyncClient.from_uri(uri, read_timeout=90) as client:
                anfang = snapshot()
                eigene = [p.pid, os.getpid()] + ([load.pid] if load else [])
                psutil.cpu_percent()
                start = perf_counter()
                c = cpu(load) if load else 0
                for i, text in enumerate(ANTWORTEN):
                    row = await anfrage(client, p, text, path / f"satz{i:02}.wav")
                    rows.append(dict(satz=i, **row))
                    print(name, i, *(round(row[k], 3) for k in ("ton_s", "unterlauf_s", "gesamt_s")),
                          flush=True)
                load_pct = (cpu(load)-c)/(perf_counter()-start)*100/n if load else 0
                waehrend = differenz(anfang, snapshot(), eigene)
                data = dict(grenze=GRENZE, grundlast=grundlast, waehrend=waehrend, variante=asdict(v), engine=engine, threads=threads, modus=mode, wiederholung=wdh,
                            ziel_ms=v.ziel_ms,
                            logisch=n, kerne=pairs, affinitaet=actual,
                            laden_s=bereit-laden, dienststart_s=bereit-start_dienst,
                            bereit_ws_bytes=after.rss, bereit_privat_bytes=after.private,
                            last_threads=last_n, last_prozent=load_pct,
                            system_prozent=psutil.cpu_percent(), messungen=rows)
            assert p.cpu_affinity() == actual
    assert not p.is_running() and (load is None or not load.is_running())
    assert not any(c.status == psutil.CONN_LISTEN and c.laddr.port == port
                   for c in psutil.net_connections("tcp"))
    data["profil"] = [json.loads(line) for line in (path/"profil.jsonl").read_text("utf8").splitlines()]
    assert any(p.get("cpu_bestaetigt") for p in data["profil"])
    return data


@contextmanager
def nebenlast(n, affinity=None):
    if not n:
        yield None
        return
    ready = mp.Event()
    with prozess(last, n, ready, affinity) as p:
        if not ready.wait(30):
            raise TimeoutError("Nebenlast")
        time.sleep(2)
        yield p


def messen(engine, threads, mode, affinity, wdh, pairs, vorprobe=False):
    name = f"{engine}-{threads}-{mode}-{wdh}"
    if vorprobe:
        name = "sichtung-" + name
    file = OUT / (name+".json")
    if file.exists():
        return
    index = 0
    while True:
        grundlast = warten(name)
        data = asyncio.run(serie(engine, threads, mode, affinity, wdh, pairs, name, grundlast))
        fremd = data["waehrend"]["fremd"]
        print("Fremde CPU", fremd, flush=True)
        if fremd < GRENZE:
            with file.open("x", encoding="utf8") as out:
                json.dump(data, out, indent=2)
            return
        while (OUT / f"belastet-{index}-{name}.json").exists():
            index += 1
        fail = f"belastet-{index}-{name}"
        (TEMP/name).rename(TEMP/fail)
        (OUT / (fail+".json")).write_text(json.dumps(data, indent=2), encoding="utf8")
        if index >= 2:
            raise RuntimeError("Drei belastete Versuche. Erneut ansetzen.")
        time.sleep(120)


def ports_pruefen():
    if (TEMP/"ports.txt").exists():
        ports = set(map(int, (TEMP/"ports.txt").read_text().split()))
        assert not any(c.status == psutil.CONN_LISTEN and c.laddr.port in ports
                       for c in psutil.net_connections("tcp"))
        print(len(ports), "Ports frei")


def auswahl(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("varianten", nargs="*", help=", ".join(VARIANTEN))
    gruppe = parser.add_mutually_exclusive_group()
    gruppe.add_argument("--alle", action="store_true", help="Alle Varianten einschließlich der Basis")
    gruppe.add_argument("--rampe-nativ", action="store_true", help="Nur Basis und beide nativen Rampen")
    gruppe.add_argument("--box", action="store_true", help="Box-Reihe: 8-Kern-Fälle für Basis, adaptiv, q4/q5 nativ")
    parser.add_argument("--sichtung", action="store_true", help="Einmal 18 Antworten, 4 Threads, mit Last")
    args = parser.parse_args(argv)
    if (args.alle or args.rampe_nativ or args.box) == bool(args.varianten) or set(args.varianten).difference(VARIANTEN):
        parser.error("--alle, --rampe-nativ, --box oder gültige Varianten angeben")
    if args.alle:
        args.varianten = list(VARIANTEN)
    if args.rampe_nativ:
        args.varianten = list(RAMPENVERGLEICH)
    if args.box:
        args.varianten = list(BOX)
        if GRENZE != 5:
            args.varianten.append("kontrolle")
    return args


if __name__ == "__main__":
    args = auswahl()
    pairs = kerne()
    OUT.mkdir(exist_ok=True)
    assert len(ANTWORTEN) == 18 and server.DEFAULT_QWEN_REF.name == "1376.wav"
    for engine in args.varianten:
        if not all(datei.is_file() for datei in VARIANTEN[engine].dateien()):
            raise FileNotFoundError(f"Unvollständiger Build oder Gewichte für {engine}")
    try:
        for engine in args.varianten:
            for config in plan(pairs, args.box):
                if args.sichtung and config[1] != "last":
                    continue
                if engine == "kontrolle" and config[1] != "8k":
                    continue
                for wdh in range(1, 2 if args.sichtung else 4):
                    messen(engine, *config, wdh, pairs, args.sichtung)
    finally:
        ports_pruefen()
