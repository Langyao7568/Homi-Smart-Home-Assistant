"""Lädt und prüft die private Zuhause-Beschreibung ohne Zugriff auf Home Assistant."""

import os
import re
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path


ROLLEN = ("erwachsener", "kind", "gast")
STANDARD_NAME = "Homi"
RAUMTYPEN = ("wohnzimmer", "schlafzimmer", "kueche", "bad", "werkstatt", "technik", "buero", "sonstiges")


@dataclass(frozen=True)
class Persoenlichkeit:
    name: str
    weckwort: str
    stimme: str
    gesicht: str = "homi"
    erkennungshinweis: str | None = None


@dataclass(frozen=True)
class Mensch:
    kurzname: str
    rolle: str
    person_entitaet: str
    notify_dienst: str


@dataclass(frozen=True)
class Satellit:
    kurzname: str
    rolle: str
    notify_dienst: str


@dataclass(frozen=True)
class Raum:
    bereich: str
    typ: str


@dataclass(frozen=True)
class Regeln:
    haupt_wlan_ausschalten_erlaubt: bool
    alles_aus_domaenen: tuple[str, ...]
    raum_an_aus_domaenen: tuple[str, ...]


@dataclass(frozen=True)
class Anschluss:
    ha_url: str | None = None
    pc1_host: str | None = None
    pc2_host: str | None = None
    drucker_x1c_host: str | None = None
    drucker_x2d_host: str | None = None
    sauger_entitaet: str | None = None


@dataclass(frozen=True)
class Zuhause:
    persoenlichkeit: Persoenlichkeit
    menschen: tuple[Mensch, ...]
    satelliten: tuple[Satellit, ...]
    regeln: Regeln
    anschluss: Anschluss
    raeume: tuple[Raum, ...] = ()


def zuhause_pfad(basis: Path = Path(__file__).resolve().parents[1]) -> Path:
    pfad = os.environ.get("HOMI_ZUHAUSE", "")
    return Path(pfad) if pfad.strip() else basis / "zuhause" / "zuhause.toml"


def _text(tabelle: dict, feld: str, ort: str) -> str:
    wert = tabelle.get(feld)
    if not isinstance(wert, str) or not wert.strip():
        raise ValueError(f"{ort}.{feld} fehlt oder ist kein ausgefüllter Text.")
    return wert


def _tabelle(wert, ort: str) -> dict:
    if not isinstance(wert, dict):
        raise ValueError(f"Abschnitt {ort} fehlt oder ist keine TOML-Tabelle.")
    return wert


def _eintraege(daten: dict, abschnitt: str, klasse):
    eintraege = daten.get(abschnitt)
    if not isinstance(eintraege, list) or not eintraege:
        raise ValueError(f"Mindestens ein Eintrag [[{abschnitt}]] ist erforderlich.")
    kurznamen = set()
    for nummer, eintrag in enumerate(eintraege, 1):
        ort = f"{abschnitt}[{nummer}]"
        tabelle = _tabelle(eintrag, ort)
        werte = {feld.name: _text(tabelle, feld.name, ort) for feld in fields(klasse)}
        if werte["rolle"] not in ROLLEN:
            raise ValueError(f"{ort} hat eine unbekannte Rolle. Erlaubt sind {', '.join(ROLLEN)}.")
        werte["kurzname"] = werte["kurzname"].strip()
        kurzname = werte["kurzname"].upper()
        if kurzname in kurznamen:
            raise ValueError(f"Doppelter Kurzname in {ort}.")
        kurznamen.add(kurzname)
        yield klasse(**werte)


def _raeume(daten: dict):
    eintraege = daten.get("raeume", [])
    if not isinstance(eintraege, list):
        raise ValueError("Für Räume je einen Eintrag [[raeume]] verwenden.")
    bereiche = set()
    for nummer, eintrag in enumerate(eintraege, 1):
        ort = f"raeume[{nummer}]"
        tabelle = _tabelle(eintrag, ort)
        bereich = _text(tabelle, "bereich", ort).strip()
        typ = _text(tabelle, "typ", ort)
        if typ not in RAUMTYPEN:
            raise ValueError(f"{ort}.typ ist unbekannt. Erlaubt sind {', '.join(RAUMTYPEN)}.")
        if bereich.casefold() in bereiche:
            raise ValueError(f"Doppelter Bereich in {ort}.")
        bereiche.add(bereich.casefold())
        yield Raum(bereich, typ)


def raumtyp_raten(name: str) -> str:
    name = name.casefold().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue"}))
    for wort in re.findall("[a-z]+", name):
        if wort in RAUMTYPEN:
            return wort
        if wort in ("badezimmer", "gaestebad", "duschbad"):
            return "bad"
        if wort == "technikraum":
            return "technik"
        if wort == "arbeitszimmer":
            return "buero"
        if wort == "wohnkueche":
            return "kueche"
    return "sonstiges"


def _domaenen(regeln: dict, feld: str) -> tuple[str, ...]:
    werte = regeln.get(feld)
    if not isinstance(werte, list) or not werte or not all(isinstance(w, str) and w.strip() for w in werte):
        raise ValueError(f"regeln.{feld} muss eine nicht leere Liste von Domänen sein.")
    return tuple(werte)


def lade_zuhause(pfad: Path | None = None) -> Zuhause:
    """Liest die Zuhause-Beschreibung. Fehlermeldungen nennen Felder ohne private Werte."""
    if pfad is None:
        pfad = zuhause_pfad()
    try:
        with pfad.open("rb") as datei:
            daten = tomllib.load(datei)
    except tomllib.TOMLDecodeError as fehler:
        zeile = getattr(fehler, "lineno", None)
        spalte = getattr(fehler, "colno", None)
        if zeile is None:
            # Vor Python 3.14 steht die Position nur im Meldungstext.
            position = re.search(r"\(at line ([0-9]+), column ([0-9]+)\)$", str(fehler))
            if position:
                zeile, spalte = position.groups()
        ort = f" in Zeile {zeile}, Spalte {spalte}" if zeile is not None else ""
        raise ValueError(f"Ungültiges TOML{ort}.") from None
    except UnicodeDecodeError:
        raise ValueError("Die Zuhause-Beschreibung muss als UTF-8 gespeichert sein.") from None

    persoenlichkeit = _tabelle(daten.get("persoenlichkeit"), "persoenlichkeit")
    gesicht = persoenlichkeit.get("gesicht", Persoenlichkeit.gesicht)
    if gesicht != "homi":
        raise ValueError('persoenlichkeit.gesicht ist nicht verfügbar. Unterstützt wird nur "homi".')
    regeln = _tabelle(daten.get("regeln"), "regeln")
    wlan = regeln.get("haupt_wlan_ausschalten_erlaubt")
    if not isinstance(wlan, bool):
        raise ValueError("regeln.haupt_wlan_ausschalten_erlaubt muss true oder false sein.")

    anschluss = _tabelle(daten.get("anschluss", {}), "anschluss")
    return Zuhause(
        persoenlichkeit=Persoenlichkeit(
            name=_text(persoenlichkeit, "name", "persoenlichkeit"),
            weckwort=_text(persoenlichkeit, "weckwort", "persoenlichkeit"),
            stimme=_text(persoenlichkeit, "stimme", "persoenlichkeit"),
            gesicht=gesicht,
            erkennungshinweis=(_text(persoenlichkeit, "erkennungshinweis", "persoenlichkeit")
                               if "erkennungshinweis" in persoenlichkeit else None),
        ),
        menschen=tuple(_eintraege(daten, "menschen", Mensch)),
        satelliten=tuple(_eintraege(daten, "satelliten", Satellit)),
        raeume=tuple(_raeume(daten)),
        regeln=Regeln(
            haupt_wlan_ausschalten_erlaubt=wlan,
            alles_aus_domaenen=_domaenen(regeln, "alles_aus_domaenen"),
            raum_an_aus_domaenen=_domaenen(regeln, "raum_an_aus_domaenen"),
        ),
        anschluss=Anschluss(**{
            feld.name: _text(anschluss, feld.name.upper(), "anschluss")
            for feld in fields(Anschluss) if feld.name.upper() in anschluss
        }),
    )
