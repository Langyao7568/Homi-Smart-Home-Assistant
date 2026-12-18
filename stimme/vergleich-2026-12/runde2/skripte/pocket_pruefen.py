"""Nachtrag gegen den vor dem Download erfassten Stand und die Rohmessungen prüfen."""
import csv
import hashlib
import json
from pathlib import Path
import re
from statistics import mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyse import BEW, KEY, SPALTEN, TEST, TSV, rms, rund, score
from pocket import MODELLE, proben
from pocket_analyse import ERGEBNIS, NEU, VORHER, auswahl, bestand, normalisiert, tabelle
from start import PROBEN, ROH, ROOT, SAETZE, lesen, lokal


def altbestand():
    assert hashlib.sha256(VORHER.read_bytes()).hexdigest() == (
        "80ef0a5aea9b1a7e694545f991601093c6b5d823befe21302a1c64ae11ca1f2c")
    vorher = json.loads(VORHER.read_bytes())
    for name in vorher:
        pfad = ROOT / name
        if pfad != BEW:
            bestand(pfad, prefix=pfad in (TSV, KEY))
    assert len(list(PROBEN.glob("*.wav"))) == 121
    print("Unverändert: TSV- und Schlüsselpräfix, 121 Originale, 45 Blind-WAVs und Sätze.")
    return vorher


def messungen(zeilen):
    import numpy as np
    einsatz = {v: [] for v in MODELLE}
    hz = json.loads((NEU / "median.json").read_bytes())
    texte = json.loads((NEU / "whisper.json").read_bytes())
    assert len(zeilen) == 46 and zeilen == tabelle(ERGEBNIS)
    assert set(PROBEN.rglob("*.wav")) - set(PROBEN.glob("*.wav")) == {p for *_, p in proben()}
    for z, (name, i, key, datei) in zip(zeilen, proben(), strict=True):
        d = json.loads((ROH / f"{key}.json").read_bytes())
        assert d["variante"] == name and d["satz"] == f"satz{i}"
        assert d["threads"] == MODELLE[name][2] and d["geraet"] == "CPU"
        assert not d["vram_mib"] and d["ram_mib"] > 0
        x, sr = lesen(datei)
        digest = hashlib.sha256(datei.read_bytes()).hexdigest()
        assert z["sha256"] == digest and z["erkannt"] == texte[digest]
        assert z["soll"] == SAETZE[i] and float(z["whisper_treffer"]) == rund(score(SAETZE[i], z["erkannt"]))
        assert float(z["median_hz"]) == rund(hz[key]) and 120 <= hz[key] <= 1200
        assert sr == d["rate_hz"] == 24000 and len(x)/sr == d["audio_s"]
        assert d["rtf"] == d["gesamt_s"]/d["audio_s"]
        t, n = d["blockzeiten_s"], d["samples"]
        assert len(t) == len(n) == d["chunks"] > 1 and sum(n) == len(x) and min(n) > 0
        assert t == sorted(t) and 0 < t[0] == d["erstes_audio_s"] <= t[-1] <= d["gesamt_s"]
        assert n[0]/sr == d["block1_s"] and t[1]-t[0] == d["abstand12_s"]
        puffer = max(t[k]-t[0]-sum(n[:k])/sr for k in range(len(n)))
        assert d["zusatzpuffer_s"] == puffer and d["lueckenlos"] == ("ja" if not puffer else "nein")
        fenster = x[:len(x)//240*240].reshape(-1, 240)
        beginn = np.flatnonzero(np.mean(fenster**2, axis=1) >= 1e-4)[0]
        einsatz[name].append((t[0]+puffer)*1000 + beginn*10)
        for feld, wert in d.items():
            if not isinstance(wert, list):
                assert z[feld] == str(rund(wert)), (key, feld)
    print("46 neue WAVs und Messungen geprüft, davon 3 × 15 und einmal Satz 3 mit vier Threads.")
    for name, werte in einsatz.items():
        print(name, f"ab −40 dBFS RMS: {mean(werte):.1f} ms")


def blind(gewinner, vorher):
    import numpy as np
    with KEY.open(encoding="utf8", newline="") as f:
        mapping = list(csv.DictReader(f))
    with BEW.open(encoding="utf8", newline="") as f:
        spalten, *bogen = csv.reader(f)
    namen = [z["datei"] for z in mapping]
    assert len(mapping) == len(bogen) == len({n[7:11] for n in namen}) == 60
    assert all(re.fullmatch(r"satz\d\d-[a-z]{4}\.wav", n) for n in namen)
    assert {p.name for p in TEST.iterdir()} == set(namen) | {BEW.name}
    assert spalten == SPALTEN and [r[0] for r in bogen] == sorted(namen)
    assert all(r[1:] == [""]*4 for r in bogen)
    # Der alte leere Bogen muss sich durch Entfernen der 15 neuen Zeilen bytegenau ergeben.
    alt = set(namen[:45])
    kopf, *daten = BEW.read_bytes().splitlines(keepends=True)
    original = kopf + b"".join(z for z in daten if z.partition(b",")[0].decode() in alt)
    assert hashlib.sha256(original).hexdigest() == vorher["blind/bewertung.csv"][1]
    audio = normalisiert(gewinner)
    for z in mapping:
        datei = z["datei"]
        x, sr = lesen(TEST / datei)
        assert sr == 44100 and abs(rms(x)-10**(-23/20)) < 1e-6 and np.max(np.abs(x)) < .98
        if datei not in alt:
            soll = audio.pop((z["variante"], int(datei[4:6])))
            assert len(x) == len(soll) and np.max(np.abs(soll-x)) <= .5/32768
    assert not audio
    print("60 Blind-WAVs, 60 Schlüsselzeilen, 60 sortierte leere Bewertungen, alte Zeilen identisch.")


def tabelle_ausgeben(zeilen):
    for name in MODELLE:
        for ab in [0, 5]:
            g = [z for z in zeilen if z["variante"] == name and int(z["satz"][4:]) >= ab]
            if not g:
                continue
            felder = [name, f"{ab}–14" if len(g)>1 else "3"]
            for k in ("erstes_audio_s", "abstand12_s", "gesamt_s", "audio_s", "rtf", "ram_mib",
                      "median_hz", "whisper_treffer"):
                stellen = 1 if k in ("ram_mib", "median_hz") else 3
                felder.append(f"{mean(float(z[k]) for z in g):.{stellen}f}".replace(".", ","))
            felder.append(f"{sum(z['lueckenlos']=='ja' for z in g)}/{len(g)}")
            print("| " + " | ".join(felder) + " |")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Prüfung ohne -O starten")
    lokal("pocket")
    vorher = altbestand()
    alle = tabelle(TSV)
    assert len(alle) == 167
    messungen(alle[121:])
    blind(auswahl(alle[121:]), vorher)
    print("167 Messzeilen insgesamt.")
    tabelle_ausgeben(alle[121:])

