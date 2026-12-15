"""Erzeugt die private Zuhause-Beschreibung aus den bisherigen lokalen Werten."""

import argparse
import json
from dataclasses import fields
from pathlib import Path

if __package__:
    from .lokal import lese_lokal_json
    from .zuhause import Anschluss
else:
    from lokal import lese_lokal_json
    from zuhause import Anschluss


REPO = Path(__file__).resolve().parents[1]


def beschreibung(werte: dict) -> str:
    def text(schluessel: str) -> str:
        wert = werte.get(schluessel)
        if not isinstance(wert, str) or not wert.strip():
            raise SystemExit(f"{schluessel} fehlt in homi.lokal.json oder ist kein ausgefüllter Text.")
        # TOML verbietet auch das unmaskierte Steuerzeichen DEL.
        return json.dumps(wert, ensure_ascii=False).replace("\x7f", "\\u007f")

    schluessel = [feld.name.upper() for feld in fields(Anschluss)]
    anschluss = "\n".join(f"{name} = {text(name)}" for name in schluessel)
    return f"""[persoenlichkeit]
name = "Homi"
weckwort = "Hey Homi"
stimme = "tts.homi_stimme"

[[menschen]]
kurzname = "a"
rolle = "erwachsener"
person_entitaet = {text("PERSON_A_ENTITAET")}
notify_dienst = {text("HANDY_A_DIENST")}

[[menschen]]
kurzname = "b"
rolle = "erwachsener"
person_entitaet = {text("PERSON_B_ENTITAET")}
notify_dienst = {text("HANDY_B_DIENST")}

[[satelliten]]
kurzname = "buero"
rolle = "erwachsener"
notify_dienst = {text("TABLET_BUERO_DIENST")}

[[satelliten]]
kurzname = "schlafzimmer"
rolle = "erwachsener"
notify_dienst = {text("TABLET_SCHLAFZIMMER_DIENST")}

[regeln]
haupt_wlan_ausschalten_erlaubt = false
alles_aus_domaenen = ["light"]
raum_an_aus_domaenen = ["light", "cover", "fan", "media_player"]

[anschluss]
{anschluss}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--ueberschreiben", action="store_true", help="Bestehende Zuhause-Beschreibung ersetzen")
    argumente = parser.parse_args()
    ziel = REPO / "zuhause" / "zuhause.toml"
    try:
        werte = lese_lokal_json(REPO / "homi.lokal.json")
    except OSError:
        raise SystemExit("homi.lokal.json konnte nicht gelesen werden.") from None

    try:
        inhalt = beschreibung(werte).encode("utf-8")
        ziel.parent.mkdir(exist_ok=True)
        with ziel.open("wb" if argumente.ueberschreiben else "xb") as datei:
            datei.write(inhalt)
    except FileExistsError:
        raise SystemExit("zuhause/zuhause.toml existiert bereits. Ersetzen nur mit --ueberschreiben.") from None
    except (OSError, UnicodeError):
        raise SystemExit("zuhause/zuhause.toml konnte nicht geschrieben werden.") from None
    print("zuhause/zuhause.toml wurde geschrieben.")


if __name__ == "__main__":
    main()
