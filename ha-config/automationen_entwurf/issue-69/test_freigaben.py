from contextlib import contextmanager
import json
from urllib.parse import urlsplit

import pytest

from bestand import HomeAssistant
import freigaben


VORHER = {
    "switch.beispiel": {"conversation": True},
    "light.beispiel": {"conversation": True, "cloud.alexa": True},
    "binary_sensor.beispiel": {"conversation": True},
    "sensor.beispiel": {"cloud.alexa": True},
}
AUSGEDUENNT = {
    "light.beispiel": {"cloud.alexa": True},
    "binary_sensor.beispiel": {"conversation": True},
    "sensor.beispiel": {"cloud.alexa": True},
}
GESICHERTE_IDS = ["binary_sensor.beispiel", "light.beispiel", "switch.beispiel"]
ABRUF = "homeassistant/expose_entity/list"
AENDERUNG = "homeassistant/expose_entity"


class BeispielWebSocket:
    def __init__(self, *antworten, bei_aenderung=None):
        self.antworten = iter(antworten)
        self.nachrichten = []
        self.bei_aenderung = bei_aenderung

    def send(self, text):
        nachricht = json.loads(text)
        self.nachrichten.append(nachricht)
        if nachricht["type"] == AENDERUNG and self.bei_aenderung is not None:
            self.bei_aenderung()

    def recv(self, *, timeout):
        return json.dumps({
            "id": self.nachrichten[-1]["id"], "type": "result", "success": True,
            "result": next(self.antworten),
        })


def verbindung_vortaeuschen(monkeypatch, websocket):
    @contextmanager
    def verbindung():
        yield HomeAssistant(websocket, urlsplit(""), ""), ""

    monkeypatch.setattr(freigaben, "ha_verbindung", verbindung)


@pytest.fixture
def lokal(tmp_path, monkeypatch):
    (tmp_path / "ausduennen.json").write_text(json.dumps({
        "stufe1": ["switch.beispiel", "sensor.beispiel"],
        "stufe2": ["light.beispiel"],
    }), encoding="utf-8")
    monkeypatch.setattr(freigaben, "LOKAL", tmp_path)
    return tmp_path


@pytest.mark.parametrize(("stufe", "zahlen"), [("1", "3 1 2\n"), ("2", "3 2 1\n")])
def test_dry_run_liest_nur_freigaben(monkeypatch, lokal, capsys, stufe, zahlen):
    websocket = BeispielWebSocket({"exposed_entities": VORHER})
    verbindung_vortaeuschen(monkeypatch, websocket)

    assert freigaben.main(["--dry-run", "--stufe", stufe]) == 0
    ausgabe = capsys.readouterr()
    assert ausgabe.out == zahlen
    assert ausgabe.err == ""
    assert websocket.nachrichten == [{"id": 1, "type": ABRUF}]
    assert not list(lokal.glob("freigaben-vorher-*.json"))


def test_ausfuehren_sichert_vorher_und_sendet_nur_aktuell_freigegebene_ids(monkeypatch, lokal):
    def sicherung_pruefen():
        (sicherung,) = lokal.glob("freigaben-vorher-*.json")
        assert json.loads(sicherung.read_text(encoding="utf-8")) == GESICHERTE_IDS

    websocket = BeispielWebSocket(
        {"exposed_entities": VORHER}, {}, {"exposed_entities": AUSGEDUENNT},
        bei_aenderung=sicherung_pruefen,
    )
    verbindung_vortaeuschen(monkeypatch, websocket)

    assert freigaben.main(["--ausfuehren", "--stufe", "2"]) == 0
    assert websocket.nachrichten == [
        {"id": 1, "type": ABRUF},
        {
            "id": 2, "type": AENDERUNG, "assistants": ["conversation"],
            "entity_ids": ["light.beispiel", "switch.beispiel"], "should_expose": False,
        },
        {"id": 3, "type": ABRUF},
    ]


def test_fehler_beim_sichern_stoppt_ausfuehren(monkeypatch, lokal):
    def fehler(*args):
        raise OSError("Beispielhafter Dateifehler")

    monkeypatch.setattr(freigaben, "atomar_schreiben", fehler)
    websocket = BeispielWebSocket({"exposed_entities": VORHER})
    verbindung_vortaeuschen(monkeypatch, websocket)

    assert freigaben.main(["--ausfuehren", "--stufe", "1"]) == 1
    assert websocket.nachrichten == [{"id": 1, "type": ABRUF}]


@pytest.mark.parametrize("nachher", [
    {**AUSGEDUENNT, "switch.beispiel": {"conversation": True}},
    {"light.beispiel": {"cloud.alexa": True}, "sensor.beispiel": {"cloud.alexa": True}},
])
def test_ausfuehren_bricht_bei_abweichung_ab(monkeypatch, lokal, capsys, nachher):
    websocket = BeispielWebSocket({"exposed_entities": VORHER}, {}, {"exposed_entities": nachher})
    verbindung_vortaeuschen(monkeypatch, websocket)

    assert freigaben.main(["--ausfuehren", "--stufe", "2"]) == 1
    assert [nachricht["type"] for nachricht in websocket.nachrichten] == [ABRUF, AENDERUNG, ABRUF]
    assert capsys.readouterr().out == ""
    (sicherung,) = lokal.glob("freigaben-vorher-*.json")
    assert json.loads(sicherung.read_text(encoding="utf-8")) == GESICHERTE_IDS


@pytest.mark.parametrize(("nachher", "status"), [
    (VORHER, 0),
    (AUSGEDUENNT, 1),
    ({**VORHER, "light.zusaetzlich": {"conversation": True}}, 1),
])
def test_zurueck_sendet_nur_fehlende_freigaben_und_prueft_die_ganze_liste(
    monkeypatch, tmp_path, nachher, status
):
    sicherung = tmp_path / "freigaben-vorher-beispiel.json"
    sicherung.write_text(json.dumps(GESICHERTE_IDS), encoding="utf-8")
    websocket = BeispielWebSocket({"exposed_entities": AUSGEDUENNT}, {}, {"exposed_entities": nachher})
    verbindung_vortaeuschen(monkeypatch, websocket)

    assert freigaben.main(["--zurueck", str(sicherung)]) == status
    assert websocket.nachrichten == [
        {"id": 1, "type": ABRUF},
        {
            "id": 2, "type": AENDERUNG, "assistants": ["conversation"],
            "entity_ids": ["light.beispiel", "switch.beispiel"], "should_expose": True,
        },
        {"id": 3, "type": ABRUF},
    ]


def test_ungueltige_sicherung_bricht_vor_dem_verbinden_ab(monkeypatch, tmp_path):
    sicherung = tmp_path / "freigaben-vorher-beispiel.json"
    sicherung.write_text('{"entity_id": "light.beispiel"}', encoding="utf-8")

    def unerwartete_verbindung():
        pytest.fail("Die ungültige Sicherung sollte den Verbindungsaufbau verhindern.")

    monkeypatch.setattr(freigaben, "ha_verbindung", unerwartete_verbindung)

    assert freigaben.main(["--zurueck", str(sicherung)]) == 1
