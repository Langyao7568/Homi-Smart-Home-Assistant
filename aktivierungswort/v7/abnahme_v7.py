"""Abnahme der Tablet-Rufe im Vergleich zu v2 und v6."""

import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aktivierungswort.v6 import abnahme_v6 as v6
from aktivierungswort.v7.zuordnung import HIER, SPRECHER

MODELLE = ("v2", "v6", "v7")
REFERENZ = 0.97


def waehle_cutoff(alt, neu):
    return v6.waehle_cutoff(alt, neu, referenz=REFERENZ)


def tablet_messung(arbeit, v5, daten, clips, raster):
    rufe = {s: v6.wav_dateien(daten / s / "echt" / "test_positiv", leer_erlaubt=True) for s in SPRECHER}
    if not any(rufe.values()):
        raise ValueError("Keine Tablet-Testrufe für die Abnahme")
    neu = v6.echtes_raster(arbeit, v5, daten, rufe)
    for s in SPRECHER:
        clips[s]["tablet"] = rufe[s]
        clips[s]["befehle"] = v6.wav_dateien(daten / s / "echt" / "test_negativ")
        raster[f"tablet_{s}"] = neu[s]


def clipwerte(e, sprecher, typ):
    return v6.clips_vereinigen(e.clips[s][typ] for s in sprecher)


def rasterwerte(e, sprecher, praefix=""):
    return v6.clips_vereinigen(werte for s in sprecher for werte in e.raster[praefix + s].values())


def rufe(e, sprecher, c):
    trocken = v6.prozent(clipwerte(e, sprecher, "tablet"), c)
    raum = v6.prozent(rasterwerte(e, sprecher, "tablet_"), c)
    return f"{trocken} | {raum}"


def dauerwerte(e, gruppen, c):
    messungen = [e.dauer[g] for g in gruppen]
    n = sum(m.n for m in messungen)
    h = sum(m.stunden for m in messungen)
    zahl = sum(m.ausloesungen[v6.CUTOFFS.index(c)] for m in messungen)
    return f"{zahl / h:.2f} FA/h ({zahl} in {h * 60:.2f} min, n={n})"


def kontrolle(e, c):
    return " | ".join(dauerwerte(e, [g], c) for g in ("nachrichten", "dinner"))


def bericht(ergebnisse, wahl, *, regel_erfuellt=True):
    cutoffs = dict.fromkeys((0.97, 0.98, 0.99, wahl))
    zeilen = [(m, c) for c in cutoffs for m in MODELLE]
    gruppen = {s: (s,) for s in SPRECHER} | {"gesamt": SPRECHER}
    text = ["# Abnahme „Hey Homi“ v7", "",
            f"Gewählter Cutoff für v7 ist {wahl:.2f}." if regel_erfuellt else
            f"**Regel nicht erfüllt, Rückfall-Cutoff {wahl:.2f}**", "",
            "| Modell @ Cutoff | Tablet trocken | Tablet im Raster | v5 test_negativ | dinner_party_eval | "
            "Harte Gegenbeispiele v6 |", "|---|---|---|---|---|---|"]
    kurz = [(m, c, "") for m in ("v6", "v7") for c in (0.97, 0.99)]
    for m, c, marke in [*kurz, ("v7", wahl, " (gewählt)")]:
        e = ergebnisse[m]
        hart = v6.prozent(clipwerte(e, SPRECHER, "echt_hart"), c)
        text.append(f"| {m} @ {c:.2f}{marke} | {rufe(e, SPRECHER, c)} | {kontrolle(e, c)} | {hart} |")
    text += ["", "Die App verwendet 0.97 für „Normal“ und 0.99 für „Niedrig“. Gewählt wird die kleinste "
             "Schwelle von 0.80 bis 0.99 in Hundertsteln, die auf beiden Dauermengen jeweils höchstens "
             "so viele FA/h wie v6 @ 0.97 ergibt.", "",
             "Im Raster zählt jede Raumvariante als eine Probe. Alle Bedingungen verwenden dieselben Rufe.", "",
             "## Tablet-Aufnahmen v7", "",
             "| Gruppe | Modell @ Cutoff | Treffer trocken | Treffer im Raster | Befehlsteile mit Auslösung |",
             "|---|---|---|---|---|"]
    for name, sprecher in gruppen.items():
        for m, c in zeilen:
            e = ergebnisse[m]
            befehle = clipwerte(e, sprecher, "befehle")
            zahl = sum(w > c for w in befehle)
            text.append(f"| {name} | {m} @ {c:.2f} | {rufe(e, sprecher, c)} | {zahl} (n={len(befehle)}) |")

    text += ["", "## Bisherige Messmengen v6", "",
             "| Gruppe | Modell @ Cutoff | Echte Rufe trocken | Echte Rufe im Raster | Harte Gegenbeispiele | "
             "Normale Sprache | Klon-Rufe | Harte Klon-Clips |", "|---|---|---|---|---|---|---|---|"]
    for name, sprecher in gruppen.items():
        for m, c in zeilen:
            e = ergebnisse[m]
            trocken, hart, klon, klon_hart = [
                v6.prozent(clipwerte(e, sprecher, typ), c)
                for typ in ("echt_positiv", "echt_hart", "klon_positiv", "klon_hart")
            ]
            raum = v6.prozent(rasterwerte(e, sprecher), c)
            text.append(f"| {name} | {m} @ {c:.2f} | {trocken} | {raum} | {hart} | "
                        f"{dauerwerte(e, sprecher, c)} | {klon} | {klon_hart} |")

    text += ["", "## Fehlauslösungen und v5-Synthetiktests", "",
             "| Modell @ Cutoff | v5 test_negativ | dinner_party_eval | Treffer im Raster | "
             "Treffer trocken | Harte Clips mit Auslösung |", "|---|---|---|---|---|---|"]
    for m, c in zeilen:
        e = ergebnisse[m]
        mengen = (rasterwerte(e, ["v5"]), e.clips["v5"]["trocken"], e.clips["v5"]["hart"])
        text.append(f"| {m} @ {c:.2f} | {kontrolle(e, c)} | " + " | ".join(v6.prozent(x, c) for x in mengen) + " |")

    for titel, praefix in (("Tablet v7", "tablet_"), ("Echte Rufe v6", "")):
        text += ["", f"## {titel} nach Raumbedingung", "",
                 "| Gruppe | Abstand · Pegel · Hintergrund | " + " | ".join(f"{m} @ {c:.2f}" for m, c in zeilen) + " |",
                 "|---|---|" + "---|" * len(zeilen)]
        for name, sprecher in gruppen.items():
            for bedingung in sorted(ergebnisse["v2"].raster[praefix + SPRECHER[0]]):
                werte = [v6.prozent(v6.clips_vereinigen(ergebnisse[m].raster[praefix + s][bedingung]
                                                        for s in sprecher), c) for m, c in zeilen]
                text.append(f"| {name} | {bedingung.replace('_', ' · ')} | " + " | ".join(werte) + " |")
    return "\n".join(text) + "\n"


def main(argv=None):
    v6.ausfuehren(MODELLE, HIER / "ABNAHME_v7.md", bericht, waehle_cutoff,
                 referenz="v6", zusatz=tablet_messung, argv=argv)


if __name__ == "__main__":
    main()
