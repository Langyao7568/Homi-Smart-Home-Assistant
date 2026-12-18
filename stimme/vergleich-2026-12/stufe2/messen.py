"""Serielle Messung über TCP-Loopback. Je Konfiguration ein warmer Dienst."""

import argparse
import asyncio
import hashlib
import json
import multiprocessing as mp
import os
import shutil
import socket
import sys
import threading
import time
import wave
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

from referenzen import ROOT, R3, GGUF, TEMP, TEXTE
import server
from test_client import VOICE, check_description, read_event, synthesize, check_wav_sample_rates
from wyoming.audio import AudioStart, AudioChunk, AudioStop
from wyoming.client import AsyncClient
from wyoming.tts import Synthesize

ANTWORTEN = TEXTE + [
    "Im Wohnzimmer sind es 21,5 Grad. Die Heizung ist aus. Soll ich sie wieder einschalten?",
    "Der Staubsauger hat die Küche und den Flur schon gereinigt. Jetzt fährt er zurück zur Ladestation.",
    "Ich habe das große Licht im Wohnzimmer ausgeschaltet. Die kleine Lampe am Fenster bleibt an. Gute Nacht!",
]


def dienst(args):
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


def piper_b():
    src = ROOT.parents[1] / "leicht/paket-e441/de_DE-homi-medium.onnx"
    dest = TEMP / "piper-B.onnx"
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
    ram = [p.memory_info().rss]
    stop = threading.Event()

    def sample():
        while not stop.wait(.01):
            ram.append(p.memory_info().rss)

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
    ram.append(p.memory_info().rss)
    with wave.open(str(file), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "NONE"))
        w.writeframes(pcm)
    return dict(gesamt_s=t, cpu_s=used, ram_mib=max(ram)/2**20, rate=rate,
                **signal(pcm, rate, times, lengths), zeiten_s=times, samples=lengths)


async def serie(engine, threads, buffer_ms, belastet, client_test=False):
    puffer = "auto" if buffer_ms is None else buffer_ms
    name = f"{engine}-{threads}-{puffer}-" + ("last" if belastet else "frei")
    if client_test:
        name = "client-test"
    path = TEMP / name
    path.mkdir(exist_ok=True, parents=True)
    with socket.socket() as sock:
        sock.bind(("localhost", 0))
        uri = f"tcp://localhost:{sock.getsockname()[1]}"
    args = ["--uri", uri, "--engine", engine, "--log-file", path / "server.log"]
    if engine == "piper":
        args += ["--piper-modell", piper_b(), "--piper-threads", threads]
    else:
        args += ["--qwen-lib", R3 / "build/qwen.dll", "--qwen-threads", threads,
                 "--qwen-talker", GGUF / "qwen-talker-0.6b-base-Q8_0.gguf",
                 "--qwen-codec", GGUF / "qwen-tokenizer-12hz-F32.gguf"]
        if buffer_ms is not None:
            args += ["--qwen-puffer-ms", buffer_ms]
    with prozess(dienst, args) as p:
        for _ in range(600):
            if not p.is_running():
                raise RuntimeError("Dienststart fehlgeschlagen")
            try:
                async with AsyncClient.from_uri(uri, read_timeout=10) as client:
                    await check_description(client)
                break
            except OSError:
                await asyncio.sleep(.2)
        else:
            raise TimeoutError("Dienststart")
        if client_test:
            files = [path / "synthesize.wav", path / "streaming.wav"]
            for file, stream in zip(files, (False, True)):
                async with AsyncClient.from_uri(uri, read_timeout=90) as client:
                    times = await synthesize(client, file, streaming=stream)
                    print(file.name, times, flush=True)
            check_wav_sample_rates(*files)
            return
        n = os.cpu_count()
        with nebenlast(n//2 if belastet else 0) as load:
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
                data = dict(engine=engine, threads=threads, puffer_ms=buffer_ms, logisch=n,
                            last_threads=n//2 if load else 0, last_prozent=load_pct,
                            system_prozent=psutil.cpu_percent(), messungen=rows)
    out = ROOT / "messdaten"
    out.mkdir(exist_ok=True)
    (out / f"{name}.json").write_text(json.dumps(data, indent=2), encoding="utf8")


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
    parser.add_argument("engine", choices=("qwen06", "piper"))
    parser.add_argument("--threads", type=int, nargs="+", default=[8, 6, 4])
    parser.add_argument("--puffer", type=int)
    parser.add_argument("--last", choices=("frei", "last", "beide"), default="beide")
    parser.add_argument("--client-test", action="store_true", help="Nur die beiden Wyoming-Integrationstests")
    args = parser.parse_args()
    if args.client_test:
        asyncio.run(serie(args.engine, args.threads[0], args.puffer, False, client_test=True))
        raise SystemExit(0)
    for threads in args.threads:
        for belastet in (False, True):
            if args.last == "beide" or belastet == (args.last == "last"):
                asyncio.run(serie(args.engine, threads, args.puffer if args.engine == "qwen06" else 0, belastet))
