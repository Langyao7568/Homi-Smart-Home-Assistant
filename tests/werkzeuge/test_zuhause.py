import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "werkzeuge"))
from zuhause import ROLLEN, Persoenlichkeit, Raum, lade_zuhause, raumtyp_raten, zuhause_pfad


BEISPIEL = REPO / "zuhause" / "beispiel.toml"


def test_beispiel_zuhause():
    zuhause = lade_zuhause(BEISPIEL)
    assert zuhause.persoenlichkeit == Persoenlichkeit(
        "Homi", "Hey Homi", "tts.beispiel", "homi", "Ja, Homi. Stern und Blink.")
    assert [m.rolle for m in zuhause.menschen] == ["erwachsener", "erwachsener", "kind"]
    assert [m.meldungen for m in zuhause.menschen] == [True, True, False]
    assert zuhause.satelliten[0].geraetepraefix == "probe_stern"
    assert zuhause.satelliten[0].timer_entitaet == "timer.probe_stern"
    assert zuhause.automationen.wecker == zuhause.satelliten[1].kurzname
    assert {s.kurzname: s.rolle for s in zuhause.satelliten} == {
        "buero": "erwachsener", "schlafzimmer": "erwachsener", "gastzimmer": "gast",
    }
    assert zuhause.anschluss.ha_url == "https://ha.example"
    assert zuhause.regeln.geschuetzte_entitaeten == (
        "switch.probe_wlan_haupt_24_ghz", "switch.probe_wlan_haupt_5_ghz")
    assert zuhause.regeln.nacht.marke == "LEISE"
    assert zuhause.regeln.max_einschalten == 2
    assert zuhause.regeln.alles_aus_domaenen == ("light",)
    assert zuhause.regeln.raum_an_aus_domaenen == ("light", "cover", "fan", "media_player")
    assert zuhause.raeume == (Raum("Wohnküche", "kueche"), Raum("ruhe_oben", "schlafzimmer"),
                              Raum("Galerie", "sonstiges"))


def test_gesicht_und_erkennungshinweis_sind_optional(tmp_path):
    datei = tmp_path / "alt.toml"
    zeilen = BEISPIEL.read_text(encoding="utf-8").splitlines(keepends=True)
    datei.write_text("".join(z for z in zeilen if not z.startswith(("gesicht", "erkennungshinweis"))),
                     encoding="utf-8")
    p = lade_zuhause(datei).persoenlichkeit
    assert p.gesicht == "homi" and p.erkennungshinweis is None


def test_raeume_sind_optional(tmp_path):
    datei = tmp_path / "ohne.toml"
    datei.write_text(BEISPIEL.read_text(encoding="utf-8").split("[[raeume]]")[0], encoding="utf-8")
    assert lade_zuhause(datei).raeume == ()


def test_ohne_handy_und_ohne_tabletregeln(tmp_path):
    inhalt = BEISPIEL.read_text(encoding="utf-8").replace('notify_dienst = "notify.beispiel_c"', "")
    inhalt = inhalt.split("[automationen]")[0] + "[regeln]" + inhalt.split("[regeln]")[1]
    datei = tmp_path / "alt.toml"
    datei.write_text("\n".join(z for z in inhalt.splitlines()
                               if not z.startswith(("nummer", "geraetepraefix", "timer_entitaet"))), encoding="utf-8")
    haus = lade_zuhause(datei)
    assert haus.menschen[-1].notify_dienst is None and not haus.menschen[-1].meldungen
    assert all(s.nummer is None for s in haus.satelliten)
    assert haus.automationen.wecker is None


@pytest.mark.parametrize(("name", "typ"), [
    ("Küche", "kueche"), ("BÜRO", "buero"), ("Bad OG", "bad"), ("Badezimmer", "bad"),
    ("Schlafzimmer 2", "schlafzimmer"), ("Werkstatt", "werkstatt"), ("Technikraum", "technik"),
    ("Wohnzimmer", "wohnzimmer"), ("Atelier", "sonstiges"),
])
def test_typ_aus_bereichsname(name, typ):
    assert raumtyp_raten(name) == typ


def test_pfad(monkeypatch, tmp_path):
    monkeypatch.delenv("HOMI_ZUHAUSE", raising=False)
    assert zuhause_pfad() == REPO / "zuhause" / "zuhause.toml"
    datei = tmp_path / "test.toml"
    datei.write_bytes(BEISPIEL.read_bytes())
    monkeypatch.setenv("HOMI_ZUHAUSE", str(datei))
    assert lade_zuhause() == lade_zuhause(BEISPIEL)


@pytest.mark.parametrize("rolle", ["erwachsener", "kind", "gast"])
def test_rollen_fuer_mensch_und_satellit(tmp_path, rolle):
    assert set(ROLLEN) == {"erwachsener", "kind", "gast"}
    inhalt = BEISPIEL.read_text(encoding="utf-8").replace('"erwachsener"', f'"{rolle}"')
    datei = tmp_path / "test.toml"
    datei.write_text(inhalt, encoding="utf-8")
    zuhause = lade_zuhause(datei)
    assert zuhause.menschen[0].rolle == zuhause.satelliten[0].rolle == rolle


@pytest.mark.parametrize(("alt", "neu", "meldung"), [
    ("[persoenlichkeit]", "[anderes]", "persoenlichkeit"),
    ('name = "Homi"', "", "persoenlichkeit.name"),
    ('stimme = "tts.beispiel"', 'stimme = " "', "persoenlichkeit.stimme"),
    ('gesicht = "homi"', 'gesicht = "privat"', "persoenlichkeit.gesicht.*nicht verfügbar"),
    ('gesicht = "homi"', 'gesicht = 1', "persoenlichkeit.gesicht.*nicht verfügbar"),
    ('"Ja, Homi. Stern und Blink."', '""', "persoenlichkeit.erkennungshinweis"),
    ('"Ja, Homi. Stern und Blink."', 'false', "persoenlichkeit.erkennungshinweis"),
    ("[[menschen]]", "[[andere]]", "menschen"),
    ("[[satelliten]]", "[[andere]]", "satelliten"),
    ('person_entitaet = "person.beispiel_a"', "", "person_entitaet"),
    ('"person.beispiel_b"', '"sensor.privat"', "person_entitaet"),
    ('notify_dienst = "notify.beispiel_a"', "", "notify_dienst"),
    ('"notify.beispiel_a"', '"script.privat"', "notify_dienst"),
    ("meldungen = false", 'meldungen = "privat"', "meldungen"),
    ("nummer = 1", "nummer = false", "nummer"),
    ("nummer = 2", "nummer = 1", "Doppelte Tablet"),
    ('"probe_stern"', '"privat.x"', "geraetepraefix"),
    ('"probe_stern"', '"probe_mond"', "Doppelte Tablet"),
    ('"timer.probe_stern"', '"timer.probe_mond"', "Doppelte Tablet"),
    ('"timer.probe_stern"', '"sensor.privat"', "timer_entitaet"),
    ('"09:15:00"', '"25:00:00"', "saugfragen"),
    ('"scene.probe_buero_arbeiten"', '"light.privat"', "szenen"),
    ('notify_dienst = "notify.beispiel_buero"', "", "notify_dienst"),
    ('rolle = "kind"', 'rolle = "Kind"', r"menschen.*unbekannte Rolle"),
    ('rolle = "gast"', 'rolle = "privat"', r"satelliten.*unbekannte Rolle"),
    ('kurzname = "b"', 'kurzname = "a"', "Doppelter Kurzname.*menschen"),
    ('kurzname = "gastzimmer"', 'kurzname = "buero"', "Doppelter Kurzname.*satelliten"),
    ('"switch.probe_wlan_haupt_24_ghz"', '"privat"', "geschuetzte_entitaeten"),
    ('"funknetz"', '""', "gesperrte_begriffe"),
    ('max_einschalten = 2', 'max_einschalten = false', "max_einschalten"),
    ('von = 0', 'von = 25', "nacht"),
    ('"input_boolean.homi_ruhemodus"', '"privat"', "nacht.entitaet"),
    ('"stern_timer"', '0', "skript_schalter"),
    ('Stern = "Galerie"', 'Stern = 1', "gruppe_zu_bereich"),
    ('["light"]', '"light"', "alles_aus_domaenen"),
    ('"media_player"', "1", "raum_an_aus_domaenen"),
    ('"pc1.example"', "42", "anschluss.PC1_HOST"),
    ('bereich = "Galerie"', 'bereich = " wohnküche "', "Doppelter Bereich"),
    ('bereich = "Galerie"', 'bereich = ""', r"raeume.*bereich"),
    ('typ = "sonstiges"', 'typ = "privat"', r"raeume.*typ"),
    ('typ = "sonstiges"', "", r"raeume.*typ"),
    ('[anschluss]', '[[raeume]]\n[anschluss]', r"raeume.*bereich"),
    ("[regeln]", "[privat", "TOML.*Zeile"),
])
def test_fehler_ohne_private_werte(tmp_path, alt, neu, meldung):
    datei = tmp_path / "test.toml"
    datei.write_text(BEISPIEL.read_text(encoding="utf-8").replace(alt, neu), encoding="utf-8")
    with pytest.raises(ValueError, match=meldung) as fehler:
        lade_zuhause(datei)
    assert "privat" not in str(fehler.value)
