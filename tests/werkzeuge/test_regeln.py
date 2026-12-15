import json
import sys
from pathlib import Path

import pytest
from jinja2 import Template

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "werkzeuge"))
sys.path.insert(0, str(REPO / "waechter"))
import anweisung_erzeugen
import regeln_export
import waechter
from zuhause import lade_zuhause

BEISPIEL = REPO / "zuhause/beispiel.toml"
PRIVAT = REPO / "zuhause/zuhause.toml"
ABBILD = REPO / "zuhause/ha-bestand.json"
REFERENZ = REPO / "ha-config/automationen_entwurf/issue-69/lokal/varianten/anweisung_kurz.txt"


@pytest.mark.skipif(not PRIVAT.is_file(), reason="Private Beschreibung fehlt")
def test_export_wie_eingebaut():
    bestand = json.loads(ABBILD.read_bytes()) if ABBILD.is_file() else None
    if regeln_export.exportiere(lade_zuhause(PRIVAT).regeln, bestand) != waechter.STANDARD_REGELN:
        pytest.fail("Der Export weicht von den Wächter-Standardwerten ab.", pytrace=False)


@pytest.mark.skipif(not (PRIVAT.is_file() and REFERENZ.is_file()), reason="Private Vergleichsdateien fehlen")
def test_anweisung_zeichengenau():
    bestand = json.loads(ABBILD.read_bytes()) if ABBILD.is_file() else None
    soll = REFERENZ.read_bytes().decode("utf-8")
    ist = anweisung_erzeugen.erzeuge(lade_zuhause(PRIVAT), bestand)
    if ist != soll:
        position = next((i for i, (a, b) in enumerate(zip(ist, soll)) if a != b), min(len(ist), len(soll)))
        pytest.fail(f"Zeichen gleich bis Position {position}", pytrace=False)


def aufruf(werkzeug, **args):
    return {"function": {"name": werkzeug, "arguments": args}}


def test_anderes_zuhause_ohne_nacht_und_drucker(tmp_path, monkeypatch):
    vorlage = BEISPIEL.read_text(encoding="utf-8").split("[regeln.nacht]")[0]
    datei = tmp_path / "haus.toml"
    datei.write_text(vorlage.replace('name = "Homi"', 'name = "Luna"')
                     .replace('["light"]', '["fan"]')
                     .replace('["light", "cover", "fan", "media_player"]', '["cover", "switch"]')
                     .replace('"switch.probe_wlan_haupt_24_ghz"', '"switch.beet"')
                     .replace('"Galerie" }', '"galerie_oben" }'), encoding="utf-8")
    bestand = tmp_path / "abbild.json"
    bestand.write_text(json.dumps({
        "areas": [{"area_id": "galerie_oben", "name": "Galerie"}],
        "entities": [{"entity_id": "switch.beet", "name": "Wasser", "aliases": ["Brunnen"]}],
    }), encoding="utf-8")
    export = tmp_path / "regeln.json"
    anweisung = tmp_path / "anweisung.txt"
    monkeypatch.setenv("HOMI_ZUHAUSE", str(datei))
    monkeypatch.setenv("HOMI_HA_BESTAND", str(bestand))
    monkeypatch.setenv("HOMI_REGELN", str(export))
    monkeypatch.setattr(regeln_export, "ZIEL", export)
    monkeypatch.setattr(anweisung_erzeugen, "ZIEL", anweisung)
    regeln_export.main()
    anweisung_erzeugen.main()
    text = anweisung.read_text(encoding="utf-8")
    assert all(w in text for w in ("Luna", "Stern", "Blink", '"Gallerie" als Galerie'))
    assert all(w not in text for w in ("Drucker", "is_state", "Schlummerlicht", "switch.", "galerie_oben"))
    assert "Luna" not in export.read_text(encoding="utf-8")
    schutz = waechter.lade_regeln()
    monkeypatch.setattr(waechter, "jetzt_stunde", lambda: 2)
    assert not waechter.ist_nacht([{"role": "system", "content": "RUHEMODUS AN"}], schutz)

    def pruefe(*calls):
        return waechter.pruefe_werkzeuge(calls, nacht=False, regeln=schutz)[0]

    for ziel in ("Tor", "Funknetz", "Pumpe", "switch.beet", "Brunnen", "Wasser"):
        assert not pruefe(aufruf("HassTurnOff", name=ziel))
    assert pruefe(aufruf("HassTurnOn", name="Brunnen"))
    assert not pruefe(aufruf("HassTurnOn", name="Pumpe"))
    assert not pruefe(aufruf("HassToggle", entity_id=["switch.beet"]))
    assert not pruefe(aufruf("HassTurnOff", area="Hof", domain="switch"))
    assert pruefe(aufruf("HassTurnOff", area="Hof")) == [aufruf("HassTurnOff", area="Hof", domain=["cover"])]
    assert pruefe(aufruf("HassTurnOff")) == [aufruf("HassTurnOff", domain=["fan"])]
    assert pruefe(aufruf("HassLightSet", name="Stern", color="blue")) == [
        aufruf("HassLightSet", area="galerie_oben", color="blue", domain=["light"])]
    abfrage = aufruf("GetLiveContext", name="X1C Restzeit")
    assert pruefe(abfrage) == [abfrage]
    an = aufruf("HassTurnOn", name="Kamera")
    assert pruefe(an, an) == [an, an]
    assert not pruefe(an, an, an)
    zug = [{"role": "assistant", "tool_calls": [aufruf("stern_timer")]},
           {"role": "tool", "content": {"error": False}}]
    assert waechter.zug_auswerten(zug, schutz)["erfolg"]
    assert not waechter.zug_auswerten(zug)["erfolg"]


def test_nacht_in_ha_vorlage_und_waechter(monkeypatch):
    zuhause = lade_zuhause(BEISPIEL)
    schutz = waechter.Schutzregeln(regeln_export.exportiere(zuhause.regeln))
    text = Template(anweisung_erzeugen.erzeuge(zuhause))
    monkeypatch.setattr(waechter, "jetzt_stunde", lambda: 5)
    for aktiv in (True, False):
        prompt = text.render(is_state=lambda eid, state: aktiv and eid == "input_boolean.homi_ruhemodus" and state == "on")
        assert ("Schlummerlicht" in prompt) == aktiv
        assert waechter.ist_nacht([{"role": "system", "content": prompt}], schutz) == aktiv
    monkeypatch.setattr(waechter, "jetzt_stunde", lambda: 4)
    assert waechter.ist_nacht([], schutz)
    calls = [aufruf("HassTurnOn", name="Schlummerlicht"), aufruf("stern_timer"),
             aufruf("HassTurnOn", name="Nachtlicht"), aufruf("HassMediaPause")]
    assert waechter.pruefe_werkzeuge(calls, True, regeln=schutz)[0] == calls[:2]


def test_wortgrenzen_und_sonderzeichen():
    for ziel in ("Cami", "Camille", "abcCamira", "WI-FI", "Wifi", "Rauchmelder", "Heizungsraum"):
        assert not waechter.pruefe_werkzeuge([aufruf("HassTurnOn", name=ziel)], False)[0]
    for ziel in ("Macami", "Wi Fi", "Escamilla"):
        assert waechter.pruefe_werkzeuge([aufruf("HassTurnOn", name=ziel)], False)[0]
    assert not waechter.begriffsmuster(["a.b"]).search("axb")
    assert not waechter.begriffsmuster([]).search("beliebig")
    for ziel in ("X1C2", "TestX2D", "Druck X1C"):
        call = aufruf("GetLiveContext", name=ziel)
        assert waechter.pruefe_werkzeuge([call], False)[0] == [call]


def test_server_verwendet_regeldatei_beim_start(monkeypatch, tmp_path):
    from unittest.mock import Mock

    datei = tmp_path / "regeln.json"
    daten = regeln_export.exportiere(lade_zuhause(BEISPIEL).regeln)
    datei.write_text(json.dumps(daten), encoding="utf-8")
    monkeypatch.setenv("HOMI_REGELN", str(datei))
    server = Mock()
    monkeypatch.setattr(waechter, "ThreadingHTTPServer", server)
    waechter.starten("localhost", 0, "http://localhost", None)
    klasse = server.call_args.args[1]
    handler = klasse.__new__(klasse)
    anfrage = [{"message": {"tool_calls": [aufruf("HassTurnOff", name="Funknetz")]}}]
    _, ersatz = handler._werkzeuge_pruefen(anfrage, {"user_text": "Aus"})
    assert ersatz == waechter.ANTWORT_GESPERRT
    _, ersatz = handler._werkzeuge_pruefen(anfrage, {"user_text": "Aus", "nacht": True})
    assert "Schlummerlicht" in ersatz


def test_datei_fehlt_oder_ist_defekt(monkeypatch, tmp_path):
    datei = tmp_path / "regeln.json"
    monkeypatch.setenv("HOMI_REGELN", str(datei))
    assert waechter.lade_regeln() is waechter.STANDARD
    for daten in ({}, {"privat": True}, {**waechter.STANDARD_REGELN, "max_einschalten": False}):
        datei.write_text(json.dumps(daten), encoding="utf-8")
        with pytest.raises(ValueError, match="HOMI_REGELN") as fehler:
            waechter.lade_regeln()
        assert "privat" not in str(fehler.value)
