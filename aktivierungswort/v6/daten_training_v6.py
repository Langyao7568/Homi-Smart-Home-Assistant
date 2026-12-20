"""Stellt lokale Trainings-WAVs für v6 zusammen und prüft die Trennung zur Abnahme."""

import argparse
import hashlib
import os
import random
import re
import shutil
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

HIER = Path(__file__).resolve().parent
V5_DATEN = HIER.parent / "v5" / "daten_v5" / "daten"
V6_DATEN = HIER / "daten_v6"
V5_HELDOUT = re.compile(r"v5[sn]_[0-9]{2}3_|^homi_piper_[0-9]{3}0")
KLON_NUMMER = re.compile(r"_r[0-9]+_([0-9]+)(?:_b)?$")
SPRECHER = ("sprecher_a", "sprecher_b")
KLASSEN = ("positive", "negative")


@dataclass(frozen=True)
class Trainingsdatei:
    quelle: Path
    name: str
    klasse: str
    heldout: bool
    fernfeld: bool = False


def wavs(ordner, *, rekursiv=False):
    if not ordner.is_dir():
        raise ValueError(f"Datenordner fehlt: {ordner}")
    pfade = ordner.rglob("*") if rekursiv else ordner.iterdir()
    return sorted(p for p in pfade if p.suffix.lower() == ".wav" and p.is_file())


def pflicht_wavs(ordner, *, rekursiv=False):
    dateien = wavs(ordner, rekursiv=rekursiv)
    if not dateien:
        raise ValueError(f"Keine WAV-Dateien in {ordner}")
    return dateien


def zusammenstellung(v5, v6):
    training = []
    messung = {}
    mengen = Counter()

    def aufnehmen(ordner, gruppe, klasse, praefix, fernfeld=False):
        for pfad in pflicht_wavs(ordner):
            nr = KLON_NUMMER.search(pfad.stem) if ordner.parent.name == "daten" else None
            heldout = bool(V5_HELDOUT.search(pfad.name)) if praefix.startswith("v5") else bool(nr and int(nr[1]) % 10 == 3)
            name = f"{praefix}{pfad.stem}.wav"
            training.append(Trainingsdatei(pfad, name, klasse, heldout))
            mengen[gruppe] += 1
            if fernfeld:
                training.append(Trainingsdatei(pfad, f"fern_{name}", klasse, heldout, fernfeld=True))

    for ordner, klasse, praefix in (("positiv", "positive", "v5p_"), ("positiv_fern", "positive", "v5pf_"),
                                    ("negativ", "negative", "v5n_"), ("negativ_homi", "negative", "v5nh_")):
        aufnehmen(v5 / ordner, f"v5/{ordner}", klasse, praefix)

    for ordner in ("test_fern", "test_positiv", "test_hart", "test_negativ"):
        messung[f"v5/{ordner}"] = pflicht_wavs(v5 / ordner, rekursiv=True)
    for ordner in sorted(v5.glob("test_*")):
        gruppe = f"v5/{ordner.name}"
        if ordner.is_dir() and gruppe not in messung:
            messung[gruppe] = wavs(ordner, rekursiv=True)
        elif ordner.suffix.lower() == ".wav" and ordner.is_file():
            messung[gruppe] = [ordner]

    for sprecher in SPRECHER:
        kuerzel = sprecher[-1]
        daten, echt = v6 / sprecher / "daten", v6 / sprecher / "echt"
        aufnehmen(daten / "positiv", f"{sprecher}/daten/positiv", "positive", f"v6{kuerzel}_", fernfeld=True)
        aufnehmen(echt / "positiv", f"{sprecher}/echt/positiv", "positive", f"v6e{kuerzel}_", fernfeld=True)
        aufnehmen(daten / "negativ", f"{sprecher}/daten/negativ", "negative", f"v6{kuerzel}n_")
        for quelle, ordner in (("echt", "test_positiv"), ("echt", "negativ_hart"), ("echt", "negativ"),
                               ("daten", "test_positiv"), ("daten", "test_hart")):
            messung[f"{sprecher}/{quelle}/{ordner}"] = pflicht_wavs(v6 / sprecher / quelle / ordner, rekursiv=True)

    raster = v6 / "messung"
    if raster.exists():
        messung["v6/messung"] = wavs(raster, rekursiv=True)

    pruefe_namen(training)
    return training, messung, mengen


def pruefe_namen(training):
    namen = {}
    for eintrag in training:
        schluessel = eintrag.name.casefold()
        if schluessel in namen:
            raise ValueError(f"Dateinamen-Kollision für {eintrag.name}: {namen[schluessel]} und {eintrag.quelle}")
        namen[schluessel] = eintrag.quelle


def sha256(pfad):
    sha = hashlib.sha256()
    with pfad.open("rb") as datei:
        for block in iter(lambda: datei.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def pruefe_hash(pfad, digest, mess_hashes):
    if digest in mess_hashes:
        raise ValueError(f"SHA-256-Überschneidung zwischen Training und Messung: {pfad} und {mess_hashes[digest]}")


def pruefe_testtrennung(training, messung):
    mess_hashes = {sha256(p): p for gruppe in messung.values() for p in gruppe}
    train_hashes = {}
    for eintrag in training:
        pfad = eintrag.quelle
        if pfad not in train_hashes:
            train_hashes[pfad] = sha256(pfad)
            pruefe_hash(pfad, train_hashes[pfad], mess_hashes)
    return train_hashes, mess_hashes


def raumaufteilung(arbeit):
    rirs = pflicht_wavs(arbeit / "mit_rirs")
    random.Random(55).shuffle(rirs)
    if len(rirs) <= 230:
        raise ValueError("MIT-RIRs für Training und Abnahme fehlen (mindestens 231 WAVs erforderlich).")
    return rirs[:230], rirs[230:]


def musikaufteilung(arbeit):
    musik = pflicht_wavs(arbeit / "fma_16k")
    if len(musik) <= 5:
        raise ValueError("FMA-Hintergründe für Training und Abnahme fehlen (mindestens 6 WAVs erforderlich).")
    test = musik[:40][-5:]
    return [p for p in musik if p not in test], test


def bereitstelle_links(ziel, quellen, vorhanden):
    links = {p.name: p for p in quellen}
    if ziel.exists() or vorhanden:
        if (not ziel.is_dir() or ziel.is_symlink() or set(p.name for p in ziel.iterdir()) != links.keys()
                or any(not (ziel / name).is_symlink() or (ziel / name).readlink() != pfad
                       for name, pfad in links.items())):
            raise ValueError(f"Vorhandene Trainingsressourcen weichen von der Aufteilung ab: {ziel}")
        return
    with TemporaryDirectory(prefix=".ressourcen-v6-", dir=ziel.parent) as tmp:
        staging = Path(tmp) / "links"
        staging.mkdir()
        for name, pfad in links.items():
            (staging / name).symlink_to(pfad)
        staging.rename(ziel)


def erzeuge_fernfeld(training, ziel, rirs, musik):
    if not __package__:
        sys.path.insert(0, str(HIER.parents[1]))
    from aktivierungswort.v5 import fernfeld_v5 as ff
    import soundfile as sf

    def lesen(pfad):
        return sf.read(pfad, dtype="float32")[0]

    rng = random.Random(55)
    impulse = [lesen(p) for p in rirs]
    fma = [lesen(p) for p in musik[:35]]
    news = []
    for eintrag in training:
        if eintrag.name.startswith("v5n_"):
            x = lesen(ziel / eintrag.klasse / eintrag.name)
            if len(x) > 3 * ff.RATE:
                news.append(x)
                if len(news) == 300:
                    break
    originale = {e.quelle: ziel / e.klasse / e.name for e in training if not e.fernfeld}
    varianten = {}
    for eintrag in training:
        if eintrag.fernfeld:
            varianten.setdefault(eintrag.quelle, []).append(eintrag)
    for quelle, gruppe in varianten.items():
        x = lesen(originale[quelle])
        if len(gruppe) == 1:
            # Unveränderte Zufallsfolge für das einzelne v6-Duplikat.
            eintrag = gruppe[0]
            abstand = rng.choice(list(ff.ABSTAND.values()))
            hintergrund = rng.choice([None, rng.choice(fma), rng.choice(news) if news else None])
            y = ff.kette(x, rng.choice(impulse), abstand, -rng.uniform(0, 20), hintergrund, rng.uniform(3, 20), rng)
            sf.write(ziel / eintrag.klasse / eintrag.name, y, ff.RATE, subtype="PCM_16")
            continue

        zufall = random.Random(gruppe[0].name)
        raeume = zufall.sample(impulse, len(gruppe))
        abstaende = list(ff.ABSTAND.values())
        spuren = [None, fma] + ([news] if news else [])
        zufall.shuffle(abstaende)
        zufall.shuffle(spuren)
        for i, (eintrag, raum) in enumerate(zip(gruppe, raeume)):
            spur = spuren[i % len(spuren)]
            hintergrund = zufall.choice(spur) if spur else None
            y = ff.kette(x, raum, abstaende[i % len(abstaende)], -zufall.uniform(0, 20),
                         hintergrund, zufall.uniform(3, 20), zufall)
            sf.write(ziel / eintrag.klasse / eintrag.name, y, ff.RATE, subtype="PCM_16")


def heldout_datei(training):
    return "".join(f"{eintrag.name}\n" for eintrag in training if eintrag.heldout)


def pruefe_ausgabe(ziel, training, train_hashes, mess_hashes):
    for klasse in KLASSEN:
        erwartet = {e.name: e for e in training if e.klasse == klasse}
        dateien = wavs(ziel / klasse)
        if {p.name for p in dateien} != erwartet.keys():
            raise ValueError(f"Vorhandene Trainings-WAVs weichen von der Dateiliste ab: {ziel / klasse}")
        for pfad in dateien:
            digest = sha256(pfad)
            pruefe_hash(pfad, digest, mess_hashes)
            eintrag = erwartet[pfad.name]
            if not eintrag.fernfeld and digest != train_hashes[eintrag.quelle]:
                raise ValueError(f"Vorhandene Trainingsdatei weicht von der Quelle ab: {pfad}")
    if (ziel / "HELDOUT.txt").read_text(encoding="utf-8") != heldout_datei(training):
        raise ValueError(f"Vorhandene Validierung weicht von der Dateiliste ab: {ziel / 'HELDOUT.txt'}")


def bereitstellen(ziel, arbeit, training, train_hashes, mess_hashes, vorhanden):
    rirs, _ = raumaufteilung(arbeit)
    musik, _ = musikaufteilung(arbeit)
    if ziel.exists() or vorhanden:
        pruefe_ausgabe(ziel, training, train_hashes, mess_hashes)
        bereits_gebaut = True
    else:
        ziel.parent.mkdir(parents=True, exist_ok=True)
        bereits_gebaut = False
    bereitstelle_links(ziel.parent / "mit_rirs", rirs, vorhanden)
    bereitstelle_links(ziel.parent / "fma_16k", musik, vorhanden)
    if bereits_gebaut:
        return

    with TemporaryDirectory(prefix=".daten-v6-", dir=ziel.parent) as tmp:
        staging = Path(tmp) / "daten"
        for klasse in KLASSEN:
            (staging / klasse).mkdir(parents=True)
        for eintrag in training:
            if not eintrag.fernfeld:
                shutil.copyfile(eintrag.quelle, staging / eintrag.klasse / eintrag.name)
        (staging / "HELDOUT.txt").write_text(heldout_datei(training), encoding="utf-8")
        erzeuge_fernfeld(training, staging, rirs, musik)
        pruefe_ausgabe(staging, training, train_hashes, mess_hashes)
        staging.rename(ziel)


def melde_mengen(training, messung, mengen):
    for quelle, anzahl in mengen.items():
        print(f"Training {quelle}: {anzahl}")
    for quelle, dateien in messung.items():
        print(f"Messung {quelle}: {len(dateien)}")
    klassen = Counter(e.klasse for e in training)
    heldout = Counter(e.klasse for e in training if e.heldout)
    fern = sum(e.fernfeld for e in training)
    print(f"Trainingszusammenstellung: {klassen['positive']} positive (davon {fern} neue Fernfeld), "
          f"{klassen['negative']} negative; HELDOUT {heldout.total()} "
          f"({heldout['positive']} positive, {heldout['negative']} negative).")
    print(f"Messdateien: {sum(map(len, messung.values()))}", flush=True)


def argumente(beschreibung):
    parser = argparse.ArgumentParser(description=beschreibung)
    parser.add_argument("--v5-daten", type=Path, default=V5_DATEN)
    parser.add_argument("--v6-daten", type=Path, default=V6_DATEN)
    parser.add_argument("--arbeit", type=Path, default=Path("/root/hey_homi"))
    parser.add_argument("--ziel", type=Path)
    parser.add_argument("--trocken", action="store_true", default=os.environ.get("TROCKEN") == "1")
    parser.add_argument("--vorhanden", action="store_true", help="Vorbereitete WAVs und Ressourcen nur prüfen")
    return parser


def ausfuehren(parser, argv, plan):
    args = parser.parse_args(argv)
    if not args.trocken and args.ziel is None:
        parser.error("--ziel fehlt")

    try:
        training, messung, mengen = plan(args)
        melde_mengen(training, messung, mengen)
        train_hashes, mess_hashes = pruefe_testtrennung(training, messung)
        print(f"SHA-256-Testtrennung bestanden ({len(train_hashes)} Trainingsquellen).", flush=True)
        if not args.trocken:
            ziel = args.ziel.absolute()
            if ziel.is_symlink():
                raise ValueError(f"Eine Verknüpfung ist als Trainingsziel nicht zulässig: {ziel}")
            bereitstellen(ziel, args.arbeit.resolve(), training, train_hashes, mess_hashes, args.vorhanden)
            print("Trainings-WAVs, Fernfeld und Validierung geprüft.", flush=True)
    except (OSError, RuntimeError, ValueError) as fehler:
        parser.exit(1, f"{fehler}\n")


def main(argv=None):
    ausfuehren(argumente(__doc__), argv, lambda args: zusammenstellung(args.v5_daten, args.v6_daten))


if __name__ == "__main__":
    main()
