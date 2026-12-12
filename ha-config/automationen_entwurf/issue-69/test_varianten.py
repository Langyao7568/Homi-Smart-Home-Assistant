import json

import pytest

from bestand import Lesefehler
import varianten


ANWEISUNG = "  Prüfe die Messwerte.\r\nNeue Zeile mit Umlaut: Ä\n  "
KURZ = "Kurzfassung\r\n"
ENTITAETEN = [
    {
        "entity_id": "sensor.beispiel", "name": "Messwert", "aliases": [None, "Testwert"],
        "area": "Labor", "state": "0", "attributes": {"einheit": "Test"}, "domain": "sensor",
    },
    {"entity_id": "switch.beispiel", "name": "Testschalter", "area": "Labor", "aliases": None},
    {"entity_id": "light.beispiel", "name": "Testleuchte", "area": "Lager", "state": "off"},
    {"entity_id": "binary_sensor.beispiel", "name": "Testkontakt", "area": None},
]


@pytest.fixture
def lokal(tmp_path):
    ordner = tmp_path / "varianten"
    ordner.mkdir()
    (ordner / "anweisung_kurz.txt").write_bytes(KURZ.encode("utf-8"))
    (ordner / "regel_duenn.md").write_bytes(b"Beispielregel\r\n")
    (tmp_path / "bestand-20000102T000000-000000Z.json").write_text(json.dumps({
        "ollama_agenten": [{"optionen": {"prompt": ANWEISUNG}}],
        "entitaeten": ENTITAETEN,
    }), encoding="utf-8")
    (tmp_path / "ausduennen.json").write_text(json.dumps({
        "stufe1": ["switch.beispiel"],
        "stufe2": ["light.beispiel"],
    }), encoding="utf-8")
    return tmp_path


def test_schreibt_messvarianten_mit_wortgetreuer_anweisung(lokal, monkeypatch, capsys):
    (lokal / "bestand-20000101T000000-000000Z.json").write_bytes(b"veraltete Sicherung")
    monkeypatch.setattr(varianten, "LOKAL", lokal)
    assert varianten.main() == 0
    ausgabe = capsys.readouterr()
    assert ausgabe.out == f"4 3 2 {len(ANWEISUNG)} {len(KURZ)}\n"
    assert ausgabe.err == ""

    ordner = lokal / "varianten"
    assert (ordner / "anweisung_ist.txt").read_bytes() == ANWEISUNG.encode("utf-8")
    assert (ordner / "anweisung_kurz.txt").read_bytes() == KURZ.encode("utf-8")
    assert (ordner / "regel_duenn.md").read_bytes() == b"Beispielregel\r\n"
    ist, duenn, duenn2 = (
        json.loads((ordner / f"freigaben_{name}.json").read_text(encoding="utf-8"))
        for name in ("ist", "duenn", "duenn2")
    )
    assert ist == {
        "floors": [],
        "areas": [
            {"name": "Labor", "aliases": [], "floor": None},
            {"name": "Lager", "aliases": [], "floor": None},
        ],
        "context": {"area": "Büro"},
        "entities": [
            {
                "entity_id": "sensor.beispiel", "name": "Messwert", "aliases": ["Testwert"],
                "area": "Labor", "state": "0", "attributes": {"einheit": "Test"},
            },
            {
                "entity_id": "switch.beispiel", "name": "Testschalter", "aliases": [],
                "area": "Labor", "state": None, "attributes": None,
            },
            {
                "entity_id": "light.beispiel", "name": "Testleuchte", "aliases": [],
                "area": "Lager", "state": "off", "attributes": None,
            },
            {
                "entity_id": "binary_sensor.beispiel", "name": "Testkontakt", "aliases": [],
                "area": None, "state": None, "attributes": None,
            },
        ],
    }
    messwert, schalter, leuchte, kontakt = ist["entities"]
    assert duenn == {**ist, "entities": [messwert, leuchte, kontakt]}
    assert duenn2 == {**ist, "entities": [messwert, kontakt]}


def test_uebernimmt_vorhandene_etagen_und_bereichsdaten():
    daten = varianten.mock_home_aufbereiten({
        "floors": [{"name": "Testetage", "aliases": ["Oben"], "floor_id": "test"}],
        "areas": [{"name": "Labor", "aliases": ["Versuchsraum"], "floor": "Testetage"}],
        "entitaeten": [],
    })
    assert daten["floors"] == [{"name": "Testetage", "aliases": ["Oben"]}]
    assert daten["areas"] == [{"name": "Labor", "aliases": ["Versuchsraum"], "floor": "Testetage"}]


@pytest.mark.parametrize(("stufe1", "stufe2", "meldung"), [
    (["sensor.fehlt"], [], "fehlt in den gesicherten Freigaben"),
    ([], ["sensor.fehlt"], "fehlt in den gesicherten Freigaben"),
    (["light.beispiel"], ["light.beispiel"], "steht in beiden Stufen"),
    ("light.beispiel", [], "Liste mit Entitäts-IDs"),
])
def test_ungueltige_stufenlisten_erzeugen_keine_dateien(lokal, stufe1, stufe2, meldung):
    (lokal / "ausduennen.json").write_text(
        json.dumps({"stufe1": stufe1, "stufe2": stufe2}), encoding="utf-8"
    )
    with pytest.raises(Lesefehler, match=meldung):
        varianten.varianten_schreiben(lokal)
    assert {pfad.name for pfad in (lokal / "varianten").iterdir()} == {
        "anweisung_kurz.txt", "regel_duenn.md",
    }


@pytest.mark.parametrize("texte", [[], [None], ["Beispiel A", "Beispiel B"]])
def test_fehlende_oder_mehrdeutige_anweisung_ist_ein_fehler(texte):
    with pytest.raises(Lesefehler, match="keinen eindeutigen Anweisungstext"):
        varianten.anweisung_lesen({"ollama_agenten": [
            {"optionen": {"prompt": text}} for text in texte
        ]})
