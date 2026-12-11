"""Vorlesetexte und feste Texte für das Aktivierungswort-Training v6."""

import re
from dataclasses import dataclass
from pathlib import Path

from aktivierungswort.v5.texte_v5 import BEFEHLE, HARTE_NEGATIVE, RUFE

UEBERSCHRIFT = re.compile(r"^##[ \t]+Teil[ \t]+([1-4])\b[^\n]*$", re.MULTILINE)
LISTENZEILE = re.compile(r"^[ \t]*(\d+)\.[ \t]+(.+)$", re.MULTILINE)
HOMI_VARIANTE = re.compile(r"\bho+-?m+i(?:e)?\b", re.IGNORECASE)
HEY_HOMI = re.compile(r"\bhey[\W_]+homi\b", re.IGNORECASE)


@dataclass(frozen=True)
class Vorlesetext:
    teil1: tuple[str, ...]
    teil2: tuple[str, ...]
    teil3: tuple[str, ...]
    teil4: tuple[str, ...]


def validiere_sprecher(sprecher: str) -> str:
    if not re.fullmatch(r"sprecher_[a-z]", sprecher):
        raise ValueError("Sprecher muss das Format sprecher_a bis sprecher_z haben.")
    return sprecher


def lese_vorlesetext(pfad: Path) -> Vorlesetext:
    """Liest die vier gesprochenen Teile ohne die Aufnahmehinweise."""
    teile = UEBERSCHRIFT.split(Path(pfad).read_text(encoding="utf-8-sig"))
    if teile[1::2] != ["1", "2", "3", "4"]:
        raise ValueError("Der Vorlesetext muss die Überschriften für Teil 1 bis 4 in dieser Reihenfolge enthalten.")
    fliess, fragen, rufe, negative = teile[2::2]

    teil1 = tuple(re.split(r"(?<=[.!?])\s+", " ".join(fliess.split())))
    teil2 = tuple(zeile.strip() for zeile in fragen.splitlines() if zeile.strip())
    nummerierte_zeilen = LISTENZEILE.findall(rufe)
    if [int(nr) for nr, _ in nummerierte_zeilen] != list(range(1, 13)):
        raise ValueError("Teil 3 muss die nummerierten Zeilen 1 bis 12 enthalten.")
    teil3 = tuple(re.sub(r"\s*\([^()]*\)\s*$", "", zeile).strip() for _, zeile in nummerierte_zeilen)
    # Die Anleitung steht vor dem letzten Absatz mit den gesprochenen Beispielen.
    beispiele = re.split(r"\n[ \t]*\n", negative.strip())[-1]
    teil4 = tuple(re.split(r"(?<=[.?])\s+", beispiele))
    if not all(teil1) or not teil2 or not all(teil3) or not all(teil4):
        raise ValueError("Alle vier Teile des Vorlesetexts müssen gesprochene Zeilen enthalten.")
    return Vorlesetext(teil1, teil2, teil3, teil4)


def textlisten(vorlesetext: Vorlesetext) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """Ergänzt die festen Textlisten je Sprecher und prüft ihre Zweckbindung."""
    rufe = tuple(dict.fromkeys(RUFE + vorlesetext.teil3[:6]))
    befehle = tuple(dict.fromkeys(BEFEHLE + vorlesetext.teil3[6:]))
    harte_negative = tuple(dict.fromkeys(HARTE_NEGATIVE + vorlesetext.teil4))
    if any(not HOMI_VARIANTE.search(text) for text in rufe + befehle):
        raise ValueError("Zweckbindung: Jeder Ruf und Befehl muss eine Homi-Variante enthalten.")
    if any(HEY_HOMI.search(text) for text in harte_negative):
        raise ValueError("Zweckbindung: Harte Negative dürfen kein „Hey Homi“ enthalten.")
    return rufe, befehle, harte_negative
