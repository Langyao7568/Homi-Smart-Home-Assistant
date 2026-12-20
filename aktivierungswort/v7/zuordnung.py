"""Gemeinsame Herkunfts- und Rollenprüfung für die Tablet-Aufnahmen."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

HIER = Path(__file__).resolve().parent
DATEN = HIER / "daten_v7"
ZUORDNUNG = HIER.parent / "aufnahmen" / "v7" / "zuordnung.json"
SPRECHER = ("sprecher_a", "sprecher_b")


@dataclass(frozen=True)
class Aufnahme:
    datei: str
    sprecher: str
    abstand: str
    art: str
    rolle: str

    @property
    def kennung(self):
        return f"{self.sprecher}_{self.abstand}_{self.art}"

    def ziel(self, klasse):
        if self.rolle == "test" and klasse != "verworfen":
            return f"test_{klasse}"
        return klasse


def lese_zuordnung(pfad):
    daten = json.loads(pfad.read_text(encoding="utf-8-sig"))
    aufnahmen = {}
    dateien = set()
    for eintrag in daten["dateien"]:
        a = Aufnahme(**eintrag)
        if (a.sprecher not in SPRECHER or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?m", a.abstand)
                or a.art not in ("rufe", "befehl") or a.rolle not in ("train", "test")
                or Path(a.datei).name != a.datei or not a.datei.lower().endswith(".m4a")):
            raise ValueError("Ungültige Aufnahme in der Zuordnung")
        if a.kennung in aufnahmen or a.datei.casefold() in dateien:
            raise ValueError(f"Doppelte Zuordnung für {a.kennung}")
        aufnahmen[a.kennung] = a
        dateien.add(a.datei.casefold())
    if not aufnahmen:
        raise ValueError("Leere Zuordnung")
    return aufnahmen, daten.get("befehle", [])
