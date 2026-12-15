import json
import sys
from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "werkzeuge"))
import ha_namen as namen


def dashboard(*paare):
    felder = {f"n{i}": {"card": {"template": "orbit_node", "entity": eid, "variables": {"label": name}}}
              for i, (eid, name) in enumerate(paare)}
    felder["n9"] = {"card": {"template": "orbit_room_node", "variables": {"label": "Studio"}}}
    return {"views": [{"cards": [{"custom_fields": {"orbit": {"card": {"custom_fields": felder}}}}]}]}


ALT = dashboard(("fan.eins", "Brise"), ("light.zwei", "Decke"), ("scene.drei", "Arbeiten"),
                ("sensor.vier", "Werk"), ("switch.fuenf", "Tor"), ("light.sechs", "Alle"))


class Attrappe:
    def __init__(self, ordner):
        self.ordner = ordner
        self.register = {
            "fan.eins": {"name": None, "aliases": ["Brise", None, "Luft"]},
            "light.zwei": {"name": "Leuchte", "aliases": ["Mond", "Leuchte", "Stern"]},
            "scene.drei": {"name": "Studio Arbeiten", "aliases": ["Lesen"], "area_id": "raum"},
            "sensor.vier": {"name": None, "original_name": "Werk Druckstatus", "device_id": "drucker"},
            "switch.fuenf": {"name": "Tor  Camera Control Switch Status", "device_id": "kamera"},
            "light.sechs": {"name": "Studio", "area_id": "raum", "platform": "group"},
            "light.fremd": {"name": "Mond"},
        }
        for eid, eintrag in self.register.items():
            eintrag.update(entity_id=eid)
            eintrag.setdefault("aliases", [])
        self.vorher = deepcopy(self.register)
        self.schreibzugriffe = []
        self.abbruch = None
        self.ignorieren = False

    def aufrufen(self, befehl, **daten):
        if befehl == "config/area_registry/list":
            return [{"area_id": "raum", "name": "Studio"}]
        if befehl == "config/device_registry/list":
            return [{"id": "drucker", "name": "Werk", "manufacturer": "Bambu Lab"},
                    {"id": "kamera", "name_by_user": "Tor", "name": "Kamera"}]
        if befehl == "get_states":
            return [{"entity_id": "fan.eins", "attributes": {"friendly_name": "Ventilator"}}]
        eid = daten["entity_id"]
        if befehl == "config/entity_registry/get":
            return deepcopy(self.register.get(eid))
        assert befehl == "config/entity_registry/update"
        pfad, = self.ordner.glob("ha-namen-*.json")
        assert set(json.loads(pfad.read_bytes())["entitaeten"]) == {"fan.eins", "light.zwei"}
        if eid == self.abbruch:
            raise namen.Fehler("Unterbrechung")
        self.schreibzugriffe.append(daten)
        if not self.ignorieren:
            self.register[eid].update(daten)


@pytest.fixture
def ha(tmp_path, monkeypatch):
    monkeypatch.delenv("HA_TOKEN", raising=False)
    return Attrappe(tmp_path)


def ausfuehren(ha):
    pfad = namen.umbenennen(ha, ALT, ausfuehren=True, ordner=ha.ordner)
    return json.loads(pfad.read_bytes())


def test_probelauf_aus_der_dashboard_sicherung(ha, monkeypatch, capsys):
    datei = ha.ordner / "alt.json"
    datei.write_text(json.dumps(ALT), encoding="utf-8-sig")
    monkeypatch.setattr(namen, "DASHBOARD", datei)
    monkeypatch.setattr(namen, "ha_verbindung", lambda: nullcontext(ha))
    monkeypatch.setattr(sys, "argv", ["ha_namen.py", "--dry-run"])
    namen.main()
    ausgabe = capsys.readouterr().out
    assert "fan – Ventilator → Brise, Alias ergänzt: ja" in ausgabe
    assert "light – Leuchte → Decke, Alias ergänzt: nein" in ausgabe
    assert "2 Umbenennungen" in ausgabe
    assert all(eid not in ausgabe for eid in ha.register)
    assert ha.register == ha.vorher and not ha.schreibzugriffe
    assert list(ha.ordner.iterdir()) == [datei]


def test_nur_abweichungen_und_rueckweg_mit_exakter_aliasfolge(ha):
    plan = ausfuehren(ha)
    assert ha.schreibzugriffe == [
        {"entity_id": "fan.eins", "name": "Brise", "aliases": ["Brise", None, "Luft", "Ventilator"]},
        {"entity_id": "light.zwei", "name": "Decke"},
    ]
    assert plan["entitaeten"]["fan.eins"]["vorher"] == {"name": None, "aliases": ["Brise", None, "Luft"]}
    assert "device_id" not in json.dumps(plan)
    assert namen.umbenennen(ha, ALT, ausfuehren=True, ordner=ha.ordner) is None
    assert len(ha.schreibzugriffe) == 2
    namen.zurueck(ha, plan)
    namen.zurueck(ha, plan)
    assert ha.register == ha.vorher and len(ha.schreibzugriffe) == 4
    assert "aliases" not in ha.schreibzugriffe[-1]


def test_keine_zugangsdaten_im_probelauf(ha, monkeypatch, capsys):
    monkeypatch.setenv("HA_TOKEN", "Ventilator")
    with pytest.raises(namen.Fehler, match="Zugangsdaten"):
        namen.umbenennen(ha, ALT, ordner=ha.ordner)
    assert not capsys.readouterr().out


def test_abbruch_und_teilweiser_rueckweg(ha):
    ha.abbruch = "light.zwei"
    with pytest.raises(namen.Fehler, match="Unterbrechung"):
        ausfuehren(ha)
    pfad, = ha.ordner.iterdir()
    assert ha.register != ha.vorher
    namen.zurueck(ha, json.loads(pfad.read_bytes()))
    assert ha.register == ha.vorher


@pytest.mark.parametrize("aenderung", [{"name": "Fremd"}, {"aliases": ["Stern", "Leuchte", "Mond"]}])
def test_rueckweg_prueft_alle_vor_dem_schreiben(ha, aenderung):
    plan = ausfuehren(ha)
    ha.register["light.zwei"].update(aenderung)
    with pytest.raises(namen.Fehler, match="inzwischen geändert"):
        namen.zurueck(ha, plan)
    assert len(ha.schreibzugriffe) == 2


def test_zwischenzeitliche_aenderung_vor_dem_schreiben(ha, monkeypatch):
    speichern = namen.json_schreiben

    def aendern(pfad, plan):
        speichern(pfad, plan)
        ha.register["fan.eins"]["aliases"].append("Neu")

    monkeypatch.setattr(namen, "json_schreiben", aendern)
    with pytest.raises(namen.Fehler, match="zwischenzeitlich"):
        ausfuehren(ha)
    assert not ha.schreibzugriffe


def test_ohne_sicherung_kein_schreiben(ha, monkeypatch):
    def fehler(*args):
        raise OSError("Schreibschutz")

    monkeypatch.setattr(namen, "json_schreiben", fehler)
    with pytest.raises(OSError):
        ausfuehren(ha)
    assert not ha.schreibzugriffe


def test_sollstand_wird_neu_gelesen(ha):
    ha.ignorieren = True
    with pytest.raises(namen.Fehler, match="Sollstand"):
        ausfuehren(ha)


@pytest.mark.parametrize("alt", [dashboard(), dashboard(("light.fehlt", "Licht")),
                                 dashboard(("fan.eins", "Wind"), ("fan.eins", "Sturm"))])
def test_ungueltige_knoten_ohne_schreibzugriff(ha, alt):
    with pytest.raises(namen.Fehler):
        namen.umbenennen(ha, alt, ausfuehren=True, ordner=ha.ordner)
    assert not ha.schreibzugriffe and not list(ha.ordner.iterdir())


@pytest.mark.parametrize("args", [[], ["--aus"], ["--dry-run", "--ausfuehren"]])
def test_cli_verlangt_eindeutigen_modus(args, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["ha_namen.py", *args])
    monkeypatch.setattr(namen, "ha_verbindung", lambda: pytest.fail("Unerwarteter HA-Zugriff"))
    with pytest.raises(SystemExit) as fehler:
        namen.main()
    assert fehler.value.code == 2
