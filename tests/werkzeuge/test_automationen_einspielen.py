import json
import sys
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "werkzeuge"))
import automationen_einspielen as tool
from ha_bestand import Fehler


def config(k, wert):
    return {"id": "homi_" + k, "alias": wert, "triggers": [{"trigger": "homeassistant", "event": "start"}],
            "actions": [{"delay": {"seconds": 1}}]}


class Attrappe:
    def __init__(self, *configs):
        self.live = {c["id"]: c for c in configs}
        self.posts = []

    def lesen(self, k):
        return deepcopy(self.live.get(k))

    def schreiben(self, k, neu):
        self.posts.append(k)
        self.live[k] = deepcopy(neu)


def test_probelauf_ist_standard_ohne_zugriff_mit_export(monkeypatch, tmp_path, capsys):
    alt, neu = config("test", "vorher"), config("test", "nachher")
    ziel = tmp_path / "ziel.json"
    export = tmp_path / "export.json"
    ziel.write_text(json.dumps([neu]), encoding="utf-8")
    export.write_text(json.dumps([{"config": alt}]), encoding="utf-8")
    monkeypatch.setattr(tool, "ZIEL", ziel)
    monkeypatch.setattr(tool, "Rest", lambda: pytest.fail("Netzzugriff"))
    tool.main(["--live-datei", str(export)])
    ausgabe = capsys.readouterr().out
    assert "1 Änderung" in ausgabe and "/alias" in ausgabe
    assert "vorher" not in ausgabe and "nachher" not in ausgabe
    for args in (["--live-datei", str(export), "--ausfuehren"], ["--live-datei", str(export), "--zurueck", str(ziel)],
                 ["--ausf"], ["--dry-run", "--ausfuehren"]):
        with pytest.raises(SystemExit) as fehler:
            tool.main(args)
        assert fehler.value.code == 2
    ha = Attrappe(alt)
    monkeypatch.setattr(tool, "Rest", lambda: ha)
    tool.main([])
    assert not ha.posts


def test_sicherung_vor_post_nur_geaenderte_und_rueckweg(tmp_path):
    alt, neu, gleich = config("test", "alt"), config("test", "neu"), config("gleich", "gleich")

    class Pruefen(Attrappe):
        def schreiben(self, k, config):
            sicherung, = tmp_path.glob("*.json")
            plan = tool.lesen(sicherung)
            assert plan["vorher"] == [alt] and plan["nachher"] == [neu]
            super().schreiben(k, config)

    ha = Pruefen(alt, gleich)
    pfad = tool.einspielen(ha, [neu, gleich], ausfuehren=True, ordner=tmp_path)
    assert ha.posts == [neu["id"]]
    assert ha.live[neu["id"]] == neu
    assert tool.einspielen(ha, [neu, gleich], ausfuehren=True, ordner=tmp_path) is None
    tool.zurueck(ha, tool.lesen(pfad))
    tool.zurueck(ha, tool.lesen(pfad))
    assert ha.posts == [neu["id"], alt["id"]]
    assert ha.live[alt["id"]] == alt


def test_keine_posts_bei_fehlern_vorher(tmp_path, monkeypatch):
    alt, neu = config("probe", "alt"), config("probe", "neu")
    ha = Attrappe(alt)
    for liste in ([neu, config("fehlt", "x")], [neu, neu], [dict(neu, id="../probe")], []):
        with pytest.raises(Fehler):
            tool.einspielen(ha, liste, ausfuehren=True, ordner=tmp_path)
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(tool, "json_schreiben", Mock(side_effect=OSError()))
    with pytest.raises(OSError):
        tool.einspielen(ha, [neu], ausfuehren=True, ordner=tmp_path)
    assert not ha.posts


@pytest.mark.parametrize("rueckweg", [False, True])
def test_fremde_aenderung_direkt_vor_post(tmp_path, rueckweg):
    alt, neu = config("probe", "alt"), config("probe", "neu")
    ha = Attrappe(alt)
    ha.lesen = Mock(side_effect=[alt, config("probe", "fremd")])
    with pytest.raises(Fehler, match="zwischenzeitlich"):
        if rueckweg:
            tool.zurueck(ha, {"art": "automationen", "version": 1, "vorher": [neu], "nachher": [alt]})
        else:
            tool.einspielen(ha, [neu], ausfuehren=True, ordner=tmp_path)
    assert not ha.posts


def test_rueckweg_nach_teilabbruch_und_fremder_aenderung(tmp_path):
    alt = [config(k, "alt") for k in ("eins", "zwei")]
    neu = [dict(c, alias="neu") for c in alt]
    ha = Attrappe(*alt)
    ha.schreiben = Mock(side_effect=[None, Fehler("Ausfall")])
    with pytest.raises(Fehler, match="Ausfall"):
        tool.einspielen(ha, neu, ausfuehren=True, ordner=tmp_path)
    pfad, = tmp_path.glob("*.json")
    plan = tool.lesen(pfad)
    ha = Attrappe(neu[0], config("zwei", "fremd"))
    with pytest.raises(Fehler, match="inzwischen"):
        tool.zurueck(ha, plan)
    assert not ha.posts
    ha = Attrappe(neu[0], alt[1])
    tool.zurueck(ha, plan)
    assert ha.posts == [alt[0]["id"]]
    assert list(ha.live.values()) == alt
    for falsch in (dict(plan, version=2), dict(plan, vorher=alt[:1]), dict(plan, nachher=alt * 2)):
        with pytest.raises(Fehler):
            tool.zurueck(ha, falsch)


def test_sollpruefung_nach_scheinbarem_erfolg(tmp_path):
    ha = Attrappe(config("probe", "alt"))
    ha.schreiben = Mock()
    with pytest.raises(Fehler, match="Sollstand"):
        tool.einspielen(ha, [config("probe", "neu")], ausfuehren=True, ordner=tmp_path)
    assert ha.schreiben.called


def test_rest_nur_mit_attrappe(monkeypatch):
    monkeypatch.setenv("HA_TOKEN", "testwert")
    monkeypatch.setattr(tool, "lokaler_wert", lambda k: "https://ha.example/pfad/")
    verbindung = Mock()
    monkeypatch.setattr(tool, "HTTPSConnection", lambda *args, **kwargs: verbindung)
    ha = tool.Rest()
    c = config("probe", "Änderung")
    antwort = verbindung.getresponse.return_value
    antwort.status = 200
    antwort.read.return_value = json.dumps(c).encode()
    assert ha.lesen(c["id"]) == c
    pfad = "/pfad/api/config/automation/config/homi_probe"
    assert verbindung.request.call_args.args == ("GET", pfad)
    antwort.read.return_value = b'{"result":"ok"}'
    ha.schreiben(c["id"], c)
    assert verbindung.request.call_args.args == ("POST", pfad)
    assert json.loads(verbindung.request.call_args.kwargs["body"]) == c
    for status, inhalt in [(200, b'{"result":"testwert"}'), (200, b"testwert"), (404, b"testwert")]:
        antwort.status, antwort.read.return_value = status, inhalt
        with pytest.raises(Fehler) as fehler:
            ha.schreiben(c["id"], c)
        assert "testwert" not in str(fehler.value)
