"""Lokale Testaufnahmen. Ein Schreiber für alle Wyoming-Verbindungen."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

from erkenner import RATE, SPRACHE

_LOGGER = logging.getLogger("homi-zuhoeren")
DATEINAME = re.compile(r"([0-9]{8}-[0-9]{6}-[0-9]{3})\.(wav|json)")


class Aufnahmen:
    def __init__(self, ordner: Path, maximum: int, tage: int) -> None:
        self.ordner = ordner
        self.maximum = maximum
        self.tage = tage
        self._executor = ThreadPoolExecutor(1, thread_name_prefix="aufnahmen")

    def schliessen(self) -> None:
        self._executor.shutdown()

    async def regelmaessig_rotieren(self) -> None:
        """Auch beim Start und in längeren Sprechpausen abgelaufene Aufnahmen entfernen."""
        while True:
            await asyncio.get_running_loop().run_in_executor(self._executor, self._rotiere)
            await asyncio.sleep(3600)

    def einreihen(self, pcm: bytes, zeitstempel: datetime, text: str, weg: str, zeit: float) -> None:
        try:
            self._executor.submit(self._speichere, pcm, zeitstempel, text, weg, zeit)
        except Exception:
            _LOGGER.exception("Aufnahme konnte nicht eingereiht werden")

    def _speichere(self, pcm: bytes, zeitstempel: datetime, text: str, weg: str, zeit: float) -> None:
        angelegt = []
        try:
            self.ordner.mkdir(parents=True, exist_ok=True)
            # Gleichzeitige Antworten dürfen auch in derselben Millisekunde nichts überschreiben.
            dateizeit = zeitstempel
            while True:
                basis = self.ordner / dateizeit.strftime("%Y%m%d-%H%M%S-%f")[:-3]
                wav, daten = basis.with_suffix(".wav"), basis.with_suffix(".json")
                if not wav.exists() and not daten.exists():
                    break
                dateizeit += timedelta(milliseconds=1)

            with wav.open("xb") as datei:
                angelegt.append(wav)
                with wave.open(datei, "wb") as w:
                    w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                    w.writeframes(pcm)
            with daten.open("x", encoding="utf-8") as datei:
                angelegt.append(daten)
                json.dump({
                    "zeitstempel": zeitstempel.astimezone().isoformat(timespec="milliseconds"),
                    "dauer": len(pcm) / (2 * RATE),
                    "text": text,
                    "weg": weg,
                    "zeit": zeit,
                    "sprache": SPRACHE,
                }, datei, ensure_ascii=False, indent=2)
        except Exception:
            _LOGGER.exception("Aufnahme konnte nicht gespeichert werden")
            for pfad in angelegt:
                try:
                    pfad.unlink(missing_ok=True)
                except OSError:
                    _LOGGER.exception("Unvollständige Aufnahme konnte nicht gelöscht werden")
        self._rotiere()

    def _rotiere(self) -> None:
        # Nur eigene Dateinamen erfassen, auch einzelne Reste nach einem Abbruch.
        try:
            if not self.ordner.is_dir():
                return
            zeiten = {}
            with os.scandir(self.ordner) as eintraege:
                for datei in eintraege:
                    treffer = DATEINAME.fullmatch(datei.name)
                    if treffer and datei.is_file(follow_symlinks=False):
                        name = treffer[1]
                        zeit = datei.stat().st_mtime
                        zeiten[name] = min(zeit, zeiten.get(name, zeit))
            grenze = time.time() - self.tage * 86400
            neueste = sorted(zeiten, key=lambda name: (zeiten[name], name), reverse=True)
            for index, name in enumerate(neueste):
                if index < self.maximum and zeiten[name] >= grenze:
                    continue
                for endung in (".wav", ".json"):
                    try:
                        (self.ordner / (name + endung)).unlink(missing_ok=True)
                    except OSError:
                        _LOGGER.exception("Alte Aufnahme konnte nicht gelöscht werden")
        except Exception:
            _LOGGER.exception("Rotation der Aufnahmen fehlgeschlagen")
