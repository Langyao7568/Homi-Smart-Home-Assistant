"""GPU-Erkenner in einem eigenen Prozess.

Warum ein eigener Prozess:
- PyTorch (libomp) und CTranslate2/faster-whisper (libiomp5) bringen je eine OpenMP-Laufzeit mit;
  im selben Prozess bricht Python beim ersten Rechnen ab ("OMP: Error #15").
- Hängt die GPU, lässt sich ein Prozess beenden und neu starten – ein hängender Thread nicht.
Der Hauptprozess lädt deshalb nie torch.
"""
from __future__ import annotations

import dataclasses
import logging
import multiprocessing as mp
import threading
import time
import traceback
from pathlib import Path
from typing import Optional

import numpy as np

from schutz import Ergebnis

_LOGGER = logging.getLogger("homi-zuhoeren")


class GpuHaenger(RuntimeError):
    """Der GPU-Prozess hängt (keine Antwort im Zeitlimit) oder ist abgestürzt: Neustart nötig."""


class _TestErkenner:
    """Nur für Tests (modell="test:echo" / "test:haengt" / "test:absturz"): ohne torch und GPU."""

    geraet = "Test"

    def __init__(self, art: str) -> None:
        self.art = art

    def erkenne(self, audio: np.ndarray, sprechdauer_s: float, prompt: str | None = None) -> Ergebnis:
        if self.art == "haengt" and len(audio) > 16000:
            time.sleep(3600)
        if self.art == "absturz" and len(audio) > 16000:
            import os
            os._exit(9)
        return Ergebnis(text=f"{len(audio)} Samples" + (f" [{prompt}]" if prompt else ""), versuche=1)


def _arbeiter(conn, modell: str, prompt: str, device: str, dtype: str, aufwaerm: Optional[bytes]) -> None:
    try:
        start = time.perf_counter()
        if modell.startswith("test:"):
            e = _TestErkenner(modell[5:])
        else:
            from erkenner import GpuErkenner

            e = GpuErkenner(modell, prompt, device=device, dtype=dtype)
        texte = []
        if aufwaerm:
            audio = np.frombuffer(aufwaerm, np.float32)
            for _ in range(3):  # erste Aufrufe übersetzen ROCm-Kernel
                texte.append(e.erkenne(audio, len(audio) / 16000).text)
        conn.send(("bereit", dict(geraet=e.geraet, sekunden=time.perf_counter() - start, texte=texte)))
    except Exception:
        conn.send(("fehler", traceback.format_exc()))
        return
    while True:
        try:
            auftrag = conn.recv()
        except (EOFError, OSError):
            return
        if auftrag[0] == "ende":
            return
        try:
            erg = e.erkenne(np.frombuffer(auftrag[1], np.float32), auftrag[2], *auftrag[3:4])
            conn.send(("ok", dataclasses.asdict(erg)))
        except Exception:
            conn.send(("fehler", traceback.format_exc()))


class GpuProzess:
    """Gleiche Schnittstelle wie die Erkenner, dazu starten()/neu_starten()/stoppen()."""

    name = "gpu"

    def __init__(self, modell: str | Path, prompt: str, *, device: str = "cuda:0", dtype: str = "fp16",
                 zeitlimit_s: float = 5.0, ladezeit_s: float = 300.0, aufwaerm: Optional[np.ndarray] = None) -> None:
        self._args = (str(modell), prompt, device, dtype)
        self.zeitlimit_s = zeitlimit_s
        self.ladezeit_s = ladezeit_s
        self._aufwaerm = None if aufwaerm is None else aufwaerm.astype(np.float32).tobytes()
        self._ctx = mp.get_context("spawn")
        self._proc = None
        self._conn = None
        self._lock = threading.Lock()
        self.geraet = "GPU (nicht gestartet)"
        self.aufwaerm_texte: list[str] = []

    def starten(self) -> None:
        with self._lock:
            self._stoppen()
            eltern, kind = self._ctx.Pipe()
            proc = self._ctx.Process(target=_arbeiter, args=(kind, *self._args, self._aufwaerm),
                                     daemon=True, name="homi-zuhoeren-gpu")
            proc.start()
            kind.close()
            self._proc, self._conn = proc, eltern
            if not eltern.poll(self.ladezeit_s):
                self._stoppen()
                raise GpuHaenger(f"GPU-Prozess nach {self.ladezeit_s:.0f} s nicht bereit")
            art, daten = eltern.recv()
            if art != "bereit":
                self._stoppen()
                raise RuntimeError(f"GPU-Prozess konnte nicht laden:\n{daten}")
            self.geraet = daten["geraet"]
            self.aufwaerm_texte = daten["texte"]
            _LOGGER.info("GPU-Prozess %d bereit in %.1f s (%s), Aufwärmen: %s",
                         proc.pid, daten["sekunden"], self.geraet, daten["texte"])

    def neu_starten(self) -> None:
        self.starten()

    def erkenne(self, audio: np.ndarray, sprechdauer_s: float, prompt: str | None = None) -> Ergebnis:
        with self._lock:
            if self._conn is None or self._proc is None or not self._proc.is_alive():
                raise GpuHaenger("GPU-Prozess läuft nicht")
            try:
                self._conn.send(("erkenne", audio.astype(np.float32).tobytes(), sprechdauer_s, prompt))
                bereit = self._conn.poll(self.zeitlimit_s)
            except (EOFError, OSError) as fehler:
                self._stoppen()
                raise GpuHaenger(f"Verbindung zum GPU-Prozess verloren: {fehler}") from fehler
            if not bereit:
                _LOGGER.error("GPU-Prozess %d antwortet nicht nach %.1f s: beende ihn", self._proc.pid, self.zeitlimit_s)
                self._stoppen()
                raise GpuHaenger(f"keine Antwort nach {self.zeitlimit_s:.0f} s")
            try:
                art, daten = self._conn.recv()
            except (EOFError, OSError) as fehler:  # Prozess abgestürzt
                self._stoppen()
                raise GpuHaenger(f"GPU-Prozess abgestürzt: {fehler!r}") from fehler
        if art != "ok":
            raise RuntimeError(f"GPU-Fehler:\n{daten}")
        return Ergebnis(**daten)

    def stoppen(self) -> None:
        with self._lock:
            self._stoppen()

    def _stoppen(self) -> None:
        proc, conn = self._proc, self._conn
        self._proc = self._conn = None
        if conn is not None:
            try:
                conn.send(("ende",))
            except (EOFError, OSError):
                pass
        if proc is not None:
            proc.join(1.0)
            if proc.is_alive():
                proc.kill()
                proc.join(5.0)
            if proc.is_alive():
                _LOGGER.error("GPU-Prozess %d lässt sich nicht beenden (Treiber hängt?)", proc.pid)
        if conn is not None:
            conn.close()
