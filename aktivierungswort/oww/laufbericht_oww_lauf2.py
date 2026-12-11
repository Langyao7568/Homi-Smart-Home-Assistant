"""Erstellt den Abnahmebericht für openWakeWord-Lauf 2."""

import argparse
from pathlib import Path

if __package__:
    from . import abnahme_oww as abnahme
    from .laufbericht_oww import datenbericht
else:
    import abnahme_oww as abnahme
    from laufbericht_oww import datenbericht


def trainingsbericht(daten, training, pruefung):
    v = training["validierung"]
    checkpoint = v["ausgewaehlter_checkpoint"]
    onnx = pruefung["onnx"]
    zielstatus = "erreicht" if v["ziel_erreicht"] else "verfehlt"
    phasen = training["phasen"]
    schritte = " + ".join(str(phase["schritte"]) for phase in phasen)
    max_gewichte = ", ".join(str(phase["max_negative_weight"]) for phase in phasen)
    acav, deutsch, positiv = training["batchgroessen"]
    return [
        "## Training",
        "",
        "Der Trainingspfad von openWakeWord v0.6.0 verwendet einen PyTorch-DNN mit 32 Einheiten "
        "und einem zusätzlichen Block. Die 16 × 96 Embedding-Merkmale stammen aus den "
        "Standardmodellen v0.5.1. Die Adam-Lernrate folgt einer Aufwärm-, Halte- und Cosinusphase. "
        "Das Training berechnet die gewichtete binäre Kreuzentropie für schwierige Beispiele.",
        "Die Portierung beschränkt sich auf die Klassifikation bereits berechneter Merkmale. "
        "Kleine Gruppen schwieriger Beispiele sammeln ihre Gradienten bis zum nächsten Optimierungsschritt. "
        "[Trainingscode](https://github.com/dscripka/openWakeWord/blob/v0.6.0/openwakeword/train.py) · "
        "[Konfiguration](https://github.com/dscripka/openWakeWord/blob/v0.6.0/examples/custom_model.yml)",
        "",
        "Die Merkmalsaufbereitung aus Lauf 1 ersetzt die Piper-Generierung und bringt die deutschen "
        "Negativbeispiele ein. Die ACAV100M-Merkmale werden zyklisch aus der "
        "vorhandenen Datei gelesen, damit der Hauptlauf alle Fenster mit begrenztem "
        "Arbeitsspeicher nutzen kann.",
        f"Die Trainingsphasen umfassen {schritte} Schritte mit {acav} ACAV100M-Negativen, "
        f"{deutsch} deutschen Negativen und {positiv} Positiven pro Batch. Das Negativgewicht "
        f"steigt je Phase ab 1 auf die Obergrenzen {max_gewichte}. Die nächste Obergrenze "
        "verdoppelt sich, wenn selbst die beste Rate der vorherigen Phase das Ziel verfehlt.",
        "",
        *datenbericht(daten),
        "",
        f"{training['schritte']} Trainingsschritte nutzten "
        f"{training['acav_genutzte_fenster']} von {training['acav_verfuegbare_fenster']} "
        "verfügbaren ACAV100M-Merkmalsfenstern.",
        "",
        "### Offizielles openWakeWord-Validierungsset",
        "",
        f"Die ausgewertete Menge umfasst {v['stunden']:.3f} h und {v['merkmalsrahmen']} Merkmalsrahmen. "
        f"Die Checkpoint-Auswahl wertet {v['bewertete_fenster']} Fenster in Teilmengen aus. "
        f"Sie zählt Fenster mit einem Score ab {v['checkpoint_schwelle']:.2f} und teilt die Zahl "
        f"durch die tatsächliche Dauer. Das Ziel von höchstens "
        f"{v['ziel_fehlstarts_pro_stunde']:.2f} Fehlauslösungen pro Stunde wurde {zielstatus}.",
        "Unter Checkpoints, die das Ziel erreichen, entscheidet der Recall auf den vorhandenen "
        "Trainingspositiven. Bei verfehltem Ziel entscheidet die geringste Fehlerrate. "
        "Der Export übernimmt einen einzelnen Checkpoint, damit die gemessene Rate diesem "
        "Modell zugeordnet bleibt.",
        f"Der exportierte Checkpoint aus Schritt {checkpoint['schritt']} erzielte "
        f"{checkpoint['fehlstarts_pro_stunde']:.2f} Fehlauslösungen pro Stunde "
        f"({checkpoint['fehlfenster']} Fehlfenster) und "
        f"{checkpoint['recall']:.1%} Recall auf den Trainingspositiven.",
        "",
        "### Export",
        "",
        f"- Der ONNX-Export (Opset 13) lud mit `openwakeword.Model` und verarbeitete {onnx['bloecke']} WAV-Blöcke "
        f"(höchster Score {onnx['max_score']:.4f}).",
    ]


def treffer_alt(erg, i, clip_indices):
    return sum(erg["clip_maxima"][index] > erg["schwellen"][i] for index in clip_indices)


def schwellenwahl(oww, v2, clip_indices):
    # Alle Modelle teilen die Spurdauer. Der Vergleich der Ereigniszahlen
    # entspricht damit dem Vergleich der ungerundeten Raten.
    v2_dinner = v2["spur_ereignisse"]["dinner_party"][0]
    v2_treffer = treffer_alt(v2, 0, clip_indices)
    kandidaten = []
    for i, fehlstarts in enumerate(oww["spur_ereignisse"]["dinner_party"]):
        treffer = treffer_alt(oww, i, clip_indices)
        if fehlstarts <= v2_dinner and treffer >= v2_treffer:
            kandidaten.append((-treffer, fehlstarts, i))
    return min(kandidaten)[-1] if kandidaten else None


def messbericht(manifest, cache_id, v2, v5, oww, lauf1):
    if [v2["modell"], v5["modell"], oww["modell"]] != ["v2", "v5", "openWakeWord"]:
        raise ValueError("Erwartet die Messergebnisse für v2, v5 und openWakeWord-Lauf 2")
    if oww["schwellen"] != list(abnahme.OWW_SCHWELLEN):
        raise ValueError("Für Lauf 2 fehlt die vollständige Schwellenkurve bis 0.99")
    for erg in (v2, v5):
        if erg["schwellen"] != [abnahme.MWW_SCHWELLEN[erg["modell"]]]:
            raise ValueError(f"Unerwartete Messschwelle für {erg['modell']}")
    ergebnisse = [v2, v5, oww]
    if lauf1 is not None:
        if lauf1["modell"] != "openWakeWord" or 0.95 not in lauf1["schwellen"]:
            raise ValueError("Für den Vergleich fehlt das Messergebnis Lauf 1 @ 0.95")
        ergebnisse.append(lauf1)
    elif not manifest["kurz"]:
        raise ValueError("Der Hauptlauf benötigt das Vergleichsergebnis Lauf 1 @ 0.95")
    for erg in ergebnisse:
        if erg["cache_id"] != cache_id or len(erg["clip_maxima"]) != len(manifest["clips"]):
            raise ValueError("Messergebnis gehört zu einem anderen WAV-Cache")
        if any(len(erg["spur_ereignisse"][spur]) != len(erg["schwellen"]) for spur in abnahme.SPUREN):
            raise ValueError(f"Unvollständige Messreihe für {erg['modell']}")

    gruppen = {gruppe: [] for gruppe in abnahme.CLIPSPALTEN}
    for index, clip in enumerate(manifest["clips"]):
        gruppen[clip["gruppe"]].append(index)
        if clip.get("bedingung", "").endswith("_tv"):
            gruppen["tv"].append(index)
    stunden = {
        spur: sum(e["samples"] for e in manifest["spuren"] if e["gruppe"] == spur) / abnahme.RATE / 3600
        for spur in abnahme.SPUREN
    }
    alte_clips = gruppen["alt_positiv"]
    wahl = schwellenwahl(oww, v2, alte_clips)
    spalten = [*abnahme.CLIPSPALTEN.values(), *(f"{spur} Fehl/h (n)" for spur in abnahme.SPUREN)]
    kopf = "| Modell @ Schwelle | " + " | ".join(spalten) + " |"
    trennzeile = "|" + "---|" * (len(spalten) + 1)
    zeilen = [
        "## Gemeinsame Messergebnisse",
        "",
        "Spurdauern " + ", ".join(f"{spur} {stunden[spur] * 60:.2f} min" for spur in abnahme.SPUREN) + ".",
        "Fehlauslösungen pro Stunde beziehen sich auf die tatsächliche WAV-Dauer. "
        "Die Ereigniszahlen stehen in Klammern.",
        "",
        kopf,
        trennzeile,
        abnahme.zeile(v2, 0, gruppen, stunden, "v2 @ "),
        abnahme.zeile(v5, 0, gruppen, stunden, "v5 @ "),
    ]
    if lauf1 is not None:
        zeilen.append(abnahme.zeile(lauf1, lauf1["schwellen"].index(0.95), gruppen, stunden, "Lauf 1 @ "))
    if wahl is not None:
        zeilen.append(abnahme.zeile(oww, wahl, gruppen, stunden, "Lauf 2 @ "))

    zeilen.extend([
        "",
        "## Abbruchkriterium für den Tablet-Test",
        "",
        "Eine Schwelle erfüllt das Kriterium, wenn ihre Rate auf dinner_party höchstens "
        "der Rate von v2 @ 0.98 entspricht und ihre Trefferzahl auf der alten Menge mindestens "
        "so hoch ist wie bei v2 @ 0.98.",
        f"v2 @ 0.98 erreichte {treffer_alt(v2, 0, alte_clips)} von {len(alte_clips)} Treffern "
        f"auf der alten Menge und {abnahme.spurwert(v2, 0, 'dinner_party', stunden)} "
        "Fehlauslösungen pro Stunde (Ereignisse) auf dinner_party.",
        "",
    ])
    if wahl is None:
        zeilen.append("Für Lauf 2 lautet das Ergebnis „keine Schwelle erfüllt das Kriterium“.")
    else:
        zeilen.append(
            f"Die beste Schwelle für Lauf 2 ist **{oww['schwellen'][wahl]:.2f}**. "
            "Die Auswahl bevorzugt mehr Treffer auf der alten Menge, dann weniger Fehlauslösungen "
            "auf dinner_party und bei erneutem Gleichstand die niedrigere Schwelle."
        )
    zeilen.extend([
        "",
        "## openWakeWord-Schwellenkurve",
        "",
        kopf.replace("Modell @ Schwelle", "Schwelle"),
        trennzeile,
        *(abnahme.zeile(oww, i, gruppen, stunden, "") for i in range(len(oww["schwellen"]))),
        "",
        "## Messverfahren und Grenzen",
        "",
        "- Die alte Menge enthält einmalig mit festen Seeds augmentierte WAVs. Dafür kommen "
        "zurückgehaltene Raumimpulse und Hintergrunddateien zum Einsatz. Die neue Menge "
        "enthält trockene Rufe, 18 Rasterbedingungen und ähnliche Sätze. TV bezeichnet die "
        "Rasterbedingungen mit Fernseh-/Nachrichtensprache.",
        "- Alle verglichenen Modelle bekommen dieselben Mono-PCM-Daten bei 16 kHz. Die Einzelclips "
        "haben je 0,5 s Stille am Anfang und Ende. Die Geräuschspuren laufen fortlaufend je Datei.",
        "- microWakeWord verwendet fünf Prognosen pro gleitendem Mittel und 25 Schritte Cooldown "
        "bei 30 ms pro Schritt. openWakeWord verwendet 80-ms-Blöcke und zwei Sekunden Cooldown. "
        "Den letzten angebrochenen Block füllt openWakeWord mit Nullen auf.",
        "- dinner_party verwendet das DiPCo-Rohmaterial (U1/CH1). Das offizielle openWakeWord-"
        "Validierungsset enthält ebenfalls DiPCo und beeinflusst die Checkpoint-Auswahl. "
        "Die Checkpoint-Auswahl und die Abnahme teilen damit die Datenquelle.",
        "- Die Testclips sind synthetisch oder augmentiert und teilen Teile der Erzeugung mit "
        "dem Training. Echte Tablet-Aufnahmen fehlen. Der Ordner `echt/roh` ist leer (siehe #64).",
        "- Die Zuordnung der Empfindlichkeitsstufen der App zu numerischen Schwellen bleibt unbestätigt.",
        "",
        "## Empfehlung (Claude)",
        "",
        "<!-- Empfehlung nach Prüfung der Messung ergänzen. -->",
        "",
    ])
    return zeilen


def bericht(args):
    manifest, cache_id = abnahme.lies_manifest(args.cache)
    v2, v5 = abnahme.lese_json(args.mww)
    (oww,) = abnahme.lese_json(args.oww)
    lauf1 = None
    if args.lauf1 is not None:
        (lauf1,) = abnahme.lese_json(args.lauf1)
    titel = "# Abnahme „Hey Homi“ · Lauf 2"
    zeilen = [titel + (" · Kurzlauf" if manifest["kurz"] else ""), ""]
    if manifest["kurz"]:
        zeilen.extend(["Je zwei Clips pro Gruppe und Rasterbedingung sowie bis zu zwölf Sekunden pro Spur. "
                       "Die Werte belegen den Ablauf mit einer Stichprobe.", ""])
    zeilen.extend(trainingsbericht(abnahme.lese_json(args.daten), abnahme.lese_json(args.modelle / "train.json"),
                                   abnahme.lese_json(args.modelle / "pruefung.json")))
    zeilen.append("")
    zeilen.extend(messbericht(manifest, cache_id, v2, v5, oww, lauf1))
    abnahme.atomar_schreiben(args.aus, "\n".join(zeilen))
    print(f"Abnahmetabelle geschrieben: {args.aus.name}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("cache", "mww", "oww", "daten", "modelle", "aus"):
        parser.add_argument(f"--{argument}", required=True, type=Path)
    parser.add_argument("--lauf1", type=Path, help="Lauf-1-Messergebnis für denselben WAV-Cache")
    try:
        bericht(parser.parse_args())
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Fehler im Lauf-2-Bericht: {exc}\n")


if __name__ == "__main__":
    main()
