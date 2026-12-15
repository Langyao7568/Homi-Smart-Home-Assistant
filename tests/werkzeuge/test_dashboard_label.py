import json
import sys
from copy import deepcopy
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "werkzeuge"))
import dashboard_label as label


UMZUG = [{"entity_id": "light.eins", "bereich": "Flur", "favorit": True},
         {"entity_id": "light.zwei", "bereich": "Flur", "favorit": False},
         {"entity_id": "scene.drei", "bereich": "Flur", "favorit": False}]


class Attrappe:
    def __init__(self, ordner):
        self.ordner = ordner
        self.register = {
            "label": {"alt": {"label_id": "alt", "name": "Lesen"},
                      "stern": {"label_id": "stern", "name": "Homi-Favorit"}},
            "area": {"flur": {"area_id": "flur", "name": "Flur"}, "bad": {"area_id": "bad", "name": "Bad"}},
            "device": {"lampe": {"id": "lampe", "area_id": "bad"}},
            "entity": {
                "light.eins": {"entity_id": "light.eins", "area_id": "bad", "labels": ["alt"]},
                "light.zwei": {"entity_id": "light.zwei", "area_id": None, "device_id": "lampe", "labels": []},
                "scene.drei": {"entity_id": "scene.drei", "area_id": None, "labels": []},
                "switch.fremd": {"entity_id": "switch.fremd", "area_id": "bad", "labels": ["stern"]},
            },
        }
        self.vorher = deepcopy(self.register)
        self.aenderungen = []
        self.ignorieren = False
        self.abbruch = None

    def aufrufen(self, befehl, **daten):
        if befehl.endswith("_registry/list"):
            art = befehl.split("/")[1].removesuffix("_registry")
            return deepcopy(list(self.register[art].values()))
        if befehl == "config/entity_registry/get":
            return deepcopy(self.register["entity"][daten["entity_id"]])

        pfad = max(self.ordner.glob("dashboard-*.json"))
        sicherung = json.loads(pfad.read_bytes())
        assert set(sicherung["entitaeten"]) == {e["entity_id"] for e in UMZUG}
        self.aenderungen.append((befehl, daten))
        if befehl == "config/label_registry/create":
            lid = "neu_" + str(len(self.register["label"]))
            self.register["label"][lid] = {"label_id": lid, **daten}
            return deepcopy(self.register["label"][lid])
        if befehl == "config/label_registry/delete":
            del self.register["label"][daten["label_id"]]
            return None
        if befehl == "config/entity_registry/update":
            eid = daten["entity_id"]
            if self.abbruch == eid:
                raise label.Fehler("Unterbrechung")
            if not self.ignorieren:
                self.register["entity"][eid].update(daten)
            return None
        pytest.fail(f"Unerwarteter Befehl {befehl}")


@pytest.fixture
def ha(tmp_path, monkeypatch):
    monkeypatch.delenv("HA_TOKEN", raising=False)
    return Attrappe(tmp_path)


def ausfuehren(ha):
    pfad = label.umziehen(ha, UMZUG, ausfuehren=True, ordner=ha.ordner)
    return json.loads(pfad.read_bytes())


def test_probelauf_und_abbruch_vor_erster_aenderung(ha, capsys):
    assert label.umziehen(ha, UMZUG, ordner=ha.ordner) is None
    ausgabe = capsys.readouterr().out
    assert "Neue Bereichszuordnungen: 1" in ausgabe
    assert ausgabe.count("abweichenden HA-Bereich beibehalten") == 2
    assert "Eintrag 3 – Homi-Dashboard hinzufügen, Bereich zuordnen" in ausgabe
    for fehler in ({"entity_id": "scene.unbekannt"}, {"bereich": "Fehlt"}, {"favorit": "ja"}):
        with pytest.raises(label.Fehler, match="Eintrag 3"):
            label.umziehen(ha, [*UMZUG[:2], UMZUG[2] | fehler], ausfuehren=True, ordner=ha.ordner)
    assert ha.register == ha.vorher and not ha.aenderungen
    assert not list(ha.ordner.iterdir())


def test_idempotent_mit_eigenem_und_geerbtem_bereich_sowie_rueckweg(ha):
    plan = ausfuehren(ha)
    assert plan["vorhanden"] == {"Homi-Favorit": "stern"}
    assert plan["angelegt"] == {"Homi-Dashboard": "neu_2"}
    assert plan["entitaeten"]["light.eins"]["vorher"] == {"area_id": "bad", "labels": ["alt"]}
    assert plan["entitaeten"]["light.zwei"]["vorher"]["area_id"] is None
    register = ha.register["entity"]
    assert register["light.eins"] == {"entity_id": "light.eins", "area_id": "bad", "labels": ["alt", "neu_2", "stern"]}
    assert register["light.zwei"]["area_id"] is None
    assert register["scene.drei"]["area_id"] == "flur"
    assert register["switch.fremd"] == ha.vorher["entity"]["switch.fremd"]
    assert all("area_id" not in daten for _, daten in ha.aenderungen if daten.get("entity_id") != "scene.drei")
    ha.aenderungen.clear()
    weiterer_plan = ausfuehren(ha)
    assert not ha.aenderungen
    label.zurueck(ha, weiterer_plan)
    assert not ha.aenderungen
    label.zurueck(ha, plan)
    assert ha.register == ha.vorher
    label.zurueck(ha, plan)
    assert ha.register == ha.vorher


@pytest.mark.parametrize("art,schluessel", [("entity", "switch.fremd"), ("device", "lampe"), ("area", "bad")])
def test_spaeter_benutztes_label_bleibt_erhalten(ha, art, schluessel):
    plan = ausfuehren(ha)
    ha.register[art][schluessel]["labels"] = ["neu_2"]
    label.zurueck(ha, plan)
    assert "neu_2" in ha.register["label"]
    assert ha.register[art][schluessel]["labels"] == ["neu_2"]


def test_kein_loeschen_bei_wiedervergebener_label_id(ha):
    plan = ausfuehren(ha)
    ha.register["label"]["neu_2"].pop("description")
    label.zurueck(ha, plan)
    assert "neu_2" in ha.register["label"]


def test_rueckweg_bewahrt_zwischenzeitliche_aenderungen(ha):
    plan = ausfuehren(ha)
    ha.register["entity"]["scene.drei"]["labels"].append("alt")
    vorher = deepcopy(ha.register)
    with pytest.raises(label.Fehler, match="inzwischen geändert"):
        label.zurueck(ha, plan)
    assert ha.register == vorher


def test_sollstand_wird_neu_gelesen(ha):
    ha.ignorieren = True
    with pytest.raises(label.Fehler, match="Sollstand"):
        ausfuehren(ha)


def test_sicherung_muss_vor_der_ersten_aenderung_gelingen(ha, monkeypatch):
    def schreibfehler(*args):
        raise OSError("Schreibschutz")

    monkeypatch.setattr(label, "json_schreiben", schreibfehler)
    with pytest.raises(OSError):
        ausfuehren(ha)
    assert not ha.aenderungen


def test_label_nach_abbruch_beim_fortschreiben_der_sicherung(ha, monkeypatch):
    speichern = label.json_schreiben

    def unterbrechen(pfad, plan):
        if plan["angelegt"]:
            raise OSError("Unterbrechung")
        speichern(pfad, plan)

    monkeypatch.setattr(label, "json_schreiben", unterbrechen)
    with pytest.raises(OSError):
        ausfuehren(ha)
    pfad, = ha.ordner.iterdir()
    assert ha.register != ha.vorher
    label.zurueck(ha, json.loads(pfad.read_bytes()))
    assert ha.register == ha.vorher


def test_teilweise_umgezogen_mit_zwei_neuen_labels(ha):
    del ha.register["label"]["stern"]
    ha.register["entity"]["switch.fremd"]["labels"] = []
    vorher = deepcopy(ha.register)
    ha.abbruch = "light.zwei"
    with pytest.raises(label.Fehler, match="Unterbrechung"):
        ausfuehren(ha)
    assert ha.register["entity"] != vorher["entity"]
    pfad, = ha.ordner.iterdir()
    label.zurueck(ha, json.loads(pfad.read_bytes()))
    assert ha.register == vorher


@pytest.mark.parametrize("args", [[], ["--aus"], ["--dry-run", "--ausfuehren"]])
def test_cli_verlangt_eindeutigen_modus(args, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["dashboard_label.py", *args])
    monkeypatch.setattr(label, "ha_verbindung", lambda: pytest.fail("Unerwarteter HA-Zugriff"))
    with pytest.raises(SystemExit) as fehler:
        label.main()
    assert fehler.value.code == 2
