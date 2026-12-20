"""Wecker-Wiederholung (Issue 61): Einmal, Werktags oder Täglich.

Ergänzt die bestehende Automation „Homi: Wecker“ um zwei Stellen und legt den
Auswahl-Helfer an. Die Automation wird live gelesen und nur an diesen Stellen
verändert, damit keine Geräte-IDs im öffentlichen Repo stehen.

    --vorschau    Live-Automation lesen, Änderung anzeigen (nichts schreiben)
    --ausfuehren  Sicherung nach lokal/, Helfer anlegen, Automation speichern
    --rueckweg    gesicherte Automation zurückschreiben (Helfer bleibt, stört nicht)
"""

import argparse
import copy
import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen

ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER.parents[2] / "werkzeuge"))

AUTOMATION_ID = "homi_wecker"
WIEDERHOLEN = "input_select.homi_wecker_wiederholen"
AKTIV = "input_boolean.homi_wecker_aktiv"
OPTIONEN = ["Einmal", "Werktags", "Täglich"]
HELFER = {"name": "Homi Wecker wiederholen", "options": OPTIONEN, "initial": "Einmal",
          "icon": "mdi:calendar-sync"}
SICHERUNG = ORDNER / "lokal" / "homi_wecker.vor-wiederholen.json"

# Werktags: nur Montag bis Freitag. Fehlt der Helfer, gilt wie bisher „Einmal“.
TAG_BEDINGUNG = {
    "condition": "template",
    "alias": "Wiederholen: Werktags nur Mo-Fr",
    "value_template": "{{ states('%s') != 'Werktags' or now().isoweekday() <= 5 }}" % WIEDERHOLEN,
}
EINMAL_BEDINGUNG = {
    "condition": "template",
    "alias": "Wiederholen: nur bei Einmal ausschalten",
    "value_template": "{{ states('%s') not in ['Werktags', 'Täglich'] }}" % WIEDERHOLEN,
}


def ist_ausschalten(aktion):
    return (aktion.get("action") == "input_boolean.turn_off"
            and aktion.get("target", {}).get("entity_id") == AKTIV)


def ergaenze_wecker(config):
    """Gibt die Automation mit Wiederholung zurück; mehrfacher Aufruf ändert nichts mehr."""
    neu = copy.deepcopy(config)
    if TAG_BEDINGUNG not in neu["conditions"]:
        neu["conditions"].append(TAG_BEDINGUNG)
    aktionen = neu["actions"]
    for index, aktion in enumerate(aktionen):
        if ist_ausschalten(aktion):
            aktionen[index] = {"if": [EINMAL_BEDINGUNG], "then": [aktion]}
            break
        if aktion.get("if") == [EINMAL_BEDINGUNG]:
            break
    else:
        raise SystemExit("Homi: Wecker enthält das Ausschalten von homi_wecker_aktiv nicht mehr; bitte prüfen.")
    zusatz = " Wiederholen (Issue 61): input_select.homi_wecker_wiederholen Einmal/Werktags/Täglich; nur bei Einmal geht der Wecker danach aus, Werktags weckt nur Mo-Fr."
    if zusatz not in neu.get("description", ""):
        neu["description"] = neu.get("description", "") + zusatz
    return neu


# ---------------------------------------------------------------- Home Assistant
def _basis():
    from lokal import lokaler_wert
    return lokaler_wert("HA_URL").strip().rstrip("/")


def _token():
    token = os.environ.get("HA_TOKEN", "").strip()
    if not token:
        raise SystemExit("HA_TOKEN fehlt.")
    return token


def _rest(methode, pfad, daten=None):
    anfrage = Request(_basis() + pfad, method=methode,
                      data=None if daten is None else json.dumps(daten, ensure_ascii=False).encode("utf-8"),
                      headers={"Authorization": "Bearer " + _token(), "Content-Type": "application/json"})
    with urlopen(anfrage, timeout=15) as antwort:
        return json.loads(antwort.read() or b"null")


def helfer_anlegen():
    """Legt den Helfer über die WebSocket-API an, falls er fehlt (braucht websocket-client)."""
    try:
        _rest("GET", "/api/states/" + WIEDERHOLEN)
        print(WIEDERHOLEN, "existiert schon.")
        return
    except Exception:
        pass
    import websocket  # websocket-client
    ws = websocket.create_connection(_basis().replace("http", "ws", 1) + "/api/websocket", timeout=15)
    try:
        ws.recv()
        ws.send(json.dumps({"type": "auth", "access_token": _token()}))
        if json.loads(ws.recv()).get("type") != "auth_ok":
            raise SystemExit("WebSocket-Anmeldung fehlgeschlagen.")
        ws.send(json.dumps({"id": 1, "type": "input_select/create", **HELFER}, ensure_ascii=False))
        antwort = json.loads(ws.recv())
        if not antwort.get("success"):
            raise SystemExit("Helfer nicht angelegt: %s" % antwort.get("error"))
        print(WIEDERHOLEN, "angelegt.")
    finally:
        ws.close()


def automation_speichern(config):
    antwort = _rest("POST", "/api/config/automation/config/" + AUTOMATION_ID, config)
    if not isinstance(antwort, dict) or antwort.get("result") != "ok":
        raise SystemExit("Home Assistant hat das Speichern nicht bestätigt.")
    print(AUTOMATION_ID, "gespeichert.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modus = parser.add_mutually_exclusive_group(required=True)
    modus.add_argument("--vorschau", action="store_true")
    modus.add_argument("--ausfuehren", action="store_true")
    modus.add_argument("--rueckweg", action="store_true")
    args = parser.parse_args(argv)

    if args.rueckweg:
        automation_speichern(json.loads(SICHERUNG.read_text(encoding="utf-8")))
        return
    live = _rest("GET", "/api/config/automation/config/" + AUTOMATION_ID)
    neu = ergaenze_wecker(live)
    if args.vorschau:
        print(json.dumps({"conditions": neu["conditions"], "erste_aktion": neu["actions"][0]},
                         ensure_ascii=False, indent=2))
        print("geändert:", neu != live)
        return
    if not SICHERUNG.exists():
        SICHERUNG.parent.mkdir(exist_ok=True)
        SICHERUNG.write_text(json.dumps(live, ensure_ascii=False, indent=1), encoding="utf-8")
    helfer_anlegen()
    automation_speichern(neu)


if __name__ == "__main__":
    main()
