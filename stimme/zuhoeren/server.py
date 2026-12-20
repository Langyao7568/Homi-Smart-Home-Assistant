"""Homi-Zuhören: Wyoming-STT-Dienst mit Whisper turbo auf der AMD-GPU (PyTorch-ROCm).

Ablauf je Anfrage: Transcribe? -> AudioStart -> AudioChunk* -> AudioStop -> Transcript.
- Sprachprüfung (Silero-VAD): ohne Sprache wird gar nicht erkannt (leerer Text).
- Schutz gegen Halluzinationen und Wiederholungsschleifen: siehe schutz.py.
- Die GPU rechnet in einem eigenen Prozess (gpu_prozess.py). Zeitlimit je Anfrage: Antwortet er
  nicht, wird er beendet, die Anfrage geht an den CPU-Rückfall (faster-whisper int8, in diesem
  Prozess) oder bekommt einen Wyoming-Fehler – nie ein Blockieren. Der GPU-Prozess wird im
  Hintergrund neu gestartet; bis er wieder bereit ist, rechnet die CPU.
- Selbstprüfung: im Leerlauf regelmäßig ein Testsatz auf der GPU; nach einem Ausfall wird dort
  auch der Neustart erneut versucht.
Dieser Prozess lädt nie torch (OpenMP-Konflikt mit CTranslate2, siehe gpu_prozess.py).
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Callable, Optional, Protocol

import numpy as np
from wyoming.asr import Transcribe, Transcript
from wyoming.audio import AudioChunk, AudioChunkConverter, AudioStart, AudioStop
from wyoming.error import Error
from wyoming.event import Event
from wyoming.info import AsrModel, AsrProgram, Attribution, Describe, Info
from wyoming.server import AsyncEventHandler, AsyncServer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from aufnahmen import Aufnahmen  # noqa: E402
from hinweis import Hinweisquelle  # noqa: E402
from erkenner import RATE, SPRACHE  # noqa: E402
from schutz import Ergebnis  # noqa: E402

_LOGGER = logging.getLogger("homi-zuhoeren")

PROMPT = "Homi, Saugi, Saros, Dyson, Sonos."  # wie im HA-Add-on
DEFAULT_URI = "tcp://0.0.0.0:10300"
AUFWAERM_DATEI = HERE / "aufwaermen.wav"
AUFWAERM_ERWARTET = "spät"
VERSION = "1.0"


class Erkenner(Protocol):
    name: str
    geraet: str

    def erkenne(self, audio: np.ndarray, sprechdauer_s: float, prompt: str | None = None) -> Ergebnis: ...


def lese_wav(pfad: Path) -> np.ndarray:
    with wave.open(str(pfad), "rb") as w:
        if w.getframerate() != RATE or w.getsampwidth() != 2 or w.getnchannels() != 1:
            raise ValueError(f"{pfad}: erwartet 16 kHz, 16 bit, mono")
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def make_info() -> Info:
    whisper = Attribution(name="OpenAI Whisper large-v3-turbo", url="https://huggingface.co/openai/whisper-large-v3-turbo")
    return Info(
        asr=[
            AsrProgram(
                name="homi-zuhoeren",
                description="Whisper turbo auf der AMD-GPU (ROCm), CPU-Rückfall",
                attribution=whisper,
                installed=True,
                version=VERSION,
                models=[
                    AsrModel(
                        name="turbo", description="whisper-large-v3-turbo fp16", attribution=whisper,
                        installed=True, languages=["de"], version=VERSION,
                    )
                ],
            )
        ]
    )


class KeineAntwort(RuntimeError):
    """GPU ausgefallen und kein CPU-Rückfall verfügbar."""


@dataclass
class Dienst:
    """Entscheidet je Anfrage GPU oder CPU und kümmert sich um Ausfall und Neustart der GPU."""

    gpu: Optional[Erkenner]
    lade_cpu: Optional[Callable[[], Erkenner]]
    sprachpruefer: Optional[Callable[[np.ndarray], float]]
    zeitlimit_s: float = 5.0  # Rückhalt; der GPU-Prozess hat sein eigenes Zeitlimit
    max_fehler: int = 3
    gpu_ok: bool = True
    fehler_in_folge: int = 0
    neustarts: int = 0
    gpu_executor: ThreadPoolExecutor = field(default_factory=lambda: ThreadPoolExecutor(1, thread_name_prefix="gpu"))
    cpu_executor: ThreadPoolExecutor = field(default_factory=lambda: ThreadPoolExecutor(1, thread_name_prefix="cpu"))
    neustart_executor: ThreadPoolExecutor = field(default_factory=lambda: ThreadPoolExecutor(1, thread_name_prefix="neustart"))
    _cpu: Optional[Erkenner] = None
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _neustart: Optional[asyncio.Task] = None
    aufnahmen: Optional[Aufnahmen] = None
    hinweis: Optional[Callable[[], str]] = None  # aktueller Vokabel-Hinweis (#82); None = fest im Erkenner

    def _args(self, audio: np.ndarray, sprechdauer: float) -> tuple:
        return (audio, sprechdauer) if self.hinweis is None else (audio, sprechdauer, self.hinweis())

    def __post_init__(self) -> None:
        if self.gpu is None:
            self.gpu_ok = False

    async def _cpu_erkenner(self) -> Erkenner:
        if self._cpu is None:
            if self.lade_cpu is None:
                raise KeineAntwort("GPU nicht verfügbar und CPU-Rückfall abgeschaltet")
            loop = asyncio.get_running_loop()
            start = time.perf_counter()
            _LOGGER.warning("Lade CPU-Rückfall (faster-whisper)")
            self._cpu = await loop.run_in_executor(self.cpu_executor, self.lade_cpu)
            _LOGGER.warning("CPU-Rückfall geladen in %.1f s (%s)", time.perf_counter() - start, self._cpu.geraet)
        return self._cpu

    def _gpu_ausgefallen(self, grund: str) -> None:
        if self.gpu_ok:
            self.gpu_ok = False
            _LOGGER.error("GPU ausgefallen (%s): Anfragen gehen an die CPU, GPU-Neustart läuft", grund)
        self.starte_gpu_neustart()

    def starte_gpu_neustart(self) -> None:
        if self.gpu is None or not hasattr(self.gpu, "neu_starten"):
            return
        if self._neustart is not None and not self._neustart.done():
            return
        self._neustart = asyncio.get_running_loop().create_task(self._gpu_neu_starten())

    async def _gpu_neu_starten(self) -> None:
        loop = asyncio.get_running_loop()
        self.neustarts += 1
        try:
            await loop.run_in_executor(self.neustart_executor, self.gpu.neu_starten)
        except Exception:
            _LOGGER.exception("GPU-Neustart %d fehlgeschlagen, bleibe auf der CPU", self.neustarts)
            return
        self.fehler_in_folge = 0
        self.gpu_ok = True
        _LOGGER.warning("GPU nach Neustart %d wieder in Betrieb", self.neustarts)

    async def _auf_gpu(self, audio: np.ndarray, sprechdauer: float) -> Ergebnis:
        loop = asyncio.get_running_loop()
        assert self.gpu is not None
        return await asyncio.wait_for(
            loop.run_in_executor(self.gpu_executor, self.gpu.erkenne, *self._args(audio, sprechdauer)),
            self.zeitlimit_s + 2,
        )

    async def erkenne(self, audio: np.ndarray) -> tuple[Ergebnis, str]:
        """Liefert (Ergebnis, verwendetes Gerät). Wirft KeineAntwort, wenn nichts geht."""
        from gpu_prozess import GpuHaenger

        loop = asyncio.get_running_loop()
        if self.sprachpruefer is not None:
            sprechdauer = await loop.run_in_executor(self.cpu_executor, self.sprachpruefer, audio)
            if sprechdauer <= 0:
                return Ergebnis(text="", grund_leer="keine Sprache"), "vad"
        else:
            sprechdauer = len(audio) / RATE
        async with self._lock:
            if self.gpu_ok:
                try:
                    erg = await self._auf_gpu(audio, sprechdauer)
                    self.fehler_in_folge = 0
                    return erg, "gpu"
                except (asyncio.TimeoutError, GpuHaenger) as fehler:
                    self._gpu_ausgefallen(f"Hänger: {str(fehler) or 'Zeitlimit'}")
                except Exception:
                    self.fehler_in_folge += 1
                    _LOGGER.exception("GPU-Fehler (%d in Folge)", self.fehler_in_folge)
                    if self.fehler_in_folge >= self.max_fehler:
                        self._gpu_ausgefallen(f"{self.fehler_in_folge} Fehler in Folge")
            cpu = await self._cpu_erkenner()
            erg = await loop.run_in_executor(self.cpu_executor, cpu.erkenne, *self._args(audio, sprechdauer))
            return erg, "cpu"

    async def selbstpruefung(self, audio: np.ndarray) -> bool:
        """Testsatz auf der GPU, wenn sie frei ist. Nach einem Ausfall: Neustart erneut versuchen."""
        from gpu_prozess import GpuHaenger

        if not self.gpu_ok:
            self.starte_gpu_neustart()
            return False
        if self._lock.locked():
            return True
        async with self._lock:
            start = time.perf_counter()
            try:
                erg = await self._auf_gpu(audio, len(audio) / RATE)
            except (asyncio.TimeoutError, GpuHaenger):
                self._gpu_ausgefallen("Selbstprüfung ohne Antwort")
                return False
            except Exception:
                _LOGGER.exception("Selbstprüfung: GPU-Fehler")
                return False
        ok = AUFWAERM_ERWARTET in erg.text.lower()
        (_LOGGER.info if ok else _LOGGER.warning)(
            "Selbstprüfung %s in %.2f s: %s", "ok" if ok else "FALSCH", time.perf_counter() - start, erg.text
        )
        return ok

    async def pruefe_regelmaessig(self, audio: np.ndarray, abstand_s: float) -> None:
        while True:
            await asyncio.sleep(abstand_s)
            await self.selbstpruefung(audio)


class ZuhoerHandler(AsyncEventHandler):
    def __init__(self, reader, writer, *, dienst: Dienst, info: Info) -> None:
        super().__init__(reader, writer)
        self._dienst = dienst
        self._info = info
        self._wandler = AudioChunkConverter(rate=RATE, width=2, channels=1)
        self._puffer: list[bytes] = []

    async def handle_event(self, event: Event) -> bool:
        if Describe.is_type(event.type):
            await self.write_event(self._info.event())
        elif Transcribe.is_type(event.type):
            sprache = Transcribe.from_event(event).language
            if sprache and sprache != "de":
                _LOGGER.warning("Sprache %s angefragt, erkannt wird Deutsch", sprache)
        elif AudioStart.is_type(event.type):
            self._puffer = []
            self._wandler = AudioChunkConverter(rate=RATE, width=2, channels=1)  # Zustand je Aufnahme
        elif AudioChunk.is_type(event.type):
            self._puffer.append(self._wandler.convert(AudioChunk.from_event(event)).audio)
        elif AudioStop.is_type(event.type):
            await self._antworte()
        return True

    async def _antworte(self) -> None:
        pcm = b"".join(self._puffer)
        self._puffer = []
        audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
        aufnahmen = self._dienst.aufnahmen
        zeitstempel = datetime.now() if aufnahmen is not None else None
        start = time.perf_counter()
        try:
            erg, geraet = await self._dienst.erkenne(audio)
        except Exception as fehler:
            zeit = time.perf_counter() - start
            _LOGGER.exception("Erkennung fehlgeschlagen (%.1f s Audio)", len(audio) / RATE)
            antwort = Error(text=f"Spracherkennung fehlgeschlagen: {fehler}", code="homi-zuhoeren")
            text, geraet = "", "fehler"
        else:
            zeit = time.perf_counter() - start
            _LOGGER.info(
                "%.2f s Audio -> %.2f s (%s, %d Versuch%s)%s: %s", len(audio) / RATE, zeit,
                geraet, erg.versuche, "" if erg.versuche == 1 else "e",
                f" [{erg.grund_leer}]" if erg.grund_leer else "", erg.text,
            )
            for v in erg.verworfen:
                _LOGGER.warning("verworfen: %s", v)
            text = erg.text
            antwort = Transcript(text=text, language=SPRACHE)

        await self.write_event(antwort.event())
        if aufnahmen is not None and zeitstempel is not None:
            weg = "rückfall" if geraet == "cpu" and self._dienst.gpu is not None else geraet
            aufnahmen.einreihen(pcm, zeitstempel, text, weg, zeit)


def _baue_dienst(args: argparse.Namespace) -> tuple[Dienst, np.ndarray]:
    from erkenner import CpuErkenner, Sprachpruefer
    from gpu_prozess import GpuProzess

    aufwaerm = lese_wav(AUFWAERM_DATEI)
    vad = Sprachpruefer()
    lade_cpu = (
        partial(CpuErkenner, args.cpu_modell, PROMPT, threads=args.cpu_threads) if args.cpu_rueckfall else None
    )
    gpu: Optional[GpuProzess] = None
    if args.gpu:
        gpu = GpuProzess(args.modell, PROMPT, device=args.device, dtype=args.dtype,
                         zeitlimit_s=args.zeitlimit, aufwaerm=aufwaerm)
        _LOGGER.info("Starte GPU-Prozess: %s auf %s (%s)", args.modell, args.device, args.dtype)
        try:
            gpu.starten()
            if not any(AUFWAERM_ERWARTET in t.lower() for t in gpu.aufwaerm_texte):
                _LOGGER.warning("Aufwärmsatz falsch erkannt: %s", gpu.aufwaerm_texte)
        except Exception:
            if not args.cpu_rueckfall:
                raise
            _LOGGER.exception("GPU nicht nutzbar, starte mit CPU-Rückfall (Neustart wird später versucht)")
    dienst = Dienst(gpu=gpu, lade_cpu=lade_cpu, sprachpruefer=vad.sprechdauer, zeitlimit_s=args.zeitlimit)
    if args.hinweis_datei:
        dienst.hinweis = Hinweisquelle(Path(args.hinweis_datei), PROMPT).aktuell
        _LOGGER.info("Vokabel-Hinweis aus %s: %s", args.hinweis_datei, dienst.hinweis())
    dienst.gpu_ok = gpu is not None and gpu._proc is not None
    if lade_cpu is not None and (args.cpu_vorladen or not dienst.gpu_ok):
        dienst._cpu = lade_cpu()
        _LOGGER.info("CPU-Rückfall geladen (%s)", dienst._cpu.geraet)
    return dienst, aufwaerm


async def _serve(args: argparse.Namespace) -> None:
    if not args.uri.startswith("tcp://"):
        raise ValueError("Für --uri wird eine tcp://-Adresse erwartet")
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(1) as laden:
        dienst, aufwaerm = await loop.run_in_executor(laden, _baue_dienst, args)
    server = AsyncServer.from_uri(args.uri)
    rotation = None
    if args.aufnahmen_ordner:
        dienst.aufnahmen = Aufnahmen(Path(args.aufnahmen_ordner), args.aufnahmen_max, args.aufnahmen_tage)
        rotation = asyncio.create_task(dienst.aufnahmen.regelmaessig_rotieren())
        _LOGGER.info("Lokale Testaufnahmen aktiv (max. %d Stück, %d Tage)", args.aufnahmen_max, args.aufnahmen_tage)
    pruefer = None
    if args.selbstpruefung_min > 0 and dienst.gpu is not None:
        pruefer = asyncio.create_task(dienst.pruefe_regelmaessig(aufwaerm, args.selbstpruefung_min * 60))
    try:
        await server.start(partial(ZuhoerHandler, dienst=dienst, info=make_info()))
        _LOGGER.info(
            "bereit auf %s (%s, Zeitlimit %.0f s, CPU-Rückfall %s, Selbstprüfung alle %s min)",
            args.uri, "GPU" if dienst.gpu_ok else "nur CPU", args.zeitlimit,
            "an" if args.cpu_rueckfall else "aus", args.selbstpruefung_min or "–",
        )
        await asyncio.Future()
    finally:
        if pruefer is not None:
            pruefer.cancel()
        if rotation is not None:
            rotation.cancel()
        await server.stop()
        if dienst.aufnahmen is not None:
            dienst.aufnahmen.schliessen()
        if dienst.gpu is not None:
            dienst.gpu.stoppen()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--uri", default=DEFAULT_URI)
    p.add_argument("--gpu", action=argparse.BooleanOptionalAction, default=True, help="--no-gpu = nur CPU")
    p.add_argument("--modell", default="openai/whisper-large-v3-turbo", help="Ordner oder HF-Name (transformers)")
    p.add_argument("--device", default="cuda:0")
    p.add_argument("--dtype", choices=("fp16", "fp32"), default="fp16")
    p.add_argument("--zeitlimit", type=float, default=5.0, help="Sekunden je Anfrage auf der GPU (normal 0,2–0,7 s)")
    p.add_argument("--cpu-rueckfall", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--cpu-modell", default="mobiuslabsgmbh/faster-whisper-large-v3-turbo",
                   help="Ordner oder HF-Name (faster-whisper/CTranslate2)")
    p.add_argument("--cpu-threads", type=int, default=8)
    p.add_argument("--cpu-vorladen", action="store_true", help="CPU-Rückfall schon beim Start laden (+1,8 GB RAM)")
    p.add_argument("--selbstpruefung-min", type=float, default=10.0, help="0 = aus")
    p.add_argument("--aufnahmen-ordner", help="Lokaler Ordner für WAV und JSON (Standard: aus)")
    p.add_argument("--aufnahmen-max", type=int, default=2000, help="Maximale Anzahl Aufnahmen (Standard: 2000)")
    p.add_argument("--aufnahmen-tage", type=int, default=14, help="Aufbewahrung in Tagen (Standard: 14)")
    p.add_argument("--hinweis-datei", help="Vokabel-Hinweis aus HA (#82); fehlt die Datei, gilt der feste Hinweis")
    p.add_argument("--log-file", type=Path)
    args = p.parse_args()
    if args.aufnahmen_ordner and (args.aufnahmen_max < 1 or args.aufnahmen_tage < 1):
        p.error("--aufnahmen-max und --aufnahmen-tage müssen positiv sein")

    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if args.log_file is not None:
        args.log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(args.log_file, encoding="utf-8"))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=handlers)
    try:
        asyncio.run(_serve(args))
    except KeyboardInterrupt:
        _LOGGER.info("Homi-Zuhören beendet")
    except Exception:
        _LOGGER.exception("Homi-Zuhören konnte nicht gestartet werden")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
