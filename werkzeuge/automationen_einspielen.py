"""Bestehende HA-Automationen abgleichen. Nur Claude führt Änderungen nach Freigabe aus."""

import argparse
import json
import os
from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from .automationen_erzeugen import ZIEL
    from .automationen_vergleich import gleich, lesen, live_lesen, nach_id, pfade
    from .ha_bestand import Fehler, ZUHAUSE, json_schreiben
    from .lokal import lokaler_wert
else:
    from automationen_erzeugen import ZIEL
    from automationen_vergleich import gleich, lesen, live_lesen, nach_id, pfade
    from ha_bestand import Fehler, ZUHAUSE, json_schreiben
    from lokal import lokaler_wert


SICHERUNG = ZUHAUSE / "sicherung"


class Rest:
    def __init__(self):
        token = os.environ.get("HA_TOKEN", "").strip()
        if not token:
            raise Fehler("HA_TOKEN fehlt.")
        url = urlsplit(lokaler_wert("HA_URL").strip())
        if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
                or url.query or url.fragment):
            raise Fehler("HA_URL muss eine gültige HTTP- oder HTTPS-Basisadresse sein.")
        self.url = url
        self.headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def anfrage(self, k, config=None):
        typ = HTTPSConnection if self.url.scheme == "https" else HTTPConnection
        pfad = f"{self.url.path.rstrip('/')}/api/config/automation/config/{k}"
        methode = "GET" if config is None else "POST"
        body = None if config is None else json.dumps(config, ensure_ascii=False).encode("utf-8")
        try:
            with closing(typ(self.url.hostname, self.url.port, timeout=15)) as verbindung:
                verbindung.request(methode, pfad, body=body, headers=self.headers)
                antwort = verbindung.getresponse()
                if not 200 <= antwort.status < 300:
                    raise Fehler(f"{k} – {methode} fehlgeschlagen (HTTP {antwort.status}).")
                return json.loads(antwort.read())
        except (OSError, ValueError, HTTPException):
            raise Fehler(f"{k} – keine gültige Antwort auf {methode}.") from None

    def lesen(self, k):
        return self.anfrage(k)

    def schreiben(self, k, config):
        antwort = self.anfrage(k, config)
        if not isinstance(antwort, dict) or antwort.get("result") != "ok":
            raise Fehler(f"{k} – Speichern nicht bestätigt.")


class Export:
    """Nur für den Offline-Probelauf. Ohne Verbindung und ohne Schreibmethode."""

    def __init__(self, pfad):
        self.live = live_lesen(pfad)

    def lesen(self, k):
        return self.live.get(k)


def pruefe_config(k, config):
    if (not isinstance(config, dict) or config.get("id") != k or not k.startswith("homi_")
            or not isinstance(config.get("triggers"), list) or not isinstance(config.get("actions"), list)):
        raise Fehler("Automation fehlt oder hat ein unerwartetes Format. Abbruch.")


def anwenden(ha, vorher, soll):
    for k, alt in vorher.items():
        if not gleich(alt, ha.lesen(k)):
            raise Fehler(f"{k} wurde zwischenzeitlich geändert. Abbruch vor dem Überschreiben.")
        ha.schreiben(k, soll[k])
    for k, config in soll.items():
        if not gleich(config, ha.lesen(k)):
            raise Fehler(f"{k} – Sollstand nicht erreicht.")
    print(f"Sollstand geprüft. {len(vorher)} von {len(soll)} Automationen geändert.")


def einspielen(ha, configs, *, ausfuehren=False, ordner=SICHERUNG):
    soll = nach_id(configs)
    if not soll:
        raise Fehler("Leere Automationsliste.")
    vorher = {}
    for k, config in soll.items():
        pruefe_config(k, config)
        alt = ha.lesen(k)
        pruefe_config(k, alt)
        unterschiede = list(pfade(config, alt))
        if unterschiede:
            vorher[k] = alt
            for pfad in unterschiede:
                print(k, pfad)
    if not ausfuehren:
        wort = "Änderung" if len(vorher) == 1 else "Änderungen"
        print(f"Probelauf beendet. {len(vorher)} {wort} bei {len(soll)} Automationen geplant.")
        return None
    if not vorher:
        print("Keine Änderungen erforderlich.")
        return None
    zeit = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S-%fZ")
    pfad = ordner / f"automationen-{zeit}.json"
    plan = {"art": "automationen", "version": 1, "vorher": list(vorher.values()),
            "nachher": [soll[k] for k in vorher]}
    json_schreiben(pfad, plan)
    print("Sicherung für --zurueck", pfad, flush=True)
    anwenden(ha, vorher, soll)
    return pfad


def zurueck(ha, plan):
    if not isinstance(plan, dict) or plan.get("art") != "automationen" or plan.get("version") != 1:
        raise Fehler("Ungültige Automationssicherung.")
    alt, neu = nach_id(plan.get("vorher")), nach_id(plan.get("nachher"))
    if not alt or alt.keys() != neu.keys():
        raise Fehler("Unvollständige Automationssicherung.")
    # Vor dem ersten POST alle Konflikte ausschließen. Nach einem Teilabbruch
    # dürfen sowohl alte als auch bereits eingespielte Fassungen vorkommen.
    aenderungen = {}
    for k, config in alt.items():
        pruefe_config(k, config)
        pruefe_config(k, neu[k])
        aktuell = ha.lesen(k)
        if gleich(aktuell, config):
            continue
        if not gleich(aktuell, neu[k]):
            raise Fehler(f"{k} wurde inzwischen geändert. Rückweg abgebrochen.")
        aenderungen[k] = aktuell
    anwenden(ha, aenderungen, alt)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modus = parser.add_mutually_exclusive_group()
    modus.add_argument("--dry-run", action="store_true", help="Nur lesen und Plan zeigen (Standard)")
    modus.add_argument("--ausfuehren", action="store_true", help="Sichern und Änderungen einspielen")
    modus.add_argument("--zurueck", type=Path, metavar="SICHERUNG", help="Vorherigen Stand wiederherstellen")
    parser.add_argument("--live-datei", type=Path, metavar="EXPORT", help="Probelauf offline mit HA-Export")
    args = parser.parse_args(argv)
    if args.live_datei and (args.ausfuehren or args.zurueck):
        parser.error("--live-datei ist nur im Probelauf erlaubt.")
    try:
        daten = lesen(args.zurueck or ZIEL)
        ha = Export(args.live_datei) if args.live_datei else Rest()
        if args.zurueck:
            zurueck(ha, daten)
        else:
            einspielen(ha, daten, ausfuehren=args.ausfuehren)
    except Fehler as fehler:
        raise SystemExit(str(fehler)) from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit("Fehler beim Einspielen. Dateien und HA-Antwort prüfen.") from None


if __name__ == "__main__":
    main()
