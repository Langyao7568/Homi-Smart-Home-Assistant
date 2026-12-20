"""Schneidet einzeln erkannte Rufe und Befehlsteile aus den Tablet-Aufnahmen."""

import argparse
import re
import shutil
import sys
from dataclasses import dataclass, field, replace
from difflib import SequenceMatcher
from functools import cache
from itertools import pairwise
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aktivierungswort.v7.zuordnung import DATEN, HIER, SPRECHER, ZUORDNUNG, lese_zuordnung

ANRUFE = ("hey", "ey", "hei", "hallo")


@dataclass(frozen=True)
class Abschnitt:
    start: int  # Samples in der Aufnahme, Wortzeiten relativ zum Abschnitt
    ende: int
    text: str
    woerter: list
    treffer: dict[int, int] = field(default_factory=dict)  # Wortindex → Befehlsnummer
    geteilt: bool = False


def _rms(audio):
    """Energie in 10-ms-Frames."""
    import numpy as np
    from aktivierungswort.v6.schneide_aufnahme import RATE

    block = RATE // 100
    signal = audio[:len(audio) // block * block].reshape(-1, block)
    return np.sqrt(np.mean(signal ** 2, axis=1))


def _sprachframes(audio):
    import numpy as np

    rms = _rms(audio)
    hoerbar = rms[rms > 1e-5]
    if not len(hoerbar):
        return np.array([], dtype=int)
    schwelle = max(1e-5, np.quantile(hoerbar, 0.9) * 0.05)
    return np.flatnonzero(rms >= schwelle)


def segmente(audio, art):
    """Getrennte Pausenschwellen für Rufe und Satzpausen."""
    import numpy as np
    from aktivierungswort.v6.schneide_aufnahme import RATE, WHISPER_RAND

    block = RATE // 100
    aktiv = _sprachframes(audio)
    pause = 32 if art == "rufe" else 55
    gruppen = np.split(aktiv, np.flatnonzero(np.diff(aktiv) > pause) + 1)
    sprache = [(int(g[0]) * block, (int(g[-1]) + 1) * block) for g in gruppen if len(g) >= 10]
    # Whisper braucht Kontext, aber kein Stück der Nachbaräußerung.
    grenzen = [0] + [(b + c) // 2 for (_, b), (c, _) in zip(sprache, sprache[1:])] + [len(audio)]
    return [(max(grenzen[i], a - WHISPER_RAND), min(grenzen[i + 1], b + WHISPER_RAND))
            for i, (a, b) in enumerate(sprache)]


def _pausenmitte(audio, von, bis):
    """Mitte der längsten leisen Stelle im Zeitfenster, sonst Energieminimum."""
    import numpy as np
    from aktivierungswort.v6.schneide_aufnahme import RATE

    start = max(0, round(von * RATE))
    rms = _rms(audio[start:round(bis * RATE)])
    if not len(rms):
        return min(len(audio) / RATE, (von + bis) / 2)
    leise = rms <= max(rms.min(), np.quantile(rms, 0.9) * 0.05)
    grenzen = np.flatnonzero(np.diff(np.r_[False, leise, False]))
    a, b = max(zip(grenzen[::2], grenzen[1::2]), key=lambda paar: paar[1] - paar[0])
    return start / RATE + (a + b) / 200


def _abgleich(texte, befehle):
    """Ordnet exakte Worttreffer in Vorlesereihenfolge den Befehlsnummern zu.

    Abschnittsgrenzen sind keine Satzgrenzen. Ein Befehl kann über zwei
    Abschnitte verteilt sein und umgekehrt.
    """
    from aktivierungswort.v6 import schneide_aufnahme as v6

    soll = [v6._laut(s).removeprefix("hey homi ").split() for s in befehle]
    nummern = [nr for nr, satz in enumerate(soll) for _ in satz]
    ist = [w.laut for woerter in texte for w in woerter]
    vergleich = SequenceMatcher(None, ist, [w for satz in soll for w in satz], autojunk=False)
    treffer = {}
    for a, b, n in vergleich.get_matching_blocks():
        for i in range(n):
            treffer[a + i] = nummern[b + i]

    versatz = 0
    for woerter in texte:
        lokal = {i: treffer[versatz + i] for i in range(len(woerter)) if versatz + i in treffer}
        # Ein vollständig wiederholter Befehl hat keinen zweiten Platz im Soll.
        if not lokal:
            laute = [w.laut for w in woerter]
            for nr, satz in enumerate(soll):
                if satz and laute[-len(satz):] == satz:
                    lokal = dict.fromkeys(range(len(laute) - len(satz), len(laute)), nr)
                    break
        yield lokal
        versatz += len(woerter)


def _abschnitte(audio, transkripte, art, befehle):
    """Teilt erst nach der Transkription, damit die Cache-Schlüssel gleich bleiben."""
    from aktivierungswort.v6.schneide_aufnahme import RATE

    if art == "rufe":
        yield from transkripte
        return

    abgleich = _abgleich([t.woerter for t in transkripte], befehle)
    for teil, treffer in zip(transkripte, abgleich):
        start, ende, woerter = teil.start, teil.ende, teil.woerter
        grenzen = [(0, start)]
        for i, j in pairwise(treffer):
            if treffer[i] == treffer[j]:
                continue
            k = next((p for p in range(i + 1, j) if woerter[p].laut in ("hey", "ey")), i + 1)
            pause = _pausenmitte(audio[start:ende], woerter[i].ende, woerter[k].start)
            schnitt = start + round(pause * RATE)
            if grenzen[-1][1] < schnitt < ende:
                grenzen.append((k, schnitt))
        if len(grenzen) == 1:
            yield replace(teil, treffer=treffer)
            continue
        grenzen.append((len(woerter), ende))
        for (i, a), (j, b) in pairwise(grenzen):
            versatz = (a - start) / RATE
            worte = [replace(w, start=max(0, w.start - versatz), ende=w.ende - versatz)
                     for w in woerter[i:j]]
            lokal = {p - i: nr for p, nr in treffer.items() if i <= p < j}
            yield Abschnitt(a, b, " ".join(w.text for w in worte), worte, lokal, geteilt=True)


def _bekannt(laute, befehle):
    """Dasselbe Vokabular für die Rufentscheidung und den anonymisierten Bericht."""
    from aktivierungswort.v5.filter_v5 import HOMI, norm

    wortschatz = {norm(w) for satz in befehle for w in satz.split()}
    wortschatz.update("hey hallo ey hoi hei hej homi hi äh ähm".split())
    return [w in wortschatz or bool(HOMI.fullmatch(w)) for w in laute]


def aufteilen(audio, woerter, art, befehle, treffer=None):
    """Liefert Ausschnitte relativ zum Whisper-Abschnitt und ggf. den Ablehnungsgrund."""
    import numpy as np
    from aktivierungswort.v6 import schneide_aufnahme as v6

    def ausschnitt(a, b):
        return audio[max(0, round(a * v6.RATE)):round(b * v6.RATE)]

    if not woerter:
        return {}, "kein Wort erkannt"
    laute = [w.laut for w in woerter]
    homi = [i for i, laut in enumerate(laute) if v6.HOMI.fullmatch(laut)]
    if (any(w.start < 0 or w.ende < w.start for w in woerter)
            or any(a.start > b.start for a, b in zip(woerter, woerter[1:]))):
        return {}, "ungültige Wortzeiten"
    if len(homi) > 1 or sum(w in ANRUFE for w in laute) > 1:
        return {}, "mehrere Rufe"
    bekannt = _bekannt(laute, befehle)
    if art == "rufe":
        if not 0.7 <= len(audio) / v6.RATE <= 2.2:
            return {}, "Abschnitt zu kurz oder zu lang"
        erstes = next((w for w, ok in zip(laute, bekannt) if ok), None)
        if erstes == "hoi":
            return {}, "abgebrochener Ruf (hoi)"
        if erstes is not None and erstes not in ANRUFE:
            return {}, "kein eindeutiger Ruf"
        aktiv = _sprachframes(audio)
        if len(aktiv) < 10:
            return {}, "keine Sprache"
        start = min(woerter[0].start, aktiv[0] / 100) - v6.RAND
        ende = (aktiv[-1] + 1) / 100 + v6.RAND
        return {"positiv": ausschnitt(start, ende)}, ""

    if treffer is None:
        treffer = next(_abgleich([woerter], befehle))
    erstes = min(treffer, default=len(woerter))
    hey = next((i for i, w in enumerate(laute) if w in ("hey", "ey")), None)
    if hey is not None and (hey >= erstes or any(bekannt[:hey])):
        return {}, "kein eindeutiger Ruf"
    if any(v6.HOMI.fullmatch(w) or v6.ANRUF.fullmatch(w) or w in ("hoi", "hallo")
           for w in laute[erstes:]):
        return {}, "weiterer möglicher Anruf im Befehl"

    clips = {}
    grund = ""
    # Keine Überlappung mit einem vorangehenden (auch unsicheren) Homi.
    davor = max((w.ende for w in woerter[:erstes]), default=0)
    ab = max(davor, woerter[erstes].start) if treffer else None
    if hey is not None:
        start = woerter[hey].start
        if ab is not None:
            ende = ab
        else:
            ende = _pausenmitte(audio, start + 0.6, start + 1.2)
            if homi == [hey + 1]:
                ende = max(ende, woerter[hey + 1].ende)
        ruf = ausschnitt(start - v6.RAND, ende)
        if not 0.4 <= len(ruf) / v6.RATE <= 2.2 or not np.any(np.abs(ruf) > 1e-5):
            return {}, "Ruf zu kurz, zu lang oder still"
        clips["positiv"] = ruf
        if ab is None:
            return clips, "kein sicheres Befehlswort"
    elif ab is not None:
        grund = "Befehl ohne Ruf"
    else:
        return {}, "kein eindeutiger Ruf"

    befehl = ausschnitt(ab, woerter[-1].ende + v6.RAND)
    if len(befehl) >= 0.2 * v6.RATE and np.any(np.abs(befehl) > 1e-5):
        clips["negativ"] = befehl
    else:
        grund = "Befehl zu kurz oder still"
    return clips, grund


def berichtstext(text, befehle):
    # Freie Whisper-Texte bleiben im lokalen Cache. Im Bericht nur Vokabular der Aufnahme.
    from aktivierungswort.v5.filter_v5 import norm

    laute = list(map(norm, text.split()))
    return " ".join(w if ok else "…" for w, ok in zip(laute, _bekannt(laute, befehle))) or "–"


def _regel(abschnitt, clips):
    from aktivierungswort.v5.filter_v5 import HOMI

    if abschnitt.geteilt:
        return "geteilt"
    if not clips:
        return "–"
    woerter = abschnitt.woerter
    if ("positiv" in clips and (len(woerter) == 2 or min(abschnitt.treffer, default=None) == 2)
            and woerter[0].laut in ANRUFE and HOMI.fullmatch(woerter[1].laut)):
        return "sicher"
    return "Befehlsabgleich" if abschnitt.treffer else "unsicheres Homi"


def schneide(roh, aufnahmen, befehle, daten, bericht):
    import numpy as np
    import soundfile as sf
    from aktivierungswort.v6 import schneide_aufnahme as v6
    from aktivierungswort.v6.abnahme_v6 import schreibe_atomar

    modell = cache(v6._whisper_modell)
    zeilen = ["# Schnitt der Tablet-Aufnahmen v7", "",
              "Unbekannte Wörter sind mit … gekennzeichnet. Volltext nur im lokalen Cache.", ""]
    geschrieben = set()
    proben = {(s, unsicher): [] for s in SPRECHER for unsicher in (False, True)}
    ordner = [daten / s / "echt" / k for s in SPRECHER
              for k in ("positiv", "test_positiv", "negativ", "test_negativ", "verworfen")]
    probe = daten / "hoerprobe"
    for ziel in [*ordner, probe]:
        ziel.mkdir(parents=True, exist_ok=True)

    for a in aufnahmen.values():
        pfad = roh / a.datei
        audio = v6.lade(pfad)
        sha = v6._datei_sha256(pfad)
        tabelle = ["| Nr. | Abschnitt | Ziel und Dauer | Regel | Grund | Erkannt |", "|---|---|---|---|---|---|"]
        rufe = negative = verworfen = 0
        transkripte = []
        for start, ende in segmente(audio, a.art):
            text, zeiten = v6._transkribiere_abschnitt(audio[start:ende], sha, daten, start, ende, modell)
            transkripte.append(Abschnitt(start, ende, text, v6._woerter(zeiten)))
        teile = _abschnitte(audio, transkripte, a.art, befehle)
        for nr, abschnitt in enumerate(teile, 1):
            teil = audio[abschnitt.start:abschnitt.ende]
            clips, grund = aufteilen(teil, abschnitt.woerter, a.art, befehle, abschnitt.treffer)
            regel = _regel(abschnitt, clips)
            rufe += "positiv" in clips
            negative += "negativ" in clips
            if not clips:
                clips["verworfen"] = teil
                verworfen += 1
            ausgabe = []
            for klasse, clip in clips.items():
                ziel = a.ziel(klasse)
                wav = daten / a.sprecher / "echt" / ziel / f"{a.kennung}_{nr:02d}.wav"
                spitze = np.max(np.abs(clip))
                if spitze > 0.99:
                    clip = clip * (0.95 / spitze)
                sf.write(wav, clip, v6.RATE, subtype="PCM_16")
                geschrieben.add(wav)
                ausgabe.append(f"{ziel} {len(clip) / v6.RATE:.2f} s")
                if klasse == "positiv":
                    proben[a.sprecher, regel == "unsicheres Homi"].append(wav)
            zeit = f"{abschnitt.start / v6.RATE:.2f}–{abschnitt.ende / v6.RATE:.2f} s"
            tabelle.append(f"| {nr:02d} | {zeit} | {', '.join(ausgabe)} | {regel} | {grund or '–'} | "
                           f"{berichtstext(abschnitt.text, befehle)} |")
        bilanz = f"{rufe} Rufe, {negative} Befehlsteile, {verworfen} verworfen"
        print(a.kennung, bilanz, flush=True)
        zeilen.extend([f"## {a.kennung} ({a.rolle})", "", bilanz, "", *tabelle, ""])

    for clips in proben.values():
        for i in np.linspace(0, len(clips) - 1, min(3, len(clips)), dtype=int):
            ziel = probe / clips[i].name
            shutil.copyfile(clips[i], ziel)
            geschrieben.add(ziel)
    # Nur eigene, veraltete Ausgaben entfernen, auch nach einer Rollenänderung.
    for ziel in [*ordner, probe]:
        for wav in ziel.glob("sprecher_*.wav"):
            if wav not in geschrieben and re.fullmatch(r"sprecher_[ab]_[\d.]+m_(rufe|befehl)_\d+\.wav", wav.name):
                wav.unlink()
    schreibe_atomar(bericht, "\n".join(zeilen))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zuordnung", type=Path, default=ZUORDNUNG)
    parser.add_argument("--trocken", action="store_true")
    args = parser.parse_args(argv)
    aufnahmen, befehle = lese_zuordnung(args.zuordnung)
    roh = args.zuordnung.parent / "roh"
    for a in aufnahmen.values():
        if not (roh / a.datei).is_file():
            parser.error(f"Fehlende Aufnahme für {a.kennung}")
        klassen = ["positiv", "negativ", "verworfen"] if a.art == "befehl" else ["positiv", "verworfen"]
        ziele = ", ".join(a.ziel(k) for k in klassen)
        print(f"{a.datei} ({a.kennung}, {a.rolle}) -> v7/daten_v7/{a.sprecher}/echt/{{{ziele}}}")
    if not args.trocken:
        schneide(roh, aufnahmen, befehle, DATEN, HIER / "SCHNITT_v7.md")


if __name__ == "__main__":
    main()
