import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "werkzeuge"))
import zuhause_aus_lokal
from zuhause import Mensch, Persoenlichkeit, Satellit, geschuetzte_ids, lade_zuhause


@pytest.fixture
def umzug(tmp_path, monkeypatch):
    monkeypatch.setattr(zuhause_aus_lokal, "REPO", tmp_path)
    monkeypatch.setattr(sys, "argv", ["zuhause_aus_lokal.py"])
    quelle = tmp_path / "homi.lokal.json"
    ziel = tmp_path / "zuhause" / "zuhause.toml"
    werte = json.loads((REPO / "homi.lokal.beispiel.json").read_text(encoding="utf-8"))
    werte["PC1_HOST"] = 'Sonderzeichen "ä" \\ \n\x7f'
    werte["ZUSATZ"] = "nicht-uebernehmen"
    quelle.write_text(json.dumps(werte), encoding="utf-8-sig")
    return quelle, ziel, werte


def test_uebernimmt_nur_vorgesehene_werte(umzug, capsys):
    quelle, ziel, werte = umzug
    vorher = quelle.read_bytes()
    zuhause_aus_lokal.main()
    assert quelle.read_bytes() == vorher
    assert werte["ZUSATZ"] not in ziel.read_text(encoding="utf-8")
    ausgabe = capsys.readouterr()
    assert not any(wert in ausgabe.out + ausgabe.err for wert in werte.values())
    with pytest.warns(UserWarning, match="haupt_wlan_ausschalten_erlaubt"):
        zuhause = lade_zuhause(ziel)
    assert zuhause.persoenlichkeit == Persoenlichkeit("Homi", "Hey Homi", "tts.homi_stimme")
    assert zuhause.menschen == (
        Mensch("a", "erwachsener", werte["PERSON_A_ENTITAET"], werte["HANDY_A_DIENST"]),
        Mensch("b", "erwachsener", werte["PERSON_B_ENTITAET"], werte["HANDY_B_DIENST"]),
    )
    assert zuhause.satelliten == (
        Satellit("buero", "erwachsener", werte["TABLET_BUERO_DIENST"]),
        Satellit("schlafzimmer", "erwachsener", werte["TABLET_SCHLAFZIMMER_DIENST"]),
    )
    assert zuhause.regeln.haupt_wlan_ausschalten_erlaubt is False
    assert zuhause.regeln.alles_aus_domaenen == ("light",)
    assert zuhause.regeln.raum_an_aus_domaenen == ("light", "cover", "fan", "media_player")
    bestand = json.loads((REPO / "tests/werkzeuge/daten/ha-bestand-beispiel.json").read_bytes())
    assert len(geschuetzte_ids(zuhause.regeln, bestand["entities"])) == 2
    assert zuhause.anschluss.pc1_host == werte["PC1_HOST"]


@pytest.mark.parametrize("wert", ["true", "1"])
def test_altes_wlan_feld(umzug, wert):
    _, ziel, werte = umzug
    ziel.parent.mkdir()
    ziel.write_text(zuhause_aus_lokal.beschreibung(werte).replace("= false", f"= {wert}"), encoding="utf-8")
    if wert == "1":
        with pytest.raises(ValueError, match="haupt_wlan_ausschalten_erlaubt"):
            lade_zuhause(ziel)
    else:
        with pytest.warns(UserWarning, match="veraltet"):
            regeln = lade_zuhause(ziel).regeln
        assert geschuetzte_ids(regeln, [{"domain": "switch", "name": "WLAN Haupt 5", "entity_id": "switch.test"}]) == ()


def test_ueberschreiben_nur_auf_wunsch(umzug):
    _, ziel, werte = umzug
    ziel.parent.mkdir()
    ziel.write_bytes(b"vorher")
    with pytest.raises(SystemExit, match="--ueberschreiben"):
        zuhause_aus_lokal.main()
    assert ziel.read_bytes() == b"vorher"
    sys.argv.append("--ueber")
    with pytest.raises(SystemExit) as fehler:
        zuhause_aus_lokal.main()
    assert fehler.value.code == 2
    assert ziel.read_bytes() == b"vorher"
    sys.argv[-1] = "--ueberschreiben"
    zuhause_aus_lokal.main()
    assert lade_zuhause(ziel).anschluss.ha_url == werte["HA_URL"]


def test_unvollstaendige_quelle_laesst_ziel_unveraendert(umzug):
    quelle, ziel, werte = umzug
    del werte["HANDY_A_DIENST"]
    quelle.write_text(json.dumps(werte), encoding="utf-8")
    with pytest.raises(SystemExit, match="HANDY_A_DIENST") as fehler:
        zuhause_aus_lokal.main()
    assert not any(wert in str(fehler.value) for wert in werte.values())
    assert not ziel.exists()
