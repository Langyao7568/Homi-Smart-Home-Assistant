"""Wyoming-TTS-Dienst für Homi mit der geklonten Stimme DE 1."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import logging
import os
import re
import sys
import threading
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

import regex

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "vendor"))

from qwen06 import (
    DEFAULT_START_MAX_MS, RATE as QWEN_RATE, Qwen06Engine, StartBuffer, TrimStart, start_delay,
)
from ton_webhook import TonStartWebhook, notify_voice_change
from tonhoehe import lower_pitch
from zahlen_de import speak_numbers
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.error import Error
from wyoming.event import Event
from wyoming.info import Attribution, Describe, Info, TtsProgram, TtsVoice
from wyoming.server import AsyncEventHandler, AsyncServer
from wyoming.tts import (
    Synthesize,
    SynthesizeChunk,
    SynthesizeStart,
    SynthesizeStop,
    SynthesizeStopped,
)

if TYPE_CHECKING:
    import numpy as np

DEFAULT_URI = "tcp://0.0.0.0:10210"
DEFAULT_MODEL = Path(
    "F:/Wuxia/neues-spiel-konzepte/audio/stimmen-lokal/models/Qwen3-TTS-12Hz-1.7B-Base"
)
DEFAULT_REF_AUDIO = HERE.parent / "kandidaten" / "de-1.wav"
DEFAULT_REF_TEXT = (
    "Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft "
    "in seiner Station. Soll ich gute Nacht sagen?"
)
DEFAULT_DTYPE = "bfloat16"
# Homi spricht 2,5 Halbtöne tiefer als die Klon-Vorlage (Hörprobe G3).
DEFAULT_PITCH_SEMITONES = -2.5
DTYPES = ("float32", "bfloat16", "float16")
WARMUP_TEXT = "Hallo, hier ist Homi."
_AUDIO_WIDTH = 2
_MIN_SENTENCE_LENGTH = 12
_LOGGER = logging.getLogger("homi-stimme")

_EMOJI = regex.compile(
    r"[#*0-9]\ufe0f?\u20e3|[\p{Extended_Pictographic}\p{Regional_Indicator}"
    r"\p{Emoji_Modifier}\u200d\ufe0e\ufe0f\U000e0020-\U000e007f]"
)
_MARKDOWN_LINK = re.compile(r"!?\[([^\[\]\n]+)\]\([^\s)]+\)")
_MARKDOWN_PREFIX = re.compile(r"(?m)^[ \t]*(?:(?:[>+*-]|\d{1,3}[.)])[ \t]+)+")
_MARKDOWN_CHARS = str.maketrans("", "", "*_#`~")
_SENTENCE_END = re.compile(r"(?P<mark>[.!?…]+)[»”’“‘\"')\]*_`~]*(?=\s|$)")
_ABBREVIATION = re.compile(
    r"\b(?:z|b|u|a|d|h|ca|bzw|usw|dr|nr|str|vgl|ggf|inkl|min|max|bspw|etc)\.$",
    re.IGNORECASE,
)
_ORDINAL_DAY = re.compile(r"(?<![\d,.])\d{1,2}\.$")
_DATE_END = re.compile(r"(?<![\d,.])\d{1,2}\.\d{1,2}\.$")
_MONTH_AHEAD = re.compile(
    r"\s*(?:Januar|Jänner|Februar|März|April|Mai|Juni|Juli|August|September|"
    r"Oktober|November|Dezember)\b"
)

ENGINES = ("g3", "piper", "qwen06")
DEFAULT_ENGINE = "g3"
DEFAULT_VOICE_STATE = HERE / ".stimmkennung"
_FULL_HASH_LIMIT = 50 * 1024**2
_HASH_SAMPLE_SIZE = 16 * 1024**2
DEFAULT_QWEN_REF = HERE.parent / "leicht" / "korpus" / "wav" / "1376.wav"
DEFAULT_QWEN_TEXT = "Halten Sie sich bitte mit Ihrer Systemkritik zurück, zumindest ihr gegenüber."
DEFAULT_PIPER_MODEL = HERE.parent / "piper" / "de_DE-homi-medium.onnx"
_ATTRIBUTION = Attribution(
    name="Qwen3-TTS (Apache-2.0)", url="https://github.com/QwenLM/Qwen3-TTS"
)
_PIPER_ATTRIBUTION = Attribution(
    name="Piper (GPL-3.0), Stimme homi-g3", url="https://github.com/OHF-Voice/piper1-gpl"
)


def make_info(attribution: Attribution, model_id: str | None = None) -> Info:
    """Programm- und Stimmname bleiben gleich, die Version kennzeichnet das Modell."""
    return Info(
        tts=[
            TtsProgram(
                name="homi-stimme",
                attribution=attribution,
                description="Homi-Stimme",
                installed=True,
                version=None,
                supports_synthesize_streaming=True,
                voices=[
                    TtsVoice(
                        name="homi-de1",
                        attribution=attribution,
                        description="DE 1",
                        installed=True,
                        version=model_id,
                        languages=["de"],
                    )
                ],
            )
        ]
    )


_INFO = make_info(_ATTRIBUTION)


def normalize_text(text: str) -> str:
    """Remove emoji and common Markdown syntax before passing text to Qwen."""
    text = _MARKDOWN_LINK.sub(r"\1", text)
    text = _MARKDOWN_PREFIX.sub("", text)
    text = _EMOJI.sub(" ", text).translate(_MARKDOWN_CHARS)
    return speak_numbers(" ".join(text.split()))


def take_sentences(text: str, *, final: bool) -> tuple[list[str], str]:
    """Return complete phrases and preserve the original unfinished suffix."""
    # Keep offsets into the raw buffer when skipping emoji and markup.
    scan = text
    for markup in (_MARKDOWN_LINK, _MARKDOWN_PREFIX, _EMOJI):
        scan = markup.sub(lambda match: " " * len(match[0]), scan)

    sentences = []
    start = 0
    for boundary in _SENTENCE_END.finditer(scan):
        end = boundary.end()
        if boundary.group("mark") == ".":
            through_period = text[start : boundary.end("mark")]
            if _ABBREVIATION.search(through_period):
                continue
            # "am 7. Dezember" and "am 7.12. um" are dates, not sentence ends.
            if _ORDINAL_DAY.search(through_period) and _MONTH_AHEAD.match(text, end):
                continue
            if _DATE_END.search(through_period) and not (final and not text[end:].strip()):
                continue
            # A decimal number can be split across Wyoming chunks, e.g. "21." + "5".
            if not final and end == len(text) and through_period[-2:-1].isdigit():
                continue

        sentence = normalize_text(text[start:end])
        if len(sentence) >= _MIN_SENTENCE_LENGTH and any(c.isalnum() for c in sentence):
            sentences.append(sentence)
            start = end

    rest = text[start:]
    if final:
        tail = normalize_text(rest)
        if any(c.isalnum() for c in tail):
            sentences.append(tail)
        rest = ""
    return sentences, rest


def split_long_sentence(
    sentence: str, *, min_length: int = 60, min_head: int = 20, min_tail: int = 15
) -> list[str]:
    """Teilt einen langen Satz am ersten Komma, damit der erste Ton früher kommt.

    Qwen braucht etwa 0,75 s Rechenzeit pro Sekunde Audio, und der erste Ton kommt erst, wenn
    der ganze erste Satz fertig ist. Nur Kommas nach mindestens ``min_head`` Zeichen zählen,
    und der Rest muss mindestens ``min_tail`` Zeichen lang sein.
    """
    if len(sentence) <= min_length:
        return [sentence]
    for match in re.finditer(r",\s+", sentence):
        head, tail = sentence[: match.start() + 1], sentence[match.end() :]
        if len(head) >= min_head and len(tail) >= min_tail:
            return [head, tail]
    return [sentence]


def samples_to_pcm(samples: np.ndarray) -> bytes:
    """Encode a mono waveform as little-endian 16-bit PCM."""
    import numpy as np

    if not samples.size or not np.isfinite(samples).all():
        raise ValueError("Das Modell lieferte leere oder nicht endliche Audiodaten")
    return (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2").tobytes()


class VoiceEngine:
    """Synchronous Qwen model and one reusable voice-cloning prompt."""

    def __init__(
        self,
        model: Path,
        ref_audio: Path,
        ref_text: str,
        dtype: str,
        device: str,
        seed: int,
        *,
        miopen: bool = False,
        pitch_semitones: float = 0.0,
        free_cache: bool = False,
    ) -> None:
        if not model.is_dir():
            raise FileNotFoundError(f"Modellordner fehlt: {model}")
        if not ref_audio.is_file():
            raise FileNotFoundError(f"Referenzaufnahme fehlt: {ref_audio}")

        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

        import torch
        from qwen_tts import Qwen3TTSModel

        torch.backends.cudnn.enabled = miopen
        self._torch = torch
        self._seed = seed
        self._pitch_semitones = pitch_semitones
        self._free_cache = free_cache
        self._model = Qwen3TTSModel.from_pretrained(
            str(model),
            device_map=device,
            dtype=getattr(torch, dtype),
            attn_implementation="sdpa",
            local_files_only=True,
        )
        with torch.inference_mode():
            self._prompt = self._model.create_voice_clone_prompt(
                ref_audio=str(ref_audio), ref_text=ref_text
            )

    def generate_samples(self, sentence: str) -> tuple[np.ndarray, int]:
        import numpy as np

        self._torch.manual_seed(self._seed)
        # Qwen generates about 12.5 codec frames per second of speech.
        max_new_tokens = min(1024, max(64, 32 + 2 * len(sentence)))
        with self._torch.inference_mode():
            wavs, rate = self._model.generate_voice_clone(
                text=sentence,
                language="German",
                voice_clone_prompt=self._prompt,
                max_new_tokens=max_new_tokens,
            )
        return np.asarray(wavs[0], dtype=np.float32).reshape(-1), int(rate)

    def generate(self, sentence: str) -> tuple[bytes, int]:
        samples, rate = self.generate_samples(sentence)
        samples = lower_pitch(samples, rate, self._pitch_semitones)
        return samples_to_pcm(samples), rate

    def after_answer(self) -> None:
        """Nach einer Antwort: Grafikspeicher protokollieren und den PyTorch-Zwischenspeicher freigeben.

        PyTorch behält sonst den Spitzenbedarf des längsten bisherigen Satzes reserviert.
        """
        cuda = self._torch.cuda
        try:
            if not cuda.is_available():
                return
            peak = cuda.max_memory_allocated()
            reserved = cuda.memory_reserved()
            if self._free_cache:
                cuda.empty_cache()
            _LOGGER.info(
                "GPU: Spitze %.2f GB, reserviert %.2f GB -> %.2f GB, belegt %.2f GB",
                peak / 2**30, reserved / 2**30, cuda.memory_reserved() / 2**30,
                cuda.memory_allocated() / 2**30,
            )
            cuda.reset_peak_memory_stats()
        except Exception:  # Nur Buchhaltung, darf nie eine Antwort stören.
            _LOGGER.exception("GPU-Speicher konnte nicht freigegeben werden")


class PiperEngine:
    """Leichte Piper-Stimme (VITS als ONNX), läuft nur auf der CPU.

    Gleiche Schnittstelle wie VoiceEngine: generate(satz) -> (PCM, Rate) und after_answer().
    Die Tonhöhe steckt schon im Trainingsmaterial, daher standardmäßig keine Verschiebung.
    """

    def __init__(
        self, model: Path, *, threads: int | None = None, pitch_semitones: float = 0.0
    ) -> None:
        config = Path(f"{model}.json")
        if not model.is_file():
            raise FileNotFoundError(f"Piper-Modell fehlt: {model}")
        if not config.is_file():
            raise FileNotFoundError(f"Piper-Konfiguration fehlt: {config}")

        import onnxruntime
        from piper import PiperVoice

        self._voice = PiperVoice.load(model, config_path=config)
        if threads:
            options = onnxruntime.SessionOptions()
            options.intra_op_num_threads = threads
            options.inter_op_num_threads = 1
            self._voice.session = onnxruntime.InferenceSession(
                str(model), sess_options=options, providers=["CPUExecutionProvider"]
            )
        self._pitch_semitones = pitch_semitones

    def generate_samples(self, sentence: str) -> tuple[np.ndarray, int]:
        import numpy as np

        chunks = list(self._voice.synthesize(sentence))
        if not chunks:
            raise ValueError("Piper lieferte kein Audio")
        samples = np.concatenate([chunk.audio_float_array for chunk in chunks])
        return samples.astype(np.float32).reshape(-1), int(chunks[0].sample_rate)

    def generate(self, sentence: str) -> tuple[bytes, int]:
        samples, rate = self.generate_samples(sentence)
        samples = lower_pitch(samples, rate, self._pitch_semitones)
        return samples_to_pcm(samples), rate

    def after_answer(self) -> None:
        """Kein GPU-Speicher zu verwalten."""


class SentenceStream:
    """Erfasst vollständige Sätze schon beim Eingang, auch wenn der Codec noch arbeitet."""

    def __init__(self, split_first: bool, buffer: StartBuffer | None) -> None:
        self.buffer = buffer
        self.complete = False
        self._split_first = split_first
        self._pending = ""
        self._queue: asyncio.Queue[str | None] = asyncio.Queue()

    def feed(self, text: str | None) -> None:
        sentences, self._pending = take_sentences(self._pending + (text or ""), final=text is None)
        self.add(sentences, final=text is None)

    def add(self, sentences: list[str], *, final: bool) -> None:
        if sentences and self._split_first:
            sentences = split_long_sentence(sentences[0]) + sentences[1:]
            self._split_first = False
        if self.buffer is not None:
            self.buffer.extend(sentences)
        for sentence in sentences:
            self._queue.put_nowait(sentence)
        if final:
            self.complete = True
            self._queue.put_nowait(None)

    async def __aiter__(self) -> AsyncIterator[str]:
        while (sentence := await self._queue.get()) is not None:
            yield sentence


class AudioResponse:
    """Send one Wyoming audio stream, including format and sample timestamps."""

    def __init__(
        self, handler: HomiHandler, rate: int, webhook: TonStartWebhook | None = None
    ) -> None:
        self._handler = handler
        self._rate = rate
        self._frames = 0
        self._webhook = webhook
        self.requested_at = time.perf_counter()
        self.synthesis_at: float | None = None
        self.wait_seconds = 0.0
        self.wait_from_sentence = 0.0

    @property
    def started(self) -> bool:
        return self._frames > 0

    @property
    def synthesis_elapsed(self) -> float:
        assert self.synthesis_at is not None
        return time.perf_counter() - self.synthesis_at

    @property
    def _time_ms(self) -> int:
        return self._frames * 1000 // self._rate

    async def send(self, audio: bytes, *, announce: bool = True) -> None:
        first = self._frames == 0
        if first:
            now = time.perf_counter()
            self.wait_seconds = now - self.requested_at
            if self.synthesis_at is not None:
                self.wait_from_sentence = now - self.synthesis_at
            await self._handler.write_event(
                AudioStart(rate=self._rate, width=_AUDIO_WIDTH, channels=1, timestamp=0).event()
            )
        chunk_size = self._rate * _AUDIO_WIDTH
        for offset in range(0, len(audio), chunk_size):
            chunk = AudioChunk(
                rate=self._rate,
                width=_AUDIO_WIDTH,
                channels=1,
                audio=audio[offset : offset + chunk_size],
                timestamp=self._time_ms,
            )
            await self._handler.write_event(chunk.event())
            self._frames += chunk.samples
            if first and announce and self._webhook is not None:
                # Genau einmal pro Antwort, sobald der erste echte Ton beim Client ist.
                self._webhook.fire()
                first = False

    async def finish(self) -> None:
        if self._frames == 0:
            await self.send(bytes((self._rate // 5) * _AUDIO_WIDTH), announce=False)
        await self._handler.write_event(AudioStop(timestamp=self._time_ms).event())


class HomiHandler(AsyncEventHandler):
    """Handle one client's requests while sharing the model with other clients."""

    def __init__(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        *,
        engine: VoiceEngine | PiperEngine | Qwen06Engine,
        rate: int,
        executor: ThreadPoolExecutor,
        gpu_lock: asyncio.Lock,
        webhook: TonStartWebhook | None = None,
        split_first: bool = False,
        qwen_start: str = "adaptiv",
        qwen_start_max_ms: int = DEFAULT_START_MAX_MS,
        synthesis_webhook: TonStartWebhook | None = None,
        info: Info = _INFO,
    ) -> None:
        super().__init__(reader, writer)
        self._info = info
        self._webhook = webhook
        self._synthesis_webhook = synthesis_webhook
        self._split_first = split_first
        self._qwen_start = qwen_start
        self._qwen_start_max_ms = qwen_start_max_ms
        self._engine = engine
        self._rate = rate
        self._executor = executor
        self._gpu_lock = gpu_lock
        self._stream_task: asyncio.Task[None] | None = None
        self._stream_queue: SentenceStream | None = None

    async def handle_event(self, event: Event) -> bool:
        try:
            await self._handle(event)
        except Exception:
            await self._fail_request()
            return False
        return True

    async def _handle(self, event: Event) -> None:
        if Describe.is_type(event.type):
            await self.write_event(getattr(self, "_info", _INFO).event())
        elif SynthesizeStart.is_type(event.type) and self._stream_task is None:
            response = AudioResponse(self, self._rate, self._webhook)
            self._announce_synthesis("Streaming")
            queue = self._new_stream()
            self._stream_queue = queue
            self._stream_task = asyncio.create_task(self._render_stream(queue, response))
        elif SynthesizeChunk.is_type(event.type) and self._stream_queue is not None:
            self._stream_queue.feed(SynthesizeChunk.from_event(event).text)
        elif SynthesizeStop.is_type(event.type) and self._stream_queue is not None:
            self._stream_queue.feed(None)
            self._stream_queue = None
        elif Synthesize.is_type(event.type) and self._stream_task is None:
            response = AudioResponse(self, self._rate, self._webhook)
            self._announce_synthesis("Synthesize")
            sentences, _ = take_sentences(Synthesize.from_event(event).text, final=True)
            await self._render(sentences, response)
            await response.finish()
            await self._after_answer()

    def _announce_synthesis(self, kind: str) -> None:
        # Beim Eingang der Anfrage, vor jeder Erzeugung: HA weiß damit, dass Ton erst noch kommt
        # (Sätze aus dem HA-Zwischenspeicher erreichen den Dienst gar nicht).
        _LOGGER.info("Synthese-Start (%s)", kind)
        if self._synthesis_webhook is not None:
            self._synthesis_webhook.fire()

    def _new_stream(self, *, first: bool = True) -> SentenceStream:
        buffer = StartBuffer(self._qwen_start_max_ms) if isinstance(self._engine, Qwen06Engine) else None
        return SentenceStream(first and self._split_first, buffer)

    async def _render_stream(self, queue: SentenceStream, response: AudioResponse) -> None:
        try:
            await self._render(queue, response)
            await response.finish()
            await self.write_event(SynthesizeStopped().event())
            await self._after_answer()
        except Exception:
            await self._fail_request()
        finally:
            self._stream_queue = None
            self._stream_task = None

    async def _render(self, sentences: list[str] | SentenceStream, response: AudioResponse) -> None:
        if isinstance(sentences, SentenceStream):
            stream = sentences
        else:
            stream = self._new_stream(first=not response.started)
            stream.add(sentences, final=True)
        if isinstance(self._engine, Qwen06Engine):
            await self._render_qwen(self._engine, stream, response)
            return

        loop = asyncio.get_running_loop()
        async for sentence in stream:
            start = time.perf_counter()
            async with self._gpu_lock:
                audio, rate = await loop.run_in_executor(
                    self._executor, self._engine.generate, sentence
                )
            if rate != self._rate:
                raise ValueError(f"Unerwartete Audio-Samplerate: {rate} statt {self._rate}")
            await response.send(audio)
            _LOGGER.info(
                "Satz (%d Zeichen): %.2f s Audio, %.2f s inkl. Wartezeit",
                len(sentence), len(audio) / (self._rate * _AUDIO_WIDTH), time.perf_counter() - start,
            )

    async def _render_qwen(
        self, engine: Qwen06Engine, stream: SentenceStream, response: AudioResponse
    ) -> None:
        buffer = stream.buffer
        assert buffer is not None
        packets: asyncio.Queue[tuple[bytes, float, int] | None] = asyncio.Queue()
        adaptive = self._qwen_start == "adaptiv"

        async def produce() -> int:
            characters = 0
            index = -1

            async def send(audio: bytes) -> None:
                if adaptive:
                    packets.put_nowait((audio, response.synthesis_elapsed, index))
                    return
                if not response.started:
                    samples = len(audio) // _AUDIO_WIDTH
                    buffer.ready(response.synthesis_elapsed, samples, index, complete=stream.complete)
                    delay = start_delay(samples, engine.buffer_ms)
                    if delay:
                        await asyncio.sleep(delay)
                await response.send(audio)

            async for sentence in stream:
                index += 1
                characters += len(sentence)
                async with self._gpu_lock:
                    if index == 0:
                        response.synthesis_at = time.perf_counter()
                    await self._stream_qwen(engine, sentence, send)
            return characters

        if adaptive:
            # Der nächste Satz kann bereits während der Wartezeit und der Ausgabe beginnen.
            producer = asyncio.create_task(produce())
            producer.add_done_callback(lambda _: packets.put_nowait(None))
            try:
                characters = await self._send_buffered(response, packets, stream, producer)
            finally:
                producer.cancel()
                await asyncio.gather(producer, return_exceptions=True)
        else:
            characters = await produce()
        _LOGGER.info(
            "Qwen06 (%d Zeichen): Startmodus %s, Wartezeit ab Anfrage %.0f ms, "
            "ab erstem Satz %.0f ms, geschätzter RTF %.2f",
            characters, self._qwen_start, response.wait_seconds * 1000,
            response.wait_from_sentence * 1000, buffer.rtf,
        )

    async def _send_buffered(
        self, response: AudioResponse, packets: asyncio.Queue[tuple[bytes, float, int] | None],
        stream: SentenceStream, producer: asyncio.Task[int],
    ) -> int:
        buffer = stream.buffer
        assert buffer is not None
        pending = []
        while True:
            if pending:
                # Vorhandenes PCM auch dann freigeben, wenn kein weiteres Paket eintrifft.
                release_at = buffer.release_at
                remaining = release_at - response.synthesis_elapsed
                try:
                    async with asyncio.timeout(remaining):
                        packet = await packets.get()
                except TimeoutError:
                    if buffer.release_at > release_at:
                        # Während der Mindestwartezeit kam noch ein vollständiger Satz.
                        continue
                    await response.send(b"".join(pending))
                    pending.clear()
                    continue
            else:
                packet = await packets.get()
            if packet is None:
                characters = await producer  # Bei einem Fehler keinen unvollständigen Vorrat senden.
                if pending:
                    remaining = buffer.earliest - response.synthesis_elapsed
                    if remaining > 0:
                        await asyncio.sleep(remaining)
                    await response.send(b"".join(pending))
                return characters
            audio, elapsed, index = packet
            if response.started:
                await response.send(audio)
            else:
                pending.append(audio)
                if buffer.ready(elapsed, len(audio) // _AUDIO_WIDTH, index, complete=stream.complete):
                    await response.send(b"".join(pending))
                    pending.clear()

    async def _stream_qwen(
        self, engine: Qwen06Engine, sentence: str, send: Callable[[bytes], Awaitable[None]]
    ) -> None:
        """Der Codec rechnet während Startpuffer und Wyoming-Ausgabe weiter."""
        loop = asyncio.get_running_loop()
        queue = asyncio.Queue()
        stopped = threading.Event()
        trim = TrimStart()

        def receive(samples):
            if stopped.is_set():
                raise InterruptedError("Wyoming-Verbindung beendet")
            loop.call_soon_threadsafe(queue.put_nowait, samples)

        job = loop.run_in_executor(self._executor, engine.synthesize, sentence, receive)
        job.add_done_callback(lambda _: queue.put_nowait(None))
        try:
            while (block := await queue.get()) is not None:
                samples = trim.feed(block)
                if not samples.size:
                    continue
                await send(samples_to_pcm(samples))
            await job
            if not trim.started:
                raise ValueError("Qwen06 lieferte kein hörbares Audio")
        finally:
            stopped.set()
            # Bei Abbruch keine unbeobachtete Ausnahme im Executor-Future.
            if not job.done():
                job.cancel()
            elif not job.cancelled():
                job.exception()

    async def _after_answer(self) -> None:
        # Läuft erst nach AudioStop, die laufende Antwort wartet also nicht darauf.
        loop = asyncio.get_running_loop()
        async with self._gpu_lock:
            await loop.run_in_executor(self._executor, self._engine.after_answer)

    async def _fail_request(self) -> None:
        _LOGGER.exception("Wyoming-Anfrage fehlgeschlagen")
        with suppress(OSError):
            await self.write_event(Error(text="Spracherzeugung fehlgeschlagen").event())
        await self.stop()

    async def disconnect(self) -> None:
        if self._stream_task is not None:
            self._stream_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._stream_task
            # Der Task kann noch vor seinem ersten Durchlauf abgebrochen worden sein.
            self._stream_task = self._stream_queue = None


def pitch_for(args: argparse.Namespace) -> float:
    """--tonhoehe gilt, wenn gesetzt; sonst G3 -2,5 HT und Piper 0 (schon im Training enthalten)."""
    if args.tonhoehe is not None:
        return args.tonhoehe
    return DEFAULT_PITCH_SEMITONES if args.engine == "g3" else 0.0


def qwen_reference(args: argparse.Namespace) -> tuple[Path, str]:
    if (args.qwen_ref_audio is None) != (args.qwen_ref_text is None):
        raise ValueError("--qwen-ref-audio und --qwen-ref-text gemeinsam angeben")
    if args.qwen_ref_audio is None:
        return DEFAULT_QWEN_REF, DEFAULT_QWEN_TEXT
    return args.qwen_ref_audio, args.qwen_ref_text


def _file_hash(path: Path) -> str:
    with path.open("rb") as source:
        size = os.fstat(source.fileno()).st_size
        if size <= _FULL_HASH_LIMIT:
            return hashlib.file_digest(source, "sha256").hexdigest()

        # Bei großen Gewichten nur die Ränder lesen, auch bei mehrteiligen Modellen.
        digest = hashlib.sha256(f"{path.name}\0{size}\0".encode())
        digest.update(source.read(_HASH_SAMPLE_SIZE))
        source.seek(-_HASH_SAMPLE_SIZE, os.SEEK_END)
        digest.update(source.read(_HASH_SAMPLE_SIZE))
        return digest.hexdigest()


def model_id_for(args: argparse.Namespace) -> str:
    """Einmal beim Start aus den wirksamen Stimmdaten, unabhängig von Basisordner und mtime."""
    settings: dict[str, object] = {"pitch": pitch_for(args), "split": args.ersten_satz_teilen}
    if args.engine == "piper":
        settings.update(
            model=_file_hash(args.piper_modell),
            config=_file_hash(Path(f"{args.piper_modell}.json")),
        )
    elif args.engine == "qwen06":
        # Der Startmodus bleibt aus der Stimmkennung, weil er nur den Ausgabezeitpunkt des gleichen PCM ändert.
        audio, text = qwen_reference(args)
        settings.update(
            talker=_file_hash(args.qwen_talker), codec=_file_hash(args.qwen_codec),
            reference=_file_hash(audio), text=text, seed=args.seed,
        )
    else:
        # Auch die Gewichte im Unterordner speech_tokenizer gehören zum Modell.
        model_suffixes = {".safetensors", ".bin", ".pt", ".pth", ".json", ".txt", ".model"}
        files = {
            path.relative_to(args.model).as_posix(): _file_hash(path)
            for path in args.model.rglob("*")
            if path.suffix.lower() in model_suffixes
            and path.is_file() and ".cache" not in path.relative_to(args.model).parts
        }
        settings.update(
            files=files, reference=_file_hash(args.ref_audio), text=args.ref_text,
            seed=args.seed, dtype=args.dtype,
        )
    digest = hashlib.sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()
    return f"{args.engine}-{digest[:20]}"


def _load_and_warm_up(args: argparse.Namespace) -> tuple[VoiceEngine | PiperEngine | Qwen06Engine, int]:
    pitch = pitch_for(args)
    engine: VoiceEngine | PiperEngine
    if args.engine == "qwen06":
        if pitch:
            raise ValueError("Qwen06 streamt ohne PSOLA. Für die Tonlage die Referenz wählen.")
        _LOGGER.info("Lade Qwen06 (CPU, %d Threads)", args.qwen_threads)
        qwen = Qwen06Engine(
            args.qwen_lib, args.qwen_talker, args.qwen_codec,
            *qwen_reference(args),
            threads=args.qwen_threads, buffer_ms=args.qwen_puffer_ms, seed=args.seed,
        )
        start = time.perf_counter()
        try:
            trim = TrimStart()
            qwen.synthesize(WARMUP_TEXT, trim.feed)
            if not trim.started:
                raise ValueError("Qwen06-Aufwärmsatz ohne Signal")
        except BaseException:
            qwen.close()
            raise
        _LOGGER.info("Aufwärmsatz in %.2f s erzeugt", time.perf_counter() - start)
        qwen.after_answer()
        return qwen, QWEN_RATE
    if args.engine == "piper":
        _LOGGER.info(
            "Lade Piper %s (CPU, Threads %s, Tonhöhe %+.1f HT)",
            args.piper_modell, args.piper_threads or "auto", pitch,
        )
        engine = PiperEngine(args.piper_modell, threads=args.piper_threads, pitch_semitones=pitch)
    else:
        _LOGGER.info(
            "Lade Qwen3-TTS (%s, %s, MIOpen %s, Tonhöhe %+.1f HT) und berechne den Klon-Prompt",
            args.dtype,
            args.device,
            "an" if args.miopen else "aus",
            pitch,
        )
        engine = VoiceEngine(
            args.model, args.ref_audio, args.ref_text, args.dtype, args.device, args.seed,
            miopen=args.miopen, pitch_semitones=pitch, free_cache=args.gpu_cache_freigeben,
        )
    start = time.perf_counter()
    _, rate = engine.generate(WARMUP_TEXT)
    _LOGGER.info("Aufwärmsatz in %.2f s erzeugt", time.perf_counter() - start)
    engine.after_answer()
    return engine, rate


async def _serve(args: argparse.Namespace, executor: ThreadPoolExecutor) -> None:
    if not args.uri.startswith("tcp://"):
        raise ValueError("Für --uri wird eine tcp://-Adresse erwartet")
    server = AsyncServer.from_uri(args.uri)
    loop = asyncio.get_running_loop()
    engine, rate = await loop.run_in_executor(executor, _load_and_warm_up, args)
    notification = None
    try:
        model_id = await loop.run_in_executor(executor, model_id_for, args)
        attribution = _PIPER_ATTRIBUTION if args.engine == "piper" else _ATTRIBUTION
        handler = partial(
            HomiHandler, engine=engine, rate=rate, executor=executor, gpu_lock=asyncio.Lock(),
            webhook=TonStartWebhook(args.ha_webhook) if args.ha_webhook else None,
            split_first=args.ersten_satz_teilen,
            qwen_start=args.qwen_start if args.engine == "qwen06" else "fest",
            qwen_start_max_ms=args.qwen_start_max_ms if args.engine == "qwen06" else DEFAULT_START_MAX_MS,
            synthesis_webhook=(
                TonStartWebhook(args.ha_synthese_webhook, ereignis="synthese_start")
                if args.ha_synthese_webhook else None
            ),
            info=make_info(attribution, model_id),
        )
        await server.start(handler)
        _LOGGER.info("Stimmkennung: %s", model_id)
        notification = asyncio.create_task(notify_voice_change(
            model_id, args.stimmkennung_datei, args.ha_stimmwechsel_webhook
        ))
        _LOGGER.info(
            "bereit auf %s (Engine %s, %d Hz%s)", args.uri, args.engine, rate,
            f", {args.dtype}" if args.engine == "g3" else "",
        )
        if args.ha_webhook:
            _LOGGER.info("Ton-Start-Webhook aktiv")
        if args.ha_synthese_webhook:
            _LOGGER.info("Synthese-Start-Webhook aktiv")
        _LOGGER.info("Ersten Satz teilen: %s", "an" if args.ersten_satz_teilen else "aus")
        await asyncio.Future()
    finally:
        if notification is not None:
            notification.cancel()
            with suppress(asyncio.CancelledError):
                await notification
        await server.stop()
        if isinstance(engine, Qwen06Engine):
            await loop.run_in_executor(executor, engine.close)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uri", default=DEFAULT_URI)
    parser.add_argument(
        "--engine", choices=ENGINES, default=DEFAULT_ENGINE,
        help="g3 = GPU-Klon (Standard), piper = CPU, qwen06 = CPU-Klon mit Streaming",
    )
    parser.add_argument("--qwen-lib", type=Path, default=os.getenv("HOMI_QWEN_LIB"))
    parser.add_argument("--qwen-talker", type=Path, default=os.getenv("HOMI_QWEN_TALKER"))
    parser.add_argument("--qwen-codec", type=Path, default=os.getenv("HOMI_QWEN_CODEC"))
    parser.add_argument("--qwen-ref-audio", type=Path, default=os.getenv("HOMI_QWEN_REF_AUDIO"))
    parser.add_argument("--qwen-ref-text", default=os.getenv("HOMI_QWEN_REF_TEXT"))
    parser.add_argument("--qwen-threads", type=int, default=8)
    parser.add_argument(
        "--qwen-start", choices=("adaptiv", "fest"), default=os.getenv("HOMI_QWEN_START", "adaptiv"),
        help="Startpuffer für Qwen06 (Standard: adaptiv)",
    )
    parser.add_argument(
        "--qwen-start-max-ms", type=int, default=os.getenv("HOMI_QWEN_START_MAX_MS", DEFAULT_START_MAX_MS),
        help="Adaptive Freigabefrist ab Synthesebeginn des ersten Satzes in ms (Standard: %(default)s)",
    )
    parser.add_argument("--qwen-puffer-ms", type=int, help="Wartezeit in ms bei --qwen-start fest (leer = auto)")
    parser.add_argument("--piper-modell", type=Path, default=DEFAULT_PIPER_MODEL)
    parser.add_argument(
        "--piper-threads", type=int, help="CPU-Threads für Piper (leer = onnxruntime entscheidet)"
    )
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--ref-audio", type=Path, default=DEFAULT_REF_AUDIO)
    parser.add_argument("--ref-text", default=DEFAULT_REF_TEXT)
    parser.add_argument("--dtype", choices=DTYPES, default=DEFAULT_DTYPE)
    parser.add_argument("--miopen", action="store_true", help="MIOpen über das cuDNN-Backend aktivieren")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--log-file", type=Path)
    parser.add_argument("--seed", type=int, help="Standard: Qwen06 8, G3 7")
    parser.add_argument(
        "--tonhoehe", "--pitch", type=float, default=None,
        help="Grundton in Halbtönen verschieben, Klangfarbe bleibt (0 = aus; "
        f"leer = G3 {DEFAULT_PITCH_SEMITONES:+.1f}, Piper 0)",
    )
    parser.add_argument(
        "--gpu-cache-freigeben", action=argparse.BooleanOptionalAction, default=True,
        help="PyTorch-Zwischenspeicher nach jeder Antwort an den Treiber zurückgeben",
    )
    parser.add_argument(
        "--ersten-satz-teilen", action=argparse.BooleanOptionalAction, default=False,
        help="Ersten Satz einer Antwort ab 60 Zeichen am ersten Komma teilen (früherer erster Ton)",
    )
    parser.add_argument(
        "--ha-synthese-webhook",
        help="URL, die beim Eingang jeder Syntheseanfrage (vor der Erzeugung) per POST benachrichtigt wird",
    )
    parser.add_argument(
        "--ha-webhook", help="URL, die beim ersten Ton jeder Antwort per POST benachrichtigt wird"
    )
    parser.add_argument(
        "--ha-stimmwechsel-webhook", default=os.getenv("HOMI_HA_STIMMWECHSEL_WEBHOOK"),
        help="HA-Webhook zum Leeren des TTS-Caches bei geänderter Stimmkennung",
    )
    parser.add_argument(
        "--stimmkennung-datei", type=Path,
        default=os.getenv("HOMI_STIMMKENNUNG_DATEI") or DEFAULT_VOICE_STATE,
        help="Datei für die zuletzt von HA bestätigte Stimmkennung",
    )
    args = parser.parse_args()
    if args.qwen_start not in ("adaptiv", "fest"):
        parser.error("HOMI_QWEN_START muss adaptiv oder fest sein")
    if args.qwen_start_max_ms < 0:
        parser.error("--qwen-start-max-ms muss mindestens 0 sein")
    if args.seed is None:
        args.seed = 8 if args.engine == "qwen06" else 7

    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if args.log_file is not None:
        args.log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(args.log_file, encoding="utf-8"))
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=handlers
    )

    try:
        # A cancelled connection cannot interrupt a running GPU call. Keeping one
        # worker also serializes calls that were queued while it was winding down.
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix="homi-gpu") as executor:
            asyncio.run(_serve(args, executor))
    except KeyboardInterrupt:
        _LOGGER.info("Homi-Stimme beendet")
    except Exception:
        _LOGGER.exception("Homi-Stimme konnte nicht gestartet werden")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
