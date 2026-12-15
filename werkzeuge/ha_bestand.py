"""Liest die HA-Register und die Anzeigenamen für das lokale Orbit-Abbild."""

import json
import os
from contextlib import contextmanager
from itertools import count
from pathlib import Path
from tempfile import NamedTemporaryFile

if __package__:
    from . import lokal
else:
    import lokal


ZUHAUSE = Path(__file__).resolve().parents[1] / "zuhause"
BESTAND = ZUHAUSE / "ha-bestand.json"
DASHBOARD = "Homi-Dashboard"
FAVORIT = "Homi-Favorit"


class Fehler(Exception):
    """Meldung ohne Zugangsdaten oder Inhalte von API-Antworten."""


class HomeAssistant:
    def __init__(self, websocket):
        self.websocket = websocket
        self.nummern = count(1)

    def empfangen(self):
        antwort = json.loads(self.websocket.recv(timeout=20))
        if not isinstance(antwort, dict):
            raise Fehler("Unerwartete WebSocket-Antwort.")
        return antwort

    def anmelden(self, token):
        if self.empfangen().get("type") != "auth_required":
            raise Fehler("Home Assistant hat keine Anmeldung angefordert.")
        self.websocket.send(json.dumps({"type": "auth", "access_token": token}))
        if self.empfangen().get("type") != "auth_ok":
            raise Fehler("Home Assistant hat die Anmeldung abgelehnt.")

    def aufrufen(self, befehl, **felder):
        nummer = next(self.nummern)
        self.websocket.send(json.dumps({"id": nummer, "type": befehl, **felder}))
        antwort = self.empfangen()
        if (antwort.get("id") != nummer or antwort.get("type") != "result"
                or antwort.get("success") is not True or "result" not in antwort):
            raise Fehler(f"WebSocket-Befehl {befehl} fehlgeschlagen.")
        return antwort["result"]


@contextmanager
def ha_verbindung():
    token = os.environ.get("HA_TOKEN", "").strip()
    if not token:
        raise Fehler("HA_TOKEN fehlt.")
    try:
        from websockets.exceptions import WebSocketException
        from websockets.sync.client import connect
    except ImportError:
        raise Fehler("Für den Zugriff auf Home Assistant wird websockets benötigt.") from None

    try:
        with connect(lokal.ha_websocket_url(), open_timeout=10, max_size=32 * 1024 * 1024) as websocket:
            ha = HomeAssistant(websocket)
            ha.anmelden(token)
            yield ha
    except (WebSocketException, TimeoutError, ConnectionError):
        raise Fehler("WebSocket-Verbindung fehlgeschlagen.") from None


def register_lesen(ha, register, schluessel):
    eintraege = ha.aufrufen(f"config/{register}_registry/list")
    return {zeile[schluessel]: zeile for zeile in eintraege}


def bereichs_id(entitaet, geraete):
    geraet = geraete.get(entitaet.get("device_id"), {})
    return entitaet.get("area_id") or geraet.get("area_id")


def entitaet_abbilden(eid, eintrag, geraete, attribute):
    # Keine Zustände, Kamera-URLs, Gruppenmitglieder oder sonstigen Attribute übernehmen.
    geraet = geraete.get(eintrag.get("device_id"), {})
    return {
        "entity_id": eid,
        "name": (attribute.get("friendly_name") or eintrag.get("name")
                 or eintrag.get("original_name") or eid),
        "registry_name": eintrag.get("name"),
        "aliases": [alias for alias in eintrag.get("aliases") or []
                    if isinstance(alias, str) and alias.strip()],
        "area_id": bereichs_id(eintrag, geraete),
        "labels": sorted(eintrag.get("labels") or []),
        "device_id": eintrag.get("device_id"),
        "device_name": geraet.get("name_by_user") or geraet.get("name"),
        "manufacturer": geraet.get("manufacturer"),
        "model": geraet.get("model"),
        "device_class": (attribute.get("device_class") or eintrag.get("device_class")
                         or eintrag.get("original_device_class")),
        "is_group": eintrag.get("platform") == "group" or isinstance(attribute.get("entity_id"), list),
        "domain": eid.split(".", 1)[0],
    }


def bestand_lesen(ha):
    bereiche = register_lesen(ha, "area", "area_id")
    etagen = register_lesen(ha, "floor", "floor_id")
    labels = register_lesen(ha, "label", "label_id")
    geraete = register_lesen(ha, "device", "id")
    register = register_lesen(ha, "entity", "entity_id")
    # Die Kurzform von entity_registry/list lässt die Aliase aus (wie bei #69).
    ohne_aliase = [eid for eid, eintrag in register.items() if "aliases" not in eintrag]
    for start in range(0, len(ohne_aliase), 100):
        gruppe = ohne_aliase[start:start + 100]
        details = ha.aufrufen("config/entity_registry/get_entries", entity_ids=gruppe)
        for eid in gruppe:
            register[eid]["aliases"] = (details.get(eid) or {}).get("aliases")
    zustaende = {z["entity_id"]: z["attributes"] for z in ha.aufrufen("get_states")}

    entitaeten = [entitaet_abbilden(eid, register.get(eid, {}), geraete, zustaende.get(eid, {}))
                  for eid in dict.fromkeys([*register, *zustaende])]
    return {
        "areas": [{"area_id": b, "name": a["name"], "floor_id": a.get("floor_id")}
                  for b, a in bereiche.items()],
        "floors": [{"floor_id": e, "name": f["name"]} for e, f in etagen.items()],
        "labels": [{"label_id": k, "name": l["name"]} for k, l in labels.items()],
        "entities": entitaeten,
    }


def json_schreiben(pfad, daten):
    inhalt = json.dumps(daten, ensure_ascii=False, indent=2) + "\n"
    token = os.environ.get("HA_TOKEN", "").strip()
    if token and json.dumps(token, ensure_ascii=False)[1:-1] in inhalt:
        raise Fehler("Zugangsdaten in der Ausgabe erkannt. Datei nicht geschrieben.")
    pfad.parent.mkdir(parents=True, exist_ok=True)
    datei = NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=pfad.parent, delete=False)
    temporaer = Path(datei.name)
    try:
        with datei:
            datei.write(inhalt)
        temporaer.replace(pfad)
    finally:
        temporaer.unlink(missing_ok=True)


def main():
    try:
        with ha_verbindung() as ha:
            bestand = bestand_lesen(ha)
        json_schreiben(BESTAND, bestand)
    except Fehler as fehler:
        raise SystemExit(str(fehler)) from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit("Das HA-Abbild konnte nicht gelesen oder gespeichert werden.") from None
    print(f"zuhause/ha-bestand.json geschrieben. {len(bestand['entities'])} Entitäten.")


if __name__ == "__main__":
    main()
