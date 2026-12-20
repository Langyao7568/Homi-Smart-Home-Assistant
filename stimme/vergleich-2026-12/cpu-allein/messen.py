"""Serielle Messung über TCP-Loopback. Je Wiederholung ein neuer, aufgewärmter Dienst."""

import argparse
import asyncio
import ctypes
import hashlib
import json
import logging
import multiprocessing as mp
import os
import shutil
import socket
import struct
import subprocess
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
GGUF = R3 / "modelle/gguf"
TEMP = ROOT / ".laufzeit"
OUT = ROOT / "messdaten"
TEXTE = (ROOT.parent / "runde2/saetze.txt").read_text("utf8").splitlines()
sys.path.insert(0, str(ROOT.parents[1] / "dienst"))
import server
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


def plan(pairs):
    for engine in ("qwen06", "piper"):
        for threads in (8, 4):
            for mode in ("frei", "last"):
                yield engine, threads, mode, None
        yield engine, 4, "4k", [pair[0] for pair in pairs[:4]]
        yield engine, 4, "2k-smt", sum(pairs[:2], [])


def dienst(args, affinity, ready):
    if affinity:
        psutil.Process().cpu_affinity(affinity)
    if "HOMI_PIPER_SITE" in os.environ:
        sys.path.append(os.environ["HOMI_PIPER_SITE"])
    for key in ("HOMI_QWEN_REF_AUDIO", "HOMI_QWEN_REF_TEXT"):
        os.environ.pop(key, None)

    class Startmeldung(logging.Handler):
        def emit(self, record):
            if record.msg.startswith("Lade "):
                self.start = perf_counter()
            elif record.msg.startswith("bereit auf "):
                ready.send((self.start, perf_counter()))

    logging.basicConfig(level=logging.INFO, handlers=[Startmeldung()], force=True)
    sys.argv = ["server.py", *map(str, args)]
    raise SystemExit(server.main())


def last(n, ready):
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


def piper_b(path):
    src = ROOT.parents[1] / "leicht/paket-e441/de_DE-homi-medium.onnx"
    dest = path / "piper-B.onnx"
    shutil.copyfile(src, dest)
    config = json.loads(Path(str(src) + ".json").read_bytes())
    config["inference"].update(noise_scale=.4, noise_w=.5, length_scale=1.)
    Path(str(dest) + ".json").write_text(json.dumps(config), encoding="utf8")
    return dest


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


@contextmanager
def gpu_probe(pid, path, aktiv):
    if not aktiv:
        yield
        return
    with subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                           (ROOT / "gpu.ps1").read_text("utf8")],
                          cwd=path, env={**os.environ, "MESS_PID": str(pid), "MESS_ORDNER": str(path),
                                         "PSModuleAnalysisCachePath": str(path / "ModuleAnalysisCache")}) as monitor:
        try:
            yield
        finally:
            (path / "stop").touch()
            try:
                monitor.wait(8)
            except subprocess.TimeoutExpired:
                monitor.kill()
                raise
            if monitor.returncode:
                raise RuntimeError("GPU-Zähler")


async def serie(engine, threads, mode, affinity, wdh, pairs):
    name = f"{engine}-{threads}-{mode}-{wdh}"
    path = TEMP / name
    path.mkdir(exist_ok=True, parents=True)
    with socket.socket() as sock:
        sock.bind(("localhost", 0))
        port = sock.getsockname()[1]
    args = ["--uri", f"tcp://localhost:{port}", "--engine", engine]
    uri = args[1]
    if engine == "piper":
        args += ["--piper-modell", piper_b(path), "--piper-threads", threads]
    else:
        args += ["--qwen-lib", R3 / "build/qwen.dll", "--qwen-threads", threads,
                 "--qwen-talker", GGUF / "qwen-talker-0.6b-base-Q8_0.gguf",
                 "--qwen-codec", GGUF / "qwen-tokenizer-12hz-F32.gguf", "--seed", 8]
    gpu = name == "qwen06-8-frei-1"
    (path / "stop").unlink(missing_ok=True)
    receive, send = mp.Pipe(duplex=False)
    print("Start", name, flush=True)
    n = psutil.cpu_count()
    start_dienst = perf_counter()
    with receive, send, prozess(dienst, args, affinity, send) as p:
        send.close()
        if not receive.poll(120):
            raise TimeoutError("Dienststart")
        laden, bereit = receive.recv()
        async with AsyncClient.from_uri(uri, read_timeout=10) as client:
            await check_description(client)
        actual = p.cpu_affinity()
        assert actual == (affinity or list(range(n)))
        after = p.memory_info()
        with nebenlast(n//2 if mode == "last" else 0) as load, gpu_probe(p.pid, path, gpu):
            rows = []
            async with AsyncClient.from_uri(uri, read_timeout=90) as client:
                psutil.cpu_percent()
                start = perf_counter()
                c = cpu(load) if load else 0
                for i, text in enumerate(ANTWORTEN):
                    row = await anfrage(client, p, text, path / f"satz{i:02}.wav")
                    rows.append(dict(satz=i, **row))
                    print(name, i, *(round(row[k], 3) for k in ("ton_s", "unterlauf_s", "gesamt_s")),
                          flush=True)
                load_pct = (cpu(load)-c)/(perf_counter()-start)*100/n if load else 0
                data = dict(engine=engine, threads=threads, modus=mode, wiederholung=wdh,
                            puffer_ms=None if engine == "qwen06" else 0,
                            logisch=n, kerne=pairs, affinitaet=actual,
                            laden_s=bereit-laden, dienststart_s=bereit-start_dienst,
                            bereit_ws_bytes=after.rss, bereit_privat_bytes=after.private,
                            last_threads=n//2 if load else 0, last_prozent=load_pct,
                            system_prozent=psutil.cpu_percent(), messungen=rows)
            assert p.cpu_affinity() == actual
    assert not p.is_running() and (load is None or not load.is_running())
    assert not any(c.status == psutil.CONN_LISTEN and c.laddr.port == port
                   for c in psutil.net_connections("tcp"))
    with (TEMP / "ports.txt").open("a") as out:
        print(port, file=out)
    if gpu:
        data["gpu"] = json.loads((path / "gpu.json").read_text("utf-8-sig"))
    if engine == "piper":
        for suffix in ("", ".json"):
            (path / ("piper-B.onnx" + suffix)).unlink()
    with (OUT / f"{name}.json").open("x", encoding="utf8") as out:
        json.dump(data, out, indent=2)


@contextmanager
def nebenlast(n):
    if not n:
        yield None
        return
    ready = mp.Event()
    with prozess(last, n, ready) as p:
        if not ready.wait(30):
            raise TimeoutError("Nebenlast")
        time.sleep(2)
        yield p


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fortsetzen", action="store_true", help="Fertige Läufe überspringen")
    args = parser.parse_args()
    pairs = kerne()
    print("SMT-Paare", pairs, flush=True)
    OUT.mkdir(exist_ok=True)
    assert len(ANTWORTEN) == 18 and server.DEFAULT_QWEN_REF.name == "1376.wav"
    for config in plan(pairs):
        for wdh in range(1, 4):
            file = OUT / ("{}-{}-{}-{}.json".format(*config[:3], wdh))
            if file.exists():
                if args.fortsetzen:
                    continue
                raise FileExistsError(file)
            asyncio.run(serie(*config, wdh, pairs))
