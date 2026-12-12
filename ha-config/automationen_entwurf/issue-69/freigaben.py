"""Prüft oder ändert die Freigaben für conversation.

Die Ausgabe beim Ausdünnen zählt den Ist-Stand, die vorgesehenen Entzüge
und die verbleibenden Freigaben. Rückgabecodes bei Fehlern sind 2 für
Zugang oder Aufrufparameter und 1 für Dateien, Abruf oder Abweichungen.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from bestand import (
    HomeAssistant,
    LESEFEHLER,
    LOKAL,
    ZEITSTEMPEL_FORMAT,
    Lesefehler,
    Zugangsfehler,
    atomar_schreiben,
    conversation_ids,
    freigaben_lesen,
    ha_verbindung,
)
from varianten import id_menge, stufen_lesen


def aktuelle_ids(ha: HomeAssistant) -> set[str]:
    return set(conversation_ids(freigaben_lesen(ha)))


def freigabe_setzen(ha: HomeAssistant, ids: set[str], *, freigeben: bool) -> None:
    if ids:
        ha.aufrufen(
            "homeassistant/expose_entity",
            assistants=["conversation"],
            entity_ids=sorted(ids),
            should_expose=freigeben,
        )


def ausduennen(
    ha: HomeAssistant, auswahl: set[str], lokal: Path, *, ausfuehren: bool = False
) -> tuple[int, int, int]:
    vorher = aktuelle_ids(ha)
    entfernen = vorher & auswahl
    verbleiben = vorher - entfernen
    if ausfuehren:
        zeitstempel = datetime.now(timezone.utc).strftime(ZEITSTEMPEL_FORMAT)
        sicherung = lokal / f"freigaben-vorher-{zeitstempel}.json"
        atomar_schreiben(sicherung, json.dumps(sorted(vorher), ensure_ascii=False, indent=2) + "\n")
        freigabe_setzen(ha, entfernen, freigeben=False)
        if aktuelle_ids(ha) != verbleiben:
            raise Lesefehler("Die Freigaben weichen nach dem Ausdünnen vom Sollstand ab.")
    return len(vorher), len(entfernen), len(verbleiben)


def zurueck(ha: HomeAssistant, sicherung: set[str]) -> None:
    freigabe_setzen(ha, sicherung - aktuelle_ids(ha), freigeben=True)
    if aktuelle_ids(ha) != sicherung:
        raise Lesefehler("Die Freigaben weichen nach dem Wiederherstellen von der Sicherung ab.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modus = parser.add_mutually_exclusive_group(required=True)
    modus.add_argument("--dry-run", action="store_true", help="Vorschau der Ausdünnung anzeigen")
    modus.add_argument("--ausfuehren", action="store_true", help="Freigaben sichern und ausdünnen")
    modus.add_argument("--zurueck", type=Path, metavar="SICHERUNG", help="Fehlende Freigaben ergänzen")
    parser.add_argument("--stufe", type=int, choices=(1, 2), help="Stufe für das Ausdünnen")
    args = parser.parse_args(argv)
    if args.zurueck is not None and args.stufe is not None:
        parser.error("--stufe gilt für --dry-run und --ausfuehren.")
    if args.zurueck is None and args.stufe is None:
        parser.error("--dry-run und --ausfuehren benötigen --stufe.")

    try:
        if args.zurueck is not None:
            sicherung = id_menge(json.loads(args.zurueck.read_text(encoding="utf-8-sig")))
            with ha_verbindung() as (ha, _):
                zurueck(ha, sicherung)
        else:
            auswahl = stufen_lesen(LOKAL / "ausduennen.json")[args.stufe - 1]
            with ha_verbindung() as (ha, _):
                anzahlen = ausduennen(ha, auswahl, LOKAL, ausfuehren=args.ausfuehren)
            print(*anzahlen)
    except Zugangsfehler:
        return 2
    except LESEFEHLER:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
