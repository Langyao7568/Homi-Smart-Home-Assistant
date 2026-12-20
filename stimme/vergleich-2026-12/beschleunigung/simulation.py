"""Nur Archivdaten. Dieselbe Freigabeentscheidung wie im adaptiven Dienst."""
import csv
import json
from statistics import linear_regression

from auswerten import pruefe_antwort
from messen import ANTWORTEN, ROOT, server
from profil import ALT, tabelle
from prototyp import FREIGABE, PRO_ZEICHEN, SOCKEL, Startpuffer

SZENARIEN = (1.5, 1.2, 1.0, .8)


def bloecke(frames):
    """Streaming-Rampe und binärer Rest am Satzende vor dem Stillenschnitt."""
    n = 1
    while frames:
        while n > frames:
            n //= 2
        yield n * 1920
        frames -= n
        n = min(8, n * 2)


def zuordnen(samples, frames):
    # Der erste erhaltene Block kann bis zu drei Fenster des Vorblocks
    # enthalten. Alle folgenden Pakete müssen exakt zur Rampe passen.
    def folgen(teil, pos):
        if teil == len(frames):
            if pos == len(samples):
                yield []
            return
        if pos >= len(samples):
            return
        ramp = list(bloecke(frames[teil]))
        for j, n in enumerate(ramp):
            ende = pos + len(ramp) - j
            if samples[pos] <= n+720 and samples[pos+1:ende] == ramp[j+1:]:
                for rest in folgen(teil + 1, ende):
                    yield [teil] * (ende-pos) + rest

    eindeutig, = folgen(0, 0)
    return eindeutig


def archiv():
    with (ROOT/"profil-alt.tsv").open(encoding="utf8") as f:
        profil = list(csv.DictReader(f, delimiter="\t"))
    daten, kalibrierung = [], []
    for w in (1, 2, 3):
        lauf = f"qwen06-4-last-{w}"
        rows = json.loads((ALT/f"messdaten/{lauf}.json").read_bytes())["messungen"]
        for i, (text, row) in enumerate(zip(ANTWORTEN, rows, strict=True)):
            pruefe_antwort(row)
            saetze = server.take_sentences(text, final=True)[0]
            frames = [int(p["frames"]) for p in profil if p["lauf"] == lauf and int(p["antwort"]) == i]
            assert len(frames) == len(saetze) and row["satz"] == i and row["rate"] == 24000
            samples = row["samples"]
            teile = zuordnen(samples, frames)
            for j, satz in enumerate(saetze):
                dauer = sum(n for n, k in zip(samples, teile, strict=True) if k == j) / 24000
                kalibrierung.append((len(satz), dauer))
            zeiten = row["zeiten_s"].copy()
            zeiten[0] -= server.start_delay(samples[0], None)
            assert zeiten[0] > 0 and samples[0] > row["stille_ms"] * 24
            daten.append(dict(nr=i, w=w, saetze=saetze, teile=teile, zeiten=zeiten, samples=samples,
                              vorlauf=row["stille_ms"]/1000, ende=row["gesamt_s"], audio=row["audio_s"]))
    assert kalibrierung[:26] == kalibrierung[26:52] == kalibrierung[52:]
    b, a = linear_regression(*zip(*kalibrierung[:26]))
    assert (round(a, 6), round(b, 6)) == (SOCKEL, PRO_ZEICHEN)
    return daten


def abspielen(d, faktor):
    """Kausale Freigabe. Erst danach das Defizit mit sämtlichen Paketzeiten prüfen."""
    puffer = Startpuffer(d["saetze"])
    start = None
    pos = 0
    noetig = 0.
    for t, n, teil in zip(d["zeiten"], d["samples"], d["teile"], strict=True):
        t *= faktor
        if start is None:
            if pos and t >= FREIGABE:
                start = FREIGABE
            elif puffer.paket(t, n, teil):
                start = t
        noetig = max(noetig, t - pos / 24000)
        pos += n
    if start is None:
        start = min(FREIGABE, d["ende"] * faktor)
    return start + d["vorlauf"] <= 2.5 and noetig <= start + 1e-10


def rechnung():
    daten = archiv()
    basis = sum(d["ende"] for d in daten) / sum(d["audio"] for d in daten)
    rows = []
    for i in range(len(ANTWORTEN)):
        gruppe = [d for d in daten if d["nr"] == i]
        assert len(gruppe) == 3
        row = dict(antwort=i, saetze=len(gruppe[0]["saetze"]))
        for rtf in SZENARIEN:
            row[f"rtf_{rtf:.1f}"] = sum(abspielen(d, rtf/basis) for d in gruppe)
        rows.append(row)
    tabelle("simulation", rows)
    # Neben dem Raster die physikalische Obergrenze für Freigabe bis zur Frist.
    # Bei der ersten Verletzung jedes einzelnen Pakets würde der Puffer leerlaufen.
    grenzen = []
    for d in daten:
        pos = 0
        for t, n in zip(d["zeiten"], d["samples"], strict=True):
            grenzen.append(basis * (FREIGABE + pos / 24000) / t)
            pos += n
    grenze = min(grenzen)
    raster = [i/100 for i in range(50, int(100 * grenze)+1)]
    ok = [r for r in raster if all(abspielen(d, r/basis) for d in daten)]
    print("Obergrenze RTF", round(grenze, 4), "lückenlos bis RTF", max(ok, default=None),
          "Ausnahmen im Raster", [r for r in raster if ok and r < max(ok) and r not in ok])
    for k in list(rows[0])[2:]:
        print(k, sum(r[k] == 3 for r in rows), "von 18,", sum(r[k] for r in rows), "von 54")


if __name__ == "__main__":
    rechnung()
