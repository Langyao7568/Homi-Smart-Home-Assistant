"""Vergleicht eine alte Orbit-JSON offline mit dem Dashboard aus dem HA-Abbild."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ha-config"))
from gen_homi_orbit import erzeuge, lade_bestand, lade_beschreibung


def ring(ansicht):
    felder = ansicht["cards"][0].get("custom_fields", {})
    return felder.get("orbit", {}).get("card", {}).get("custom_fields", {})


def knoten(ansicht, vorlage):
    for key, feld in ring(ansicht).items():
        if key.startswith("n") and key[1:].isdigit():
            karte = feld["card"]
            if karte["template"] == vorlage:
                yield karte


def raeume(ansichten):
    return {k["tap_action"]["navigation_path"].split("/")[-1]: k["variables"]["label"]
            for k in knoten(ansichten["homi"], "orbit_room_node")}


def geraete(ansicht):
    return {k["entity"]: (k["variables"]["label"], k["variables"]["face"])
            for k in knoten(ansicht, "orbit_node")}


def knoepfe(element, ort=""):
    """Erfasst auch Ziele, Halten, Favoriten und die Gruppen am Raumknopf."""
    if isinstance(element, list):
        for index, kind in enumerate(element):
            yield from knoepfe(kind, f"{ort}/{index}")
    if not isinstance(element, dict):
        return
    aktionen = {k: element[k] for k in ("tap_action", "hold_action", "double_tap_action") if k in element}
    vorlage = element.get("template")
    if aktionen or vorlage in ("orbit_roomoff", "orbit_back"):
        werte = element.get("variables", {})
        yield ort, (vorlage, element.get("entity"), element.get("name"), aktionen,
                    werte.get("toggles"), werte.get("lamps"))
    felder = element.get("custom_fields")
    if isinstance(felder, str):
        # Die Bildkarte des Druckers deaktiviert lediglich den Tipp auf das Bild.
        if "tap_action" in felder.replace("tap_action: {action: 'none'}", ""):
            yield ort + "/dynamisch", felder
    elif isinstance(felder, dict):
        for key, feld in felder.items():
            if isinstance(feld, dict) and "card" in feld:
                yield from knoepfe(feld["card"], f"{ort}/{key}")
    if "cards" in element:
        yield from knoepfe(element["cards"], ort)


def knopftitel(ort, wert):
    if isinstance(wert, tuple):
        name = wert[2]
        if isinstance(name, str) and name and not name.startswith("[[["):
            return f"{ort} ({name})"
    return ort


def unterschiede(gruppe, alt, neu, *, titel, reihenfolge=True):
    for key in alt:
        if key not in neu:
            yield f"{gruppe} – fehlt: {titel(key, alt[key])}"
        elif alt[key] != neu[key]:
            vorher, nachher = titel(key, alt[key]), titel(key, neu[key])
            wechsel = f" → {nachher}" if nachher != vorher else ""
            yield f"{gruppe} – geändert: {vorher}{wechsel}"
    for key in neu:
        if key not in alt:
            yield f"{gruppe} – neu: {titel(key, neu[key])}"
    if reihenfolge and [k for k in alt if k in neu] != [k for k in neu if k in alt]:
        yield f"{gruppe} – Reihenfolge geändert"


def vergleichen(alt, neu):
    vorher, nachher = [{v["path"]: v for v in d["views"]} for d in (alt, neu)]
    raeume_alt, raeume_neu = raeume(vorher), raeume(nachher)
    ansichten = [{k: (v["title"], v.get("back_path")) for k, v in seiten.items()}
                 for seiten in (vorher, nachher)]
    liste = list(unterschiede("Ansichten", *ansichten, titel=lambda k, v: v[0]))
    liste.extend(unterschiede("Räume", raeume_alt, raeume_neu, titel=lambda k, v: v))
    for pfad, titel in (raeume_alt | raeume_neu).items():
        a = geraete(vorher[pfad]) if pfad in vorher else {}
        b = geraete(nachher[pfad]) if pfad in nachher else {}
        liste.extend(unterschiede(f"Geräte in {titel}", a, b, titel=lambda k, v: v[0]))
    for pfad, ansicht in vorher.items():
        if pfad in nachher:
            a = dict(knoepfe(ansicht["cards"]))
            b = dict(knoepfe(nachher[pfad]["cards"]))
            liste.extend(unterschiede(f"Knöpfe in {ansicht['title']}", a, b,
                                      titel=knopftitel, reihenfolge=False))
    vorlagen = [{name: aktionen for name, karte in d["button_card_templates"].items()
                 if (aktionen := dict(knoepfe(karte)))} for d in (alt, neu)]
    liste.extend(unterschiede("Knopfvorlagen", *vorlagen, titel=lambda k, v: k, reihenfolge=False))
    return liste


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alt", type=Path, help="Gesicherte bisherige Dashboard-JSON")
    parser.add_argument("--bestand", type=Path, help="Anderes HA-Abbild")
    parser.add_argument("--oeffentlich", action="store_true", help="Neue Fassung mit Platzhaltern vergleichen")
    args = parser.parse_args()
    try:
        alt = json.loads(args.alt.read_text(encoding="utf-8-sig"))
        neu = erzeuge(lade_bestand(args.bestand), lade_beschreibung(), oeffentlich=args.oeffentlich)
        liste = vergleichen(alt, neu)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        raise SystemExit("Vergleich fehlgeschlagen. Dashboard-JSON und HA-Abbild prüfen.") from None
    if not liste:
        print("Keine Abweichungen.")
    for zeile in liste:
        print("-", zeile)
    return int(bool(liste))


if __name__ == "__main__":
    raise SystemExit(main())
