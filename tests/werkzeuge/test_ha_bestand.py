import json
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "werkzeuge"))
import ha_bestand as bestand


class Attrappe:
    def __init__(self):
        self.befehle = []
        self.antworten = {
            "config/floor_registry/list": [{"floor_id": "og", "name": "Oben", "icon": "ignorieren"}],
            "config/area_registry/list": [{"area_id": "a", "name": "Garten"},
                                          {"area_id": "b", "name": "Studio", "floor_id": "og"}],
            "config/label_registry/list": [{"label_id": "zeigen", "name": "Homi-Dashboard",
                                           "description": "ignorieren"}],
            "config/device_registry/list": [
                {"id": "test", "area_id": "a", "labels": ["zeigen"], "manufacturer": "Beispiel",
                 "model": "Beispielgerät", "name_by_user": "Kugel", "name": "Leuchte", "identifiers": ["ignorieren"]}],
            "config/entity_registry/list": [
                {"entity_id": "sensor.eins", "area_id": "b", "device_id": "test", "labels": ["zeigen"],
                 "name": "Registername", "original_device_class": "humidity"},
                {"entity_id": "light.zwei", "device_id": "test", "original_name": "Zwei", "aliases": ["Mond"]},
                {"entity_id": "sensor.drei", "name": "Drei", "original_device_class": "battery"}],
            "config/entity_registry/get_entries": {
                "sensor.eins": {"aliases": ["Stern", None, "Blitz"], "name": "ignorieren"},
                "sensor.drei": None,
            },
            "get_states": [
                {"entity_id": "sensor.eins", "state": "ignorieren",
                 "attributes": {"friendly_name": "Eins", "device_class": "temperature",
                                "access_token": "ignorieren", "entity_picture": "ignorieren"}},
                {"entity_id": "scene.nur_zustand", "attributes": {}}],
        }

    def aufrufen(self, befehl, **felder):
        if befehl == "config/entity_registry/get_entries":
            assert felder == {"entity_ids": ["sensor.eins", "sensor.drei"]}
        self.befehle.append(befehl)
        return self.antworten[befehl]


def test_bestand_nur_lesend_und_reduziert(tmp_path, monkeypatch):
    ha = Attrappe()
    pfad = tmp_path / "zuhause" / "ha-bestand.json"
    monkeypatch.setattr(bestand, "BESTAND", pfad)
    monkeypatch.setattr(bestand, "ha_verbindung", lambda: nullcontext(ha))
    monkeypatch.setenv("HA_TOKEN", "ignorieren")
    bestand.main()
    assert sorted(ha.befehle) == sorted(ha.antworten)
    inhalt = pfad.read_text(encoding="utf-8")
    assert "ignorieren" not in inhalt
    daten = json.loads(inhalt)
    assert daten["labels"] == [{"label_id": "zeigen", "name": "Homi-Dashboard"}]
    assert daten["floors"] == [{"floor_id": "og", "name": "Oben"}]
    assert daten["areas"][1]["floor_id"] == "og"
    eins, zwei, drei, vier = daten["entities"]
    assert eins == {"entity_id": "sensor.eins", "name": "Eins", "domain": "sensor",
                    "aliases": ["Stern", "Blitz"], "registry_name": "Registername",
                    "device_name": "Kugel", "is_group": False,
                    "area_id": "b", "device_id": "test", "labels": ["zeigen"],
                    "device_class": "temperature", "manufacturer": "Beispiel", "model": "Beispielgerät"}
    assert zwei["area_id"] == "a" and zwei["name"] == "Zwei" and zwei["labels"] == []
    assert zwei["aliases"] == ["Mond"]
    assert drei["aliases"] == vier["aliases"] == []
    assert drei["area_id"] is None and drei["device_class"] == "battery"
    assert vier["name"] == "scene.nur_zustand" and vier["labels"] == []


@pytest.mark.parametrize("eintrag,attribute", [({"platform": "group"}, {}), ({}, {"entity_id": ["light.test"]})])
def test_lichtgruppe_ohne_mitgliederliste_im_abbild(eintrag, attribute):
    e = bestand.entitaet_abbilden("light.gruppe", eintrag, {}, attribute)
    assert e["is_group"] is True
    assert "light.test" not in json.dumps(e)


def test_token_auch_im_namen_nie_speichern(tmp_path, monkeypatch):
    pfad = tmp_path / "alt.json"
    pfad.write_bytes(b"vorher")
    monkeypatch.setenv("HA_TOKEN", "nur-ein-test")
    with pytest.raises(bestand.Fehler, match="Zugangsdaten"):
        bestand.json_schreiben(pfad, {"name": "nur-ein-test"})
    assert pfad.read_bytes() == b"vorher"


def test_websocket_ueber_lokale_url_und_umgebung(monkeypatch):
    import websockets.sync.client

    socket = Mock()
    socket.recv.side_effect = map(json.dumps, [
        {"type": "auth_required"}, {"type": "auth_ok"},
        {"type": "result", "id": 1, "success": True, "result": []},
        {"type": "result", "id": 5, "success": True, "result": ["privat"]},
    ])
    verbindung = Mock(return_value=nullcontext(socket))
    monkeypatch.setattr(websockets.sync.client, "connect", verbindung)
    monkeypatch.setattr(bestand.lokal, "ha_websocket_url", lambda: "wss://ha.example/api/websocket")
    monkeypatch.setenv("HA_TOKEN", "nur-ein-test")
    with bestand.ha_verbindung() as ha:
        assert ha.aufrufen("get_states") == []
        with pytest.raises(bestand.Fehler) as fehler:
            ha.aufrufen("get_states")
    assert "privat" not in str(fehler.value)
    assert verbindung.call_args.args == ("wss://ha.example/api/websocket",)
    anmeldung, erstens, zweitens = [json.loads(c.args[0]) for c in socket.send.call_args_list]
    assert anmeldung == {"type": "auth", "access_token": "nur-ein-test"}
    assert erstens == {"id": 1, "type": "get_states"}
    assert zweitens == {"id": 2, "type": "get_states"}


def test_ohne_token_kein_zugriff(monkeypatch):
    monkeypatch.delenv("HA_TOKEN", raising=False)
    with pytest.raises(bestand.Fehler, match="HA_TOKEN"):
        with bestand.ha_verbindung():
            pytest.fail("Unerwartete Verbindung")
