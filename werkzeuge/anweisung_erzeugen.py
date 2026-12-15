"""Erzeugt die private Anweisung offline. Die HA-Bedingung bleibt für HA erhalten."""

import json
import os
from pathlib import Path

from jinja2 import Environment, StrictUndefined

if __package__:
    from .ha_bestand import BESTAND
    from .zuhause import Zuhause, lade_zuhause
else:
    from ha_bestand import BESTAND
    from zuhause import Zuhause, lade_zuhause


VORLAGE = BESTAND.with_name("anweisung.vorlage.txt")
ZIEL = BESTAND.with_name("anweisung.txt")


def erzeuge(zuhause: Zuhause, bestand: dict | None = None) -> str:
    regeln = zuhause.regeln
    bereiche = {b["area_id"].casefold(): b["name"] for b in bestand["areas"]} if bestand is not None else {}
    beispiele = [f'"{gehoert}" als {bereiche.get(ziel.casefold(), ziel)}'
                 for gehoert, ziel in regeln.raumbeispiele.items()]
    beispiele.append(regeln.wortlaut.get("befehl", '"ein schalten" als einschalten'))
    umgebung = Environment(
        variable_start_string="[[", variable_end_string="]]",
        block_start_string="[%", block_end_string="%]",
        trim_blocks=True, keep_trailing_newline=True, undefined=StrictUndefined,
    )
    vorlage = umgebung.from_string(VORLAGE.read_text(encoding="utf-8"))
    return vorlage.render(name=zuhause.persoenlichkeit.name, r=regeln, w=regeln.wortlaut, beispiele=beispiele)


def main():
    try:
        pfad = Path(os.environ.get("HOMI_HA_BESTAND") or BESTAND)
        bestand = json.loads(pfad.read_text(encoding="utf-8-sig")) if pfad.exists() else None
        text = erzeuge(lade_zuhause(), bestand)
        ZIEL.write_bytes(text.encode("utf-8"))
    except (OSError, ValueError, KeyError, TypeError):
        raise SystemExit("Anweisung konnte nicht erzeugt werden. Beschreibung und HA-Abbild prüfen.") from None
    print("zuhause/anweisung.txt geschrieben.")


if __name__ == "__main__":
    main()
