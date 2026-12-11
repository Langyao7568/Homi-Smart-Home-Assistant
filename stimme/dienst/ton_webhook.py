"""Meldet Home Assistant per Webhook, wann der erste Ton einer Antwort rausgeht.

Der Aufruf läuft in einem eigenen Daemon-Thread mit kurzem Timeout. Die Synthese wartet
nie darauf; Fehler werden nur geloggt.
"""

from __future__ import annotations

import json
import logging
import threading
import urllib.request

_LOGGER = logging.getLogger("homi-stimme")
BODY = json.dumps({"ereignis": "ton_start"}).encode("utf-8")


class TonStartWebhook:
    """POST {"ereignis": <ereignis>} an Home Assistant; ton_start oder synthese_start."""

    def __init__(self, url: str, timeout: float = 1.0, ereignis: str = "ton_start") -> None:
        self.url = url
        self.timeout = timeout
        self.ereignis = ereignis
        self.body = json.dumps({"ereignis": ereignis}).encode("utf-8")

    def fire(self) -> threading.Thread:
        thread = threading.Thread(target=self._post, name="homi-ton-webhook", daemon=True)
        thread.start()
        return thread

    def _post(self) -> None:
        request = urllib.request.Request(
            self.url, data=self.body, method="POST", headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                response.read()
        except Exception as error:  # Webhook ist Komfort, nie ein Grund zu scheitern.
            _LOGGER.warning("Webhook %s fehlgeschlagen: %s", self.ereignis, error)
