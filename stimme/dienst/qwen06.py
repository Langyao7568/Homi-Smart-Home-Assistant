"""Qwen3-TTS 0,6B Base auf der CPU über die qwentts.cpp-C-API (ABI 6)."""

from __future__ import annotations

import ctypes as c
import os
import wave
from collections import deque
from collections.abc import Callable
from pathlib import Path

import numpy as np

RATE = 24000
DEFAULT_BUFFER_MS = 560
DEFAULT_START_MAX_MS = 2250
I, P, S, F, B = c.c_int, c.c_void_p, c.c_char_p, c.c_float, c.c_bool
_Block = c.CFUNCTYPE(B, c.POINTER(F), I, P)


# Feldreihenfolge und Alignment wie in src/qwen.h, Stand Runde 3.
class _Init(c.Structure):
    _fields_ = [("abi", I), ("talker", S), ("codec", S), ("fa", B), ("clamp", B),
                ("batch", I), ("chunk", F), ("device", S)]


class _Ref(c.Structure):
    _fields_ = [("emb", P), ("dim", I), ("codes", P), ("frames", I), ("books", I)]


class _Audio(c.Structure):
    _fields_ = [("samples", P), ("n", I), ("sr", I), ("channels", I)]


class _TTS(c.Structure):
    _fields_ = [("abi", I), ("text", S), ("lang", S), ("instruct", S), ("speaker", S),
                ("ref_audio", P), ("n", I), ("ref_text", S), ("seed", c.c_int64),
                ("limit", I), ("temp", F), ("k", I), ("p", F), ("rep", F),
                ("sub_temp", F), ("sub_k", I), ("sub_p", F), ("dump", S),
                ("cancel", P), ("cancel_data", P), ("on_chunk", _Block), ("user_data", P),
                ("emb", P), ("dim", I), ("codes", P), ("frames", I)]


def _library(path: Path):
    lib = c.CDLL(str(path.resolve()))
    for name, result, *args in [
        ("qt_init_default_params", None, c.POINTER(_Init)), ("qt_init", P, c.POINTER(_Init)),
        ("qt_tts_default_params", None, c.POINTER(_TTS)), ("qt_last_error", S),
        ("qt_extract_voice_ref", I, P, P, I, c.POINTER(_Ref)),
        ("qt_synthesize", I, P, c.POINTER(_TTS), c.POINTER(_Audio)),
        ("qt_voice_ref_free", None, c.POINTER(_Ref)), ("qt_free", None, P),
    ]:
        fn = getattr(lib, name)
        fn.argtypes, fn.restype = args, result
    return lib


def _reference(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (RATE, 1, 2):
            raise ValueError("Qwen06 benötigt eine Mono-Referenz mit 24 kHz und 16 Bit PCM")
        samples = np.frombuffer(wav.readframes(wav.getnframes()), "<i2")
        if len(samples) != wav.getnframes() or len(samples) < 1920:
            raise ValueError("Unvollständige oder zu kurze Qwen06-Referenz")
        return samples.astype(np.float32) / 32768


class TrimStart:
    """Einmal je Satz bis −40 dBFS RMS in 10-ms-Fenstern, mit 30 ms Vorlauf."""

    def __init__(self) -> None:
        self._tail = np.empty(0, dtype=np.float32)
        self.started = False

    def feed(self, block: np.ndarray) -> np.ndarray:
        if not np.isfinite(block).all():
            raise ValueError("Qwen06 lieferte nicht endliche Audiodaten")
        if self.started:
            return block
        x = np.concatenate((self._tail, block))
        window = RATE // 100
        end = len(x) // window * window
        power = np.mean(x[:end].reshape(-1, window) ** 2, axis=1)
        active = np.flatnonzero(power >= 1e-4)
        if active.size:
            self.started = True
            return x[max(0, int(active[0]) - 3) * window:]
        self._tail = x[max(0, end - 3 * window):].copy()
        return x[:0]


def start_delay(first_samples: int, buffer_ms: int | None) -> float:
    """Fester Wert oder automatisch höchstens bis zur nächsten vollen Codec-Breite."""
    if buffer_ms is not None:
        return buffer_ms / 1000
    # Nach 80/160/320 ms liefert qwentts.cpp bis zu 640 ms je Block.
    # Liegt beim Spracheinsatz schon viel Audio vor, kann es früher losgehen.
    return min(DEFAULT_BUFFER_MS / 1000, max(0.0, 0.640 - first_samples / RATE))


class StartBuffer:
    """Ein Start für die gesamte Antwort, Zeiten ab Synthesebeginn des ersten Satzes."""

    def __init__(self, max_ms: int = DEFAULT_START_MAX_MS) -> None:
        self.deadline = max_ms / 1000
        self.earliest = 0.0
        self.rtf = 0.0
        self._durations: list[float] = []
        self._intervals: deque[tuple[float, float]] = deque(maxlen=4)
        self._sentence = -1
        self._last = self._audio = self._in_sentence = 0.0

    def extend(self, sentences: list[str]) -> None:
        # Geschätzte PCM-Dauer nach Stillenschnitt, kalibriert an 26 Sätzen.
        self._durations.extend(0.448374 + 0.048868 * len(s) for s in sentences)

    def ready(self, elapsed: float, samples: int, index: int, *, complete: bool) -> bool:
        """Auch bei offenem Text (complete=False) zählen alle bisher bekannten Sätze."""
        if self._sentence < 0:
            # Spätes erstes PCM verlängert die Frist höchstens um die Auto-Wartezeit.
            self.earliest = min(elapsed, self.deadline) + start_delay(samples, None)
        duration = samples / RATE
        if index == self._sentence:
            self._intervals.append((elapsed - self._last, duration))
        else:
            # Das angeschnittene erste Paket zählt nicht als volles Blockintervall.
            self._sentence, self._in_sentence = index, 0.0
        self._in_sentence += duration
        self._audio += duration
        self._last = elapsed

        # Bisherige Erzeugung inkl. Prefill und Schnitt stabilisiert die Blockrate.
        self.rtf = elapsed / (self._audio + 0.55 * (index + 1))
        if self._intervals:
            times, lengths = zip(*self._intervals)
            self.rtf = max(self.rtf, sum(times) / sum(lengths))
        return elapsed >= self.release_at

    @property
    def release_at(self) -> float:
        """Ein Folgesatz kann den Bedarf noch während der Auto-Wartezeit erhöhen."""
        if self._enough_audio():
            return self.earliest
        return max(self.earliest, self.deadline)

    def _enough_audio(self) -> bool:
        index = self._sentence
        if not self._intervals or index >= len(self._durations):
            return False

        rtf = 1.15 * self.rtf
        following = self._durations[index + 1:]
        remaining = max(0.0, 1.12 * self._durations[index] - self._in_sentence)
        remaining += 1.12 * sum(following)
        # Nächster Block (bis acht Frames), Satzwechsel und laufendes Defizit.
        needed = rtf * (0.64 + 0.55 * len(following))
        needed += max(0.0, rtf - 1) * max(0.0, remaining - 0.64)
        return self._audio >= needed + 0.05


class Qwen06Engine:
    """Ein Kontext, ein ICL-Prompt und genau ein Syntheseauftrag gleichzeitig."""

    def __init__(
        self, library: Path, talker: Path, codec: Path, ref_audio: Path, ref_text: str,
        *, threads: int = 8, buffer_ms: int | None = None, seed: int = 8,
    ) -> None:
        for label, path in (("qwentts.cpp-Bibliothek", library), ("Talker", talker),
                            ("Codec", codec), ("Referenz", ref_audio)):
            if not path or not path.is_file():
                raise FileNotFoundError(f"{label} fehlt: {path}")
        if threads < 1 or (buffer_ms is not None and buffer_ms < 0) or not ref_text.strip():
            raise ValueError("Threads > 0, Startpuffer >= 0 und Referenztext erforderlich")
        self.buffer_ms = buffer_ms
        self._text = ref_text.encode()
        self._seed = seed
        x = _reference(ref_audio)
        # Die CPU-Version aus Runde 3 liest die Threadzahl beim Laden.
        os.environ["HOMI_THREADS"] = str(threads)
        self._lib = lib = _library(library)
        init = _Init()
        params = _TTS()
        lib.qt_init_default_params(init)
        lib.qt_tts_default_params(params)
        if init.abi != 6 or params.abi != 6:
            raise RuntimeError("qwentts.cpp aus Runde 3 mit ABI 6 erforderlich")
        init.talker, init.codec = str(talker.resolve()).encode(), str(codec.resolve()).encode()
        init.device, init.batch = b"CPU", 1
        self._ref = _Ref()
        self._ctx = lib.qt_init(init)
        if not self._ctx:
            raise RuntimeError(lib.qt_last_error())
        try:
            if lib.qt_extract_voice_ref(self._ctx, x.ctypes.data, len(x), self._ref):
                raise RuntimeError(lib.qt_last_error())
            if not self._ref.dim or not self._ref.frames or self._ref.books != 16:
                raise RuntimeError("Unvollständiger Qwen06-Stimmprompt")
        except BaseException:
            self.close()
            raise

    def synthesize(self, sentence: str, receive: Callable[[np.ndarray], None]) -> None:
        """Blockiert im Dienst-Executor. Nur die Kopie überlebt den nativen Callback."""
        if not self._ctx:
            raise RuntimeError("Qwen06 ist bereits beendet")
        error = None

        @_Block
        def chunk(samples, n, _):
            nonlocal error
            try:
                if n > 0:
                    receive(np.ctypeslib.as_array(samples, shape=(n,)).copy())
                return True
            except BaseException as exc:
                # ctypes würde die Ausnahme sonst verwerfen.
                error = exc
                return False

        p = _TTS()
        self._lib.qt_tts_default_params(p)
        ref = self._ref
        p.emb, p.dim, p.codes, p.frames = ref.emb, ref.dim, ref.codes, ref.frames
        p.ref_text, p.lang, p.seed = self._text, b"german", self._seed
        p.text, p.limit, p.on_chunk = sentence.encode(), min(1024, max(64, 32 + 2 * len(sentence))), chunk
        status = self._lib.qt_synthesize(self._ctx, p, _Audio())
        if error is not None:
            raise error
        if status:
            raise RuntimeError(self._lib.qt_last_error())

    def after_answer(self) -> None:
        """Prompt und Codec bleiben bis zum Dienstende im RAM."""

    def close(self) -> None:
        if self._ctx:
            self._lib.qt_voice_ref_free(self._ref)
            self._lib.qt_free(self._ctx)
            self._ctx = None
