"""Orbit-Namen in HA übernehmen. Nur Claude führt den Abgleich nach Freigabe aus."""

import argparse
import json
import os
import re
from datetime import datetime, timezone
from html import unescape
from pathlib import Path

if __package__:
    from .dashboard_vergleich import knoten
    from .ha_bestand import (ZUHAUSE, Fehler, entitaet_abbilden, ha_verbindung,
                             json_schreiben, register_lesen)
else:
    from dashboard_vergleich import knoten
    from ha_bestand import (ZUHAUSE, Fehler, entitaet_abbilden, ha_verbindung,
                            json_schreiben, register_lesen)

from gen_homi_orbit import anzeigename


DASHBOARD = ZUHAUSE.parent / "ha-config" / "lokal" / "backup-dashboard-homi-vor-issue70-etappe2.json"
SICHERUNG = ZUHAUSE / "sicherung"


def bisherige_namen(dashboard):
    namen = {}
    for ansicht in dashboard["views"]:
        for karte in knoten(ansicht, "orbit_node"):
            eid = karte["entity"]
            name = unescape(karte["variables"]["label"]).strip()
            if (not re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z0-9_]+", eid)
                    or not name or namen.get(eid, name) != name):
                raise Fehler("Ungültiger oder widersprüchlicher Dashboard-Knoten.")
            namen[eid] = name
    if not namen:
        raise Fehler("Keine Geräteknoten in der Dashboard-Sicherung.")
    return namen


def lesen(ha, eid):
    eintrag = ha.aufrufen("config/entity_registry/get", entity_id=eid)
    if not eintrag or eintrag.get("entity_id") != eid or "aliases" not in eintrag:
        raise Fehler("Entität oder Aliasliste fehlt im Entitätsregister.")
    return eintrag


def stand(eintrag):
    # Auch leere Registry-Namen und Platzhalter in der Aliasliste unverändert sichern.
    aliase = eintrag["aliases"]
    if not isinstance(aliase, list) or not all(a is None or isinstance(a, str) for a in aliase):
        raise Fehler("Ungültige Aliasliste im Entitätsregister.")
    return {"name": eintrag.get("name"), "aliases": aliase.copy()}


def soll(ziel):
    aliase = ziel["vorher"]["aliases"].copy()
    alt = ziel["effektiv"]
    if not any(a and a.strip().casefold() == alt.strip().casefold() for a in aliase):
        aliase.append(alt)
    return {"name": ziel["name"], "aliases": aliase}


def planen(ha, dashboard):
    namen = bisherige_namen(dashboard)
    bereiche = register_lesen(ha, "area", "area_id")
    geraete = register_lesen(ha, "device", "id")
    zustaende = {z["entity_id"]: z["attributes"] for z in ha.aufrufen("get_states")}
    token = os.environ.get("HA_TOKEN", "").strip()
    ziele = {}
    for eid, name in namen.items():
        eintrag = lesen(ha, eid)
        e = entitaet_abbilden(eid, eintrag, geraete, zustaende.get(eid, {}))
        raum = bereiche.get(e["area_id"], {}).get("name")
        if anzeigename(e, raum) == name or eintrag.get("name") == name:
            continue
        if e["name"] == eid:
            raise Fehler("Kein effektiver Name für einen Dashboard-Knoten vorhanden.")
        if token and (token in e["name"] or token in name):
            raise Fehler("Zugangsdaten in der Ausgabe erkannt. Abbruch.")
        ziele[eid] = {"vorher": stand(eintrag), "effektiv": e["name"], "name": name}
    return {"version": 1, "art": "ha-namen", "entitaeten": ziele}


def aktualisieren(ha, eid, alt, neu):
    if stand(lesen(ha, eid)) != alt:
        raise Fehler("Entitätsregister zwischenzeitlich geändert. Abbruch vor dem Überschreiben.")
    felder = {k: v for k, v in neu.items() if v != alt[k]}
    ha.aufrufen("config/entity_registry/update", entity_id=eid, **felder)


def pruefen(ha, erwartet):
    for nummer, (eid, wert) in enumerate(erwartet.items(), 1):
        if stand(lesen(ha, eid)) != wert:
            raise Fehler(f"Sollstand bei Eintrag {nummer} nicht erreicht.")
    print("Namen und Aliase geprüft.")


def umbenennen(ha, dashboard, *, ausfuehren=False, ordner=SICHERUNG):
    plan = planen(ha, dashboard)
    ziele = plan["entitaeten"]
    erwartet = {eid: soll(ziel) for eid, ziel in ziele.items()}
    if not ausfuehren:
        for eid, ziel in ziele.items():
            ergaenzt = erwartet[eid]["aliases"] != ziel["vorher"]["aliases"]
            print(f"{eid.split('.')[0]} – {ziel['effektiv']} → {ziel['name']}, "
                  f"Alias ergänzt: {'ja' if ergaenzt else 'nein'}")
        print(f"Probelauf beendet. {len(ziele)} Umbenennungen geplant. Keine Änderungen.")
        return None
    if not ziele:
        print("Keine Umbenennungen erforderlich.")
        return None
    zeit = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S-%fZ")
    pfad = ordner / f"ha-namen-{zeit}.json"
    json_schreiben(pfad, plan)
    print("Sicherung für --zurueck:", pfad, flush=True)
    for eid, ziel in ziele.items():
        aktualisieren(ha, eid, ziel["vorher"], erwartet[eid])
    pruefen(ha, erwartet)
    return pfad


def zurueck(ha, plan):
    if plan.get("art") != "ha-namen" or plan.get("version") != 1 or not plan.get("entitaeten"):
        raise Fehler("Ungültige Namenssicherung.")
    vorher = {}
    aenderungen = {}
    # Erst alle Konflikte prüfen. Nach einem Abbruch können einzelne Einträge
    # bereits oder noch im ursprünglichen Zustand sein.
    for nummer, (eid, ziel) in enumerate(plan["entitaeten"].items(), 1):
        vorher[eid] = stand(ziel["vorher"])
        aktuell = stand(lesen(ha, eid))
        if aktuell == vorher[eid]:
            continue
        if aktuell != soll(ziel):
            raise Fehler(f"Eintrag {nummer} wurde inzwischen geändert. Rückweg abgebrochen.")
        aenderungen[eid] = aktuell
    for eid, aktuell in aenderungen.items():
        aktualisieren(ha, eid, aktuell, vorher[eid])
    pruefen(ha, vorher)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modus = parser.add_mutually_exclusive_group(required=True)
    modus.add_argument("--dry-run", action="store_true", help="Nur lesen und Plan zeigen")
    modus.add_argument("--ausfuehren", action="store_true", help="Sichern und umbenennen")
    modus.add_argument("--zurueck", type=Path, metavar="SICHERUNG", help="Namen und Aliase wiederherstellen")
    args = parser.parse_args()
    try:
        daten = json.loads((args.zurueck or DASHBOARD).read_text(encoding="utf-8-sig"))
        with ha_verbindung() as ha:
            if args.zurueck:
                zurueck(ha, daten)
            else:
                umbenennen(ha, daten, ausfuehren=args.ausfuehren)
    except Fehler as fehler:
        raise SystemExit(str(fehler)) from None
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        raise SystemExit("Fehler beim Namensabgleich. Sicherung und HA-Register prüfen.") from None


if __name__ == "__main__":
    main()
