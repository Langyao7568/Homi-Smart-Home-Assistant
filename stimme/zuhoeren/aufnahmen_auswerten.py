"""Lokale Testaufnahmen zusammenfassen und eine CSV für die Handkorrektur anlegen."""
import argparse
import csv
import json
import math
import statistics
import sys
from itertools import count
from pathlib import Path

from aufnahmen import DATEINAME


def auswerten(ordner: Path) -> Path:
    zeilen = []
    for pfad in sorted(ordner.glob("*.json")):
        if not DATEINAME.fullmatch(pfad.name):
            continue
        wav = pfad.with_suffix(".wav")
        try:
            if not wav.is_file():
                raise ValueError("WAV fehlt")
            daten = json.loads(pfad.read_text(encoding="utf-8"))
            dauer, zeit = float(daten["dauer"]), float(daten["zeit"])
            text, weg = daten["text"], daten["weg"]
            if not all(math.isfinite(x) and x >= 0 for x in (dauer, zeit)):
                raise ValueError("Ungültige Zeitangabe")
            if not isinstance(text, str) or not isinstance(weg, str):
                raise ValueError("Ungültiger Text oder Weg")
        except (OSError, ValueError, KeyError, TypeError) as fehler:
            print(f"Überspringe {pfad.name}: {fehler}", file=sys.stderr)
            continue
        markierung = "leer" if not text.strip() else "kurz" if dauer < 1 else ""
        zeilen.append((wav.name, dauer, text, weg, zeit, markierung, ""))

    # Bereits eingetragene Korrekturen bei erneuter Auswertung erhalten.
    for nummer in count(1):
        ziel = ordner / f"testsatz-{nummer}.aufnahmen.csv"
        try:
            with ziel.open("x", encoding="utf-8", newline="") as datei:
                writer = csv.writer(datei)
                writer.writerow(("datei", "dauer", "text", "weg", "zeit", "markierung", "richtig"))
                writer.writerows(zeilen)
            break
        except FileExistsError:
            continue

    print(f"Anzahl: {len(zeilen)}")
    print(f"Gesamtdauer: {sum(z[1] for z in zeilen):.2f} s")
    median = f"{statistics.median(z[4] for z in zeilen):.3f} s" if zeilen else "–"
    print(f"Median der Erkennungszeit: {median}")
    print(f"CSV: {ziel}")
    return ziel


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ordner", type=Path)
    args = parser.parse_args()
    if not args.ordner.is_dir():
        parser.error("Aufnahmeordner nicht gefunden")
    auswerten(args.ordner)
