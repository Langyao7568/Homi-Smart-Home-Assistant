"""Prüft die vorhandenen v7-Daten und bereitet ausschließlich hart_v7 neu vor."""

import argparse
import math
import os
import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aktivierungswort.v6 import daten_training_v6 as v6
from aktivierungswort.v6.abnahme_v6 import schreibe_atomar
from aktivierungswort.v7 import daten_training_v7 as v7
from aktivierungswort.v8 import mining_v7 as mining
from aktivierungswort.v8.fehlstarts_v7 import DINNER

HIER = Path(__file__).resolve().parent


def pruefe_wavs(arbeit, daten_v5, daten_v6, daten_v7, zuordnung):
    training, messung, mengen = v7.zusammenstellung(daten_v5, daten_v6, daten_v7, zuordnung)
    v6.melde_mengen(training, messung, mengen)
    train_hashes, mess_hashes = v6.pruefe_testtrennung(training, messung)
    v6.pruefe_ausgabe(arbeit / "v7s/daten", training, train_hashes, mess_hashes)
    # merkmale.py verlinkt nur die nicht zurückgehaltenen WAVs in den Trainingssplit.
    links = arbeit / "v7s/clips/negative/train"
    if links.exists():
        erwartet = {e.name for e in training if e.klasse == "negative" and not e.heldout}
        if {p.name for p in links.glob("*.wav")} != erwartet:
            raise ValueError("Abweichende Trainingsliste in v7s/clips/negative/train")
        for name in erwartet:
            if (links / name).resolve(strict=True) != arbeit / "v7s/daten/negative" / name:
                raise ValueError(f"Unzulässige v7-Trainingsquelle: {name}")

    # Bei der alten Basismenge können die ursprünglichen WAVs schon fehlen.
    basis = arbeit / "clips/negative/train"
    geprueft = 0
    for pfad in basis.glob("*.wav"):
        quelle = pfad.resolve()
        if {"test_negativ", "test_positiv", "test_hart", "test_fern", "dinner_party_eval"} & set(quelle.parts):
            raise ValueError(f"Unzulässige WAV-Quelle: {quelle}")
        if quelle.is_file():
            v6.pruefe_hash(quelle, v6.sha256(quelle), mess_hashes)
            geprueft += 1
    print(f"SHA-256-Testtrennung bestanden ({len(train_hashes)} Trainingsquellen, "
          f"WAVs aus v7s einschließlich Fernfeld, {geprueft} verfügbare Basisnegative).", flush=True)


def pruefe_konfiguration(arbeit):
    import yaml

    gewicht = float(os.environ.get("HART_GEWICHT", "8.0"))
    if not math.isfinite(gewicht) or gewicht <= 0:
        raise ValueError("HART_GEWICHT muss eine positive endliche Zahl sein")
    anteil = float(os.environ.get("HART_NEGATIV_ANTEIL", "0.5"))
    if not 0 <= anteil <= 1:
        raise ValueError("HART_NEGATIV_ANTEIL muss zwischen 0 und 1 liegen")
    modell = arbeit / "export_v7/hey_homi.tflite"
    if not modell.is_file() or not modell.stat().st_size:
        raise ValueError(f"v7-Modell fehlt: {modell}")
    config = arbeit / "trained_models/hey_homi_v7/training_config.yaml"
    if config.exists():
        daten = yaml.load(config.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        if (int(daten["spectrogram_length"]), int(daten["stride"]), int(daten["window_step_ms"])) != (
                mining.LAENGE, mining.STRIDE, 10):
            raise ValueError("Die v7-Trainingskonfiguration passt nicht zu v8")
    print(f"hart_v7: Gewicht {gewicht}, Eingabe {mining.LAENGE} × 40, maximal {mining.LIMIT} Clips, "
          f"davon höchstens {int(mining.LIMIT * anteil)} aus beiden features/negative.")
    return modell, anteil


def vorbereiten(args):
    from mmap_ninja.ragged import RaggedMmap

    arbeit = args.arbeit.resolve()
    modell, anteil = pruefe_konfiguration(arbeit)
    pruefe_wavs(arbeit, args.v5_daten, args.v6_daten, args.v7_daten, args.zuordnung)
    for positiv in ("features/positive", "v7s/features/positive"):
        mining.mmap_pfade(arbeit, positiv)
    quellen = mining.lade_quellen(arbeit)
    dinner = RaggedMmap(str(arbeit / DINNER))
    mining.pruefe_spuren(quellen, dinner)
    ziel = arbeit / "v8s/features/hart_v7"
    print(f"Trennprüfung der Trainingsquellen bestanden. dinner_party_eval ({len(dinner)} Spuren), "
          "v5 test_negativ und v7 echt/test_* bleiben ausgeschlossen.", flush=True)
    if args.trocken:
        if ziel.exists():
            mining.pruefe_hart(ziel, quellen, dinner)
        else:
            print("hart_v7 noch nicht vorhanden. Geprüft wurden die geplanten Quellen.")
        return

    alle, statistik = mining.funde_mit_cache(modell, quellen, arbeit / "v8s/mining_funde.json")
    funde, verworfen = mining.auswahl(alle, quellen, anteil)
    bericht = HIER / "MINING_v7.md"
    try:
        if funde:
            mining.speichern(ziel, funde, quellen, dinner)
    except mining.Ueberschneidung as fehler:
        schreibe_atomar(bericht, mining.bericht(statistik, funde, verworfen, anteil, fehler))
        raise
    schreibe_atomar(bericht, mining.bericht(statistik, funde, verworfen, anteil))
    if not funde:
        raise ValueError("Kein geeignetes Fenster ≥ 0.5, kein Training mit leerer Menge hart_v7")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arbeit", type=Path, default=Path(os.environ.get("ARBEIT", "/root/hey_homi")))
    parser.add_argument("--v5-daten", type=Path, default=v6.V5_DATEN)
    parser.add_argument("--v6-daten", type=Path, default=v6.V6_DATEN)
    parser.add_argument("--v7-daten", type=Path, default=v7.DATEN)
    parser.add_argument("--zuordnung", type=Path, default=v7.ZUORDNUNG)
    parser.add_argument("--trocken", action="store_true", default=os.environ.get("TROCKEN") == "1")
    try:
        vorbereiten(parser.parse_args(argv))
    except (OSError, RuntimeError, ValueError) as fehler:
        sys.stdout.flush()
        parser.exit(1, f"v8-Datenprüfung fehlgeschlagen: {fehler}\n")


if __name__ == "__main__":
    main()
