"""Homi-Wächter: Proxy zwischen Home Assistant und Ollama.

Prüft Werkzeugaufrufe und Schaltmeldungen und fragt bei abgebrochenen
Textantworten einmal nach.
"""
from __future__ import annotations

import argparse
import errno
import http.client
import json
import os
import re
import socket
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STANDARD_NAME = "Homi"
STANDARD_HINWEIS = "Ja, Homi. Saugi, Saros, Dyson und Sonos."

ERSATZ_NICHT_VERSTANDEN = "Das habe ich leider nicht verstanden. Welches Gerät meinst du?"
ERSATZ_NICHT_GEKLAPPT = "Das hat leider nicht geklappt."
ERSATZ_ABBRUCH = "Das habe ich gerade nicht vollständig hinbekommen, frag bitte noch einmal."

_OFFENE_ENDEN = {
    "ist", "es", "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "einem", "einer", "eines",
    "und", "oder", "mit", "von", "bei", "zu", "im", "in", "auf", "für", "um", "zum", "zur", "vom", "beim",
    "wird", "hat", "habe", "sind", "ich", "du", "wir", "sehr", "etwa", "aber", "dass", "wie", "so", "noch",
    "zwischen", "während", "weil", "wenn", "ob", "damit", "sowie", "sondern", "ungefähr",
}

# Partizipien, mit denen das Modell eine erledigte Schaltung meldet.
# Ein beliebiges Präfix ist erlaubt: ein-, aus-, an-, um-, zurück-, hoch- usw.
PARTIZIPIEN = (
    "geschaltet", "angemacht", "gedimmt", "gestellt", "gesetzt", "geöffnet", "geschlossen",
    "gestartet", "gestoppt", "pausiert", "geschickt", "erhöht", "verringert",
    "aktiviert", "gesperrt", "entsperrt", "gefahren", "gedreht", "geregelt",
)
_PARTIZIP_RE = re.compile(r"\w*(?:" + "|".join(PARTIZIPIEN) + r")\b", re.IGNORECASE)
# „ist jetzt an“, „läuft nun“, „jetzt aus“
_ZUSTAND_JETZT_RE = re.compile(
    r"\b(?:ist|sind|läuft|laufen)\s+(?:jetzt|nun)\b|\b(?:jetzt|nun)\s+(?:an|aus|ein)\b",
    re.IGNORECASE,
)
_VERNEINUNG_RE = re.compile(r"\b(?:nicht|kein\w*|nirgends|nichts)\b", re.IGNORECASE)
_ICH_HABE_RE = re.compile(r"\b(?:ich\s+habe?|habe?\s+ich)\b", re.IGNORECASE)
_FRAGEWORT_RE = re.compile(
    r"^\s*(?:ist|sind|wie|welche\w*|was|wo|wann|läuft|laufen|hast|gibt)\b", re.IGNORECASE
)
_SATZ_RE = re.compile(r"[^.!?]+[.!?]*")

HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade", "content-length",
}


def ist_abgebrochen(text: str, done_reason: str | None) -> bool:
    """Nur für reine Textantworten. Fehlende Satzzeichen allein reichen nicht."""
    text = text.strip()
    if not text:
        return False
    if done_reason == "length":
        return True
    if text.lower() in {"das war es", "so ist es", "das bin ich", "mach ich", "danke sehr", "bitte sehr"}:
        return False
    # Das Wort muss ganz am Ende stehen. Satzschlusszeichen und Emojis schließen einen Treffer aus.
    ende = re.search(r"\b(\w+)[,;:]?$", text)
    return bool(ende and ende[1].lower() in _OFFENE_ENDEN)


def behauptet_schaltung(text: str, *, nutzerfrage: bool = False) -> bool:
    """True, wenn mindestens ein Satz eine erledigte Schaltung meldet.

    Fragen und verneinte Sätze zählen nicht als Behauptung.
    """
    for satz in _SATZ_RE.findall(text or ""):
        satz = satz.strip()
        if not satz or satz.endswith("?"):
            continue
        if _VERNEINUNG_RE.search(satz):
            continue
        if nutzerfrage:
            # „Ich habe nachgesehen, das Licht ist eingeschaltet“ ist eine Zustandsauskunft.
            for teil in re.split(r"[,;:]", satz):
                if _ICH_HABE_RE.search(teil) and _PARTIZIP_RE.search(teil):
                    return True
        elif _PARTIZIP_RE.search(satz) or _ZUSTAND_JETZT_RE.search(satz):
            return True
    return False


def ist_frage(text: str) -> bool:
    text = (text or "").strip()
    return text.endswith("?") or bool(_FRAGEWORT_RE.search(text))


def _tool_ergebnis(inhalt) -> dict | None:
    if isinstance(inhalt, dict):
        return inhalt
    try:
        wert = json.loads(inhalt)
    except (TypeError, ValueError):
        return None
    if not isinstance(wert, dict):
        return None
    # HA verpackt Werkzeug-Ergebnisse als {"data": {...Intent-Antwort...}, "error": false}.
    innen = wert.get("data")
    if "response_type" not in wert and isinstance(innen, dict) and "response_type" in innen:
        return innen
    if wert.get("error") is True and "response_type" not in wert:
        return {"response_type": "error"}
    return wert


def zug_auswerten(messages: list, regeln=None) -> dict:
    """Wertet die Nachrichten nach der letzten user-Nachricht aus."""
    regeln = regeln or STANDARD
    letzte_user = -1
    for i, m in enumerate(messages or []):
        if isinstance(m, dict) and m.get("role") == "user":
            letzte_user = i
    user_text = ""
    if letzte_user >= 0:
        user_text = str(messages[letzte_user].get("content") or "")
    tools = 0
    aktion_versucht = False
    erfolg = False
    # Skript-Werkzeuge, die etwas stellen (Wecker), liefern {"data": {"result": ...}, "error": false} statt einer Intent-Antwort.
    skript_aufruf = any(
        isinstance(m, dict) and m.get("role") == "assistant"
        and any(_werkzeug(c)[0] in regeln.skript_schalter for c in (m.get("tool_calls") or []) if isinstance(c, dict))
        for m in (messages or [])[letzte_user + 1:]
    )
    for m in (messages or [])[letzte_user + 1:]:
        if not isinstance(m, dict) or m.get("role") != "tool":
            continue
        tools += 1
        ergebnis = _tool_ergebnis(m.get("content"))
        if skript_aufruf and isinstance(ergebnis, dict) and "response_type" not in ergebnis:
            innen = ergebnis.get("data") if isinstance(ergebnis.get("data"), dict) else ergebnis
            # echtes HA-Format (2026-12-09): {"data": {"result": {...}}, "error": false}
            if ergebnis.get("error") is not True and (innen.get("success") is True or ergebnis.get("error") is False):
                aktion_versucht = True
                erfolg = True
                continue
        if not ergebnis or "response_type" not in ergebnis:
            continue
        aktion_versucht = True
        if ergebnis.get("response_type") != "action_done":
            continue
        daten = ergebnis.get("data") or {}
        success = daten.get("success") or []
        failed = daten.get("failed") or []
        # Aktionen ohne Zielliste (z. B. Timer) gelten als Erfolg, solange nichts fehlschlug.
        if success or not failed:
            erfolg = True
    return {
        "user_text": user_text,
        "tools": tools,
        "aktion_versucht": aktion_versucht,
        "erfolg": erfolg,
    }


def ersatz_fuer(text: str, zug: dict) -> tuple[str | None, str]:
    """Liefert (Ersatztext, Grund) oder (None, "") wenn der Text bleiben darf."""
    if zug["erfolg"]:
        return None, ""
    if not behauptet_schaltung(text, nutzerfrage=ist_frage(zug["user_text"])):
        return None, ""
    if zug["aktion_versucht"]:
        return ERSATZ_NICHT_GEKLAPPT, "Schaltung behauptet, Werkzeug ohne Erfolg"
    return ERSATZ_NICHT_VERSTANDEN, "Schaltung behauptet, kein Schaltwerkzeug aufgerufen"


# ------------------------------------------------------------ Schutzregeln
# Freigegeben vom Nutzer am 2026-12-08 nach dem Vorfall 03:35 (Whisper-Halluzination schaltete ganze Räume).
# Der Wächter muss auch als einzelne Datei ohne Zuhause-Beschreibung starten.
STANDARD_REGELN = {
    "geschuetzte_ziele": [],  # Haupt-WLAN bereits durch die Sperrbegriffe abgedeckt
    "gesperrte_begriffe": ["kamera", "camera", r"\bcami", "camira", "dock", "router", "wlan", "wi-fi",
                           "wifi", "fritz", "internet", "heizung", "thermostat", "rauch", "smoke"],
    "raum_an_aus_domaenen": ["light", "cover", "fan", "media_player"],
    "alles_aus_domaenen": ["light"],
    "max_einschalten": 3,
    "skript_schalter": ["homi_wecker_stellen", "homi_erinnerung_stellen", "homi_erinnerung_loeschen",
                        "homi_einschlaf_timer"],
    "druckerbegriffe": [r"\bx1c\b", r"\bx2d\b", "drucker", "druck"],
    "gruppe_zu_bereich": {"Büro": "Büro"},
    "nacht": {
        "entitaet": "input_boolean.homi_ruhemodus", "marke": "RUHEMODUS AN", "von": 0, "bis": 6,
        "nachtlicht": "Nachtlicht",
        "erlaubt": ["HassTurnOff", "HassMediaPause", "HassListAddItem", "HassNevermind", "todo_get_items",
                    "homi_wettervorhersage", "homi_wecker_stellen", "homi_erinnerung_stellen",
                    "homi_erinnerungen_abfragen", "homi_erinnerung_loeschen", "homi_einschlaf_timer",
                    "HassListCompleteItem"],
    },
}

ANTWORT_HALLUZINATION = "Ich habe nichts verstanden."
ANTWORT_GESPERRT = "Das darf ich per Sprache nicht schalten."
ANTWORT_NACHT_UNKLAR = "Das habe ich nicht verstanden."

_HALLUZINATION_RE = re.compile(
    r"untertitel|amara\.org|copyright|vielen dank (?:fürs|für's|für das|für ihr) zuschauen|"
    r"licht im schlafzimmer, büro, bad|schlafzimmer, büro, bad, küche|"
    r"^thank you\W*$|^thanks for watching|^you\W*$|"
    r"^hörer aus(?:schalten|machen)?\W*$",  # BUG-28: Whisper-Phantomsatz bei Geräusch
    re.IGNORECASE,
)
# BUG-27: HassLightSet kennt kein „weiß“ als Farbe – Weißtöne als Farbtemperatur (Kelvin) setzen.
WEISS_KELVIN = [
    (re.compile(r"warm|2700", re.IGNORECASE), 2700),
    (re.compile(r"kalt|cold|cool|tageslicht|daylight|6500", re.IGNORECASE), 6500),
    (re.compile(r"wei(?:ß|ss)|white|neutral|^#?f{6}$", re.IGNORECASE), 4000),
]
# Ausdrücklich gesagte Weißtöne gehen vor der Kelvinzahl, die die KI selbst wählt.
WEISS_GESAGT = [
    (re.compile(r"warm\s*wei(?:ß|ss)", re.IGNORECASE), 2700),
    (re.compile(r"kalt\s*wei(?:ß|ss)|kaltes licht|tageslicht", re.IGNORECASE), 6500),
]
_WEISS_RE = re.compile(r"wei(?:ß|ss)|white|tageslicht|daylight|^#?f{6}$", re.IGNORECASE)
# HassLightSet kennt nur englische Farbnamen (CSS); deutsche Namen übersetzen.
FARBEN_DE = {
    "rot": "red", "grün": "green", "gruen": "green", "blau": "blue", "gelb": "yellow", "orange": "orange",
    "lila": "purple", "violett": "violet", "pink": "deeppink", "rosa": "pink", "türkis": "turquoise",
    "tuerkis": "turquoise", "cyan": "cyan", "magenta": "magenta", "braun": "brown", "gold": "gold",
    "hellblau": "lightblue", "dunkelblau": "darkblue", "hellgrün": "lightgreen", "dunkelgrün": "darkgreen",
    "dunkelrot": "darkred", "mint": "mediumspringgreen", "lavendel": "lavender", "himmelblau": "skyblue",
}
BEFEHLSWOERTER = {"an", "aus", "ein", "ausschalten", "einschalten", "anmachen", "ausmachen", "anschalten"}
SCHALT_WERKZEUGE = {"HassTurnOn", "HassTurnOff", "HassLightSet", "HassSetPosition", "HassToggle"}


def begriffsmuster(begriffe):
    """Nur Wortgrenzen am Rand sind besonders. Alle übrigen Zeichen sind wörtlich."""
    teile = []
    for begriff in begriffe:
        wort = begriff.removeprefix(r"\b").removesuffix(r"\b")
        if not wort.strip():
            raise ValueError("Leerer Suchbegriff.")
        links = r"\b" if begriff.startswith(r"\b") else ""
        rechts = r"\b" if begriff.endswith(r"\b") else ""
        teile.append(links + re.escape(wort) + rechts)
    return re.compile("|".join(teile) or r"(?!)", re.IGNORECASE)


class Schutzregeln:
    """Einmal beim Start prüfen und für alle Anfragen desselben Servers aufbereiten."""

    def __init__(self, daten: dict):
        def text(wert):
            return isinstance(wert, str) and bool(wert.strip())

        def liste(werte):
            return isinstance(werte, list) and all(map(text, werte))

        if not isinstance(daten, dict) or daten.keys() != STANDARD_REGELN.keys():
            raise ValueError("Unerwartete Regelfelder.")
        for feld, standard in STANDARD_REGELN.items():
            if isinstance(standard, list) and not liste(daten[feld]):
                raise ValueError(f"Ungültige Liste für {feld}.")
        self.raum = daten["raum_an_aus_domaenen"]
        self.alles_aus = daten["alles_aus_domaenen"]
        self.maximum = daten["max_einschalten"]
        if (not self.raum or not self.alles_aus or type(self.maximum) is not int or self.maximum < 0
                or not all(re.fullmatch("[a-z][a-z0-9_]*", d) for d in self.raum + self.alles_aus)):
            raise ValueError("Ungültige Schaltgrenzen.")
        self.skript_schalter = set(daten["skript_schalter"])
        self.gesperrt = begriffsmuster(daten["gesperrte_begriffe"])
        self.geschuetzt = {ziel.strip().casefold() for ziel in daten["geschuetzte_ziele"]}
        self.geschuetzte_domaenen = {z.split(".")[0] for z in self.geschuetzt if "." in z}
        self.drucker = begriffsmuster(daten["druckerbegriffe"])
        self.modelle = {w[2:-2].lower() for w in daten["druckerbegriffe"]
                        if w.startswith(r"\b") and w.endswith(r"\b")}
        gruppen = daten["gruppe_zu_bereich"]
        if not isinstance(gruppen, dict) or not all(text(k) and text(v) for k, v in gruppen.items()):
            raise ValueError("Ungültige Gruppenzuordnung.")
        # BUG-30: Farbsteuerung über den Bereich erreicht auch einzeln verstellte Lampen.
        self.gruppen = [(re.compile(r"^\s*(?:licht im\s+)?" + re.escape(k) +
                                    r"\s*(?:licht|lampen?)?\s*$", re.I), v) for k, v in gruppen.items()]
        n = self.nacht = daten["nacht"]
        if n is not None:
            if (not isinstance(n, dict) or n.keys() != STANDARD_REGELN["nacht"].keys()
                    or not all(text(n[k]) for k in ("entitaet", "marke", "nachtlicht")) or not liste(n["erlaubt"])
                    or not re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z0-9_]+", n["entitaet"])
                    or type(n["von"]) is not int or type(n["bis"]) is not int or not 0 <= n["von"] <= n["bis"] <= 24):
                raise ValueError("Ungültige Nachtregeln.")
            self.nachtlicht = re.compile(re.escape(n["nachtlicht"]), re.I)
            self.antwort_nacht = f"Nachts schalte ich nur das {n['nachtlicht']}."

    def gesperrtes_ziel(self, name, args):
        ziel = " ".join(str(args.get(k) or "") for k in ("name", "area", "floor", "device_class", "domain", "entity_id"))
        if self.gesperrt.search(ziel):
            return True
        if name == "HassTurnOn":
            return False
        for feld in ("name", "entity_id"):
            wert = args.get(feld)
            for ziel in wert if isinstance(wert, list) else [wert]:
                if isinstance(ziel, str) and ziel.strip().casefold() in self.geschuetzt:
                    return True
        return False


STANDARD = Schutzregeln(STANDARD_REGELN)
ANTWORT_NACHT = STANDARD.antwort_nacht


def lade_regeln() -> Schutzregeln:
    pfad = os.environ.get("HOMI_REGELN", "").strip()
    if not pfad:
        return STANDARD
    try:
        return Schutzregeln(json.loads(Path(pfad).read_text(encoding="utf-8-sig")))
    except FileNotFoundError:
        return STANDARD
    except (ValueError, OSError):
        raise ValueError("HOMI_REGELN konnte nicht gelesen oder geprüft werden.") from None


def jetzt_stunde() -> int:
    return time.localtime().tm_hour


def wortmenge(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def ist_halluzination(text: str, name: str = STANDARD_NAME, hinweis: str = STANDARD_HINWEIS) -> bool:
    """Typische Whisper-Erfindungen bei Stille oder Geräusch."""
    t = " ".join((text or "").lower().split())
    if not t.strip(" .,!?"):
        return True
    if _HALLUZINATION_RE.search(t):
        return True
    woerter = re.findall(r"\w+", t)
    hinweis_woerter = wortmenge(hinweis)
    gesagt = set(woerter)
    if gesagt and gesagt <= hinweis_woerter:
        # BUG-24/36: Bei „Ja“ erst ab zwei verschiedenen Geräten ein Echo.
        # „Ja“ und „Ja, <Name>“ bleiben mögliche Zustimmungen.
        if "ja" not in gesagt or len(gesagt - wortmenge(name) - {"ja", "und"}) >= 2:
            return True
    teile = [x.strip(" .!?") for x in re.split(r"[,;.]", t) if x.strip(" .!?")]
    if (len(teile) >= 4 and sum(len(x.split()) <= 2 for x in teile) >= 4
            and woerter[-1] not in BEFEHLSWOERTER):
        return True  # reine Aufzählung wie „Bad, Küche, Büro, Flur“ (mit „aus“ am Ende ein Befehl, BUG-25)
    paare: dict[tuple[str, str], int] = {}
    for paar in zip(woerter, woerter[1:]):
        paare[paar] = paare.get(paar, 0) + 1
        if paare[paar] >= 3:
            return True  # Endlosschleife „Büro, Bad, Büro, Bad, …“
    return False


ANTWORT_OHNE_FRAGE = "Ich habe gerade nichts gefragt."
ZUSTIMMUNG_KERN = {"ja", "jo", "jap", "jep", "yes", "yeah", "okay", "ok", "oki", "gerne", "gern", "klar", "genau",
                   "sicher", "richtig", "doch", "einverstanden"}
ZUSTIMMUNG_REST = {"bitte", "mach", "das", "mal", "natürlich", "danke", "auf", "jeden", "fall", "sehr", "gut"}


def ist_zustimmung(text: str, name: str = STANDARD_NAME) -> bool:
    """Reine Zustimmung wie „Ja.“, „Ja, bitte.“, „Okay, mach das.“ (BUG-38)."""
    woerter = re.findall(r"\w+", (text or "").lower())
    return (bool(woerter) and len(woerter) <= 5 and any(w in ZUSTIMMUNG_KERN for w in woerter)
            and set(woerter) <= ZUSTIMMUNG_KERN | ZUSTIMMUNG_REST | wortmenge(name))


def hat_rueckfrage(messages: list) -> bool:
    """Hat Homi direkt vor der letzten Nutzernachricht etwas gefragt?"""
    vorher = [m for m in (messages or [])[:-1] if isinstance(m, dict) and m.get("role") in ("user", "assistant")]
    if not vorher or vorher[-1].get("role") != "assistant":
        return False
    return "?" in str(vorher[-1].get("content") or "")


def ruhemodus_ans_ende(messages: list, marke: str = "RUHEMODUS AN") -> bool:
    """Ruhemodus-Zeile aus der Homi-Anweisung ans Ende der Systemnachricht schieben.

    Die Zeile steht im HA-Template vorne im Systemprompt. Wechselt der Ruhemodus,
    wäre sonst der ganze Rest (Werkzeuge, Geräteliste) für den Prompt-Cache neu.
    Ändert die Nachricht an Ort und Stelle; die Marke bleibt in der Systemnachricht.
    """
    for m in messages or []:
        if not (isinstance(m, dict) and m.get("role") == "system"):
            continue
        inhalt = m.get("content")
        if not isinstance(inhalt, str) or marke not in inhalt:
            return False
        zeilen = inhalt.split("\n")
        i = next(k for k, z in enumerate(zeilen) if marke in z)
        block = zeilen[i].strip()
        vorne = zeilen[:i]
        while vorne and not vorne[-1].strip():  # Leerzeile aus dem Template gehört zum Block
            vorne.pop()
        rest = "\n".join(vorne + zeilen[i + 1:]).rstrip()
        m["content"] = f"{rest}\n\n{block}" if rest else block
        return True
    return False


def ist_nacht(messages: list, regeln=STANDARD) -> bool:
    nacht = regeln.nacht
    if nacht is None:
        return False
    for m in messages or []:
        if isinstance(m, dict) and m.get("role") == "system" and nacht["marke"] in str(m.get("content") or ""):
            return True
    return nacht["von"] <= jetzt_stunde() < nacht["bis"]


def _werkzeug(call: dict) -> tuple[str, dict]:
    f = call.get("function") or {}
    name = str(f.get("name") or "").split("__")[-1]  # HA-Vorsätze wie intent__ oder llm__
    args = f.get("arguments") or {}
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {}
    return name, args if isinstance(args, dict) else {}


def pruefe_werkzeuge(calls: list, nacht: bool, user_text: str = "", regeln=STANDARD) -> tuple[list, list]:
    """Liefert (erlaubte, gesperrte) Werkzeugaufrufe; erlaubte ggf. umgeschrieben."""
    erlaubt, gesperrt = [], []
    for call in calls or []:
        name, args = _werkzeug(call)
        if name in SCHALT_WERKZEUGE and regeln.gesperrtes_ziel(name, args):
            gesperrt.append((call, "gesperrtes Gerät"))
            continue
        if nacht and regeln.nacht:
            ok = name in regeln.nacht["erlaubt"] or name.startswith("Get") or "Timer" in name
            if name == "HassTurnOn" and regeln.nachtlicht.search(str(args.get("name") or "")):
                ok = True
            if not ok:
                gesperrt.append((call, "Ruhemodus"))
                continue
        bereich = args.get("area") or args.get("floor")
        einzelziel = args.get("name") or args.get("entity_id")
        # Bisher gibt HA die Ziele für „Alles aus“ selbst vor. Nur bei abweichenden
        # Domänen oder zusätzlichem Schutz muss der Wächter den Aufruf eingrenzen.
        alles_aus = (name == "HassTurnOff" and not args.get("device_class")
                     and (regeln.alles_aus != STANDARD.alles_aus or regeln.geschuetzte_domaenen))
        if name in ("HassTurnOn", "HassTurnOff") and not einzelziel and (bereich or alles_aus):
            dom = args.get("domain")
            dom = [dom] if isinstance(dom, str) else list(dom or [])
            auswahl = regeln.raum if bereich else regeln.alles_aus
            neu = [d for d in dom if d in auswahl] or (auswahl[:1] if bereich else auswahl)
            if neu != dom:
                f = dict(call.get("function") or {})
                f["arguments"] = {**args, "domain": neu}
                call = {**call, "function": f}
        if name == "HassLightSet" and isinstance(args.get("color"), str) and args["color"].strip().lower() in FARBEN_DE:
            f = dict(call.get("function") or {})
            f["arguments"] = {**args, "color": FARBEN_DE[args["color"].strip().lower()]}
            call = {**call, "function": f}
        if name == "HassLightSet" and isinstance(args.get("color"), str) and _WEISS_RE.search(args["color"].strip()):
            farbe = args["color"].strip()
            kelvin = next(k for muster, k in WEISS_KELVIN if muster.search(farbe))
            f = dict(call.get("function") or {})
            f["arguments"] = {**{k: v for k, v in args.items() if k != "color"}, "temperature": kelvin}
            call = {**call, "function": f}
        if name == "HassLightSet" and ("temperature" in _werkzeug(call)[1]):
            gesagt = next((k for muster, k in WEISS_GESAGT if muster.search(user_text or "")), None)
            if gesagt and _werkzeug(call)[1]["temperature"] != gesagt:  # Nutzer sagte „kaltweiß“, KI schickt 4000
                f = dict(call.get("function") or {})
                f["arguments"] = {**_werkzeug(call)[1], "temperature": gesagt}
                call = {**call, "function": f}
        ca = _werkzeug(call)[1]
        if name == "HassLightSet" and ("color" in ca or "temperature" in ca) and isinstance(ca.get("name"), str):
            bereich = next((b for muster, b in regeln.gruppen if muster.search(ca["name"])), None)
            if bereich:
                f = dict(call.get("function") or {})
                f["arguments"] = {**{k: v for k, v in ca.items() if k != "name"}, "area": bereich, "domain": ["light"]}
                call = {**call, "function": f}
        if regeln.geschuetzte_domaenen and name in SCHALT_WERKZEUGE and name != "HassTurnOn":
            ziel = _werkzeug(call)[1]
            if not (ziel.get("name") or ziel.get("entity_id")):
                dom = ziel.get("domain") or (["light"] if name == "HassLightSet" else [])
                if not dom or regeln.geschuetzte_domaenen.intersection([dom] if isinstance(dom, str) else dom):
                    gesperrt.append((call, "geschützte Entität in Sammelaktion"))
                    continue
        drucker = regeln.drucker.search(" ".join(str(v) for v in args.values())) if name == "GetLiveContext" else None
        if drucker and drucker[0].lower() in regeln.modelle and args.get("name") != drucker[0].upper():
            f = dict(call.get("function") or {})  # nur Druckername: Druckstatus, Fortschritt und Restzeit mitliefern
            f["arguments"] = {"name": drucker.group(0).upper()}
            call = {**call, "function": f}
        erlaubt.append(call)
    ein = [c for c in erlaubt if _werkzeug(c)[0] == "HassTurnOn"]
    if len(ein) > regeln.maximum:
        gesperrt += [(c, "zu viele Einschaltbefehle") for c in ein]
        erlaubt = [c for c in erlaubt if _werkzeug(c)[0] != "HassTurnOn"]
    return erlaubt, gesperrt


def ohne_rueckfragen(text: str) -> str:
    """Nachts: Fragesätze streichen, damit HA das Gespräch nicht offen hält."""
    saetze = [s.strip() for s in _SATZ_RE.findall(text or "") if s.strip()]
    rest = [s for s in saetze if not s.rstrip().endswith("?")]
    if rest == saetze:
        return text
    return " ".join(rest) if rest else ANTWORT_NACHT_UNKLAR


class TonMelder:
    """Mund-Signal für Antworten aus dem TTS-Zwischenspeicher von Home Assistant.

    Bei neuen Sätzen ruft HA den Stimmdienst, der beim ersten Ton den Webhook auslöst. Wiederholt
    sich ein Satz wörtlich, spielt HA ihn aus dem Zwischenspeicher, ohne den Stimmdienst zu fragen –
    dann käme kein Signal und Homis Mund bliebe zu. Der Wächter merkt sich gesprochene Sätze und
    löst bei einer Wiederholung den Webhook selbst aus (mehrmals kurz nacheinander; die
    Sprechsignal-Automation wartet erst ab dem „speaking“-Ereignis, Extra-Aufrufe schaden nicht).
    """

    VERZOEGERUNGEN = (0.3, 0.8, 1.6)
    MAX_SAETZE = 5000

    def __init__(self, url: str, senden=None, datei: Path | None = None):
        self.url = url
        self.bekannt: dict[str, None] = {}
        self.lock = threading.Lock()
        self.senden = senden or self._post
        self.datei = datei  # überlebt Neustarts, wie HAs Zwischenspeicher
        # Die festen Sätze des Wächters wurden schon gesprochen und liegen bei HA im Zwischenspeicher.
        for s in (ANTWORT_HALLUZINATION, ANTWORT_GESPERRT, ANTWORT_NACHT, ANTWORT_NACHT_UNKLAR,
                  ERSATZ_NICHT_VERSTANDEN, ERSATZ_NICHT_GEKLAPPT):
            self.bekannt[s] = None
        if datei and datei.exists():
            for zeile in datei.read_text(encoding="utf-8").splitlines():
                try:
                    self.bekannt[json.loads(zeile)] = None
                except ValueError:
                    pass

    @staticmethod
    def _schluessel(text: str) -> str:
        return text.strip()

    def _post(self, url: str) -> None:
        try:
            ziel = urllib.parse.urlsplit(url)
            conn = http.client.HTTPConnection(ziel.hostname, ziel.port or 80, timeout=3)
            conn.request("POST", ziel.path, body=b"{}", headers={"Content-Type": "application/json"})
            conn.getresponse().read()
            conn.close()
        except OSError:
            pass

    def gesprochen(self, text: str) -> bool:
        """Merkt sich den Satz; True, wenn er schon bekannt war und das Signal ausgelöst wird."""
        s = self._schluessel(text)
        if not s or not self.url:
            return False
        with self.lock:
            wiederholt = s in self.bekannt
            self.bekannt[s] = None
            while len(self.bekannt) > self.MAX_SAETZE:
                self.bekannt.pop(next(iter(self.bekannt)))
            if self.datei and not wiederholt:
                with self.datei.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(s, ensure_ascii=False) + "\n")
        if wiederholt:
            threading.Thread(target=self._signal, daemon=True).start()
        return wiederholt

    def _signal(self):
        start = time.monotonic()
        for v in self.VERZOEGERUNGEN:
            time.sleep(max(0.0, v - (time.monotonic() - start)))
            self.senden(self.url)


class Protokoll:
    def __init__(self, pfad: Path | None):
        self.pfad = pfad
        self.lock = threading.Lock()
        self.anfragen = 0
        self.ersetzt = 0
        self.dump: Path | None = None
        self.melder: TonMelder | None = None
        if pfad:
            pfad.parent.mkdir(parents=True, exist_ok=True)

    def gesprochen(self, text: str) -> None:
        if self.melder and text and self.melder.gesprochen(text):
            self.schreiben({"text": text, "grund": "Satz aus TTS-Zwischenspeicher, Mund-Signal ausgelöst"})

    def chat_antwort(self, ende: dict, versuch: int = 1) -> None:
        self.schreiben({"versuch": versuch, "done_reason": ende.get("done_reason"),
                        "eval_count": ende.get("eval_count"), "total_duration": ende.get("total_duration")})

    def schreiben(self, eintrag: dict) -> None:
        eintrag = {"zeit": time.strftime("%Y-%m-%dT%H:%M:%S"), **eintrag}
        zeile = json.dumps(eintrag, ensure_ascii=False)
        with self.lock:
            if self.pfad:
                with self.pfad.open("a", encoding="utf-8") as f:
                    f.write(zeile + "\n")
        print(zeile, flush=True)


def baue_handler(ollama: str, protokoll: Protokoll, timeout: float = 600.0, *,
                 name: str = STANDARD_NAME, hinweis: str = STANDARD_HINWEIS, regeln=STANDARD):
    ziel = urllib.parse.urlsplit(ollama)
    host = ziel.hostname or "localhost"
    if host == "localhost":
        host = socket.gethostbyname(host)  # Ollama lokal wie bisher über IPv4 ansprechen.
    port = ziel.port or 11434

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):  # noqa: A002 - Signatur der Basisklasse
            pass

        # -- Hilfen -------------------------------------------------------
        def _body(self) -> bytes:
            laenge = int(self.headers.get("Content-Length") or 0)
            return self.rfile.read(laenge) if laenge else b""

        def _upstream(self, body: bytes):
            conn = http.client.HTTPConnection(host, port, timeout=timeout)
            headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP_BY_HOP and k.lower() != "host"}
            headers["Host"] = f"{host}:{port}"
            if body or self.command in ("POST", "PUT"):
                headers["Content-Length"] = str(len(body))
            try:
                conn.request(self.command, self.path, body=body or None, headers=headers)
                return conn, conn.getresponse()
            except (OSError, http.client.HTTPException):
                conn.close()
                raise

        def _kopf(self, resp, chunked: bool, laenge: int | None = None):
            self.send_response(resp.status, resp.reason)
            for k, v in resp.getheaders():
                if k.lower() not in HOP_BY_HOP:
                    self.send_header(k, v)
            if chunked:
                self.send_header("Transfer-Encoding", "chunked")
            elif laenge is not None:
                self.send_header("Content-Length", str(laenge))
            self.end_headers()

        def _chunk(self, daten: bytes):
            if daten:
                self.wfile.write(f"{len(daten):X}\r\n".encode() + daten + b"\r\n")
                self.wfile.flush()

        def _chunk_ende(self):
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()

        def _fehler(self, exc: Exception):
            daten = json.dumps({"error": f"{name}-Wächter: Ollama nicht erreichbar ({exc})"}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(daten)))
            self.end_headers()
            self.wfile.write(daten)

        # -- Durchreichen -------------------------------------------------
        def _durchreichen(self, body: bytes, *, chat_stream: bool | None = None):
            try:
                conn, resp = self._upstream(body)
            except OSError as exc:
                self._fehler(exc)
                return
            try:
                laenge = resp.getheader("Content-Length")
                if chat_stream is not None and resp.status == 200:
                    self._chat_ungeprueft(resp, chat_stream)
                    return
                if self.command == "HEAD" or resp.status in (204, 304):
                    self._kopf(resp, chunked=False, laenge=int(laenge) if laenge else 0)
                    return
                if laenge is not None:
                    daten = resp.read()
                    self._kopf(resp, chunked=False, laenge=len(daten))
                    self.wfile.write(daten)
                    return
                self._kopf(resp, chunked=True)
                while True:
                    stueck = resp.read1(65536)
                    if not stueck:
                        break
                    self._chunk(stueck)
                self._chunk_ende()
            finally:
                conn.close()

        # -- /api/chat ----------------------------------------------------
        def _chat_ungeprueft(self, resp, stream: bool):
            # Ohne Werkzeugliste nur das Ende für die Statistik merken.
            if stream:
                self._kopf(resp, chunked=True)
                letzte = b""
                for zeile in resp:
                    if zeile.strip():
                        letzte = zeile
                    self._chunk(zeile)
            else:
                letzte = resp.read()
            try:
                ende = json.loads(letzte)
            except ValueError:
                ende = {}
            if isinstance(ende, dict):
                protokoll.chat_antwort(ende)
            if stream:
                self._chunk_ende()
            else:
                self._kopf(resp, chunked=False, laenge=len(letzte))
                self.wfile.write(letzte)

        def _chat(self, body: bytes):
            try:
                anfrage = json.loads(body or b"{}")
            except ValueError:
                self._durchreichen(body)
                return
            stream = anfrage.get("stream", True) is not False
            if not anfrage.get("tools"):
                # Nur Anfragen mit Werkzeugliste (wie von HA) prüfen; alles andere unverändert.
                self._durchreichen(body, chat_stream=stream)
                return
            protokoll.anfragen += 1
            if protokoll.dump:
                protokoll.dump.write_text(json.dumps(anfrage.get("messages"), ensure_ascii=False, indent=1), encoding="utf-8")
            messages = anfrage.get("messages") or []
            zug = zug_auswerten(messages, regeln)
            zug["nacht"] = ist_nacht(messages, regeln)
            if regeln.nacht and ruhemodus_ans_ende(messages, regeln.nacht["marke"]):
                # Prompt-Cache: Tag- und Nachtvariante teilen sich jetzt fast den ganzen Prompt.
                body = json.dumps(anfrage, ensure_ascii=False).encode("utf-8")
            letzte = messages[-1] if messages and isinstance(messages[-1], dict) else {}
            if letzte.get("role") == "user" and ist_halluzination(zug["user_text"], name, hinweis):
                # Whisper-Erfindung: gar nicht erst an das Modell geben.
                protokoll.schreiben({"user": zug["user_text"], "ersatz": ANTWORT_HALLUZINATION,
                                     "grund": "Whisper-Halluzination verworfen", "nacht": zug["nacht"]})
                self._eigene_antwort(anfrage.get("model") or "", ANTWORT_HALLUZINATION, stream)
                return
            if (letzte.get("role") == "user" and ist_zustimmung(zug["user_text"], name)
                    and not hat_rueckfrage(messages)):
                # BUG-38: „Ja, bitte.“ ohne vorherige Rückfrage darf nichts schalten.
                protokoll.schreiben({"user": zug["user_text"], "ersatz": ANTWORT_OHNE_FRAGE,
                                     "grund": "Zustimmung ohne Rückfrage", "nacht": zug["nacht"]})
                self._eigene_antwort(anfrage.get("model") or "", ANTWORT_OHNE_FRAGE, stream)
                return
            # Erst nach der Entscheidung einen einzigen HTTP-Kopf an HA schicken.
            fehler = None
            for versuch in (1, 2):
                try:
                    resp, objs, roh = self._chat_lesen(body, stream)
                except (OSError, http.client.HTTPException, ValueError) as exc:
                    if versuch == 1:
                        self._fehler(exc)
                        return
                    fehler = str(exc)
                    break
                if not objs:
                    if versuch == 2:
                        fehler = f"HTTP {resp.status}" if resp.status != 200 else "Keine Chat-Nachricht"
                        break
                    self._kopf(resp, chunked=False, laenge=len(roh))
                    self.wfile.write(roh)
                    return
                ende = objs[-1]
                protokoll.chat_antwort(ende, versuch)
                nachrichten = [o.get("message") or {} for o in objs]
                text = None  # Werkzeugaufrufe können auch erst im letzten Stück stehen.
                if not any(n.get("tool_calls") for n in nachrichten):
                    text = "".join(n.get("content") or "" for n in nachrichten)
                if versuch == 2 and (roh or ende.get("done") is not True or any(o.get("error") for o in objs)
                                     or (text is not None and not text.strip())):
                    fehler = "Ungültige oder leere Antwort"
                    break
                if text is not None and ist_abgebrochen(text, ende.get("done_reason")):
                    self._melden(zug, text, None if versuch == 1 else ERSATZ_ABBRUCH, "abgebrochene Antwort")
                    continue
                self._chat_ausgeben(resp, objs, roh, stream, zug, text)
                return

            if fehler is not None:
                protokoll.schreiben({"grund": "Wiederholung fehlgeschlagen", "fehler": fehler,
                                     "ersatz": ERSATZ_ABBRUCH})
            self._eigene_antwort(anfrage.get("model") or "", ERSATZ_ABBRUCH, stream)

        def _chat_lesen(self, body: bytes, stream: bool):
            conn, resp = self._upstream(body)
            try:
                daten = resp.read()
            finally:
                conn.close()
            if resp.status != 200:
                return resp, [], daten
            objs, roh = [], []
            for zeile in daten.splitlines(keepends=True) if stream else [daten]:
                if not zeile.strip():
                    continue
                try:
                    obj = json.loads(zeile)
                except ValueError:
                    roh.append(zeile)
                    continue
                if not isinstance(obj, dict) or not isinstance(obj.get("message") or {}, dict):
                    raise ValueError("Ungültige Chat-Nachricht")
                nachricht = obj.get("message") or {}
                calls = nachricht.get("tool_calls") or []
                if not isinstance(nachricht.get("content") or "", str) or not isinstance(calls, list):
                    raise ValueError("Ungültiger Nachrichteninhalt")
                if any(not isinstance(c, dict) or not isinstance(c.get("function"), dict)
                       or not c["function"].get("name") for c in calls):
                    raise ValueError("Ungültiger Werkzeugaufruf")
                objs.append(obj)
            return resp, objs, b"".join(roh)

        def _eigene_antwort(self, model: str, text: str, stream: bool):
            basis = {"model": model, "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            ende = {**basis, "done": True, "done_reason": "stop"}
            if not stream:
                ende["message"] = {"role": "assistant", "content": text}
                daten = json.dumps(ende, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(daten)))
                self.end_headers()
                self.wfile.write(daten)
            else:
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                self._ausgeben_text(basis, ende, text)
                self._chunk_ende()
            protokoll.gesprochen(text)

        def _melden(self, zug, original, ersatz, grund):
            protokoll.ersetzt += 1
            protokoll.schreiben({
                "user": zug["user_text"], "original": original, "ersatz": ersatz, "grund": grund,
                "nacht": zug.get("nacht", False), "anfragen": protokoll.anfragen, "ersetzt": protokoll.ersetzt,
            })

        def _text_pruefen(self, text: str, zug) -> str | None:
            """Neuer Text für eine reine Textantwort oder None, wenn sie bleiben darf."""
            ersatz, grund = ersatz_fuer(text, zug)
            neu = ersatz or text
            if zug.get("nacht"):
                kurz = ohne_rueckfragen(neu)
                if kurz != neu:
                    neu, grund = kurz, (grund + "; " if grund else "") + "Ruhemodus: Rückfrage entfernt"
            if neu == text:
                return None
            self._melden(zug, text, neu, grund)
            return neu

        def _werkzeuge_pruefen(self, objs: list[dict], zug) -> tuple[list[dict], str | None]:
            """Filtert tool_calls über alle Stücke. Liefert (Stücke, Ersatztext wenn nichts erlaubt blieb)."""
            alle = [c for o in objs for c in ((o.get("message") or {}).get("tool_calls") or [])]
            erlaubt, gesperrt = pruefe_werkzeuge(alle, zug.get("nacht", False), zug.get("user_text", ""), regeln)
            if not gesperrt and erlaubt == alle:
                return objs, None
            protokoll.ersetzt += 1
            protokoll.schreiben({
                "user": zug["user_text"], "nacht": zug.get("nacht", False),
                "gesperrt": [[_werkzeug(c)[0], _werkzeug(c)[1], g] for c, g in gesperrt],
                "erlaubt": [[_werkzeug(c)[0], _werkzeug(c)[1]] for c in erlaubt],
                "grund": "Werkzeugaufrufe gefiltert", "anfragen": protokoll.anfragen, "ersetzt": protokoll.ersetzt,
            })
            if not erlaubt:
                return objs, regeln.antwort_nacht if zug.get("nacht") else ANTWORT_GESPERRT
            # Alle erlaubten Aufrufe ins erste Werkzeug-Stück, aus den übrigen Stücken entfernen.
            neu, gesetzt = [], False
            for o in objs:
                n = o.get("message") or {}
                if n.get("tool_calls"):
                    n = {k: v for k, v in n.items() if k != "tool_calls"}
                    if not gesetzt:
                        n["tool_calls"] = erlaubt
                        gesetzt = True
                    o = {**o, "message": n}
                neu.append(o)
            return neu, None

        def _chat_ausgeben(self, resp, objs, roh, stream, zug, text: str | None):
            if text is None:
                objs, ersatz = self._werkzeuge_pruefen(objs, zug)
            else:
                ersatz = self._text_pruefen(text, zug)
            if stream:
                self._kopf(resp, chunked=True)
                if ersatz is not None:
                    self._ausgeben_text(objs[0], objs[-1], ersatz)
                else:
                    for o in objs:
                        self._chunk((json.dumps(o, ensure_ascii=False) + "\n").encode("utf-8"))
                self._chunk(roh)
                self._chunk_ende()
            else:
                obj = objs[0]
                if ersatz is not None:
                    nachricht = {"role": "assistant"} if text is None else obj["message"]
                    obj["message"] = {**nachricht, "content": ersatz}
                daten = json.dumps(obj, ensure_ascii=False).encode("utf-8")
                self._kopf(resp, chunked=False, laenge=len(daten))
                self.wfile.write(daten)
            if ersatz is not None or text is not None:
                protokoll.gesprochen(ersatz if ersatz is not None else text)

        def _ausgeben_text(self, vorlage: dict, ende: dict, text: str):
            basis = dict(vorlage)
            basis["done"] = False
            for k in ("done_reason", "total_duration", "load_duration", "prompt_eval_count",
                      "prompt_eval_duration", "eval_count", "eval_duration"):
                basis.pop(k, None)
            basis["message"] = {"role": "assistant", "content": text}
            self._chunk((json.dumps(basis, ensure_ascii=False) + "\n").encode("utf-8"))
            schluss = dict(ende)
            schluss["message"] = {"role": "assistant", "content": ""}
            self._chunk((json.dumps(schluss, ensure_ascii=False) + "\n").encode("utf-8"))

        # -- Methoden -----------------------------------------------------
        def do_POST(self):
            body = self._body()
            if urllib.parse.urlsplit(self.path).path == "/api/chat":
                self._chat(body)
            else:
                self._durchreichen(body)

        def do_GET(self):
            self._durchreichen(self._body())

        def do_DELETE(self):
            self._durchreichen(self._body())

        def do_PUT(self):
            self._durchreichen(self._body())

        def do_HEAD(self):
            self._durchreichen(b"")

    return Handler


class WaechterServer(ThreadingHTTPServer):
    # Unter Windows kann SO_REUSEADDR sogar einen laufenden Listener überlagern.
    allow_reuse_address = sys.platform != "win32"

    def server_bind(self):
        if sys.platform == "win32":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def starten(listen_host: str, listen_port: int, ollama: str, log: Path | None) -> ThreadingHTTPServer:
    protokoll = Protokoll(log)
    name = os.environ.get("HOMI_NAME", "").strip() or STANDARD_NAME
    hinweis = os.environ.get("HOMI_ERKENNUNGSHINWEIS", STANDARD_HINWEIS)
    handler = baue_handler(ollama, protokoll, name=name, hinweis=hinweis, regeln=lade_regeln())
    server = WaechterServer((listen_host, listen_port), handler)
    server.daemon_threads = True
    server.protokoll = protokoll  # für Tests
    return server


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Homi-Wächter: Proxy vor Ollama gegen Falschmeldungen")
    p.add_argument("--listen-host", default="")
    p.add_argument("--listen-port", type=int, default=11435)
    p.add_argument("--ollama", default="http://localhost:11434")
    p.add_argument("--dump", default="", help="letzte geprüfte Chat-Anfrage in diese Datei schreiben (Fehlersuche)")
    p.add_argument("--log-file", default=str(Path(__file__).resolve().parent.parent / "logs" / "waechter.log"))
    p.add_argument("--ton-webhook",
                   help="Mund-Signal bei Sätzen aus dem TTS-Zwischenspeicher; leer = aus")
    a = p.parse_args(argv)
    webhook_id = os.environ.get("HOMI_TON_WEBHOOK_ID", "").strip()
    if a.ton_webhook is None and webhook_id:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "werkzeuge"))
        from lokal import lokaler_wert

        ha_url = lokaler_wert("HA_URL").rstrip("/")
        a.ton_webhook = f"{ha_url}/api/webhook/{webhook_id}"
    for strom in (sys.stdout, sys.stderr):
        try:
            strom.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        server = starten(a.listen_host, a.listen_port, a.ollama, Path(a.log_file) if a.log_file else None)
    except OSError as exc:
        # Windows meldet bei exklusiv belegten Ports auch WSAEACCES.
        if exc.errno == errno.EADDRINUSE or getattr(exc, "winerror", None) in (10013, 10048):
            print(f"Wächter: Port {a.listen_host or '*'}:{a.listen_port} bereits belegt oder gesperrt.", file=sys.stderr)
        else:
            print(f"Wächter: Start auf {a.listen_host or '*'}:{a.listen_port} fehlgeschlagen: {exc}", file=sys.stderr)
        return 1
    if a.dump:
        server.protokoll.dump = Path(a.dump)
    if a.ton_webhook:
        datei = Path(a.log_file).with_name("gesprochen.jsonl") if a.log_file else None
        server.protokoll.melder = TonMelder(a.ton_webhook, datei=datei)
    print(f"bereit: {a.listen_host or '*'}:{a.listen_port} -> {a.ollama}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
