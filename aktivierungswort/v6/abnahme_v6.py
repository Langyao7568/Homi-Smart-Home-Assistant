"""Vergleicht v2, v5 und v6 in der WSL-Trainingsumgebung."""

import argparse
import os
import random
import shutil
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

HIER = Path(__file__).resolve().parent
V5 = HIER.parent / "v5"
SPRECHER = ("sprecher_a", "sprecher_b")
MODELLE = ("v2", "v5", "v6")
CUTOFFS = tuple(i / 100 for i in range(80, 100))
REFERENZ = 0.98
RUECKFALL_CUTOFF = 0.99


@dataclass(frozen=True)
class Dauerergebnis:
    n: int
    stunden: float
    ausloesungen: tuple[int, ...]

    def pro_stunde(self, i):
        return self.ausloesungen[i] / self.stunden


@dataclass(frozen=True)
class Ergebnis:
    clips: dict[str, dict[str, Sequence[float]]]
    raster: dict[str, dict[str, Sequence[float]]]
    dauer: dict[str, Dauerergebnis]


def wav_dateien(ordner, *, leer_erlaubt=False):
    dateien = sorted(ordner.glob("*.wav"))
    if not dateien and not (leer_erlaubt and ordner.is_dir()):
        raise ValueError(f"Keine WAV-Dateien in {ordner}")
    return dateien


def audio_lesen(pfad):
    import soundfile as sf
    from fernfeld_v5 import RATE

    audio, rate = sf.read(str(pfad), dtype="float32")
    if rate != RATE or audio.ndim != 1 or not len(audio):
        raise ValueError(f"Erwartet wird eine nichtleere Mono-WAV mit {RATE} Hz: {pfad}")
    return audio


def echtes_raster(arbeit, daten_v5, daten_v6, rufe, zielname="echt_fern"):
    import numpy as np
    import soundfile as sf
    from daten_training_v6 import musikaufteilung, raumaufteilung
    from fernfeld_v5 import ABSTAND, PEGEL, RATE, kette

    _, rir_test = raumaufteilung(arbeit)
    _, musik_test = musikaufteilung(arbeit)
    if not rir_test or len(musik_test) != 5:
        raise ValueError("Für das Messraster fehlen Testräume oder die fünf Testhintergründe.")
    raeume = [audio_lesen(pfad) for pfad in rir_test]
    hintergruende = {
        "still": None,
        "tv": audio_lesen(daten_v5 / "test_negativ" / "nachrichten_qwen.wav"),
        "spiel": np.concatenate([audio_lesen(pfad) for pfad in musik_test]),
    }
    messung = daten_v6 / "messung"
    messung.mkdir(parents=True, exist_ok=True)
    ziel = messung / zielname
    dateien = {s: {} for s in SPRECHER}
    with TemporaryDirectory(prefix=".echt_fern_", dir=messung) as temp:
        zwischenstand = Path(temp) / "raster"
        for sprecher, pfade in rufe.items():
            clips = [(pfad.name, audio_lesen(pfad)) for pfad in pfade]
            for abstand, hall in ABSTAND.items():
                for pegel, db in PEGEL.items():
                    for hintergrund, spur in hintergruende.items():
                        bedingung = f"{abstand}_{pegel}_{hintergrund}"
                        rng = random.Random(f"{abstand}{pegel}{hintergrund}")
                        relativ = Path(sprecher) / bedingung
                        ordner = zwischenstand / relativ
                        ordner.mkdir(parents=True)
                        dateien[sprecher][bedingung] = []
                        for name, audio in clips:
                            y = kette(audio, rng.choice(raeume), hall, db, spur, 10.0, rng)
                            sf.write(ordner / name, y, RATE, subtype="PCM_16")
                            dateien[sprecher][bedingung].append(ziel / relativ / name)
        if ziel.exists():
            shutil.rmtree(ziel)
        zwischenstand.rename(ziel)
    return dateien


def dauermerkmale(dateien):
    from abnahme_v5 import RATE, feat

    spuren, samples = [], 0
    for pfad in dateien:
        audio = audio_lesen(pfad)
        spuren.append(feat(audio))
        samples += len(audio)
    return spuren, samples / RATE / 3600


def auswerten(modell, clips, raster, spuren):
    import numpy as np
    from abnahme_v5 import COOLDOWN, STRIDE, compute_false_accepts_per_hour, kurve

    def spitzen(gruppe):
        return [float(kurve(modell, spek).max(initial=0)) for spek in gruppe]

    dauer = {}
    for gruppe, (merkmale, audio_stunden) in spuren.items():
        kurven = [kurve(modell, spek) for spek in merkmale]
        kurven_stunden = sum(map(len, kurven)) * STRIDE * 0.01 / 3600
        if not kurven_stunden:
            raise ValueError(f"Keine Streaming-Vorhersagen für {gruppe}")
        raten = compute_false_accepts_per_hour(
            kurven, np.array(CUTOFFS), COOLDOWN, stride=STRIDE, step_s=0.01
        )
        # Erst den Zähler zurückgewinnen, dann durch die tatsächliche Audiodauer teilen.
        # Die Funktion aus v5 teilt durch die Dauer der geglätteten Vorhersagen.
        anzahl = tuple(round(rate * kurven_stunden) for rate in raten)
        dauer[gruppe] = Dauerergebnis(len(kurven), audio_stunden, anzahl)
    return Ergebnis(
        {gruppe: {k: spitzen(v) for k, v in mengen.items()} for gruppe, mengen in clips.items()},
        {gruppe: {k: spitzen(v) for k, v in mengen.items()} for gruppe, mengen in raster.items()},
        dauer,
    )


def waehle_cutoff(v2, v6, referenz=REFERENZ):
    ref = CUTOFFS.index(referenz)
    kontrollmengen = ("nachrichten", "dinner")
    for i, cutoff in enumerate(CUTOFFS):
        if all(v6[k].pro_stunde(i) <= v2[k].pro_stunde(ref) for k in kontrollmengen):
            return cutoff
    return None


def clips_vereinigen(mengen):
    return [wert for menge in mengen for wert in menge]


def quote(werte, cutoff):
    return sum(wert > cutoff for wert in werte) / len(werte)


def prozent(werte, cutoff):
    if len(werte) == 0:
        return "– (n=0)"
    return f"{quote(werte, cutoff):.1%} (n={len(werte)})"


def bericht(ergebnisse, wahl, *, regel_erfuellt=True):
    cutoffs = (REFERENZ, 0.97) + ((wahl,) if wahl not in (REFERENZ, 0.97) else ())
    zeilen = [(modell, cutoff) for cutoff in cutoffs for modell in MODELLE]
    auswahl = (f"Gewählter Cutoff: v6 {wahl:.2f}" if regel_erfuellt else
               f"**Regel nicht erfüllt, Rückfall-Cutoff {wahl:.2f}**")
    text = ["# Abnahme „Hey Homi“ v2, v5 und v6", "",
            f"Bezug: v2 @ {REFERENZ:.2f} wie auf dem Tablet eingestellt.",
            auswahl, "",
            "Für die Auswahl zählen Nachrichten + Homi und dinner_party_eval jeweils gegen v2.", "",
            "## Echte und geklonte Testaufnahmen", "",
            "Beim Raumraster ist `n` die Zahl der Raumvarianten. Dieselben trockenen Rufe "
            "liegen allen Bedingungen zugrunde.", "",
            "| Gruppe | Modell @ Cutoff | Echte Rufe trocken | Echte Rufe im Raumraster | "
            "Echte harte Gegenbeispiele lösen aus | Echte normale Sprache | Klon-Rufe | "
            "Harte Klon-Clips lösen aus |", "|---|---|---|---|---|---|---|---|"]
    typen = ("echt_positiv", "echt_hart", "klon_positiv", "klon_hart")
    gruppen = {s: (s,) for s in SPRECHER} | {"gesamt": SPRECHER}
    for name, sprecher in gruppen.items():
        for modell, cutoff in zeilen:
            e = ergebnisse[modell]
            trocken, hart, klon, klon_hart = [
                prozent(clips_vereinigen(e.clips[s][typ] for s in sprecher), cutoff) for typ in typen
            ]
            raster = clips_vereinigen(werte for s in sprecher for werte in e.raster[s].values())
            sprache = [e.dauer[s] for s in sprecher]
            i = CUTOFFS.index(cutoff)
            n = sum(messung.n for messung in sprache)
            h = sum(messung.stunden for messung in sprache)
            anzahl = sum(messung.ausloesungen[i] for messung in sprache)
            text.append(f"| {name} | {modell} @ {cutoff:.2f} | {trocken} | {prozent(raster, cutoff)} | "
                        f"{hart} | {anzahl} ({anzahl / h:.2f}/h, n={n}, {h * 60:.2f} min) | {klon} | {klon_hart} |")

    text += ["", "## Echte Rufe nach Raumbedingung", "",
             "| Gruppe | Abstand · Pegel · Hintergrund | "
             + " | ".join(f"{m} @ {c:.2f}" for m, c in zeilen) + " |",
             "|---|---|" + "---|" * len(zeilen)]
    bedingungen = sorted(ergebnisse["v2"].raster[SPRECHER[0]])
    for name, sprecher in gruppen.items():
        for bedingung in bedingungen:
            werte = [prozent(clips_vereinigen(ergebnisse[m].raster[s][bedingung] for s in sprecher), c)
                     for m, c in zeilen]
            text.append(f"| {name} | {bedingung.replace('_', ' · ')} | " + " | ".join(werte) + " |")

    kontrollmengen = ergebnisse["v2"].dauer
    text += ["", "## Fehlauslösungen pro Stunde", "",
             f"Ausgewertete Dauer: Nachrichten und Homi {kontrollmengen['nachrichten'].stunden * 60:.2f} min, "
             f"dinner_party_eval {kontrollmengen['dinner'].stunden:.2f} h.", "",
             "| Modell @ Cutoff | Qwen-Nachrichten + Homis Piper-Stimme | dinner_party_eval |",
             "|---|---|---|"]
    for modell, cutoff in zeilen:
        dauer = ergebnisse[modell].dauer
        i = CUTOFFS.index(cutoff)
        text.append(f"| {modell} @ {cutoff:.2f} | {dauer['nachrichten'].pro_stunde(i):.2f} | "
                    f"{dauer['dinner'].pro_stunde(i):.2f} |")

    text += ["", "## Regression auf den v5-Synthetiktests", "",
             "| Modell @ Cutoff | Treffer im Raster | Treffer trocken | Harte Clips lösen aus |",
             "|---|---|---|---|"]
    werte = {}
    for modell, cutoff in zeilen:
        e = ergebnisse[modell]
        mengen = (clips_vereinigen(e.raster["v5"].values()), e.clips["v5"]["trocken"], e.clips["v5"]["hart"])
        werte[modell, cutoff] = tuple(quote(menge, cutoff) for menge in mengen)
        text.append(f"| {modell} @ {cutoff:.2f} | " + " | ".join(prozent(menge, cutoff) for menge in mengen) + " |")

    text += ["", "| Cutoff | Δ Treffer Raster | Δ Treffer trocken | Δ Harte Clips lösen aus | v6 gegenüber v5 |",
             "|---|---|---|---|---|"]
    for cutoff in cutoffs:
        raster, trocken, hart = (neu - alt for neu, alt in zip(werte["v6", cutoff], werte["v5", cutoff]))
        status = "Rückgang" if raster < 0 or trocken < 0 or hart > 0 else "Auf v5-Niveau oder besser"
        text.append(f"| {cutoff:.2f} | {raster * 100:+.2f} Pp. | {trocken * 100:+.2f} Pp. | "
                    f"{hart * 100:+.2f} Pp. | {status} |")
    return "\n".join(text) + "\n"


def schreibe_atomar(pfad, text):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=pfad.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(text)
            f.close()
            temp.replace(pfad)
        finally:
            temp.unlink(missing_ok=True)


def ausfuehren(modelle, berichtspfad, verfasse, auswahl, *, referenz, zusatz=None, raster_ziel=None, argv=None):
    kandidat = modelle[-1]
    arbeit = Path(os.environ.get("ARBEIT", "/root/hey_homi"))
    parser = argparse.ArgumentParser(description=f"Abnahme für {', '.join(modelle)}" if zusatz else __doc__)
    parser.add_argument("--daten-v5", type=Path, default=V5 / "daten_v5" / "daten")
    parser.add_argument("--daten-v6", type=Path, default=HIER / "daten_v6")
    if zusatz:
        parser.add_argument("--daten-v7", type=Path, default=HIER.parent / "v7" / "daten_v7")
    for name in modelle:
        parser.add_argument(f"--{name}", type=Path, default=arbeit / f"export_{name}" / "hey_homi.tflite")
    parser.add_argument("--aus", type=Path, default=berichtspfad)
    parser.add_argument("--cutoff-aus", type=Path, help="Gewählten Cutoff zusätzlich als Zahl speichern")
    args = parser.parse_args(argv)
    if args.cutoff_aus:
        if args.cutoff_aus.resolve() == args.aus.resolve():
            parser.error("--cutoff-aus und --aus benötigen verschiedene Pfade")
        args.cutoff_aus.unlink(missing_ok=True)
    for name in modelle:
        modell = getattr(args, name)
        if not modell.is_file():
            parser.error(f"Modell {name} fehlt: {modell}")

    sys.path[:0] = [str(V5), str(HIER)]
    from abnahme_v5 import Model, STRIDE, clipfeat
    from mmap_ninja.ragged import RaggedMmap

    try:
        v5 = args.daten_v5
        echt_rufe = {s: wav_dateien(args.daten_v6 / s / "echt" / "test_positiv") for s in SPRECHER}
        clips, spuren = {}, {}
        if zusatz:
            raster = echtes_raster(arbeit, v5, raster_ziel or args.daten_v7, echt_rufe, "echt_fern_v6")
        else:
            raster = echtes_raster(arbeit, v5, args.daten_v6, echt_rufe)
        for s in SPRECHER:
            quelle = args.daten_v6 / s
            clips[s] = {
                "echt_positiv": echt_rufe[s],
                "echt_hart": wav_dateien(quelle / "echt" / "negativ_hart"),
                "klon_positiv": wav_dateien(quelle / "daten" / "test_positiv"),
                "klon_hart": wav_dateien(quelle / "daten" / "test_hart"),
            }
            spuren[s] = dauermerkmale(wav_dateien(quelle / "echt" / "negativ"))
        if zusatz:
            zusatz(arbeit, v5, args.daten_v7, clips, raster)
        clips["v5"] = {"trocken": wav_dateien(v5 / "test_positiv"), "hart": wav_dateien(v5 / "test_hart")}
        raster["v5"] = {o.name: wav_dateien(o) for o in sorted((v5 / "test_fern").iterdir()) if o.is_dir()}
        if not raster["v5"]:
            raise ValueError(f"Keine Raumbedingungen in {v5 / 'test_fern'}")
        spuren["nachrichten"] = dauermerkmale(wav_dateien(v5 / "test_negativ"))
        amb = RaggedMmap(str(arbeit / "negative_datasets/dinner_party_eval/testing_ambient/dipco_u01_ch1_mmap"))
        dinner = [amb[i] for i in range(len(amb))]
        spuren["dinner"] = dinner, sum(len(spur) for spur in dinner) * 0.01 / 3600
        for mengen in (clips, raster):
            for gruppe in mengen.values():
                for name, dateien in gruppe.items():
                    gruppe[name] = [clipfeat(pfad) for pfad in dateien]

        ergebnisse = {}
        for name in modelle:
            modell = Model(str(getattr(args, name)), stride=STRIDE)
            ergebnisse[name] = auswerten(modell, clips, raster, spuren)
            print(f"{name} ausgewertet", flush=True)
        wahl = auswahl(ergebnisse[referenz].dauer, ergebnisse[kandidat].dauer)
        regel_erfuellt = wahl is not None
        if not regel_erfuellt:
            wahl = RUECKFALL_CUTOFF
        schreibe_atomar(args.aus, verfasse(ergebnisse, wahl, regel_erfuellt=regel_erfuellt))
        print(f"Abnahmebericht geschrieben: {args.aus}", flush=True)
        if args.cutoff_aus:
            schreibe_atomar(args.cutoff_aus, f"{wahl:.2f}\n")
        print(f"Gewählter Cutoff: {kandidat} {wahl:.2f}", flush=True)
    except (OSError, ValueError) as fehler:
        parser.exit(1, f"Abnahme fehlgeschlagen: {fehler}\n")


def main():
    ausfuehren(MODELLE, HIER / "ABNAHME_v6.md", bericht, waehle_cutoff, referenz="v2")


if __name__ == "__main__":
    main()
