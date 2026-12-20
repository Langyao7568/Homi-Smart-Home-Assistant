"""Sucht in den Trainings-Mmaps die stärksten v7-Fenster und prüft jedes gespeicherte Beispiel."""

import hashlib
import json
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

import numpy as np

from aktivierungswort.v6.abnahme_v6 import schreibe_atomar

QUELLEN = ("negative_datasets/speech", "negative_datasets/dinner_party", "negative_datasets/no_speech",
           "features/negative", "v7s/features/negative")
BEREITS_GEWICHTET = {"features/negative", "v7s/features/negative"}
STRIDE = 3
LAENGE = 204  # MixedNet-Eingabe einschließlich des Kontexts der Faltungen, siehe training_config.yaml
MIN_VERSCHIEDEN = 20
MIN_ECHT = LAENGE // 2
LIMIT = 20_000
MMAP = "training/wakeword_mmap"


@dataclass
class Statistik:
    fenster: int = 0
    ab_05: int = 0
    ab_09: int = 0


class Fund(NamedTuple):
    wert: float
    pfad: str
    spur: int
    ende: int

    @property
    def quelle(self):
        return self.pfad.split("/training/", 1)[0]


class Ueberschneidung(ValueError):
    """Mindestens ein gespeicherter Clip kommt in der Messung vor."""


def mmap_pfade(arbeit, quelle):
    basis = arbeit / quelle / "training"
    if basis.resolve(strict=True) != basis:
        raise ValueError(f"Umgeleitete Trainingsquelle: {basis}")
    pfade = []
    for pfad in basis.rglob("*"):
        if pfad.is_symlink() or pfad.name.startswith("test_") or pfad.name in {
                "dinner_party_eval", "testing", "validation", "testing_ambient", "validation_ambient"}:
            raise ValueError(f"Unzulässiger Quellpfad: {pfad}")
        if pfad.is_dir() and pfad.name.endswith("_mmap"):
            pfade.append(pfad)
    if not pfade:
        raise ValueError(f"Keine Trainingsmerkmale: {basis}")
    return sorted(pfade)


def lade_quellen(arbeit):
    from mmap_ninja.ragged import RaggedMmap

    quellen = {}
    for quelle in QUELLEN:
        pfade = mmap_pfade(arbeit, quelle)
        n = 0
        for pfad in pfade:
            mmap = RaggedMmap(str(pfad))
            n += len(mmap)
            quellen[pfad.relative_to(arbeit).as_posix()] = mmap
        if not n:
            raise ValueError(f"Leere Trainingsquelle: {quelle}")
        print(f"Mining-Quelle {quelle}: {n} Spektrogramme in {len(pfade)} Mmaps", flush=True)
    return quellen


def suche(modell, quellen):
    statistik = {q: Statistik() for q in QUELLEN}
    funde = []
    if modell.input_feature_slices != STRIDE:
        raise ValueError("Unerwartete Streaming-Eingabe des v7-Modells")
    for pfad, mmap in quellen.items():
        quelle = pfad.split("/training/", 1)[0]
        zahlen = statistik[quelle]
        for i in range(len(mmap)):
            spek = mmap[i]
            if spek.ndim != 2 or spek.shape[1] != 40:
                raise ValueError(f"Ungültiges Spektrogramm: {pfad} [{i}]")
            modell.model.reset_all_variables()
            werte = np.asarray(modell.predict_spectrogram(spek), dtype=np.float32)
            if werte.shape != (len(spek) // STRIDE,) or not np.all((werte >= 0) & (werte <= 1)):
                raise ValueError(f"Ungültige Streaming-Vorhersagen: {pfad} [{i}]")
            treffer = np.flatnonzero(werte >= 0.5)
            zahlen.fenster += len(werte)
            zahlen.ab_05 += len(treffer)
            zahlen.ab_09 += int(np.count_nonzero(werte >= 0.9))
            # Auch niedrigere Treffer zum Nachfüllen behalten, jeweils nur den Fundort.
            for j in treffer:
                funde.append(Fund(float(werte[j]), pfad, i, (int(j) + 1) * STRIDE))
        print(f"{pfad}: bis hier {zahlen.fenster} Fenster der Quelle, {zahlen.ab_05} ab 0.5", flush=True)
    return funde, statistik


def lade_cache(cache, schluessel):
    daten = json.loads(cache.read_text(encoding="utf-8"))
    if daten["schluessel"] != schluessel:
        return None
    statistik = {q: Statistik(**daten["statistik"][q]) for q in QUELLEN}
    # Hunderttausende Funde teilen sich die wenigen geprüften Pfadstrings.
    pfade = {p: p for p in schluessel["quellen"]}
    funde = []
    anzahl = Counter()
    for wert, pfad, spur, ende in daten["funde"]:
        if (type(spur) is not int or not 0 <= spur < schluessel["quellen"][pfad]
                or type(ende) is not int or ende <= 0 or ende % STRIDE or not 0.5 <= wert <= 1):
            raise ValueError("Ungültiger Fund")
        fund = Fund(wert, pfade[pfad], spur, ende)
        funde.append(fund)
        anzahl[fund.quelle] += 1
    if any(anzahl[q] != s.ab_05 for q, s in statistik.items()):
        raise ValueError("Unvollständige Fundliste")
    return funde, statistik


def funde_mit_cache(modell, quellen, cache):
    schluessel = {"sha256": hashlib.sha256(modell.read_bytes()).hexdigest(),
                  "quellen": {pfad: len(mmap) for pfad, mmap in quellen.items()},
                  "stride": STRIDE}
    if cache.resolve() != cache:
        raise ValueError(f"Umgeleiteter Mining-Cache: {cache}")
    if cache.is_file():
        try:
            treffer = lade_cache(cache, schluessel)
            if treffer is not None:
                print(f"Mining-Cache: {len(treffer[0])} Funde geladen, kein erneuter Scan.", flush=True)
                return treffer
        except (KeyError, TypeError, ValueError):
            print("Mining-Cache unlesbar oder unvollständig, erneuter Scan.", flush=True)

    from microwakeword.inference import Model

    funde, statistik = suche(Model(str(modell), stride=STRIDE), quellen)
    cache.parent.mkdir(parents=True, exist_ok=True)
    schreibe_atomar(cache, json.dumps({"schluessel": schluessel, "funde": funde,
                                       "statistik": {q: asdict(s) for q, s in statistik.items()}},
                                      separators=(",", ":")))
    return funde, statistik


def skaliert(spek):
    # Dieselbe Skalierung wie in microWakeWord. Alle Quellen teilen sich eine float32-Mmap.
    if spek.dtype == np.uint16:
        return spek.astype(np.float32) * 0.0390625
    return np.ascontiguousarray(spek, dtype=np.float32)


def clip(spek, ende):
    if not 0 < ende <= len(spek) or ende % STRIDE:
        raise ValueError("Ungültiges Fensterende")
    teil = skaliert(spek[max(0, ende - LAENGE):ende])
    if len(teil) < LAENGE:
        teil = np.pad(teil, ((LAENGE - len(teil), 0), (0, 0)))
    return teil


def verschiedene_zeilen(daten, ende):
    # Künstliche Nullzeilen dürfen die Zahl verschiedener Beobachtungen nicht erhöhen.
    return len(np.unique(daten[-min(ende, LAENGE):], axis=0))


def auswahl(funde, quellen, anteil, limit=LIMIT):
    rest_negative = int(limit * anteil)
    verworfen = Counter()
    beste = []
    for fund in sorted(funde, reverse=True):
        gewichtet = fund.quelle in BEREITS_GEWICHTET
        if gewichtet and not rest_negative:
            continue
        if fund.ende < MIN_ECHT:
            verworfen[fund.quelle] += 1
            continue
        daten = clip(quellen[fund.pfad][fund.spur], fund.ende)
        if verschiedene_zeilen(daten, fund.ende) < MIN_VERSCHIEDEN:
            verworfen[fund.quelle] += 1
            continue
        beste.append(fund)
        if gewichtet:
            rest_negative -= 1
        if len(beste) == limit:
            break
    return beste, verworfen


def sha256(spek):
    return hashlib.sha256(skaliert(spek)).hexdigest()


def pruefe_spuren(quellen, dinner):
    # Auch unter anderem Namen übernommene ganze Messspuren finden, ohne sämtliche
    # Trainingsdaten zu hashen. Nur gleich lange Spuren können identisch sein.
    hashes = {(len(dinner[i]), sha256(dinner[i])) for i in range(len(dinner))}
    laengen = {n for n, _ in hashes}
    if not laengen:
        raise ValueError("Keine Messspuren in dinner_party_eval")
    for pfad, mmap in quellen.items():
        for i in range(len(mmap)):
            spur = mmap[i]
            if len(spur) in laengen and (len(spur), sha256(spur)) in hashes:
                raise ValueError(f"SHA-256-Überschneidung mit dinner_party_eval: {pfad} [{i}]")


def diagnose(hart, herkunft, positionen):
    zeilen = [f"SHA-256-Überschneidung hart_v7 mit dinner_party_eval ({len(positionen)} Clips). "
              "Positionen in Merkmalszeilen ab 0, Ende exklusiv."]
    for index in sorted(positionen)[:10]:
        fund = Fund(**herkunft[index]["fund"])
        daten = skaliert(hart[index])
        spur, start, ende = positionen[index]
        auffuellung = max(0, LAENGE - fund.ende) / LAENGE
        zeilen.append(
            f"- Index {index}, Quelle {fund.pfad}, Spur {fund.spur}, Ende {fund.ende}, Wert {fund.wert:.8g}, "
            f"verschiedene Zeilen {verschiedene_zeilen(daten, fund.ende)}, "
            f"Standardabweichung {np.std(daten, dtype=np.float64):.6g}, Nullauffüllung {auffuellung:.2%}, "
            f"dinner_party_eval [{spur}] Zeilen [{start}, {ende})")
    return "\n".join(zeilen)


def pruefe_hart(ziel, quellen, dinner):
    from mmap_ninja.ragged import RaggedMmap

    if mmap_pfade(ziel.parent, ziel.name) != [ziel / MMAP]:
        raise ValueError("Unerwartete Mmaps in hart_v7")
    herkunft = json.loads((ziel / "herkunft.json").read_text(encoding="utf-8"))
    hart = RaggedMmap(str(ziel / MMAP))
    if not 0 < len(hart) == len(herkunft) <= LIMIT:
        raise ValueError("Anzahl der harten Clips und Herkunft stimmen nicht überein")
    enden = {}
    hashes = {}
    for i, eintrag in enumerate(herkunft):
        fund = Fund(**eintrag["fund"])
        if fund.pfad not in quellen or not 0 <= fund.spur < len(quellen[fund.pfad]) or not 0.5 <= fund.wert <= 1:
            raise ValueError(f"Unzulässige Herkunft in hart_v7: {fund.pfad}")
        erwartet = clip(quellen[fund.pfad][fund.spur], fund.ende)
        digest = sha256(hart[i])
        if hart[i].shape != (LAENGE, 40) or not digest == eintrag["sha256"] == sha256(erwartet):
            raise ValueError(f"SHA-256 der Merkmale weicht von der Quelle ab: hart_v7 [{i}]")
        laenge = min(fund.ende, LAENGE)
        hashes.setdefault((laenge, digest), []).append(i)
        enden.setdefault(erwartet[-1].tobytes(), set()).add(laenge)

    # Erst die letzte Zeile vergleichen, dann nur für mögliche Treffer den ganzen
    # Ausschnitt hashen. Auch zeitversetzte Kopien aus langen Messspuren erkennen.
    positionen = {}
    for i in range(len(dinner)):
        spur = skaliert(dinner[i])
        for ende, zeile in enumerate(spur, 1):
            for laenge in enden.get(zeile.tobytes(), ()):
                if ende < laenge:
                    continue
                start = ende - laenge
                digest = sha256(clip(spur[start:ende], laenge))
                # Nur die erste Messposition je Clip, auch bei wiederholten Treffern.
                for index in hashes.pop((laenge, digest), ()):
                    positionen[index] = (i, start, ende)
    if positionen:
        raise Ueberschneidung(diagnose(hart, herkunft, positionen))
    print(f"hart_v7: {len(hart)} Clips, Quellpfade und SHA-256 geprüft.", flush=True)


def speichern(ziel, funde, quellen, dinner):
    from mmap_ninja.ragged import RaggedMmap

    if ziel.resolve() != ziel:
        raise ValueError(f"Umgeleitetes Mining-Ziel: {ziel}")
    ziel.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".mining-", dir=ziel.parent) as tmp:
        neu = Path(tmp) / "hart_v7"
        (neu / "training").mkdir(parents=True)
        herkunft = []

        def clips():
            for fund in funde:
                daten = clip(quellen[fund.pfad][fund.spur], fund.ende)
                herkunft.append({"fund": fund._asdict(), "sha256": sha256(daten)})
                yield daten

        RaggedMmap.from_generator(out_dir=str(neu / MMAP), sample_generator=clips(), batch_size=100, verbose=False)
        (neu / "herkunft.json").write_text(json.dumps(herkunft), encoding="utf-8")
        pruefe_hart(neu, quellen, dinner)
        if ziel.exists():
            if not (ziel / "herkunft.json").is_file():
                raise ValueError(f"Unbekannter Bestand am Mining-Ziel: {ziel}")
            ziel.rename(Path(tmp) / "vorher")
        neu.rename(ziel)


def bericht(statistik, funde, verworfen, anteil, fehler=None):
    behalten = Counter(f.quelle for f in funde)
    text = ["# Mining mit „Hey Homi“ v7", "",
            "Exportiertes Streaming-TFLite auf CPU. Eine Vorhersage je drei Merkmalszeilen, "
            "ohne Glättung oder Sperrzeit. Nur Trainingsdaten.", "",
            "| Quelle | Fenster | ≥ 0.5 | ≥ 0.9 | Entartet verworfen | Ausgewählt |",
            "|---|---:|---:|---:|---:|---:|"]
    for q, s in statistik.items():
        text.append(f"| {q} | {s.fenster} | {s.ab_05} | {s.ab_09} | {verworfen[q]} | {behalten[q]} |")
    text += ["", f"Für hart_v7 ausgewählt: {len(funde)} Clips mit je {LAENGE} × 40 Merkmalen. "
             f"Absteigend nach Wert bis {LIMIT}, davon höchstens {int(LIMIT * anteil)} aus "
             "`features/negative` und `v7s/features/negative` zusammen.",
             "", f"Bei der Auswahl geprüfte Clips mit weniger als {MIN_ECHT} echten oder weniger als "
             f"{MIN_VERSCHIEDEN} verschiedenen echten Zeilen wurden als entartet verworfen."]
    if fehler:
        text += ["", "## Abbruch vor der Übernahme", "", str(fehler)]
    return "\n".join(text) + "\n"
