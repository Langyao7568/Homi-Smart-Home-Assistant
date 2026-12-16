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
        if not s.app:
            yield prefix + "_schoner"
            yield prefix + "_sprechen"
        for regel in ("sprechsignal", "waechter"):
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
    live = vergleich.live_lesen(export)
    diff = list(vergleich.vergleichen(configs, live))
    erwartet = set()
    # Übergang vom alten Export. Nach der Umstellung muss der Vergleich wieder exakt sein.
    if (any(s.nummer == 1 and s.app for s in haus.satelliten)
            and generator.tablet.STIMME in werte(live.get("homi_tablet_sprechsignal"))):
        erwartet = {
            "homi_tablet_sprechsignal", "homi_tablet_waechter", "homi_tablet_timer_ansagen",
            "homi_tablet2_sprechsignal", "homi_ruhemodus", "homi_tablet_pflege", "homi_ausfall_melden",
            "homi_weckwort_mitschrift", "homi_erinnerungen_faellig", "homi_begruessung", "homi_sauger_meldungen",
        }
        if not vergleich.gleich(configs, vergleich.lesen(ORDNER / "automationen.json")):
            pytest.fail("Der gespeicherte Probelauf weicht von der Erzeugung ab.", pytrace=False)
    if {k for k, _ in diff} != erwartet:
        pytest.fail("\n".join(f"{k} {pfad}" for k, pfad in diff), pytrace=False)
    einspielen.einspielen(einspielen.Export(export), configs, ordner=tmp_path)
    assert f" {len(erwartet)} Änderungen" in capsys.readouterr().out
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


APP = '''art = "homi_app"
raum = "Flur"
assist_satellite = "assist_satellite.probe"
speaking = "binary_sensor.ton"
battery = "sensor.akku"
charging = "binary_sensor.laden"
status = "sensor.panel_status"
navigieren = "text.panel_ziel"
bildschirm = "light.panel"
media_player = "media_player.probe"'''


@pytest.mark.parametrize(("aenderung", "feld"), [
    (APP.replace("homi_app", "falsch"), "art"),
    (APP.replace('battery = "sensor.akku"', ""), "battery"),
    (APP.replace("sensor.panel_status", "light.panel_status"), "status"),
    (APP.replace("sensor.panel_status", "sensor.akku"), "Doppelte Tablet"),
    (APP + '\ngeraetepraefix = "probe"', "geraetepraefix"),
    (APP.replace("homi_app", "kiosk_satellite"), "App-Entitäten"),
])
def test_app_braucht_eindeutige_entitaeten(tmp_path, aenderung, feld):
    p = tmp_path / "haus.toml"
    p.write_text(BEISPIEL.read_text("utf-8").replace('geraetepraefix = "probe_stern"', aenderung), "utf-8")
    with pytest.raises(ValueError, match=feld):
        lade_zuhause(p)


@pytest.fixture
def gemischt(tmp_path):
    p = tmp_path / "haus.toml"
    p.write_text(BEISPIEL.read_text("utf-8").replace('geraetepraefix = "probe_stern"', APP), "utf-8")
    haus = lade_zuhause(p)
    app = haus.satelliten[0].app
    assert haus.satelliten[0].art == "homi_app" and haus.satelliten[1].art == "kiosk_satellite"
    assert app.navigieren == "text.panel_ziel" and app.media_player == "media_player.probe"
    # Das Abbild kennt noch das frühere Kiosk-Gerät.
    bestand = vergleich.lesen(ABBILD)
    configs = generator.erzeuge(haus, bestand)
    for wert in werte(configs):
        if "{{" in wert or "{%" in wert:
            Environment().parse(wert)
    return haus, bestand, vergleich.nach_id(configs)


def test_app_ansagen_ohne_seitenwechsel_und_mitschrift_nur_kiosk(gemischt):
    haus, bestand, index = gemischt
    assert set(index) == erwartete_ids(haus)
    app = haus.satelliten[0].app
    assert "probe_stern_" not in str(index)
    assert app.navigieren not in str(index)
    assert "homi_tablet2_schoner" in index and "homi_tablet2_sprechen" in index
    for k in ("homi_begruessung", "homi_sauger_meldungen", "homi_tablet_timer_ansagen"):
        assert app.assist_satellite in werte(index[k]["actions"])
        assert "assist_satellite.announce" in werte(index[k]["actions"])
    timer = index["homi_tablet_timer_ansagen"]
    assert timer["actions"][0]["entity_id"] == haus.regeln.nacht.entitaet
    assert timer["actions"][-1]["continue_on_error"]
    folge = index["homi_erinnerungen_faellig"]["actions"][-1]["repeat"]["sequence"]
    auswahl = Template(folge[0]["variables"]["sat"])
    assert auswahl.render(repeat={"item": {}}, states=lambda e: "unknown") == app.assist_satellite
    mitschrift = Template(index["homi_weckwort_mitschrift"]["conditions"][0]["value_template"])
    for sensor in bestand["entities"]:
        if sensor["entity_id"].endswith("_voice_satellite"):
            daten = dict(sensor, reason="voice")
            assert mitschrift.render(trigger={"event": {"data": daten}}) == str("probe_stern" not in sensor["entity_id"])
    allein = replace(haus, satelliten=haus.satelliten[:1], automationen=replace(haus.automationen, wecker=None))
    assert "homi_weckwort_mitschrift" not in vergleich.nach_id(generator.erzeuge(allein))


def test_app_mund_ist_geraetegebunden_und_schliesst_auch_ohne_tonende(gemischt):
    haus, _, index = gemischt
    app = haus.satelliten[0].app
    signal = index["homi_tablet_sprechsignal"]
    assert signal["mode"] == "restart"
    ton, offline, ruhe, aus, start = signal["triggers"]
    assert ton["event_type"] == "panel_assistant_speaking"
    assert offline["entity_id"] == app.status and {"offline", "unavailable"} <= set(offline["to"])
    assert ruhe["entity_id"] == app.assist_satellite and "idle" in ruhe["to"]
    assert aus["entity_id"] == app.speaking and aus["from"] == "on"
    assert start["event"] == "start"
    eigen = Template(signal["conditions"][0]["value_template"])
    aktion = signal["actions"][0]
    oeffnen = Template(aktion["if"][0]["value_template"])
    assert aktion["if"][1] == generator.zustand(app.status, "online")
    for art in ("announcement", "response"):
        for phase in ("started", "ended", "error", "aborted"):
            trigger = dict(ton, event={"data": {"device_id": "test", "kind": art, "phase": phase}})
            assert eigen.render(trigger=trigger, device_id=lambda e: "test" if e == app.assist_satellite else None) == "True"
            for fremd in ("anderes", None):
                assert eigen.render(trigger=trigger, device_id=lambda e: fremd) == "False"
            assert oeffnen.render(trigger=trigger) == str(phase == "started")
    for trigger in (offline, ruhe, aus, start):
        assert eigen.render(trigger=trigger) == "True" and oeffnen.render(trigger=trigger) == "False"
    for zweig, dienst in (("then", "turn_on"), ("else", "turn_off")):
        assert aktion[zweig] == [generator.aktion("input_boolean." + dienst, "input_boolean.homi_spricht")]


def test_gemeinsame_regeln_pruefen_tablets_einzeln(gemischt):
    haus, _, index = gemischt
    app = haus.satelliten[0].app
    ruhe = index["homi_ruhemodus"]["actions"][0]["choose"]
    for k in ("an", "aus"):
        schritte, = [f["sequence"] for f in ruhe if f["conditions"][0]["id"] == k]
        assert schritte[0]["if"] == [generator.zustand(app.status, "online"), generator.zustand(app.bildschirm, "on")]
        assert schritte[0]["continue_on_error"] and schritte[0]["then"][0]["continue_on_error"]
        assert "select.probe_mond_assistent" in werte(schritte[1:])
    ausfall = index["homi_ausfall_melden"]
    assert any(t["entity_id"] == app.status and "offline" in t["to"] for t in ausfall["triggers"])
    lang = Template(ausfall["actions"][1]["choose"][1]["conditions"][1]["value_template"])
    assert lang.render(trigger={"from_state": None, "to_state": None}) == "False"
    assert "unavailable" in index["homi_tablet2_sprechsignal"]["triggers"][1]["to"]
    assert app.assist_satellite not in str(index["homi_tablet2_sprechsignal"])
    waechter = index["homi_tablet_waechter"]
    assert {app.status, app.battery, app.charging} <= set(werte(waechter["triggers"]))
    pflege = index["homi_tablet_pflege"]
    assert "switch." not in str([pflege, waechter])
    faelle = pflege["actions"][0]["choose"]
    pruefung = faelle[-1]["sequence"]
    assert all(s["continue_on_error"] for s in pruefung)
    assert app.status not in str(pruefung[1:])
    for bedingungen in (faelle[0]["conditions"][1:], faelle[1]["conditions"][1:], pruefung[0]["if"]):
        gueltig = Template(bedingungen[0]["value_template"])
        assert bedingungen[1] == generator.zustand(app.status, "online")
        for akku, laden, ok in [("12", "off", True), ("unavailable", "off", False),
                                ("12", "unavailable", False), ("unknown", "on", False)]:
            staende = {app.battery: akku, app.charging: laden}
            assert gueltig.render(states=staende.get, is_number=str.isdigit) == str(ok)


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
