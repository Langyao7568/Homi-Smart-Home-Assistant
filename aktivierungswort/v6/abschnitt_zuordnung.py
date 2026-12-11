"""Ordnet VAD-Abschnitte den Vorlesezeilen aus Teil 3 und 4 zu."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import cache
from statistics import median
from typing import TYPE_CHECKING

from aktivierungswort.v5.filter_v5 import ANRUF, HOMI, norm

if TYPE_CHECKING:
    from aktivierungswort.v6.schneide_aufnahme import Wort


ABSCHNITTSLUECKE = 0.45
POSITIONSLUECKE = 0.8
BEFEHLSAEHNLICHKEIT = 0.8
NEGATIVAEHNLICHKEIT = 0.82
POSITIONSAEHNLICHKEIT = 0.35


@dataclass(frozen=True)
class Abschnitt:
    start: float
    ende: float
    text: str
    woerter: tuple[Wort, ...]
    nummern: tuple[int, ...] = (3, 4)


@dataclass(frozen=True)
class Zeilentreffer:
    abschnitte: tuple[Abschnitt, ...]
    woerter: tuple[Wort, ...]
    wert: float
    geteilt: bool = False
    rufstart: float | None = None
    resttext: str = ""
    positionell: bool = False


@dataclass(frozen=True)
class _Kandidat:
    anfang: int
    ende: int
    treffer: tuple[Zeilentreffer, ...]
    punkte: float


def _laute(text):
    return tuple(filter(None, map(norm, text.split())))


def _rufpositionen(laute):
    return [i for i, (anruf, name) in enumerate(zip(laute, laute[1:]))
            if ANRUF.fullmatch(re.sub(r"^he{3,}y$", "hey", anruf)) and HOMI.fullmatch(name)]


def _klang(laute):
    return "".join(laute).replace("heuholen", "heulen").replace("heimweh", "heimweg")


def _aehnlichkeit(soll, ist):
    return SequenceMatcher(None, _klang(soll), _klang(ist), autojunk=False).ratio()


def _folgen(abschnitte):
    for anfang, abschnitt in enumerate(abschnitte):
        erlaubt = set(abschnitt.nummern)
        yield anfang, anfang + 1, (abschnitt,), erlaubt.copy()
        for ende in range(anfang + 1, len(abschnitte)):
            links, rechts = abschnitte[ende - 1:ende + 1]
            if round(rechts.start - links.ende, 9) >= ABSCHNITTSLUECKE:
                break
            erlaubt.intersection_update(rechts.nummern)
            # Ein erneuter Anruf beginnt einen eigenen Versuch.
            if not erlaubt or 0 in _rufpositionen(_laute(rechts.text)):
                break
            yield anfang, ende + 1, tuple(abschnitte[anfang:ende + 1]), erlaubt.copy()


def _ruf(ist, woerter, soll, abschnitte, nachlauf_erlaubt):
    rufe = _rufpositionen(ist)
    wortrufe = _rufpositionen([w.laut for w in woerter])
    for i in reversed(range(len(rufe))):
        anfang = rufe[i]
        fortsetzung = ist[anfang + 2:rufe[i + 1] if i + 1 < len(rufe) else len(ist)]
        if bool(fortsetzung) != (len(soll) > 2):
            continue
        wert = _aehnlichkeit(("hey", "homi", *soll[2:]), ("hey", "homi", *fortsetzung))
        resttext = ""
        if nachlauf_erlaubt:
            # Der letzte Befehl kann zusammen mit Gemurmel im selben Abschnitt liegen.
            for grenze in range(max(1, len(soll) - 3), min(len(soll), len(fortsetzung))):
                befehl = _aehnlichkeit(soll[2:], fortsetzung[:grenze])
                if befehl >= 0.9 and befehl > wert:
                    wert = befehl
                    resttext = " ".join(fortsetzung[grenze:])
        if wert < BEFEHLSAEHNLICHKEIT:
            continue
        vorlauf = None
        rufwoerter = woerter[wortrufe[i]:] if len(wortrufe) == len(rufe) else ()
        if anfang:
            if not rufwoerter or rufwoerter[0].ende <= rufwoerter[0].start:
                continue
            vorlauf = rufwoerter[0].start
        return Zeilentreffer(abschnitte, rufwoerter, wert, rufstart=vorlauf, resttext=resttext)
    return None


def _negativ(ist, woerter, soll, abschnitte, geteilt=False, positionell=False):
    wert = _aehnlichkeit(soll, ist)
    minimum = POSITIONSAEHNLICHKEIT if positionell else NEGATIVAEHNLICHKEIT
    if wert >= minimum and not _rufpositionen(ist):
        return Zeilentreffer(abschnitte, woerter, wert, geteilt=geteilt, positionell=positionell)
    return None


def _paar(woerter, links, rechts, abschnitt, positionell=False):
    if (any(w.start >= w.ende for w in woerter)
            or any(vor.ende > nach.start for vor, nach in zip(woerter, woerter[1:]))):
        return
    for grenze in range(1, len(woerter)):
        teile = (woerter[:grenze], woerter[grenze:])
        treffer = tuple(_negativ(tuple(w.laut for w in teil), teil, soll, (abschnitt,),
                                 geteilt=True, positionell=positionell)
                        for teil, soll in zip(teile, (links, rechts)))
        if all(treffer):
            yield treffer


def _kurzrufpunkte(text, treffer):
    woerter = treffer.woerter
    if len(woerter) < 2:
        return 0
    return (0.15 * (text.rstrip()[-1] == woerter[1].text[-1:])
            + 0.10 * (norm(text.split()[0]) == woerter[0].laut))


def _kandidaten(abschnitte, zeilen):
    ergebnis = [[] for _ in zeilen]
    letzte_rufzeile = max((nr for teil, nr, _, _ in zeilen if teil == 3), default=0)
    for a, b, gruppe, erlaubt in _folgen(abschnitte):
        ist = tuple(laut for abschnitt in gruppe for laut in _laute(abschnitt.text))
        woerter = tuple(w for abschnitt in gruppe for w in abschnitt.woerter)
        for i, (teil, nr, text, soll) in enumerate(zeilen):
            if teil not in erlaubt:
                continue
            treffer = (_ruf(ist, woerter, soll, gruppe, nr == letzte_rufzeile) if teil == 3
                       else _negativ(ist, woerter, soll, gruppe))
            if treffer:
                variantenpunkte = _kurzrufpunkte(text, treffer) if teil == 3 and nr <= 6 else 0
                ergebnis[i].append(_Kandidat(a, b, (treffer,), treffer.wert + variantenpunkte))
            if teil == 4 and len(gruppe) == 1 and i + 1 < len(zeilen):
                for paar in _paar(woerter, soll, zeilen[i + 1][3], gruppe[0]):
                    ergebnis[i].append(_Kandidat(a, b, paar, sum(t.wert for t in paar)))
    return ergebnis


def _neuansaetze(kandidaten, abschnitte, zeilen):
    belegt = defaultdict(set)
    kurze = set()
    for i, zeile in enumerate(kandidaten):
        teil, nr, _, _ = zeilen[i]
        if teil == 3 and nr <= 6:
            kurze.update(k.anfang for k in zeile)
        else:
            for k in zeile:
                belegt[k.anfang].add(i)

    # Eindeutig gleiche Befehle oder Gegenbeispiele hintereinander sind Neuansätze.
    reihenfolge = sorted(belegt)
    wiederholt = {(a, next(iter(belegt[a]))) for a, b in zip(reihenfolge, reihenfolge[1:])
                  if belegt[a] == belegt[b] and len(belegt[a]) == 1}
    kurze = sorted(kurze)
    pausen = [abschnitte[b].start - abschnitte[a].ende for a, b in zip(kurze, kurze[1:])]
    kurz = min(1.0, 0.55 * median(pausen)) if pausen else 0
    # Bei den gleichlautenden kurzen Rufen ist die Pause nur ein Indiz.
    return wiederholt, {a: max(0, kurz - pause) for a, pause in zip(kurze, pausen)}


def _positionsgruppen(abschnitte):
    gruppen = []
    for abschnitt in abschnitte:
        if gruppen and round(abschnitt.start - gruppen[-1][-1].ende, 9) < POSITIONSLUECKE:
            gruppen[-1].append(abschnitt)
        else:
            gruppen.append([abschnitt])
    return tuple(tuple(gruppe) for gruppe in gruppen)


def _positionstreffer(gruppe, zeile, gegenbeispiele):
    teil, _, _, soll = zeile
    if any(teil not in a.nummern for a in gruppe):
        return None
    ist = tuple(laut for abschnitt in gruppe for laut in _laute(abschnitt.text))
    woerter = tuple(w for abschnitt in gruppe for w in abschnitt.woerter)
    if teil == 4:
        return _negativ(ist, woerter, soll, gruppe, positionell=True)
    if not ist or not ANRUF.fullmatch(re.sub(r"^he{3,}y$", "hey", ist[0])):
        return None
    # Ein erkanntes Gegenbeispiel wie „Hey Romy“ darf keine Ruflücke füllen.
    if any(_negativ(ist, woerter, negativ, gruppe) for negativ in gegenbeispiele):
        return None
    wert = _aehnlichkeit(soll, ist)
    if wert >= POSITIONSAEHNLICHKEIT:
        return Zeilentreffer(gruppe, woerter, wert, positionell=True)
    return None


def _positionspaar(gruppe, zeilen):
    if len(gruppe) != 1 or len(zeilen) != 2 or any(z[0] != 4 for z in zeilen):
        return ()
    abschnitt, = gruppe
    if 4 not in abschnitt.nummern or _rufpositionen(_laute(abschnitt.text)):
        return ()
    paare = _paar(abschnitt.woerter, zeilen[0][3], zeilen[1][3], abschnitt, positionell=True)
    schneidbar = (paar for paar in paare if all(
        max(abschnitt.start, t.woerter[0].start) < min(abschnitt.ende, t.woerter[-1].ende)
        for t in paar))
    return max(schneidbar, key=lambda paar: sum(t.wert for t in paar), default=())


def _positionsluecke(abschnitte, zeilen, gegenbeispiele):
    gruppen = _positionsgruppen(abschnitte)

    @cache
    def ab(g, z):
        if g == len(gruppen):
            return ((),) if z == len(zeilen) else ()
        restgruppen = len(gruppen) - g
        restzeilen = len(zeilen) - z
        if not restgruppen <= restzeilen <= 2 * restgruppen:
            return ()
        einzel = _positionstreffer(gruppen[g], zeilen[z], gegenbeispiele)
        paar = _positionspaar(gruppen[g], zeilen[z:z + 2]) if restzeilen > restgruppen else ()
        wege = []
        for treffer in ((einzel,) if einzel else (), paar):
            if treffer:
                wege.extend(treffer + rest for rest in ab(g + 1, z + len(treffer)))
        return tuple(wege[:2])

    wege = ab(0, 0)
    return wege[0] if len(wege) == 1 else ()


def ordne_abschnitte_zu(abschnitte, vorlesetext, nummern=(3, 4)):
    """Liefert Rufe, harte Negative und nicht zugeordnete Abschnitte in Zeitreihenfolge."""
    zeilen = [(teil, nr, text, _laute(text))
              for teil in (3, 4) if teil in nummern
              for nr, text in enumerate(getattr(vorlesetext, f"teil{teil}"), 1)]
    kandidaten = _kandidaten(abschnitte, zeilen)
    wiederholt, kurze_pausen = _neuansaetze(kandidaten, abschnitte, zeilen)

    def schluessel(weg):
        abgedeckt = tuple(i + n for i, k in weg for n in range(len(k.treffer)))
        neuansaetze = sum((k.anfang, i) in wiederholt for i, k in weg)
        punkte = sum(k.punkte - (kurze_pausen.get(k.anfang, 0) if zeilen[i][:2] in kurzen else 0)
                     for i, k in weg)
        return (len(abgedeckt), -neuansaetze, round(punkte, 6),
                tuple(-i for i in abgedeckt), tuple(k.anfang for _, k in weg))

    kurzen = {(3, nr) for nr in range(1, 7)}

    @cache
    def ab(i, anfang):
        if i >= len(zeilen):
            return ()
        wege = [ab(i + 1, anfang)]
        for kandidat in kandidaten[i]:
            if kandidat.anfang >= anfang:
                wege.append(((i, kandidat),) + ab(i + len(kandidat.treffer), kandidat.ende))
        return max(wege, key=schluessel)

    weg = ab(0, 0)
    treffer = {i + n: t for i, kandidat in weg for n, t in enumerate(kandidat.treffer)}
    gegenbeispiele = tuple(_laute(text) for text in vorlesetext.teil4)
    for (i, links), (j, rechts) in zip(weg, weg[1:]):
        start = i + len(links.treffer)
        if zeilen[i][0] == zeilen[j][0] and start < j and links.ende < rechts.anfang:
            luecke = _positionsluecke(abschnitte[links.ende:rechts.anfang],
                                      zeilen[start:j], gegenbeispiele)
            treffer.update(enumerate(luecke, start))
    if weg:
        i, links = weg[-1]
        start = i + len(links.treffer)
        # Am Ende kann ein Abschnitt noch die beiden letzten Gegenbeispiele enthalten.
        if zeilen[i][0] == 4:
            paar = _positionspaar(abschnitte[links.ende:links.ende + 1], zeilen[start:])
            treffer.update(enumerate(paar, start))

    ergebnisse = {3: {}, 4: {}}
    verwendet = set()
    for i, t in sorted(treffer.items()):
        teil, nr, _, _ = zeilen[i]
        ergebnisse[teil][nr] = t
        verwendet.update(t.abschnitte)
    return ergebnisse[3], ergebnisse[4], [a for a in abschnitte if a not in verwendet]
