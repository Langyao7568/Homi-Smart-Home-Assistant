"""Lädt und prüft die private Zuhause-Beschreibung ohne Zugriff auf Home Assistant."""

import os
import re
import tomllib
import warnings
from dataclasses import dataclass, field, fields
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
    notify_dienst: str | None = None
    meldungen: bool = True


@dataclass(frozen=True)
class AppEntitaeten:
    assist_satellite: str
    speaking: str
    battery: str
    charging: str
    status: str
    navigieren: str
    bildschirm: str
    media_player: str


@dataclass(frozen=True)
class Satellit:
    kurzname: str
    rolle: str
    notify_dienst: str
    geraetepraefix: str | None = None
    nummer: int | None = None
    timer_entitaet: str | None = None
    pflege_id: str | None = None
    art: str = "kiosk_satellite"
    app: AppEntitaeten | None = None
    raum: str | None = None


@dataclass(frozen=True)
class Automationen:
    seiten_basis: str = ""
    wecker: str | None = None
    wecklicht: str | None = None
    wecksaetze: tuple[str, ...] = ("Guten Morgen.", "Zeit zum Aufstehen.")
    wetter: str = "weather.home"
    lichter_aus: tuple[str, ...] = ()
    abendlicht: tuple[str, ...] = ()
    szenen: tuple[str, ...] = ()
    szenenlichter: tuple[str, ...] = ()
    zweiter_sauger: str | None = None
    saugfragen: tuple[str, ...] = ()
    saugzeiten: tuple[str, ...] = ()
    skript_empfaenger: tuple[str, ...] = ()
    beschreibungen: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Raum:
    bereich: str
    typ: str


@dataclass(frozen=True)
class Nacht:
    entitaet: str
    marke: str
    erlaubt: tuple[str, ...]
    nachtlicht: str
    von: int
    bis: int


@dataclass(frozen=True)
class Regeln:
    geschuetzte_entitaeten: tuple[str, ...]
    alles_aus_domaenen: tuple[str, ...]
    raum_an_aus_domaenen: tuple[str, ...]
    gesperrte_begriffe: tuple[str, ...]
    max_einschalten: int
    skript_schalter: tuple[str, ...]
    druckerbegriffe: tuple[str, ...]
    gruppe_zu_bereich: dict[str, str]
    nacht: Nacht | None
    spitznamen: tuple[str, ...]
    raumbeispiele: dict[str, str]
    wortlaut: dict[str, str]
    haupt_wlan_ausschalten_erlaubt: bool | None = None
    bisheriges_format: bool = False


def geschuetzte_ids(regeln: Regeln | None, entitaeten: list[dict]) -> tuple[str, ...]:
    """Alte Beschreibungen und Dashboard ohne Beschreibung behalten den WLAN-Schutz."""
    if regeln and regeln.haupt_wlan_ausschalten_erlaubt is not False:
        return regeln.geschuetzte_entitaeten
    return tuple(e["entity_id"] for e in entitaeten if e["domain"] == "switch"
                 and re.search(r"wlan_haupt_(?:24|5)_ghz|wlan haupt (?:2[.,]4|5)",
                               f"{e['entity_id']} {e['name']}", re.I))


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
    automationen: Automationen = field(default_factory=Automationen)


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


def _verweis(tabelle, feld, ort, domaene):
    wert = _text(tabelle, feld, ort)
    # Die alten Beispielwerte aus homi.lokal.json enthalten Großbuchstaben.
    if not re.fullmatch(rf"{domaene}\.[a-zA-Z0-9_]+", wert):
        raise ValueError(f"{ort}.{feld} braucht einen Verweis auf {domaene}.")
    return wert


def _kennung(wert, ort):
    if not isinstance(wert, str) or not re.fullmatch("[a-z0-9_]+", wert):
        raise ValueError(f"Ungültige Kennung in {ort}.")
    return wert


def _eintraege(daten: dict, abschnitt: str):
    eintraege = daten.get(abschnitt)
    if not isinstance(eintraege, list) or not eintraege:
        raise ValueError(f"Mindestens ein Eintrag [[{abschnitt}]] ist erforderlich.")
    kurznamen = set()
    for nummer, eintrag in enumerate(eintraege, 1):
        ort = f"{abschnitt}[{nummer}]"
        tabelle = _tabelle(eintrag, ort)
        rolle = _text(tabelle, "rolle", ort)
        if rolle not in ROLLEN:
            raise ValueError(f"{ort} hat eine unbekannte Rolle. Erlaubt sind {', '.join(ROLLEN)}.")
        kurzname = _text(tabelle, "kurzname", ort).strip()
        if kurzname.upper() in kurznamen:
            raise ValueError(f"Doppelter Kurzname in {ort}.")
        kurznamen.add(kurzname.upper())
        yield ort, tabelle, kurzname, rolle


def _menschen(daten):
    for ort, t, kurzname, rolle in _eintraege(daten, "menschen"):
        meldungen = t.get("meldungen", rolle != "gast")
        if not isinstance(meldungen, bool):
            raise ValueError(f"{ort}.meldungen muss true oder false sein.")
        person = _verweis(t, "person_entitaet", ort, "person")
        dienst = (_verweis(t, "notify_dienst", ort, "notify")
                  if meldungen or "notify_dienst" in t else None)
        yield Mensch(kurzname, rolle, person, dienst, meldungen)


def _satelliten(daten):
    nummern, praefixe, timer, entitaeten = set(), set(), set(), set()
    domaenen = {"assist_satellite": "assist_satellite", "speaking": "binary_sensor",
                "battery": "sensor", "charging": "binary_sensor", "status": "sensor",
                "navigieren": "text", "bildschirm": "light", "media_player": "media_player"}
    pflege = {"pruefen"}
    for ort, t, kurzname, rolle in _eintraege(daten, "satelliten"):
        dienst = _verweis(t, "notify_dienst", ort, "notify")
        art = t.get("art", "kiosk_satellite")
        if art not in ("kiosk_satellite", "homi_app"):
            raise ValueError(f"{ort}.art muss kiosk_satellite oder homi_app sein.")
        if art == "kiosk_satellite" and domaenen.keys() & t.keys():
            raise ValueError(f"{ort} enthält App-Entitäten ohne art = homi_app.")
        if art == "kiosk_satellite" and not {"nummer", "geraetepraefix", "timer_entitaet", "pflege_id"} & t.keys():
            yield Satellit(kurzname, rolle, dienst)
            continue
        nr = t.get("nummer")
        if type(nr) is not int or nr < 1:
            raise ValueError(f"{ort}.nummer muss eine positive ganze Zahl sein.")
        prefix = app = raum = None
        if art == "homi_app":
            if "geraetepraefix" in t:
                raise ValueError(f"{ort}.geraetepraefix entfällt bei homi_app.")
            werte = {feld: _entitaet(_verweis(t, feld, ort, dom), f"{ort}.{feld}")
                     for feld, dom in domaenen.items()}
            if len(set(werte.values())) != len(werte) or entitaeten.intersection(werte.values()):
                raise ValueError(f"Doppelte Tablet-Entität in {ort}.")
            entitaeten.update(werte.values())
            app = AppEntitaeten(**werte)
            if "raum" in t:
                raum = _text(t, "raum", ort)
        else:
            prefix = _kennung(t.get("geraetepraefix"), f"{ort}.geraetepraefix")
        kennung = _kennung(t.get("pflege_id", kurzname), f"{ort}.pflege_id")
        zeit = _verweis(t, "timer_entitaet", ort, "timer") if "timer_entitaet" in t else None
        ausloeser = {kennung, kennung + "_laedt"}
        if nr in nummern or prefix in praefixe or ausloeser & pflege or (zeit and zeit in timer):
            raise ValueError(f"Doppelte Tablet-Zuordnung in {ort}.")
        nummern.add(nr)
        if prefix:
            praefixe.add(prefix)
        pflege.update(ausloeser)
        timer.add(zeit)
        yield Satellit(kurzname, rolle, dienst, geraetepraefix=prefix, nummer=nr, timer_entitaet=zeit,
                       pflege_id=kennung, art=art, app=app, raum=raum)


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


def _liste(tabelle: dict, feld: str, *, pflicht=False, ort="regeln") -> tuple[str, ...]:
    werte = tabelle.get(feld, None if pflicht else [])
    if not isinstance(werte, list) or not all(isinstance(w, str) and w.strip() for w in werte):
        raise ValueError(f"{ort}.{feld} muss eine Liste ausgefüllter Texte sein.")
    return tuple(werte)


def _zuordnung(regeln: dict, feld: str, ort="regeln") -> dict[str, str]:
    werte = _tabelle(regeln.get(feld, {}), f"{ort}.{feld}")
    if not all(k.strip() and isinstance(v, str) and v.strip() for k, v in werte.items()):
        raise ValueError(f"{ort}.{feld} braucht ausgefüllte Schlüssel und Texte.")
    return werte


def _automationen(t):
    ort = "automationen"
    werte = {}
    for feld in ("lichter_aus", "abendlicht", "szenen", "szenenlichter"):
        liste = _liste(t, feld, ort=ort)
        domaene = "scene" if feld == "szenen" else "light"
        if any(not _entitaet(e, f"{ort}.{feld}").startswith(domaene + ".") for e in liste):
            raise ValueError(f"{ort}.{feld} braucht Verweise auf {domaene}.")
        werte[feld] = liste
    if bool(werte["szenen"]) != bool(werte["szenenlichter"]):
        raise ValueError("automationen.szenen und szenenlichter gemeinsam angeben.")
    for feld, domaene in (("wecklicht", "light"), ("wetter", "weather"), ("zweiter_sauger", "vacuum")):
        if feld in t:
            werte[feld] = _verweis(t, feld, ort, domaene)
    for feld in ("wecker", "seiten_basis"):
        if feld in t:
            werte[feld] = _text(t, feld, ort)
    if "wecksaetze" in t:
        werte["wecksaetze"] = _liste(t, "wecksaetze", ort=ort)
        if len(werte["wecksaetze"]) < 2:
            raise ValueError("automationen.wecksaetze braucht mindestens zwei Sätze zum Wechseln.")
    for feld in ("saugfragen", "saugzeiten"):
        zeiten = _liste(t, feld, ort=ort)
        if any(not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d", z) for z in zeiten):
            raise ValueError(f"{ort}.{feld} braucht Uhrzeiten im Format HH:MM:SS.")
        werte[feld] = zeiten
    if werte["saugfragen"] or werte["saugzeiten"]:
        if not werte["saugfragen"] or len(werte["saugzeiten"]) != 2 or not werte.get("zweiter_sauger"):
            raise ValueError("Für den Saugplan zweiter_sauger, saugfragen und zwei saugzeiten angeben.")
    dienste = _liste(t, "skript_empfaenger", ort=ort)
    if any(not re.fullmatch(r"notify\.[a-z0-9_]+", dienst) for dienst in dienste):
        raise ValueError("automationen.skript_empfaenger braucht Verweise auf notify.")
    return Automationen(**werte, skript_empfaenger=dienste, beschreibungen=_zuordnung(t, "beschreibungen", ort))


def _domaenen(regeln: dict, feld: str) -> tuple[str, ...]:
    werte = _liste(regeln, feld)
    if not werte or not all(re.fullmatch("[a-z][a-z0-9_]*", w) for w in werte):
        raise ValueError(f"regeln.{feld} muss eine nicht leere Liste von Domänen sein.")
    return werte


def _entitaet(wert: str, ort: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z0-9_]+", wert):
        raise ValueError(f"Ungültige Entitäts-ID in {ort}.")
    return wert


def _nacht(regeln: dict) -> Nacht | None:
    if "nacht" not in regeln:
        return None
    t = _tabelle(regeln["nacht"], "regeln.nacht")
    von, bis = t.get("von", 0), t.get("bis", 6)
    if type(von) is not int or type(bis) is not int or not 0 <= von <= bis <= 24:
        raise ValueError("regeln.nacht braucht ganze Stunden mit 0 <= von <= bis <= 24.")
    return Nacht(
        entitaet=_entitaet(_text(t, "entitaet", "regeln.nacht"), "regeln.nacht.entitaet"),
        marke=_text(t, "marke", "regeln.nacht"),
        erlaubt=_liste(t, "erlaubt", pflicht=True),
        nachtlicht=_text(t, "nachtlicht", "regeln.nacht"),
        von=von, bis=bis,
    )


def _regeln(t: dict) -> Regeln:
    alt = t.get("haupt_wlan_ausschalten_erlaubt")
    if alt is not None:
        if not isinstance(alt, bool):
            raise ValueError("regeln.haupt_wlan_ausschalten_erlaubt muss true oder false sein.")
        if "geschuetzte_entitaeten" in t:
            raise ValueError("Bitte nur geschuetzte_entitaeten oder haupt_wlan_ausschalten_erlaubt angeben.")
        warnings.warn("regeln.haupt_wlan_ausschalten_erlaubt ist veraltet. Bitte geschuetzte_entitaeten "
                      "angeben. Bei false wird das Haupt-WLAN aus dem HA-Abbild geschützt.", stacklevel=3)
    ids = _liste(t, "geschuetzte_entitaeten", pflicht=alt is None)
    for eid in ids:
        _entitaet(eid, "regeln.geschuetzte_entitaeten")
    bisher = alt is not None and t.keys() <= {
        "haupt_wlan_ausschalten_erlaubt", "raum_an_aus_domaenen", "alles_aus_domaenen",
    }
    maximum = t.get("max_einschalten", 3)
    if type(maximum) is not int or maximum < 0:
        raise ValueError("regeln.max_einschalten muss eine nicht negative ganze Zahl sein.")
    return Regeln(
        geschuetzte_entitaeten=ids,
        haupt_wlan_ausschalten_erlaubt=alt,
        alles_aus_domaenen=_domaenen(t, "alles_aus_domaenen"),
        raum_an_aus_domaenen=_domaenen(t, "raum_an_aus_domaenen"),
        bisheriges_format=bisher,
        gesperrte_begriffe=_liste(t, "gesperrte_begriffe", pflicht=not bisher),
        max_einschalten=maximum,
        skript_schalter=_liste(t, "skript_schalter"),
        druckerbegriffe=_liste(t, "druckerbegriffe"),
        gruppe_zu_bereich=_zuordnung(t, "gruppe_zu_bereich"),
        nacht=_nacht(t),
        spitznamen=_liste(t, "spitznamen"),
        raumbeispiele=_zuordnung(t, "raumbeispiele"),
        wortlaut=_zuordnung(t, "wortlaut"),
    )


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
        menschen=tuple(_menschen(daten)),
        satelliten=tuple(_satelliten(daten)),
        automationen=_automationen(_tabelle(daten.get("automationen", {}), "automationen")),
        raeume=tuple(_raeume(daten)),
        regeln=_regeln(regeln),
        anschluss=Anschluss(**{
            feld.name: _text(anschluss, feld.name.upper(), "anschluss")
            for feld in fields(Anschluss) if feld.name.upper() in anschluss
        }),
    )
