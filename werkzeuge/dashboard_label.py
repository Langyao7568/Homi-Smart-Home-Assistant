"""Einmaliger Umzug der Orbit-Knoten. Nur Claude führt ihn nach Freigabe aus."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

if __package__:
    from .ha_bestand import (DASHBOARD, FAVORIT, ZUHAUSE, Fehler, bereichs_id,
                             ha_verbindung, json_schreiben, register_lesen)
else:
    from ha_bestand import (DASHBOARD, FAVORIT, ZUHAUSE, Fehler, bereichs_id,
                            ha_verbindung, json_schreiben, register_lesen)


UMZUG = ZUHAUSE / "dashboard-umzug.json"
SICHERUNG = ZUHAUSE / "sicherung"
NAMEN = (DASHBOARD, FAVORIT)


def label_ids(labels):
    ergebnis = {}
    for lid, label in labels.items():
        name = label["name"]
        if name in NAMEN:
            if name in ergebnis:
                raise Fehler(f"Label {name} ist nicht eindeutig.")
            ergebnis[name] = lid
    return ergebnis


def stand(entitaet):
    # Die Zuordnung am Gerät bleibt beim Rückweg erhalten. Gesichert wird
    # daher nur der am Registereintrag selbst gesetzte Bereich.
    return {"area_id": entitaet.get("area_id"), "labels": sorted(entitaet.get("labels") or [])}


def planen(ha, umzug):
    if not isinstance(umzug, list) or not umzug:
        raise Fehler("Die Umzugsliste fehlt oder ist leer.")
    labels = label_ids(register_lesen(ha, "label", "label_id"))
    bereiche = register_lesen(ha, "area", "area_id")
    geraete = register_lesen(ha, "device", "id")
    register = register_lesen(ha, "entity", "entity_id")
    ziele = {}
    for nummer, zeile in enumerate(umzug, 1):
        eid = zeile["entity_id"]
        if eid not in register or eid in ziele or not isinstance(zeile["favorit"], bool):
            raise Fehler(f"Eintrag {nummer} ist ungültig, doppelt oder fehlt im Entitätsregister.")
        entitaet = register[eid]
        vorher = stand(entitaet)
        bereich = bereichs_id(entitaet, geraete)
        ziel = vorher["area_id"]
        if not bereich:
            treffer = [k for k, a in bereiche.items() if a["name"].casefold() == zeile["bereich"].casefold()]
            if len(treffer) != 1:
                raise Fehler(f"Kein eindeutiger HA-Bereich für Eintrag {nummer}.")
            ziel = treffer[0]
        ziele[eid] = {"vorher": vorher, "ziel_bereich": ziel, "favorit": zeile["favorit"],
                      "anderer_bereich": bool(bereich and bereiche[bereich]["name"].casefold()
                                               != zeile["bereich"].casefold())}
    return {"version": 1, "vorhanden": labels, "angelegt": {}, "entitaeten": ziele,
            "kennung": "Homi-Dashboard-Umzug " + uuid4().hex}


def soll(ziel, labels):
    ids = set(ziel["vorher"]["labels"])
    ids.add(labels[DASHBOARD])
    if ziel["favorit"]:
        ids.add(labels[FAVORIT])
    return {"area_id": ziel["ziel_bereich"], "labels": sorted(ids)}


def aktualisieren(ha, eid, alt, neu):
    if alt == neu:
        return
    aktuell = ha.aufrufen("config/entity_registry/get", entity_id=eid)
    if not aktuell or stand(aktuell) != alt:
        raise Fehler("Entitätsregister zwischenzeitlich geändert. Abbruch vor dem Überschreiben.")
    felder = {k: v for k, v in neu.items() if v != alt[k]}
    ha.aufrufen("config/entity_registry/update", entity_id=eid, **felder)


def pruefen(ha, erwartet):
    register = register_lesen(ha, "entity", "entity_id")
    for nummer, (eid, wert) in enumerate(erwartet.items(), 1):
        if eid not in register or stand(register[eid]) != wert:
            raise Fehler(f"Sollstand bei Eintrag {nummer} nicht erreicht.")
    return register


def vorschau(plan):
    for nummer, ziel in enumerate(plan["entitaeten"].values(), 1):
        alt = ziel["vorher"]
        namen = NAMEN if ziel["favorit"] else (DASHBOARD,)
        hinweise = [name + " hinzufügen" for name in namen if plan["vorhanden"].get(name) not in alt["labels"]]
        if ziel["ziel_bereich"] != alt["area_id"]:
            hinweise.append("Bereich zuordnen")
        if ziel["anderer_bereich"]:
            hinweise.append("abweichenden HA-Bereich beibehalten")
        if hinweise:
            print(f"Eintrag {nummer} – " + ", ".join(hinweise))


def umziehen(ha, umzug, *, ausfuehren=False, ordner=SICHERUNG):
    plan = planen(ha, umzug)
    ziele = plan["entitaeten"]
    fehlend = [name for name in NAMEN if name not in plan["vorhanden"]]
    print("Neue Labels:", ", ".join(fehlend) or "keine")
    print("Dashboard:", len(ziele), "Favoriten:", sum(z["favorit"] for z in ziele.values()),
          "Neue Bereichszuordnungen:", sum(z["vorher"]["area_id"] != z["ziel_bereich"] for z in ziele.values()))
    if not ausfuehren:
        vorschau(plan)
        print("Probelauf beendet. Keine Änderungen.")
        return None

    zeit = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S-%fZ")
    pfad = ordner / f"dashboard-{zeit}.json"
    json_schreiben(pfad, plan)
    print("Sicherung für --zurueck:", pfad, flush=True)
    for name in fehlend:
        label = ha.aufrufen("config/label_registry/create", name=name, description=plan["kennung"],
                            color=None, icon=None)
        plan["angelegt"][name] = label["label_id"]
        json_schreiben(pfad, plan)
    labels = plan["vorhanden"] | plan["angelegt"]
    register = register_lesen(ha, "label", "label_id")
    if label_ids(register) != labels or any(register[lid].get("description") != plan["kennung"]
                                            for lid in plan["angelegt"].values()):
        raise Fehler("Die HA-Labels entsprechen nicht dem Plan.")

    erwartet = {eid: soll(ziel, labels) for eid, ziel in ziele.items()}
    for eid, ziel in ziele.items():
        aktualisieren(ha, eid, ziel["vorher"], erwartet[eid])
    pruefen(ha, erwartet)
    print("Sollstand geprüft.")
    return pfad


def zurueck(ha, plan):
    if plan.get("version") != 1 or not plan.get("kennung") or not plan.get("entitaeten"):
        raise Fehler("Ungültige Umzugssicherung.")
    labels = register_lesen(ha, "label", "label_id")
    # Die Kennung schützt auch bei neu vergebener ID und bei Abbruch
    # zwischen dem Anlegen eines Labels und dem Fortschreiben der Sicherung.
    eigene = {l["name"]: lid for lid, l in labels.items()
              if l.get("description") == plan["kennung"] and l["name"] in NAMEN
              and l["name"] not in plan["vorhanden"] and plan["angelegt"].get(l["name"], lid) == lid}
    register = register_lesen(ha, "entity", "entity_id")
    vorher = {}
    ids = plan["vorhanden"] | plan["angelegt"] | eigene
    for nummer, (eid, ziel) in enumerate(plan["entitaeten"].items(), 1):
        vorher[eid] = ziel["vorher"]
        if eid not in register:
            raise Fehler(f"Eintrag {nummer} fehlt beim Rückweg.")
        aktuell = stand(register[eid])
        if aktuell != vorher[eid] and (not set(NAMEN) <= ids.keys() or aktuell != soll(ziel, ids)):
            raise Fehler(f"Eintrag {nummer} wurde inzwischen geändert. Rückweg abgebrochen.")
    for eid, alt in vorher.items():
        aktualisieren(ha, eid, stand(register[eid]), alt)
    register = pruefen(ha, vorher)

    for name, lid in eigene.items():
        # Auch eine spätere Zuweisung an einen Bereich oder ein Gerät
        # würde durch das Löschen des Labels verloren gehen.
        geraete = register_lesen(ha, "device", "id")
        bereiche = register_lesen(ha, "area", "area_id")
        if any(lid in (e.get("labels") or []) for gruppe in (register, geraete, bereiche) for e in gruppe.values()):
            print(f"{name} wird noch verwendet und bleibt erhalten.")
            continue
        aktuell = register_lesen(ha, "label", "label_id").get(lid)
        if aktuell and aktuell["name"] == name and aktuell.get("description") == plan["kennung"]:
            ha.aufrufen("config/label_registry/delete", label_id=lid)
            if lid in register_lesen(ha, "label", "label_id"):
                raise Fehler(f"{name} konnte nicht entfernt werden.")
    print("Vorherige Labels und Bereiche geprüft.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modus = parser.add_mutually_exclusive_group(required=True)
    modus.add_argument("--dry-run", action="store_true", help="Nur lesen und Plan zeigen")
    modus.add_argument("--ausfuehren", action="store_true", help="Sichern und umziehen")
    modus.add_argument("--zurueck", type=Path, metavar="SICHERUNG", help="Umzug zurücknehmen")
    args = parser.parse_args()
    try:
        daten = json.loads((args.zurueck or UMZUG).read_text(encoding="utf-8-sig"))
        with ha_verbindung() as ha:
            if args.zurueck:
                zurueck(ha, daten)
            else:
                umziehen(ha, daten, ausfuehren=args.ausfuehren)
    except Fehler as fehler:
        raise SystemExit(str(fehler)) from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit("Fehler beim Dashboard-Umzug. Dateien und HA-Register prüfen.") from None


if __name__ == "__main__":
    main()
