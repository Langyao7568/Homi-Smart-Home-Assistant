"""Erweitert das v6-Training um Rufe und Befehlsteile der Tablet-Aufnahmen."""

import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aktivierungswort.v6 import daten_training_v6 as v6
from aktivierungswort.v7.zuordnung import DATEN, SPRECHER, ZUORDNUNG, lese_zuordnung


def pruefe_rolle(pfad, aufnahmen, sprecher, ordner):
    kennung, _, nr = pfad.stem.rpartition("_")
    quelle = aufnahmen.get(kennung)
    klasse = ordner.removeprefix("test_")
    if (not quelle or quelle.sprecher != sprecher or not nr.isdecimal() or int(nr) < 1
            or quelle.ziel(klasse) != ordner or (klasse == "negativ" and quelle.art != "befehl")
            or pfad.is_symlink()):
        raise ValueError(f"Herkunft oder Rolle stimmt nicht mit zuordnung.json überein: {pfad}")
    return int(nr)


def zusammenstellung(daten_v5, daten_v6, daten_v7, zuordnung):
    aufnahmen, _ = lese_zuordnung(zuordnung)
    training, messung, mengen = v6.zusammenstellung(daten_v5, daten_v6)
    # Auch in ältere Trainingsordner verschobene Tablet-Clips erkennen.
    for eintrag in training:
        ursprung = aufnahmen.get(eintrag.quelle.stem.rpartition("_")[0])
        if ursprung and ursprung.rolle == "test":
            raise ValueError(f"Tablet-Clip mit Rolle test im Training: {eintrag.quelle}")
    for s in SPRECHER:
        echt = daten_v7 / s / "echt"
        for ordner in ("positiv", "negativ", "test_positiv", "test_negativ"):
            gruppe = f"v7/{s}/echt/{ordner}"
            if ordner == "test_positiv":
                # Manche Befehlsaufnahmen enthalten keinen einzigen vorangestellten Ruf.
                pfade = v6.wavs(echt / ordner, rekursiv=True)
                messung[gruppe] = []
            else:
                pfade = v6.pflicht_wavs(echt / ordner, rekursiv=ordner.startswith("test_"))
            for pfad in pfade:
                nr = pruefe_rolle(pfad, aufnahmen, s, ordner)
                if ordner.startswith("test_"):
                    messung.setdefault(gruppe, []).append(pfad)
                    continue
                heldout = nr % 10 == 3
                positiv = ordner == "positiv"
                klasse = "positive" if positiv else "negative"
                praefix = f"v7e{s[-1]}_" if positiv else f"v7e{s[-1]}n_"
                training.append(v6.Trainingsdatei(pfad, praefix + pfad.name, klasse, heldout))
                mengen[gruppe] += 1
                if positiv:
                    for i in range(1, 6):
                        name = f"{praefix}fern{i}_{pfad.name}"
                        training.append(v6.Trainingsdatei(pfad, name, klasse, heldout, fernfeld=True))

    if not any(messung[f"v7/{s}/echt/test_positiv"] for s in SPRECHER):
        raise ValueError("Keine Tablet-Testrufe für die Abnahme")
    raster = daten_v7 / "messung"
    if raster.exists():
        messung["v7/messung"] = v6.wavs(raster, rekursiv=True)
    v6.pruefe_namen(training)
    return training, messung, mengen


def main(argv=None):
    parser = v6.argumente(__doc__)
    parser.add_argument("--v7-daten", type=Path, default=DATEN)
    parser.add_argument("--zuordnung", type=Path, default=ZUORDNUNG)
    v6.ausfuehren(parser, argv, lambda a: zusammenstellung(a.v5_daten, a.v6_daten, a.v7_daten, a.zuordnung))


if __name__ == "__main__":
    main()
