"""Nur im separaten Dienstprozess auf der lokalen Momentaufnahme aktiv."""
import asyncio
from collections import deque
import ctypes as c
import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, asdict

import psutil

from stand import ROOT

R3 = ROOT.parent/"runde3"
MODELLE = ROOT/"modelle"


@dataclass(frozen=True)
class Variante:
    build: str = "nativ"
    pool: bool = True
    kv: bool = False
    kurz: bool = False
    komma: bool = False
    prioritaet: bool = False
    referenz: bool = False
    talker: str = "Q8_0"
    codec: str = "F32"
    ziel_ms: int = 0
    cache: bool = False
    pipeline: bool = False
    adaptiv: bool = False
    faltung: bool = False

    def dateien(self):
        dll = (R3/"build" if self.build == "basis" else ROOT/("bau-"+self.build))/"qwen.dll"
        talker = MODELLE/f"talker-{self.talker}.gguf"
        codec = (R3/"modelle/gguf/qwen-tokenizer-12hz-F32.gguf" if self.codec == "F32"
                 else MODELLE/f"codec-{self.codec}.gguf")
        return dll, talker, codec


VARIANTEN = {
    "basis": Variante("basis", pool=False),
    "pool": Variante(),
    "simd": Variante("simd"),
    "avx2": Variante("avx2"),
    "omp": Variante("omp", pool=False),
    "prio": Variante("simd", prioritaet=True),
    "q4": Variante("simd", talker="Q4_K_M"),
    "q5": Variante("simd", talker="Q5_K_M"),
    "q6": Variante("simd", talker="Q6_K"),
    "codec": Variante("simd", codec="Q8_0"),
    "prefix": Variante("simd", kv=True),
    "ref3": Variante("simd", referenz=True),
    "komma": Variante("simd", komma=True),
    "rampe": Variante("simd", kurz=True),
    "rampe-nativ": Variante("nativ", pool=False, kurz=True),
    "rampe-nativ-adaptiv": Variante("nativ", pool=False, kurz=True, adaptiv=True),
    "puffer": Variante("simd", ziel_ms=910),
    "kombi": Variante("simd", kv=True, prioritaet=True, ziel_ms=910),
    "cache": Variante("basis", pool=False, cache=True),
    "adaptiv": Variante("basis", pool=False, adaptiv=True),
    "pipeline": Variante("nativ", pipeline=True),
    "faltung": Variante("nativ", faltung=True),
    "kombi2": Variante("nativ", pipeline=True, faltung=True, adaptiv=True),
    # Box-Reihe: Talker-Quantisierung allein, auf dem unveränderten Basis-Rechenweg.
    "q4-nativ": Variante("basis", pool=False, talker="Q4_K_M"),
    "q5-nativ": Variante("basis", pool=False, talker="Q5_K_M"),
    # Wie basis; nur 8k, als Kontrolle unter angehobener Fremdlast-Grenze.
    "kontrolle": Variante("basis", pool=False),
}

RAMPE_NATIV = ("rampe-nativ", "rampe-nativ-adaptiv")
BOX = ("basis", "adaptiv", "q4-nativ", "q5-nativ")

FEST = ("Hallo, ich bin Homi! Wie kann ich dir helfen?", "Erledigt.", "Licht ist an.",
        "Das Licht im Wohnzimmer ist jetzt aus.", "Die Tür ist zu.", "Die Tür ist zu?",
        "Rot oder blau?", "Wirklich?")


class Satzspeicher:
    """Nur feste, vollständige Antworten. Jeweils frisches AudioResponse für Zeitstempel."""
    def __init__(self, erlaubt):
        self.erlaubt = frozenset(erlaubt)
        self.daten = {}

    def speichere(self, kennung, saetze, pcm):
        if saetze in self.erlaubt and pcm and len(pcm) % 2 == 0:
            self.daten[kennung, saetze] = bytes(pcm)

    def hole(self, kennung, saetze):
        return self.daten.get((kennung, saetze))


def startpause(vergangen, samples, ziel_ms):
    return max(0., min(ziel_ms/1000-vergangen, .64-samples/24000))


# Lineare Anpassung an die 26 getrimmten Sätze aus cpu-allein (simulation.py).
SOCKEL, PRO_ZEICHEN = .448374, .048868
TON_GRENZE = 2.3
FREIGABE = TON_GRENZE - .030 - .020  # PCM-Vorlauf und Reserve für die Ausgabe


class Startpuffer:
    """Ein Start für die ganze Antwort. Nur bereits verfügbare Pakete beobachten."""
    def __init__(self, saetze, vollstaendig=True):
        self.dauer = []
        self.ergaenzen(saetze)
        self.vollstaendig = vollstaendig
        self.fenster = deque(maxlen=4)
        self.teil = -1
        self.letztes = self.audio = self.im_satz = 0.

    def ergaenzen(self, saetze):
        self.dauer.extend(SOCKEL + PRO_ZEICHEN * len(s) for s in saetze)

    def paket(self, vergangen, samples, teil):
        # Ab dem zweiten Paket des Satzes entspricht die PCM-Länge genau
        # den neuen Frames. Den Stillenschnitt nicht als langsame Rate werten.
        neu = samples / 24000
        if teil == self.teil:
            self.fenster.append((vergangen - self.letztes, neu))
        else:
            self.teil, self.im_satz = teil, 0.
        self.im_satz += neu
        self.audio += neu
        self.letztes = vergangen
        if vergangen >= FREIGABE:
            return True
        if not self.vollstaendig or not self.fenster:
            return False

        zeit, frames = zip(*self.fenster)
        # Bei einem Schwall aufgestauter Pakete die Schätzung stabilisieren.
        # 0,55 Audio-Sekunden je Satz als Gegenwert für Prefill und Schnitt.
        rtf = 1.15 * max(sum(zeit) / sum(frames), vergangen / (self.audio + .55 * (teil + 1)))
        weitere = self.dauer[teil + 1:]
        rest = max(0., 1.12 * self.dauer[teil] - self.im_satz) + 1.12 * sum(weitere)
        # Der nächste Block (max. 8 Frames) muss vollständig vorliegen.
        # Danach fällt bei RTF > 1 zusätzlich das fortlaufende Defizit an.
        bedarf = rtf * (.64 + .55 * len(weitere)) + max(0., rtf - 1) * max(0., rest - .64)
        return self.audio >= bedarf + .05


async def ausgeben(puffer, beginn, erzeugen, response):
    """Der Produzent startet Folgesätze auch während Pufferung und Netzwerkausgabe."""
    pakete = asyncio.Queue()

    class Eingang:
        started = True  # Den bisherigen Satzpuffer in _stream_qwen überspringen.
        teil = -1

        async def send(self, audio):
            pakete.put_nowait((time.perf_counter() - beginn, self.teil, audio))

    job = asyncio.create_task(erzeugen(Eingang()))
    job.add_done_callback(lambda _: pakete.put_nowait(None))
    vorrat = []
    gestartet = False
    try:
        while True:
            if vorrat:
                # Die Frist gilt unabhängig vom Eintreffen des nächsten Pakets.
                rest = FREIGABE - (time.perf_counter() - beginn)
                try:
                    paket = await asyncio.wait_for(pakete.get(), max(0., rest))
                except TimeoutError:
                    await response.send(b"".join(vorrat))
                    vorrat.clear()
                    gestartet = True
                    continue
            else:
                paket = await pakete.get()
            if paket is None:
                await job
                if vorrat:
                    await response.send(b"".join(vorrat))
                return
            seit, teil, pcm = paket
            if gestartet:
                await response.send(pcm)
            else:
                vorrat.append(pcm)
                if puffer.paket(seit, len(pcm)//2, teil):
                    await response.send(b"".join(vorrat))
                    vorrat.clear()
                    gestartet = True
    finally:
        job.cancel()
        await asyncio.gather(job, return_exceptions=True)


def port_optionen(v):
    for key, aktiv in (("HOMI_POOL", v.pool), ("HOMI_KV", v.kv), ("HOMI_KURZ", v.kurz),
                       ("HOMI_PIPELINE", v.pipeline), ("HOMI_FALTUNG", v.faltung)):
        if aktiv:
            os.environ[key] = "1"
        else:
            os.environ.pop(key, None)


def einrichten(v, path, threads):
    import server
    import qwen06
    from profil import aus_log

    port_optionen(v)
    if v.prioritaet:
        psutil.Process().nice(psutil.ABOVE_NORMAL_PRIORITY_CLASS)
    os.environ["OMP_NUM_THREADS"] = str(threads)
    os.environ["OMP_DYNAMIC"] = "FALSE"
    lib = qwen06._library(v.dateien()[0])
    diagnose = []
    protokoll = path/"profil.jsonl"
    protokoll.write_text("", encoding="utf8")

    @c.CFUNCTYPE(None, c.c_int, c.c_char_p, c.c_void_p)
    def log(level, msg, user):
        line = msg.decode("utf8", "replace")
        if line.startswith(("[Perf]", "[Batch] Admit", "[Homi]")) or "backend: CPU" in line:
            diagnose.append(line)
        if level >= 3:
            print("DLL-Fehler", line, flush=True)

    lib.qt_log_set.argtypes = [type(log), c.c_void_p]
    lib.qt_log_set.restype = None
    lib.qt_log_set(log, None)
    server._messung_log = log, lib
    original = server.Qwen06Engine
    trim = server.TrimStart
    teilen = server.split_long_sentence
    handler = server.HomiHandler
    speichern = Satzspeicher(tuple(server.take_sentences(t, final=True)[0]) for t in FEST)
    version = hashlib.sha256(v.dateien()[0].read_bytes()+json.dumps(asdict(v), sort_keys=True).encode()).hexdigest()

    def schreiben(**felder):
        with protokoll.open("a", encoding="utf8") as file:
            print(json.dumps(felder), file=file)

    class Engine(original):
        def synthesize(self, sentence, receive):
            times, lengths = [], []

            def block(x):
                times.append(time.perf_counter()-start)
                lengths.append(x.size)
                receive(x)

            start = time.perf_counter()
            super().synthesize(sentence, block)
            text = "\n".join(diagnose)
            diagnose.clear()
            row, = aus_log(text)
            seed = re.search(r"\[Homi\] Seed ([\d.]+)", text)
            prefix = re.search(r"\[Homi\] Prefix (\d+)", text)
            cpu = (f"[Homi] Pipeline {threads-threads//2}+{threads//2}" if v.pipeline
                   else f"backend: CPU (CPU threads: {threads})")
            schreiben(art="dll", **row, prefix=int(prefix[1]) if prefix else 0,
                      seed_ms=float(seed[1]) if seed else None, block_s=times, samples=lengths,
                      cpu_bestaetigt=cpu in text)

    class Schnitt(trim):
        def __init__(self):
            super().__init__()
            self.zeit = 0
            self.entfernt = 0

        def feed(self, block):
            schon = self.started
            start = time.perf_counter()
            x = super().feed(block)
            self.zeit += time.perf_counter()-start
            self.entfernt += block.size-x.size
            if self.started and not schon:
                schreiben(art="schnitt", vorlauf_ms=self.entfernt/24, schnitt_ms=1000*self.zeit)
            return x

    class TestHandler(handler):
        async def _render(self, sentences, response):
            if not v.cache or not sentences or self._stream_task is not None:
                return await super()._render(sentences, response)
            key = tuple(sentences)
            engine_id = self._info.tts[0].voices[0].version, version
            pcm = speichern.hole(engine_id, key)
            if pcm:
                schreiben(art="treffer")
                return await response.send(pcm)
            if key not in speichern.erlaubt:
                return await super()._render(sentences, response)
            chunks = []
            send = response.send

            async def sammeln(audio, **kwargs):
                await send(audio, **kwargs)
                chunks.append(audio)
            response.send = sammeln
            try:
                await super()._render(sentences, response)
                speichern.speichere(engine_id, key, b"".join(chunks))
            finally:
                response.send = send

    if v.adaptiv:
        class AdaptivHandler(TestHandler):
            async def _handle(self, event):
                if self._stream_task is None and (server.Synthesize.is_type(event.type) or
                                                   server.SynthesizeStart.is_type(event.type)):
                    self._beginn = time.perf_counter()
                await super()._handle(event)

            async def _render(self, sentences, response, stream=None):
                puffer = Startpuffer([], vollstaendig=stream is None)

                async def erzeugen(eingang):
                    async def weiter(teile):
                        if self._split_first and teile and eingang.teil < 0:
                            teile = server.split_long_sentence(teile[0]) + teile[1:]
                        puffer.ergaenzen(teile)
                        for satz in teile:
                            eingang.teil += 1
                            async with self._gpu_lock:
                                await self._stream_qwen(self._engine, satz, eingang)

                    await weiter(sentences)
                    if stream is not None:
                        rest = ""
                        while True:
                            text = await stream.get()
                            puffer.vollstaendig = text is None
                            teile, rest = server.take_sentences(rest + (text or ""), final=text is None)
                            await weiter(teile)
                            if text is None:
                                break

                await ausgeben(puffer, self._beginn, erzeugen, response)

            async def _render_stream(self, queue):
                response = server.AudioResponse(self, self._rate, self._webhook)
                try:
                    await self._render([], response, queue)
                    await response.finish()
                    await self.write_event(server.SynthesizeStopped().event())
                    await self._after_answer()
                except Exception:
                    await self._fail_request()
                finally:
                    self._stream_queue = self._stream_task = None

        server.HomiHandler = AdaptivHandler
    elif v.ziel_ms:
        # Ein Client im Messdienst. Die Startzeit gehört zum aktuellen Asyncio-Task.
        import contextvars
        beginn = contextvars.ContextVar("beginn")

        class PufferHandler(TestHandler):
            async def _stream_qwen(self, engine, sentence, response):
                beginn.set(time.perf_counter())
                return await super()._stream_qwen(engine, sentence, response)

        server.start_delay = lambda samples, _: startpause(time.perf_counter()-beginn.get(), samples, v.ziel_ms)
        server.HomiHandler = PufferHandler
    else:
        server.HomiHandler = TestHandler
    if v.komma:
        server.split_long_sentence = lambda s: teilen(s, min_length=35, min_head=12, min_tail=12)
    server.Qwen06Engine = Engine
    server.TrimStart = Schnitt
