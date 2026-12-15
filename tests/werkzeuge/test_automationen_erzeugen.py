import json
import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from jinja2 import Environment, Template

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "werkzeuge"))
import automationen_einspielen as einspielen
import automationen_erzeugen as generator
import automationen_vergleich as vergleich
from ha_bestand import Fehler
from zuhause import lade_zuhause


ORDNER = REPO / "zuhause"
BEISPIEL = ORDNER / "beispiel.toml"
ABBILD = Path(__file__).parent / "daten/ha-bestand-beispiel.json"
PRIVAT = [ORDNER / f for f in ("zuhause.toml", "ha-bestand.json", "automationen-live.json")]


def werte(objekt):
    if isinstance(objekt, dict):
        for v in objekt.values():
            yield from werte(v)
    elif isinstance(objekt, list):
        for v in objekt:
            yield from werte(v)
    elif isinstance(objekt, str):
        yield objekt


def tablet_ids(haus):
    for s in haus.satelliten:
        if s.nummer is None:
            continue
        prefix = "homi_tablet" + (str(s.nummer) if s.nummer != 1 else "")
        for regel in ("schoner", "sprechen", "sprechsignal", "waechter"):
            yield prefix + "_" + regel
        if s.timer_entitaet:
            yield prefix + "_timer_ansagen"


def erwartete_ids(haus):
    gemeinsam = {
        "homi_satz_einkaufsliste_handy", "homi_alle_weg", "homi_abendlicht", "homi_saugen",
        "homi_sauger_meldungen", "homi_wecker", "homi_ruhemodus", "homi_ausfall_melden",
        "homi_tablet_pflege", "homi_weckwort_mitschrift", "homi_erinnerungen_faellig",
        "homi_begruessung", "homi_druck_fertig", "homi_dyson_pflege",
    }
    einkauf = {"homi_einkaufsliste_beim_gehen_" + m.kurzname for m in haus.menschen
               if m.rolle != "gast" and m.meldungen}
    return gemeinsam | einkauf | set(tablet_ids(haus))


@pytest.mark.skipif(not all(p.is_file() for p in PRIVAT), reason="Private Vergleichsdateien fehlen")
def test_privater_abgleich_und_probelauf(capsys, tmp_path):
    beschreibung, bestand, export = PRIVAT
    haus = lade_zuhause(beschreibung)
    configs = generator.erzeuge(haus, vergleich.lesen(bestand))
    if set(vergleich.nach_id(configs)) != erwartete_ids(haus):
        pytest.fail("Der Umfang der erzeugten Automationen weicht ab.", pytrace=False)
    diff = list(vergleich.vergleichen(configs, vergleich.live_lesen(export)))
    if diff:
        pytest.fail("\n".join(f"{k} {pfad}" for k, pfad in diff), pytrace=False)
    einspielen.einspielen(einspielen.Export(export), configs, ordner=tmp_path)
    assert " 0 Änderungen" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


@pytest.fixture
def anderes_zuhause(tmp_path):
    # Andere Kurz- und Raumnamen, Gerät des Weckers unabhängig von der Position.
    text = BEISPIEL.read_text(encoding="utf-8").replace('name = "Homi"', 'name = "Stern"')
    for alt, neu in (("buero", "diele"), ("schlafzimmer", "koje"), ("gastzimmer", "atelier")):
        text = text.replace(f'kurzname = "{alt}"', f'kurzname = "{neu}"')
    text = (text.replace('rolle = "kind"', 'rolle = "gast"')
            .replace('notify_dienst = "notify.beispiel_c"', "")
            .replace('kurzname = "b"', 'kurzname = "blau"')
            .replace('wecker = "schlafzimmer"', 'wecker = "atelier"'))
    pfad = tmp_path / "haus.toml"
    pfad.write_text(text, encoding="utf-8")
    haus = lade_zuhause(pfad)
    bestand = vergleich.lesen(ABBILD)
    for bereich in bestand["areas"]:
        bereich["name"] = {"buero": "Diele", "schlafzimmer": "Koje", "wohnzimmer": "Atelier"}.get(
            bereich["area_id"], bereich["name"])
    return haus, bestand


def test_anderes_zuhause(anderes_zuhause):
    haus, bestand = anderes_zuhause
    configs = generator.erzeuge(haus, bestand)
    index = vergleich.nach_id(configs)
    assert set(index) == erwartete_ids(haus)
    assert len(configs) == len(erwartete_ids(haus))
    assert "homi_heimkommen" not in index
    assert all(v not in set(werte(configs)) for v in ("notify.beispiel_c", "person.beispiel_c"))
    for v in werte(configs):
        if "{{" in v or "{%" in v:
            Environment().parse(v)

    namen = index["homi_ausfall_melden"]["actions"][0]["variables"]["name"]
    mitschrift = index["homi_weckwort_mitschrift"]["actions"][0]["variables"]["tablet"]
    pflege = index["homi_tablet_pflege"]
    ruhe = index["homi_ruhemodus"]
    geraete = {e["entity_id"]: e for e in bestand["entities"]}
    raeume = {a["area_id"]: a["name"] for a in bestand["areas"]}
    for s in haus.satelliten:
        stimme = f"sensor.{s.geraetepraefix}_voice_satellite"
        assist = f"assist_satellite.{s.geraetepraefix}_assist_satellit"
        sensor = geraete[stimme]
        raum = raeume[sensor["area_id"]]
        signal, = [v for k, v in index.items() if k.endswith("_sprechsignal") and stimme in werte(v)]
        assert signal["triggers"][0]["event_data"]["device_id"] == sensor["device_id"]
        assert Template(mitschrift).render(trigger={"event": {"data": sensor}}) == raum
        assert Template(namen).render(trigger={"entity_id": assist}) == f"das {raum}-Tablet"
        assert all(assist in t["entity_id"] for t in index["homi_ausfall_melden"]["triggers"])
        assert any(t.get("entity_id") == assist for t in ruhe["triggers"])
        assert s.notify_dienst in werte(configs)
        assert f"sensor.{s.geraetepraefix}_battery" in werte(pflege)
        assert f"input_boolean.homi_tablet{s.nummer}_akku_gemeldet" in werte(pflege)
        timer, = [v for k, v in index.items() if k.endswith("_timer_ansagen") and s.timer_entitaet in werte(v)]
        assert timer["triggers"][0]["event_data"]["entity_id"] == s.timer_entitaet
        assert timer["actions"][0]["target"]["entity_id"] == f"select.{s.geraetepraefix}_dashboard_view"
        assert timer["actions"][1]["entity_id"] == haus.regeln.nacht.entitaet
        assert timer["actions"][-1]["target"]["entity_id"] == assist
        assert (assist in werte(index["homi_wecker"])) == (s.kurzname == haus.automationen.wecker)
    assert haus.persoenlichkeit.name + " Nacht" in werte(ruhe)
    assert [t["at"] for t in ruhe["triggers"] if t["trigger"] == "time"] == [
        f"{stunde:02}:00:00" for stunde in (haus.regeln.nacht.von, haus.regeln.nacht.bis)]
    for k in ("homi_druck_fertig", "homi_dyson_pflege"):
        assert haus.satelliten[0].notify_dienst in werte(index[k])
    assert index == vergleich.nach_id(generator.erzeuge(replace(haus, satelliten=haus.satelliten[::-1]), bestand))


@pytest.mark.parametrize("kind_mit_meldungen", [True, False])
def test_anwesenheit_und_empfaenger_getrennt(anderes_zuhause, kind_mit_meldungen):
    haus, bestand = anderes_zuhause
    kind = replace(haus.menschen[0], kurzname="klein", rolle="kind", person_entitaet="person.probe_kind",
                   notify_dienst="notify.probe_kind", meldungen=kind_mit_meldungen)
    haus = replace(haus, menschen=haus.menschen + (kind,))
    index = vergleich.nach_id(generator.erzeuge(haus, bestand))
    assert set(index) == erwartete_ids(haus)
    personen = [m.person_entitaet for m in haus.menschen if m.rolle != "gast"]
    empfaenger = [m.notify_dienst for m in haus.menschen if m.meldungen]
    assert index["homi_alle_weg"]["conditions"][1]["entity_id"] == personen
    abendlicht = index["homi_abendlicht"]["conditions"][0]
    assert abendlicht["condition"] == "or"
    assert [v["entity_id"] for v in abendlicht["conditions"]] == personen
    saugen = index["homi_saugen"]
    assert all(t["entity_id"] == personen for t in saugen["triggers"] if t["trigger"] == "state")
    wahl = saugen["actions"][0]["choose"]
    assert wahl[0]["conditions"][1] == abendlicht
    assert wahl[2]["conditions"][1]["entity_id"] == personen
    assert all(p + ".last_changed" in wahl[2]["conditions"][-1]["value_template"] for p in personen)
    wartezeit = Template(wahl[2]["conditions"][-1]["value_template"])
    jetzt = datetime.now(timezone.utc)
    staende = {p.split(".")[1]: {"last_changed": jetzt - timedelta(minutes=16)} for p in personen}
    assert wartezeit.render(states={"person": staende}, now=lambda: jetzt) == "True"
    for stand in staende.values():
        alt = stand["last_changed"]
        stand["last_changed"] = jetzt - timedelta(minutes=1)
        assert wartezeit.render(states={"person": staende}, now=lambda: jetzt) == "False"
        stand["last_changed"] = alt
    for schritte in (wahl[0]["sequence"], wahl[1]["sequence"], index["homi_satz_einkaufsliste_handy"]["actions"],
                     index["homi_erinnerungen_faellig"]["actions"], index["homi_tablet_pflege"]["actions"]):
        assert {v for v in werte(schritte) if v.startswith("notify.")} == set(empfaenger)
    for m in haus.menschen:
        k = "homi_einkaufsliste_beim_gehen_" + m.kurzname
        if m.meldungen:
            assert index[k]["triggers"][0]["entity_id"] == m.person_entitaet
            assert index[k]["actions"][-1]["action"] == m.notify_dienst
        else:
            assert k not in index
    assert "person.beispiel_c" not in str(index)


def test_erinnerung_am_gefragten_tablet_sonst_am_haupttablet(anderes_zuhause):
    haus, bestand = anderes_zuhause
    index = vergleich.nach_id(generator.erzeuge(haus, bestand))
    folge = index["homi_erinnerungen_faellig"]["actions"][-1]["repeat"]["sequence"]
    auswahl = Template(folge[0]["variables"]["sat"])
    t = sorted(haus.satelliten, key=lambda s: s.nummer)
    haupt, gefragt = [f"assist_satellite.{s.geraetepraefix}_assist_satellit" for s in (t[0], t[-1])]
    frage = {"item": {"description": gefragt + "|test"}}
    assert auswahl.render(repeat=frage, states=lambda e: "idle") == gefragt
    assert auswahl.render(repeat=frage, states=lambda e: "unavailable") == haupt
    assert folge[1]["if"][0]["entity_id"] == haus.regeln.nacht.entitaet
    assert folge[-1]["action"] == "todo.remove_item"


def test_keine_nacht_kein_handy_ein_timer(anderes_zuhause):
    haus, bestand = anderes_zuhause
    haus = replace(haus, regeln=replace(haus.regeln, nacht=None),
                   menschen=tuple(replace(m, meldungen=False) for m in haus.menschen),
                   satelliten=tuple(replace(s, timer_entitaet=None) if s.nummer != 1 else s for s in haus.satelliten))
    index = vergleich.nach_id(generator.erzeuge(haus, bestand))
    assert not any("einkaufsliste" in k for k in index)
    assert "homi_ruhemodus" not in index and "homi_ruhemodus" not in str(index)
    assert "script.homi_handy_meldung" not in str(index)
    assert {k for k in index if k.endswith("_timer_ansagen")} == {"homi_tablet_timer_ansagen"}
    assert "homi_alle_weg" in index


def test_sammelskripte_nur_mit_unveraenderten_handys(anderes_zuhause):
    haus, bestand = anderes_zuhause
    dienste = tuple(m.notify_dienst for m in haus.menschen if m.meldungen)
    haus = replace(haus, automationen=replace(haus.automationen, skript_empfaenger=dienste))
    skripte = {"script.homi_saugen_frage", "script.homi_handy_meldung"}
    assert skripte <= set(werte(generator.erzeuge(haus, bestand)))
    for mensch in (replace(haus.menschen[0], notify_dienst="notify.probe_neu"),
                   replace(haus.menschen[0], meldungen=False)):
        neu = replace(haus, menschen=(mensch, *haus.menschen[1:]))
        empfaenger = set(werte(generator.erzeuge(neu, bestand)))
        assert not skripte & empfaenger
        assert dienste[0] not in empfaenger
        assert (mensch.notify_dienst in empfaenger) == mensch.meldungen


def test_fehlendes_tablet_ist_fehler(anderes_zuhause):
    haus, _ = anderes_zuhause
    with pytest.raises(ValueError, match="Tablet"):
        generator.erzeuge(haus, {})


def test_offline_cli(tmp_path, monkeypatch, capsys):
    ziel = tmp_path / "automationen.json"
    live = tmp_path / "export.json"
    monkeypatch.setattr(generator, "ZIEL", ziel)
    monkeypatch.setenv("HOMI_ZUHAUSE", str(BEISPIEL))
    monkeypatch.setenv("HOMI_HA_BESTAND", str(ABBILD))
    generator.main()
    configs = vergleich.lesen(ziel)
    export = [{"config": dict(reversed(c.items()))} for c in configs[::-1]]
    export.append({"config": {"id": "unbeteiligt"}})
    live.write_text(json.dumps(export), encoding="utf-8")
    assert vergleich.main([str(live)]) == 0
    assert vergleich.main([str(live), "--datei", str(ziel)]) == 0
    capsys.readouterr()
    export[0]["config"]["alias"] = "privater Wert"
    live.write_text(json.dumps(export), encoding="utf-8")
    assert vergleich.main([str(live)]) == 1
    assert capsys.readouterr().out.strip() == configs[-1]["id"] + " /alias"


def test_vergleich_ist_strikt_und_zeigt_keine_werte():
    soll = {"id": "probe", "a": [1, True, 2.0], "b": None}
    ist = {"id": "probe", "a": [True, 1, 2], "privat": "geheim"}
    assert list(vergleich.pfade(soll, ist)) == ["/a/0", "/a/1", "/a/2", "/b", "/*"]
    assert not vergleich.gleich([1, 2], [2, 1])
    assert list(vergleich.vergleichen([soll], {})) == [("probe", "/")]
    with pytest.raises(Fehler):
        vergleich.nach_id([soll, soll])
