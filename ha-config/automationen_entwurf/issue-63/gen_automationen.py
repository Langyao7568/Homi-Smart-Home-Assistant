"""Setzt das Weckwort offline ein und lässt die HA-Vorlagen unverändert."""

import json
import sys
from pathlib import Path

ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER.parents[2] / "werkzeuge"))
from zuhause import lade_zuhause


def entwurf():
    weckwort = lade_zuhause().persoenlichkeit.weckwort
    vorlage = (ORDNER / "automationen.yaml").read_text(encoding="utf-8")
    return vorlage.replace('"__WECKWORT__"', json.dumps(weckwort, ensure_ascii=False))


if __name__ == "__main__":
    ziel = ORDNER / "lokal" / "automationen.yaml"
    inhalt = entwurf()
    ziel.parent.mkdir(exist_ok=True)
    with ziel.open("x", encoding="utf-8") as datei:
        datei.write(inhalt)
