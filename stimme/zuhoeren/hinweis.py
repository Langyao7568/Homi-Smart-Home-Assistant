"""Vokabel-Hinweis für Whisper aus den Namen in Home Assistant (#82).

Whisper hört Raum- und Gerätenamen gern falsch („Führerlicht“ statt „Bürolicht“). Ein kurzer Hinweis
(`initial_prompt` bzw. `prompt_ids`) mit den Namen aus HA hilft. Dieses Modul baut den Hinweis aus HA-Daten,
holt sie bei Bedarf über die REST-API (Token aus einer Umgebungsvariable) und schreibt eine Hinweisdatei,
die der Dienst bei jeder Anfrage auf Änderungen prüft.

Regeln, damit der Phantom-Schutz nicht leidet:
- Der alte Kopf „Homi, Saugi, Saros, Dyson, Sonos“ steht immer vorn (der Schutz erkennt Kopien davon).
- Nur Namenswörter (groß geschrieben, ohne Ziffern, ohne Technikbegriffe), keine Verben wie „an“ oder „aus“.
- Höchstens MAX_WOERTER Wörter; ohne erreichbares HA bleibt die letzte gute Datei stehen.
"""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from typing import Iterable

_LOGGER = logging.getLogger(__name__)

KOPF = ("Homi", "Saugi", "Saros", "Dyson", "Sonos")
MAX_WOERTER = 40
DOMAENEN = ("light", "switch", "fan", "climate", "humidifier", "media_player", "vacuum", "scene", "cover",
            "todo", "lock", "input_boolean", "valve", "water_heater")
# Technikbegriffe aus Herstellernamen, die nichts zum Sprechen beitragen
STOPP = {
    "licht", "lampe", "lamp", "light", "hue", "color", "white", "candle", "led", "screen", "screensaver", "active",
    "honor", "magicpad", "mediaplayer", "bildschirm", "ruhebild", "sonic", "home", "homi", "xiaomi", "smart",
    "camera", "kamera", "monitor", "sensor", "switch", "decke", "druckraumbeleuchtung", "status", "mode",
}
# Wird aus jedem Bereich mit Licht zusätzlich gebildet: „Büro“ -> „Bürolicht“
LICHT_ENDUNG = "licht"

_WORT = re.compile(r"[A-Za-zÄÖÜäöüß]+")


def _woerter(name: str) -> list[str]:
    # Namen wie „Fernsi (UE65RU7379UXZG) Fernsi“: Klammern und Codes weg
    name = re.sub(r"\([^)]*\)", " ", name)
    out = []
    for tok in name.split():
        if any(c.isdigit() for c in tok):
            break  # ab Modellnummern folgt Herstellertext („Wohnzimmer 1 Decke 1“, „X1C …“)
        for w in _WORT.findall(tok):
            if len(w) < 3 or not w[0].isupper() or w.isupper() or w.lower() in STOPP:
                continue
            out.append(w)
    return out


def _slug(text: str) -> str:
    """Wie HA-Entity-IDs: „Büro“ -> „buro“."""
    t = text.lower()
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")


def _licht_wort(bereich: str) -> str:
    """„Büro“ -> „Bürolicht“, „Küche“ -> „Küchenlicht“."""
    return bereich + ("n" if bereich.endswith("e") else "") + LICHT_ENDUNG


def baue_hinweis(bereiche: Iterable[str], entitaeten: Iterable[tuple[str, str]], *,
                 ohne: Iterable[str] = (), max_woerter: int = MAX_WOERTER) -> str:
    """bereiche: Namen und Aliase der Bereiche; entitaeten: (entity_id, Name oder Alias), nur freigegebene.

    ohne: Wörter, die nie in den Hinweis dürfen, vor allem Fehlhörungen, die in HA als Alias stehen
    („Warschraum“): Im Hinweis würden sie Whisper genau das falsche Wort beibringen.
    """
    woerter: list[str] = list(KOPF)
    gesehen = {w.lower() for w in woerter} | {w.strip().lower() for w in ohne if w.strip()}

    def neu(w: str) -> None:
        if w.lower() not in gesehen and len(woerter) < max_woerter:
            gesehen.add(w.lower())
            woerter.append(w)

    bereiche = [b for b in bereiche if b]
    entitaeten = [(e, n) for e, n in entitaeten if e.split(".")[0] in DOMAENEN and n]
    # Reihenfolge: Bereiche, dann „<Bereich>licht“, dann Geräte, zuletzt Szenen (am ehesten verzichtbar)
    for b in bereiche:
        for w in _woerter(b):
            neu(w)
    lichter = [(e, n) for e, n in entitaeten if e.startswith("light.")]
    for b in bereiche:
        b = b.strip()
        slug = _slug(b)
        hat_licht = any(slug in e or b.lower() in n.lower() for e, n in lichter)
        if " " not in b and len(b) >= 3 and hat_licht:
            neu(_licht_wort(b))
    for e, n in entitaeten:
        if not e.startswith("scene."):
            for w in _woerter(n):
                neu(w)
    for e, n in entitaeten:
        if e.startswith("scene."):
            for w in _woerter(n):
                neu(w)
    return ", ".join(woerter) + "."


class _WebSocket:
    """Kleinster WebSocket-Client (nur ws://, Textrahmen), damit der Dienst kein weiteres Paket braucht."""

    def __init__(self, url: str, timeout: float) -> None:
        import base64
        import socket
        from urllib.parse import urlparse

        u = urlparse(url)
        if u.scheme != "ws":
            raise ValueError("nur ws:// wird unterstützt")
        self._s = socket.create_connection((u.hostname, u.port or 80), timeout=timeout)
        schluessel = base64.b64encode(os.urandom(16)).decode()
        anfrage = (f"GET {u.path or '/'} HTTP/1.1\r\nHost: {u.netloc}\r\nUpgrade: websocket\r\n"
                   f"Connection: Upgrade\r\nSec-WebSocket-Key: {schluessel}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self._s.sendall(anfrage.encode())
        kopf = b""
        while b"\r\n\r\n" not in kopf:
            stueck = self._s.recv(1)
            if not stueck:
                raise ConnectionError("Verbindung beim Handshake geschlossen")
            kopf += stueck
        statuszeile = kopf.split(b"\r\n", 1)[0]
        if b" 101 " not in statuszeile:
            raise ConnectionError(f"kein WebSocket: {statuszeile!r}")

    def _genau(self, n: int) -> bytes:
        daten = b""
        while len(daten) < n:
            stueck = self._s.recv(n - len(daten))
            if not stueck:
                raise ConnectionError("Verbindung geschlossen")
            daten += stueck
        return daten

    def senden(self, objekt: dict) -> None:
        import struct

        nutz = json.dumps(objekt).encode()
        maske = os.urandom(4)
        n = len(nutz)
        kopf = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else
                                 bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else
                                 bytes([0x80 | 127]) + struct.pack(">Q", n))
        self._s.sendall(kopf + maske + bytes(b ^ maske[i % 4] for i, b in enumerate(nutz)))

    def empfangen(self) -> dict:
        import struct

        teile = b""
        while True:
            b0, b1 = self._genau(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._genau(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._genau(8))[0]
            maske = self._genau(4) if b1 & 0x80 else None
            nutz = self._genau(n)
            if maske:
                nutz = bytes(b ^ maske[i % 4] for i, b in enumerate(nutz))
            op = b0 & 0x0F
            if op == 0x8:
                raise ConnectionError("HA hat die Verbindung geschlossen")
            if op in (0x9, 0xA):  # Ping/Pong überspringen
                continue
            teile += nutz
            if b0 & 0x80:
                return json.loads(teile.decode())

    def schliessen(self) -> None:
        self._s.close()


def hole_aus_ha(url: str, token: str, *, timeout: float = 15.0) -> tuple[list[str], list[tuple[str, str]]]:
    """Bereiche (mit Aliasen) und für Assist freigegebene Entitäten (Name + Aliase) über die WebSocket-API."""
    ws = _WebSocket(re.sub(r"^http", "ws", url.rstrip("/")) + "/api/websocket", timeout)
    try:
        ws.empfangen()
        ws.senden({"type": "auth", "access_token": token})
        if ws.empfangen().get("type") != "auth_ok":
            raise PermissionError("HA-Anmeldung abgelehnt")

        def frage(i: int, anfrage: dict):
            ws.senden({"id": i, **anfrage})
            while True:
                antwort = ws.empfangen()
                if antwort.get("id") == i:
                    if not antwort.get("success", True):
                        raise RuntimeError(f"HA-Fehler bei {anfrage['type']}: {antwort.get('error')}")
                    return antwort["result"]

        ergebnisse = {typ: frage(i, {"type": typ}) for i, typ in enumerate(
            ("homeassistant/expose_entity/list", "config/area_registry/list", "get_states"), 1)}
        freigegeben = [e for e, v in ergebnisse["homeassistant/expose_entity/list"]["exposed_entities"].items()
                       if v.get("conversation")]
        eintraege = frage(9, {"type": "config/entity_registry/get_entries", "entity_ids": freigegeben}) or {}
    finally:
        ws.schliessen()
    bereiche: list[str] = []
    for a in ergebnisse["config/area_registry/list"]:
        bereiche.append(a["name"])
        bereiche.extend(a.get("aliases") or [])
    namen = {s["entity_id"]: s.get("attributes", {}).get("friendly_name") or "" for s in ergebnisse["get_states"]}
    entitaeten: list[tuple[str, str]] = []
    for e in freigegeben:
        entitaeten.append((e, namen.get(e, "")))
        for alias in (eintraege.get(e) or {}).get("aliases") or []:
            entitaeten.append((e, alias))
    return bereiche, entitaeten


def lies_hinweisdatei(pfad: Path, rueckfall: str) -> str:
    try:
        text = pfad.read_text(encoding="utf-8").strip()
    except OSError:
        return rueckfall
    return text or rueckfall


def schreibe_hinweisdatei(pfad: Path, text: str) -> bool:
    """Schreibt nur bei Änderung (atomar). Wahr, wenn sich etwas geändert hat."""
    if lies_hinweisdatei(pfad, "") == text:
        return False
    tmp = pfad.with_suffix(pfad.suffix + ".tmp")
    tmp.write_text(text + "\n", encoding="utf-8")
    os.replace(tmp, pfad)
    return True


class Hinweisquelle:
    """Liefert den aktuellen Hinweis; liest die Datei nur neu, wenn sich ihre Änderungszeit ändert."""

    def __init__(self, pfad: Path | None, rueckfall: str) -> None:
        self._pfad = pfad
        self._rueckfall = rueckfall
        self._mtime: float | None = None
        self._text = rueckfall

    def aktuell(self) -> str:
        if self._pfad is None:
            return self._rueckfall
        try:
            mtime = self._pfad.stat().st_mtime
        except OSError:  # Datei weg = Rückweg auf den festen Hinweis
            if self._text != self._rueckfall:
                _LOGGER.info("Hinweisdatei fehlt: fester Vokabel-Hinweis")
            self._mtime, self._text = None, self._rueckfall
            return self._text
        if mtime != self._mtime:
            self._mtime = mtime
            neu = lies_hinweisdatei(self._pfad, self._rueckfall)
            if neu != self._text:
                _LOGGER.info("Vokabel-Hinweis geladen (%d Wörter)", len(neu.split()))
            self._text = neu
        return self._text


def main() -> int:
    """Kommandozeile: Hinweis aus HA bauen und in die Datei schreiben (für eine geplante Aufgabe)."""
    import argparse

    p = argparse.ArgumentParser(description=main.__doc__)
    p.add_argument("--ha-url", required=True, help="z. B. http://homeassistant.local:8123")
    p.add_argument("--token-variable", default="HOMI_HA_TOKEN", help="Umgebungsvariable mit dem HA-Token")
    p.add_argument("--datei", type=Path, required=True)
    p.add_argument("--ohne", default="", help="Komma-Liste: Wörter, die nie in den Hinweis dürfen (Fehlhörungen)")
    p.add_argument("--anzeigen", action="store_true", help="nur ausgeben, nichts schreiben")
    args = p.parse_args()
    token = os.environ.get(args.token_variable, "")
    if not token:
        print(f"Umgebungsvariable {args.token_variable} fehlt")
        return 2
    bereiche, entitaeten = hole_aus_ha(args.ha_url, token)
    text = baue_hinweis(bereiche, entitaeten, ohne=args.ohne.split(","))
    if args.anzeigen:
        print(text)
        return 0
    print(("geändert: " if schreibe_hinweisdatei(args.datei, text) else "unverändert: ") + text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
