"""Schutz gegen Whisper-Halluzinationen: Prüfungen und Versuchsfolge (ohne Modell, gut testbar)."""
from __future__ import annotations

import re
import zlib
from dataclasses import dataclass, field
from typing import Callable, Optional

# Grenzwerte wie bei OpenAI/faster-whisper (Kompression) bzw. aus den Testsätzen abgeleitet.
MAX_KOMPRESSION = 2.4
MAX_WOERTER_PRO_S = 6.0
MIN_WIEDERHOLUNG = 3  # dieselbe Wortgruppe 3-mal direkt hintereinander

_BEKANNTE = re.compile(
    r"untertitel|amara\.org|sous-titr|subtitles? by|vielen dank f(ü|ue)rs zuschauen|"
    r"danke f(ü|ue)rs zuschauen|copyright|www\.|\.com\b|swr 20\d\d|zdf, 20\d\d",
    re.IGNORECASE,
)


def woerter(text: str) -> list[str]:
    return re.findall(r"[\wäöüß]+", text.lower())


def kompressionsrate(text: str) -> float:
    daten = text.encode("utf-8")
    if not daten:
        return 0.0
    return len(daten) / len(zlib.compress(daten))


def hat_wiederholung(text: str, *, min_wdh: int = MIN_WIEDERHOLUNG, max_n: int = 4) -> bool:
    """Wahr, wenn eine Gruppe aus 1..max_n Wörtern mindestens min_wdh-mal direkt aufeinander folgt."""
    w = woerter(text)
    for n in range(1, max_n + 1):
        for start in range(0, len(w) - n * min_wdh + 1):
            gruppe = w[start:start + n]
            if all(w[start + k * n:start + (k + 1) * n] == gruppe for k in range(1, min_wdh)):
                return True
    return False


def nur_prompt(text: str, prompt: str) -> bool:
    """Wahr, wenn der Text wie ein nachgesprochener Vokabel-Hinweis aussieht.

    Alle Wörter stammen aus dem Hinweis und es sind mindestens drei, oder es sind zwei, die
    genau den Anfang des Hinweises wiederholen ("Homi, Saugi"). Kurze echte Befehle aus
    Hinweiswörtern wie "Wohnzimmer, Musik" bleiben so erlaubt (#82).
    """
    w = woerter(text)
    p = woerter(prompt)
    vokabular = set(p)
    if len(w) < 2 or not vokabular or not all(x in vokabular for x in w):
        return False
    return len(w) >= 3 or w == p[:len(w)]


def pruefe(text: str, sprechdauer_s: float, prompt: str) -> Optional[str]:
    """Grund, warum der Text verworfen wird, oder None, wenn er plausibel ist."""
    if not text.strip():
        return None  # leer ist erlaubt (nichts verstanden)
    if _BEKANNTE.search(text):
        return "bekannte Halluzination"
    if nur_prompt(text, prompt):
        return "nur Vokabel-Hinweis"
    if hat_wiederholung(text):
        return "Wiederholungsschleife"
    if kompressionsrate(text) > MAX_KOMPRESSION:
        return "Kompressionsrate"
    if sprechdauer_s > 0 and len(woerter(text)) > MAX_WOERTER_PRO_S * max(sprechdauer_s, 1.0):
        return "zu viele Wörter für die Sprechdauer"
    return None


@dataclass(frozen=True)
class Versuch:
    beam: int = 5
    mit_prompt: bool = True
    no_repeat: int = 0
    temperatur: float = 0.0


# Erst wie das HA-Add-on; dann mit Wiederholungssperre; dann ohne Vokabel-Hinweis
# (der Hinweis selbst wird gern halluziniert); zuletzt mit Temperatur (Rückfall wie bei OpenAI).
VERSUCHE: tuple[Versuch, ...] = (
    Versuch(),
    Versuch(no_repeat=3),
    Versuch(mit_prompt=False, no_repeat=3),
    Versuch(beam=1, mit_prompt=False, no_repeat=3, temperatur=0.4),
)


@dataclass
class Ergebnis:
    text: str
    versuche: int = 0
    verworfen: list[str] = field(default_factory=list)
    grund_leer: Optional[str] = None


def mit_schutz(
    dekodiere: Callable[[Versuch], str],
    sprechdauer_s: float,
    prompt: str,
    versuche: tuple[Versuch, ...] = VERSUCHE,
) -> Ergebnis:
    """Versuche der Reihe nach, bis ein Text die Prüfung besteht. Sonst leerer Text."""
    erg = Ergebnis(text="")
    for v in versuche:
        text = dekodiere(v).strip()
        erg.versuche += 1
        grund = pruefe(text, sprechdauer_s, prompt)
        if grund is None:
            erg.text = text
            return erg
        erg.verworfen.append(f"{grund}: {text[:80]}")
    erg.grund_leer = "alle Versuche verworfen"
    return erg
