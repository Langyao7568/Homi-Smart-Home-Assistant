"""Meldet Home Assistant Synthese, ersten Ton und Stimmwechsel im Hintergrund."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
import urllib.request
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError

_LOGGER = logging.getLogger("homi-stimme")


class TonStartWebhook:
    """JSON-POST an Home Assistant mit kurzem Timeout."""

    def __init__(self, url: str, timeout: float = 1.0, ereignis: str = "ton_start") -> None:
        self.url = url
        self.timeout = timeout
        self.ereignis = ereignis

    def fire(self) -> threading.Thread:
        thread = threading.Thread(target=self.post, name="homi-ton-webhook", daemon=True)
        thread.start()
        return thread

    def post(self, **daten: str | None) -> bool:
        try:
            body = json.dumps({"ereignis": self.ereignis, **daten}).encode("utf-8")
            request = urllib.request.Request(
                self.url, data=body, method="POST", headers={"Content-Type": "application/json"}
            )
            if request.type not in ("http", "https"):
                _LOGGER.warning("Webhook %s benötigt HTTP oder HTTPS", self.ereignis)
                return False
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                # Eine weitergeleitete GET-Anfrage kann z. B. eine Anmeldeseite liefern.
                if response.geturl() != request.full_url:
                    _LOGGER.warning("Webhook %s weitergeleitet", self.ereignis)
                    return False
                status = response.status
        except HTTPError as error:
            status = error.code
            error.close()
        except Exception as error:
            # Fehlermeldungen von urllib können die geheime Webhook-URL enthalten.
            _LOGGER.warning("Webhook %s fehlgeschlagen (%s)", self.ereignis, type(error).__name__)
            return False
        if 200 <= status < 300:
            return True
        _LOGGER.warning("Webhook %s fehlgeschlagen (HTTP %s)", self.ereignis, status)
        return False


def _save_voice_id(path: Path, model_id: str) -> None:
    """Die alte Kennung erst nach dem vollständigen Schreiben atomar ersetzen."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(
        dir=path.parent, prefix=path.name + ".", suffix=".tmp", delete=False
    )
    pending = Path(temp.name)
    try:
        with temp:
            temp.write((model_id + "\n").encode())
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


async def notify_voice_change(model_id: str, state: Path, url: str | None) -> None:
    """Melde nur unbestätigte Änderungen, ohne den Synthese-Executor zu belegen."""
    if not url:
        _LOGGER.warning("Kein Stimmwechsel-Webhook konfiguriert. HA-TTS-Cache bleibt unverändert.")
        return

    try:
        previous = (await asyncio.to_thread(state.read_text, encoding="utf-8")).strip() or None
    except FileNotFoundError:
        previous = None
    except (OSError, UnicodeError):
        _LOGGER.warning("Stimmkennung nicht lesbar. Melde vorsorglich einen Stimmwechsel.")
        previous = None
    if previous == model_id:
        return

    hook = TonStartWebhook(url, ereignis="stimmwechsel")
    for attempt in range(6):
        if attempt:
            await asyncio.sleep(30)
        if await asyncio.to_thread(hook.post, alt=previous, neu=model_id):
            _LOGGER.info("Stimmwechsel-Webhook bestätigt")
            try:
                await asyncio.to_thread(_save_voice_id, state, model_id)
            except OSError:
                _LOGGER.warning("Stimmkennung nicht gespeichert. Erneute Meldung beim nächsten Start.")
            return
    _LOGGER.warning("Stimmwechsel unbestätigt. Erneuter Versuch beim nächsten Start.")
