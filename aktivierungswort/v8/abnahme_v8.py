"""Vergleicht v6 bis v8 auf den unveränderten Messmengen von v7."""

import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aktivierungswort.v6 import abnahme_v6 as v6
from aktivierungswort.v7 import abnahme_v7 as v7
from aktivierungswort.v7.zuordnung import SPRECHER

HIER = Path(__file__).resolve().parent
MODELLE = ("v6", "v7", "v8")


def waehle_cutoff(alt, neu):
    grenze = alt["nachrichten"].pro_stunde(v6.CUTOFFS.index(0.97))
    for i, cutoff in enumerate(v6.CUTOFFS):
        if neu["dinner"].ausloesungen[i] == 0 and neu["nachrichten"].pro_stunde(i) <= grenze:
            return cutoff
    return None


def bericht(ergebnisse, wahl, *, regel_erfuellt=True):
    cutoffs = dict.fromkeys((0.97, 0.98, 0.99, wahl))
    zeilen = [(f"{m} @ {c:.2f}", ergebnisse[m], c) for c in cutoffs for m in MODELLE]
    gruppen = {s: (s,) for s in SPRECHER} | {"gesamt": SPRECHER}
    text = ["# Abnahme „Hey Homi“ v8", "",
            f"Gewählter Cutoff für v8 ist {wahl:.2f}." if regel_erfuellt else
            f"**Regel nicht erfüllt, Rückfall-Cutoff {wahl:.2f}**", "",
            "| Modell @ Cutoff | Tablet trocken | Tablet im Raster | v5 test_negativ | dinner_party_eval | "
            "Harte Gegenbeispiele v6 |", "|---|---|---|---|---|---|"]
    for m, c in (("v6", 0.99), ("v7", 0.99), ("v8", wahl)):
        e = ergebnisse[m]
        marke = " (gewählt)" if m == "v8" else ""
        hart = v6.prozent(v7.clipwerte(e, SPRECHER, "echt_hart"), c)
        text.append(f"| {m} @ {c:.2f}{marke} | {v7.rufe(e, SPRECHER, c)} | {v7.kontrolle(e, c)} | {hart} |")
    text += ["", "Gewählt wird der kleinste Cutoff von 0.80 bis 0.99 in Hundertsteln mit null Fehlstarts "
             "auf dinner_party_eval und höchstens so vielen FA/h auf v5 test_negativ wie v6 @ 0.97.",
             "Im Raster zählt jede Raumvariante als eine Probe. Alle Bedingungen verwenden dieselben Rufe.", "",
             "## Tablet-Aufnahmen v7", "",
             "| Gruppe | Modell @ Cutoff | Treffer trocken | Treffer im Raster | Befehlsteile mit Auslösung |",
             "|---|---|---|---|---|"]
    for name, sprecher in gruppen.items():
        for modell, e, c in zeilen:
            befehle = v7.clipwerte(e, sprecher, "befehle")
            zahl = sum(w > c for w in befehle)
            text.append(f"| {name} | {modell} | {v7.rufe(e, sprecher, c)} | {zahl} (n={len(befehle)}) |")

    text += ["", "## Bisherige Messmengen v6", "",
             "| Gruppe | Modell @ Cutoff | Echte Rufe trocken | Echte Rufe im Raster | Harte Gegenbeispiele | "
             "Normale Sprache | Klon-Rufe | Harte Klon-Clips |", "|---|---|---|---|---|---|---|---|"]
    for name, sprecher in gruppen.items():
        for modell, e, c in zeilen:
            trocken, hart, klon, klon_hart = [
                v6.prozent(v7.clipwerte(e, sprecher, typ), c)
                for typ in ("echt_positiv", "echt_hart", "klon_positiv", "klon_hart")
            ]
            raum = v6.prozent(v7.rasterwerte(e, sprecher), c)
            text.append(f"| {name} | {modell} | {trocken} | {raum} | {hart} | "
                        f"{v7.dauerwerte(e, sprecher, c)} | {klon} | {klon_hart} |")

    text += ["", "## Fehlauslösungen und v5-Synthetiktests", "",
             "| Modell @ Cutoff | v5 test_negativ | dinner_party_eval | Treffer im Raster | "
             "Treffer trocken | Harte Clips mit Auslösung |", "|---|---|---|---|---|---|"]
    for modell, e, c in zeilen:
        mengen = (v7.rasterwerte(e, ["v5"]), e.clips["v5"]["trocken"], e.clips["v5"]["hart"])
        text.append(f"| {modell} | {v7.kontrolle(e, c)} | " + " | ".join(v6.prozent(x, c) for x in mengen) + " |")

    for titel, praefix in (("Tablet v7", "tablet_"), ("Echte Rufe v6", "")):
        text += ["", f"## {titel} nach Raumbedingung", "",
                 "| Gruppe | Abstand · Pegel · Hintergrund | " + " | ".join(m for m, _, _ in zeilen) + " |",
                 "|---|---|" + "---|" * len(zeilen)]
        for name, sprecher in gruppen.items():
            for bedingung in sorted(ergebnisse["v6"].raster[praefix + SPRECHER[0]]):
                werte = [v6.prozent(v6.clips_vereinigen(e.raster[praefix + s][bedingung]
                                                        for s in sprecher), c) for _, e, c in zeilen]
                text.append(f"| {name} | {bedingung.replace('_', ' · ')} | " + " | ".join(werte) + " |")
    return "\n".join(text) + "\n"


def tablet_messung(arbeit, v5, daten, clips, raster):
    rufe = {s: v6.wav_dateien(daten / s / "echt/test_positiv", leer_erlaubt=True) for s in SPRECHER}
    if not any(rufe.values()):
        raise ValueError("Keine Tablet-Testrufe für die Abnahme")
    neu = v6.echtes_raster(arbeit, v5, HIER / "daten_v8", rufe)
    for s in SPRECHER:
        clips[s]["tablet"] = rufe[s]
        clips[s]["befehle"] = v6.wav_dateien(daten / s / "echt/test_negativ")
        raster[f"tablet_{s}"] = neu[s]


def main(argv=None):
    v6.ausfuehren(MODELLE, HIER / "ABNAHME_v8.md", bericht, waehle_cutoff,
                 referenz="v6", zusatz=tablet_messung, raster_ziel=HIER / "daten_v8", argv=argv)


if __name__ == "__main__":
    main()
