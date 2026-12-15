import json
import sys
from copy import deepcopy
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "werkzeuge"))
import dashboard_vergleich as vergleich


BEISPIEL = Path(__file__).parent / "daten" / "ha-bestand-beispiel.json"


@pytest.fixture
def dashboard():
    return vergleich.erzeuge(vergleich.lade_bestand(BEISPIEL))


def test_knotennamen_aus_ha_mit_raum_und_geraet():
    bestand = vergleich.lade_bestand(BEISPIEL)
    eintraege = {e["entity_id"]: e for e in bestand["entities"]}
    eintraege["scene.probe_buero_arbeiten"].update(name="Büro Arbeiten", aliases=["Schaffen"])
    eintraege["scene.probe_wohnzimmer_film"].update(name="Wohnzimmer Film")
    eintraege["light.probe_badezimmer"].update(name="Bad", model="Hue color lamp", manufacturer="Signify")
    eintraege["light.probe_waschraum"].update(name="Badewanne")
    eintraege["light.probe_buro_buro"].update(name="Büro", is_group=True)
    eintraege["light.probe_wohnzimmer_1"].update(name="Wohnzimmer", model="Room",
                                                manufacturer="Signify Netherlands B.V.")
    eintraege["fan.probe_luft"].update(registry_name="Wirbel", aliases=["Ventilator"])
    eintraege["switch.probe_eingang"].update(name="Tor  Camera Control Switch Status", device_name="Tor")
    eintraege["switch.probe_fenster"].update(name="Hof  Camera Control Schalter-Status", device_name="Hof")
    eintraege["switch.probe_tuer"].update(name="Hof Beleuchtung", device_name="Hof")
    neu = vergleich.erzeuge(bestand)
    alt = deepcopy(neu)
    erwartet = {
        "scene.probe_buero_arbeiten": "Arbeiten", "scene.probe_wohnzimmer_film": "Film",
        "light.probe_badezimmer": "Licht", "light.probe_waschraum": "Badewanne",
        "light.probe_buro_buro": "Alle", "light.probe_wohnzimmer_1": "Alle",
        "fan.probe_luft": "Wirbel", "sensor.probe_drucker_a_druckstatus": "X1C",
        "switch.probe_eingang": "Tor", "switch.probe_fenster": "Hof", "switch.probe_tuer": "Hof Beleuchtung",
    }
    for ansicht in alt["views"]:
        for karte in vergleich.knoten(ansicht, "orbit_node"):
            if karte["entity"] in erwartet:
                karte["variables"]["label"] = erwartet.pop(karte["entity"])
    assert not erwartet
    assert vergleich.vergleichen(alt, neu) == []


def test_kommando_vergleicht_ohne_dateien_zu_erzeugen(tmp_path, monkeypatch, capsys, dashboard):
    alt = tmp_path / "alt.json"
    alt.write_text(json.dumps(dashboard), encoding="utf-8")
    vorher = alt.read_bytes()
    monkeypatch.setenv("HOMI_ZUHAUSE", str(tmp_path / "ohne.toml"))
    monkeypatch.setattr(sys, "argv", ["dashboard_vergleich.py", str(alt), "--bestand", str(BEISPIEL)])
    assert vergleich.main() == 0
    assert capsys.readouterr().out == "Keine Abweichungen.\n"
    assert list(tmp_path.iterdir()) == [alt] and alt.read_bytes() == vorher
    dashboard["views"].pop()
    alt.write_text(json.dumps(dashboard), encoding="utf-8")
    assert vergleich.main() == 1
    assert "Ansichten – neu: Timer" in capsys.readouterr().out


def test_aenderungen_an_raum_geraeten_und_zielen(dashboard):
    neu = deepcopy(dashboard)
    views = {v["path"]: v for v in neu["views"]}
    vergleich.ring(views["homi"])["n0"]["card"]["variables"]["label"] = "Salon"
    geraete = vergleich.ring(views["wohnzimmer"])
    del geraete["n1"]
    geraete["n2"]["card"]["entity"] = "light.andere"
    geraete["n0"]["card"]["hold_action"]["navigation_path"] = "/anderes-ziel"
    links = views["homi"]["cards"][0]["custom_fields"]["left"]["card"]["custom_fields"]
    links["timer"]["card"]["tap_action"]["navigation_path"] = "/andere-seite"
    neu["button_card_templates"]["orbit_roomoff"]["tap_action"] = {"action": "none"}
    delta = "\n".join(vergleich.vergleichen(dashboard, neu))
    assert "Räume – geändert: Wohnzimmer → Salon" in delta
    assert "Geräte in Salon – fehlt: Deckenlicht vorn" in delta
    assert "Geräte in Salon – neu: Deckenlicht hinten" in delta
    assert "Knöpfe in Wohnzimmer – geändert: /0/orbit/n0" in delta
    assert "Knöpfe in Homi – geändert: /0/left/timer" in delta
    assert "Knopfvorlagen – geändert: orbit_roomoff" in delta
    assert "light.andere" not in delta


def test_reihenfolge_und_favoriten_sind_teil_des_vergleichs(dashboard):
    bestand = vergleich.lade_bestand(BEISPIEL)
    bestand["areas"].reverse()
    for e in bestand["entities"]:
        if "liebling" in e["labels"]:
            e["labels"].remove("liebling")
    delta = vergleich.vergleichen(dashboard, vergleich.erzeuge(bestand))
    assert "Räume – Reihenfolge geändert" in delta
    assert "Ansichten – Reihenfolge geändert" in delta
    assert any("Knöpfe in Homi" in zeile and "/right/" in zeile for zeile in delta)


def test_druckerbild_ist_kein_knopf_druckabbruch_schon(dashboard):
    neu = deepcopy(dashboard)
    seite = next(v for v in neu["views"] if v["path"] == "geraet-x1c")
    felder = seite["cards"][0]["custom_fields"]["sheet"]["card"]["custom_fields"]
    felder["c1"]["card"]["custom_fields"] += " "
    assert vergleich.vergleichen(dashboard, neu) == []
    del felder["c4"]["card"]["custom_fields"]["stop"]
    delta, = vergleich.vergleichen(dashboard, neu)
    assert "Knöpfe in X1C" in delta and "Abbrechen" in delta
