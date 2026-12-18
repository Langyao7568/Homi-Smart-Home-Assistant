"""Runde-2-Analyse in getrennten Arbeitsdateien, dann nur die neuen Zeilen ergänzen."""
import csv
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import secrets
import shutil
from statistics import mean
import string
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyse
from pocket import BASIS, MODELLE, proben
from start import QPY, WPY, ROOT, ROH, lokal, schreiben

NEU = ROH / "pocket"
ERGEBNIS = NEU / "zeilen.tsv"
VORHER = BASIS / "vorher.json"


@contextmanager
def arbeitskopien(blind=None):
    # analyse.py erwartet flache Dateinamen und schreibt seine ganze TSV neu.
    # Pro Aufruf nur die Pocket-Proben in einem separaten Ordner bereitstellen.
    if not blind:
        NEU.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BASIS) as tmp:
        for name, _, key, wav in proben():
            if blind and name != blind:
                continue
            shutil.copyfile(wav, Path(tmp) / (key + ".wav"))
            if not blind:
                shutil.copyfile(ROH / (key + ".json"), NEU / (key + ".json"))
        alt = analyse.PROBEN, analyse.ROH, analyse.TSV, analyse.VARIANTEN, analyse.BLIND
        try:
            analyse.PROBEN, analyse.ROH, analyse.TSV = Path(tmp), NEU, ERGEBNIS
            analyse.VARIANTEN, analyse.BLIND = list(MODELLE), (blind,)
            yield
        finally:
            analyse.PROBEN, analyse.ROH, analyse.TSV, analyse.VARIANTEN, analyse.BLIND = alt


def tabelle(pfad):
    with pfad.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def auswahl(zeilen):
    def rang(name):
        gruppe = [z for z in zeilen if z["variante"] == name]
        assert len(gruppe) == 15
        treffer = mean(analyse.score(z["soll"], z["erkannt"]) for z in gruppe)
        hz = mean(float(z["median_hz"]) for z in gruppe)
        return treffer, -max(320-hz, 0, hz-340)

    return max((v for v in MODELLE if not v.endswith("-4t")), key=rang)


def normalisiert(name):
    import numpy as np
    with arbeitskopien(name):
        audio = analyse.normiert()
    assert all(abs(analyse.rms(x)-10**(-23/20)) < 1e-8 and np.max(np.abs(x)) < .98
               for x in audio.values())
    return audio


def bestand(pfad, prefix=False):
    n, sha = json.loads(VORHER.read_bytes())[pfad.relative_to(ROOT).as_posix()]
    daten = pfad.read_bytes()
    if prefix:
        daten = daten[:n]
    if len(daten) != n or hashlib.sha256(daten).hexdigest() != sha:
        raise ValueError(f"Altbestand geändert: {pfad}")


def ergaenzen():
    from analyse import TSV, BEW, KEY, TEST, SPALTEN
    bestand(TSV)
    bestand(KEY)
    zeilen = tabelle(ERGEBNIS)
    assert len(zeilen) == 46 and len(tabelle(TSV)) == 121
    kopf, rest = ERGEBNIS.read_bytes().split(b"\n", 1)
    assert TSV.read_bytes().split(b"\n", 1)[0] == kopf and TSV.read_bytes().endswith(b"\n")
    with KEY.open(encoding="utf8", newline="") as f:
        alt = list(csv.DictReader(f))
    codes = {z["datei"][7:11] for z in alt}
    assert len(codes) == len(alt) == 45 and KEY.read_bytes().endswith(b"\n")
    name = auswahl(zeilen)
    audio = normalisiert(name)
    neue = []
    for i in range(15):
        while True:
            code = "".join(secrets.choice(string.ascii_lowercase) for _ in range(4))
            datei = f"satz{i:02}-{code}.wav"
            if code not in codes and not (TEST / datei).exists():
                break
        codes.add(code)
        neue.append(datei)
    with BEW.open(encoding="utf-8-sig", newline="") as f:
        spalten, *bogen = csv.reader(f)
    leer = not any(any(z[1:]) for z in bogen)
    if leer:
        bestand(BEW)
        assert spalten == SPALTEN and [z[0] for z in bogen] == [z["datei"] for z in alt]
        bogen.extend([datei, "", "", "", ""] for datei in neue)
        tmp = BASIS / "bewertung-neu.csv"
        with tmp.open("w", encoding="utf8", newline="") as f:
            csv.writer(f).writerows([spalten, *sorted(bogen)])
    for i, datei in enumerate(neue):
        schreiben(TEST / datei, audio[name, i], 44100)
    with TSV.open("ab") as f:
        f.write(rest)
    with KEY.open("a", encoding="utf8", newline="") as f:
        csv.writer(f).writerows((datei, name) for datei in neue)
    if leer:
        bestand(BEW)
        tmp.replace(BEW)
    else:
        print("Bewertungen vorhanden, bewertung.csv bleibt unverändert.")
    print("Ergänzt", name, len(neue), "Blindkopien,", len(zeilen), "Messzeilen")


if __name__ == "__main__":
    lokal("pocket")
    schritt = sys.argv[1]
    if schritt == "analyse":
        for py, aufgabe in [(QPY, "median"), (WPY, "whisper")]:
            subprocess.run([py, "-I", "-B", "-X", "utf8", "-u", __file__, aufgabe], check=True)
    elif schritt == "ergaenzen":
        ergaenzen()
    elif schritt in ("median", "whisper"):
        with arbeitskopien():
            {"median": analyse.median, "whisper": analyse.whisper}[schritt]()
    else:
        raise ValueError(schritt)

