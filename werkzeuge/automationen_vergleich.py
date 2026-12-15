"""Vergleicht erzeugte Automationen offline mit einem privaten HA-Export."""

import argparse
import json
import re
from pathlib import Path

if __package__:
    from .automationen_erzeugen import lokal_erzeugen
    from .ha_bestand import Fehler
else:
    from automationen_erzeugen import lokal_erzeugen
    from ha_bestand import Fehler


def lesen(pfad):
    return json.loads(pfad.read_text(encoding="utf-8-sig"))


def nach_id(configs):
    if not isinstance(configs, list):
        raise Fehler("Automationsliste erwartet.")
    ergebnis = {}
    for config in configs:
        k = config.get("id") if isinstance(config, dict) else None
        if not isinstance(k, str) or not re.fullmatch("[a-zA-Z0-9_-]+", k) or k in ergebnis:
            raise Fehler("Fehlende, doppelte oder ungültige Automations-ID.")
        ergebnis[k] = config
    return ergebnis


def live_lesen(pfad):
    daten = lesen(pfad)
    if not isinstance(daten, list) or not all(isinstance(d, dict) and "config" in d for d in daten):
        raise Fehler("HA-Export mit config je Automation erwartet.")
    return nach_id([d["config"] for d in daten])


def pfade(soll, ist, pfad=""):
    """Nur Schlüsselreihenfolge ignorieren. Auch true und 1 sind verschieden."""
    if type(soll) is not type(ist):
        yield pfad or "/"
    elif isinstance(soll, dict):
        for k in sorted(soll.keys() | ist.keys()):
            # Unbekannte Schlüssel aus HA könnten selbst private Daten enthalten.
            feld = k if k in soll and re.fullmatch("[a-zA-Z0-9_]+", k) else "*"
            ort = f"{pfad}/{feld}"
            if k not in soll or k not in ist:
                yield ort
            else:
                yield from pfade(soll[k], ist[k], ort)
    elif isinstance(soll, list):
        for i in range(max(len(soll), len(ist))):
            ort = f"{pfad}/{i}"
            if i >= len(soll) or i >= len(ist):
                yield ort
            else:
                yield from pfade(soll[i], ist[i], ort)
    elif soll != ist:
        yield pfad or "/"


def gleich(soll, ist):
    return next(pfade(soll, ist), None) is None


def vergleichen(configs, live):
    for k, config in nach_id(configs).items():
        for pfad in pfade(config, live.get(k)):
            yield k, pfad


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("export", type=Path)
    parser.add_argument("--datei", type=Path, help="Bereits erzeugte Liste statt Neuerzeugung im Speicher")
    args = parser.parse_args(argv)
    try:
        configs = lesen(args.datei) if args.datei else lokal_erzeugen()
        if not configs:
            raise Fehler("Keine Automationen zum Vergleich.")
        unterschiede = list(vergleichen(configs, live_lesen(args.export)))
    except Fehler as fehler:
        raise SystemExit(str(fehler)) from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit("Vergleich fehlgeschlagen. Beschreibung, Abbild und Export prüfen.") from None
    for kennung, pfad in unterschiede:
        print(kennung, pfad)
    if not unterschiede:
        print(f"{len(configs)} Automationen gleich.")
    return int(bool(unterschiede))


if __name__ == "__main__":
    raise SystemExit(main())
