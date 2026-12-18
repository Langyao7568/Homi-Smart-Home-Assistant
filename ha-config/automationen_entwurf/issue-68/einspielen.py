"""Löst die Platzhalter für die Automationen aus Issue 68 auf."""

import argparse
import json
import os
import re
import sys
from contextlib import closing
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from pathlib import Path
from urllib.parse import urlsplit


ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER.parents[2] / "werkzeuge"))
from lokal import lokaler_wert


AUTOMATIONS_IDS = (
    "homi_satz_einkaufsliste_handy",
    "homi_einkaufsliste_beim_gehen_a",
    "homi_einkaufsliste_beim_gehen_b",
)
LOKALE_SCHLUESSEL = {
    "notify.HANDY_A": "HANDY_A_DIENST",
    "notify.HANDY_B": "HANDY_B_DIENST",
    "person.PERSON_A": "PERSON_A_ENTITAET",
    "person.PERSON_B": "PERSON_B_ENTITAET",
}
PLATZHALTER = re.compile(r"\b[a-z][a-z0-9_]*\.[A-Z][A-Z0-9_]*\b")


def ersetze_platzhalter(wert, ersatz):
    if isinstance(wert, dict):
        return {key: ersetze_platzhalter(value, ersatz) for key, value in wert.items()}
    if isinstance(wert, list):
        return [ersetze_platzhalter(element, ersatz) for element in wert]
    if isinstance(wert, str):
        return ersatz.get(wert, wert)
    return wert


def lade_automationen():
    ersatz = {}
    for platzhalter, schluessel in LOKALE_SCHLUESSEL.items():
        wert = lokaler_wert(schluessel).strip()
        domain = platzhalter.split(".", 1)[0]
        if not re.fullmatch(rf"{domain}\.[a-z0-9_]+", wert):
            raise SystemExit(f"{schluessel} braucht einen aufgelösten Wert im Format {domain}.<kennung>.")
        ersatz[platzhalter] = wert

    automationen = []
    for kennung in AUTOMATIONS_IDS:
        datei = ORDNER / f"{kennung}.json"
        try:
            entwurf = json.loads(datei.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise SystemExit(f"{datei.name}: Der JSON-Entwurf konnte nicht gelesen werden.") from None
        if not isinstance(entwurf, dict) or entwurf.get("id") != kennung:
            raise SystemExit(f"{datei.name}: Die Automations-ID stimmt nicht mit dem Dateinamen überein.")

        automation = ersetze_platzhalter(entwurf, ersatz)
        if PLATZHALTER.search(json.dumps(automation, ensure_ascii=False)):
            raise SystemExit(f"{datei.name}: Der Entwurf enthält noch einen Platzhalter.")
        automationen.append(automation)
    return automationen


def speichere_automationen(automationen):
    token = os.environ.get("HA_TOKEN", "").strip()
    if not token:
        raise SystemExit("Zum Einspielen fehlt die Umgebungsvariable HA_TOKEN.")

    try:
        url = urlsplit(lokaler_wert("HA_URL").strip())
        host, port = url.hostname, url.port
        if url.scheme not in ("http", "https") or not host or url.username is not None:
            raise ValueError
        if url.query or url.fragment:
            raise ValueError
    except ValueError:
        raise SystemExit("HA_URL muss eine gültige HTTP- oder HTTPS-Basisadresse sein.") from None

    verbindungstyp = HTTPSConnection if url.scheme == "https" else HTTPConnection
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    for automation in automationen:
        kennung = automation["id"]
        pfad = f"{url.path.rstrip('/')}/api/config/automation/config/{kennung}"
        daten = json.dumps(automation, ensure_ascii=False).encode("utf-8")
        try:
            with closing(verbindungstyp(host, port, timeout=15)) as verbindung:
                verbindung.request("POST", pfad, body=daten, headers=headers)
                antwort = verbindung.getresponse()
                if not 200 <= antwort.status < 300:
                    raise SystemExit(f"{kennung}: Speichern fehlgeschlagen (HTTP {antwort.status}).")
                bestaetigung = json.loads(antwort.read())
        except (OSError, ValueError, HTTPException):
            raise SystemExit(f"{kennung}: Keine gültige Antwort beim Speichern.") from None
        if not isinstance(bestaetigung, dict) or bestaetigung.get("result") != "ok":
            raise SystemExit(f"{kennung}: Home Assistant hat das Speichern nicht bestätigt.")
        print(f"{kennung}: gespeichert.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    befehle = parser.add_mutually_exclusive_group(required=True)
    befehle.add_argument("--dry-run", action="store_true", help="Aufgelöste JSON-Entwürfe lokal ausgeben.")
    befehle.add_argument("--ausfuehren", action="store_true", help="Freigegebene Automationen per POST speichern.")
    args = parser.parse_args(argv)

    automationen = lade_automationen()
    if args.dry_run:
        print(json.dumps(automationen, ensure_ascii=False, indent=2))
    else:
        speichere_automationen(automationen)


if __name__ == "__main__":
    main()
