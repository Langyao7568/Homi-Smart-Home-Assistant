"""Erzeugt die lokalen Messvarianten aus der jüngsten Bestandssicherung.

Die Ausgabe zählt die Entitäten in ist, duenn und duenn2 und danach die
Zeichen der Ist- und Kurzanweisung. Rückgabecode 1 meldet einen Fehler.
"""

from __future__ import annotations

import json
from pathlib import Path

from bestand import JsonObjekt, LESEFEHLER, LOKAL, Lesefehler, atomar_schreiben


def id_menge(eintraege: object) -> set[str]:
    if not isinstance(eintraege, list) or any(
        not isinstance(entitaet_id, str) or not entitaet_id.strip() for entitaet_id in eintraege
    ):
        raise Lesefehler("Eine Liste mit Entitäts-IDs wurde erwartet.")
    return set(eintraege)


def stufen_lesen(pfad: Path) -> tuple[set[str], set[str]]:
    """Liest die kumulativen Ausschlüsse für Stufen 1 und 2."""
    daten = json.loads(pfad.read_text(encoding="utf-8-sig"))
    stufe1 = id_menge(daten["stufe1"])
    stufe2 = id_menge(daten["stufe2"])
    if stufe1 & stufe2:
        raise Lesefehler("Eine Entitäts-ID steht in beiden Stufen.")
    return stufe1, stufe1 | stufe2


def anweisung_lesen(bestand: JsonObjekt) -> str:
    texte = {agent["optionen"].get("prompt") for agent in bestand["ollama_agenten"]}
    if len(texte) == 1:
        anweisung = texte.pop()
        if isinstance(anweisung, str):
            return anweisung
    raise Lesefehler("Der Bestand enthält keinen eindeutigen Anweisungstext.")


def alias_liste(zeile: JsonObjekt) -> list[str]:
    # Der eigene Name steht bereits separat im Mock-Format.
    return [alias for alias in zeile.get("aliases") or [] if isinstance(alias, str)]


def mock_home_aufbereiten(bestand: JsonObjekt) -> JsonObjekt:
    entitaeten = bestand["entitaeten"]
    bereiche = bestand.get("areas")
    if bereiche is None:
        bereichsnamen = (entitaet.get("area") for entitaet in entitaeten)
        bereiche = [{"name": name} for name in dict.fromkeys(bereichsnamen) if name is not None]
    return {
        "floors": [
            {"name": etage["name"], "aliases": alias_liste(etage)}
            for etage in bestand.get("floors") or []
        ],
        "areas": [
            {"name": bereich["name"], "aliases": alias_liste(bereich), "floor": bereich.get("floor")}
            for bereich in bereiche
        ],
        "context": {"area": "Büro"},
        "entities": [
            {
                "entity_id": entitaet["entity_id"],
                "name": entitaet.get("name"),
                "aliases": alias_liste(entitaet),
                "area": entitaet.get("area"),
                "state": entitaet.get("state"),
                "attributes": entitaet.get("attributes"),
            }
            for entitaet in entitaeten
        ],
    }


def varianten_schreiben(lokal: Path) -> tuple[int, ...]:
    sicherung = max((pfad for pfad in lokal.glob("bestand-*.json") if pfad.is_file()), default=None)
    if sicherung is None:
        raise Lesefehler("Keine Bestandssicherung gefunden.")
    bestand = json.loads(sicherung.read_text(encoding="utf-8-sig"))
    stufe1, stufe2 = stufen_lesen(lokal / "ausduennen.json")
    freigegeben = {entitaet["entity_id"] for entitaet in bestand["entitaeten"]}
    if stufe2 - freigegeben:
        raise Lesefehler("Eine Entitäts-ID der Stufen fehlt in den gesicherten Freigaben.")

    anweisung = anweisung_lesen(bestand)
    ordner = lokal / "varianten"
    kurz = (ordner / "anweisung_kurz.txt").read_bytes().decode("utf-8-sig")
    vorlage = mock_home_aufbereiten(bestand)
    atomar_schreiben(ordner / "anweisung_ist.txt", anweisung)

    anzahlen = []
    for name, ausschluesse in (("ist", set()), ("duenn", stufe1), ("duenn2", stufe2)):
        entitaeten = [
            entitaet for entitaet in vorlage["entities"]
            if entitaet["entity_id"] not in ausschluesse
        ]
        daten = {**vorlage, "entities": entitaeten}
        atomar_schreiben(ordner / f"freigaben_{name}.json", json.dumps(daten, ensure_ascii=False, indent=2) + "\n")
        anzahlen.append(len(entitaeten))
    return (*anzahlen, len(anweisung), len(kurz))


def main() -> int:
    try:
        anzahlen = varianten_schreiben(LOKAL)
    except LESEFEHLER:
        return 1
    print(*anzahlen)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
