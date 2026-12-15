"""Exportiert ausschließlich die Sprachregeln für den eigenständig laufenden Wächter."""

import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

if __package__:
    from .ha_bestand import BESTAND, Fehler, json_schreiben
    from .zuhause import Regeln, geschuetzte_ids, lade_zuhause
else:
    from ha_bestand import BESTAND, Fehler, json_schreiben
    from zuhause import Regeln, geschuetzte_ids, lade_zuhause

REPO = Path(__file__).resolve().parents[1]
ZIEL = REPO / "zuhause" / "regeln.json"
sys.path.insert(0, str(REPO / "waechter"))
from waechter import STANDARD_REGELN, Schutzregeln, begriffsmuster


def sprachziele(regeln, entitaeten, begriffe):
    """IDs und HA-Namen, soweit nicht schon durch die allgemeine Sperre erfasst."""
    muster = begriffsmuster(begriffe)
    index = {e["entity_id"]: e for e in entitaeten}
    ziele = []
    for eid in geschuetzte_ids(regeln, entitaeten):
        e = index.get(eid, {})
        domaene, objekt = eid.split(".")
        sammelaktion = domaene in regeln.raum_an_aus_domaenen + regeln.alles_aus_domaenen
        for ziel in (eid, objekt, objekt.replace("_", " "), e.get("name"), e.get("registry_name"), *e.get("aliases", [])):
            if ziel and ((ziel == eid and sammelaktion) or not muster.search(ziel)):
                ziele.append(ziel)
    return list(dict.fromkeys(ziele))


def exportiere(regeln: Regeln, bestand: dict | None = None) -> dict:
    if regeln.bisheriges_format:
        # Alte Beschreibungen kannten nur die Domänen und den WLAN-Schalter.
        daten = dict(STANDARD_REGELN)
    else:
        n = regeln.nacht
        daten = {
            "gesperrte_begriffe": list(regeln.gesperrte_begriffe),
            "max_einschalten": regeln.max_einschalten,
            "skript_schalter": list(regeln.skript_schalter),
            "druckerbegriffe": list(regeln.druckerbegriffe),
            "gruppe_zu_bereich": regeln.gruppe_zu_bereich,
            "nacht": {**asdict(n), "erlaubt": list(n.erlaubt)} if n else None,
        }
    daten["alles_aus_domaenen"] = list(regeln.alles_aus_domaenen)
    daten["raum_an_aus_domaenen"] = list(regeln.raum_an_aus_domaenen)
    entitaeten = bestand["entities"] if bestand is not None else []
    daten["geschuetzte_ziele"] = sprachziele(regeln, entitaeten, daten["gesperrte_begriffe"])
    Schutzregeln(daten)
    return daten


def main():
    try:
        pfad = Path(os.environ.get("HOMI_HA_BESTAND") or BESTAND)
        bestand = json.loads(pfad.read_text(encoding="utf-8-sig")) if pfad.exists() else None
        json_schreiben(ZIEL, exportiere(lade_zuhause().regeln, bestand))
    except (OSError, ValueError, TypeError, KeyError, Fehler):
        raise SystemExit("Regeln konnten nicht exportiert werden. Beschreibung und HA-Abbild prüfen.") from None
    print("zuhause/regeln.json geschrieben.")


if __name__ == "__main__":
    main()
