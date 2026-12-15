from pathlib import Path

import pytest

from bestand import (
    FORMULAR_PFAD,
    Lesefehler,
    bereichs_id,
    bestand_lesen,
    diagnose_optionen,
    entitaeten_aufbereiten,
    ollama_formular_lesen,
    uebersicht,
    zaehle_domaenen,
)


def test_pipelines_aus_der_persoenlichkeit(tmp_path, monkeypatch):
    beispiel = Path(__file__).resolve().parents[3] / "zuhause" / "beispiel.toml"
    datei = tmp_path / "zuhause.toml"
    datei.write_text(beispiel.read_text(encoding="utf-8").replace("Homi", "Luna"), encoding="utf-8")
    monkeypatch.setenv("HOMI_ZUHAUSE", str(datei))

    class BeispielHA:
        def lesen(self, befehl):
            if befehl == "homeassistant/expose_entity/list":
                return {"exposed_entities": {}}
            if befehl == "assist_pipeline/pipeline/list":
                return {"pipelines": [
                    {"name": "Homi Nacht"},
                    {"name": "Luna", "id": "tag", "conversation_engine": "conversation.beispiel"},
                ]}
            return []

        def http_json(self, pfad):
            return []

    daten = bestand_lesen(BeispielHA(), "test")
    assert daten["fehlende_zielpipelines"] == ["Luna Nacht"]
    assert daten["ollama_agenten"][0]["pipelines"] == [{"name": "Luna", "id": "tag"}]


@pytest.mark.parametrize(
    ("entitaet", "erwartet"),
    [
        ({"area_id": "atelier", "device_id": "geraet-a"}, "atelier"),
        ({"area_id": None, "device_id": "geraet-a"}, "werkstatt"),
        ({"area_id": "alter-bereich", "device_id": "geraet-a"}, "alter-bereich"),
        ({"device_id": "unbekannt"}, None),
        ({}, None),
    ],
)
def test_bereich_der_entitaet_hat_vorrang(entitaet, erwartet):
    assert bereichs_id(entitaet, {"geraet-a": {"area_id": "werkstatt"}}) == erwartet


def test_zaehle_domaenen():
    assert list(zaehle_domaenen([
        {"domain": "switch"}, {"domain": "light"}, {"domain": "switch"},
    ]).items()) == [("light", 1), ("switch", 2)]
    assert zaehle_domaenen([]) == {}


def test_entitaeten_aufbereiten_beruecksichtigt_freigaben_und_fehlende_registerdaten():
    freigaben = {
        "switch.beispiel": {"conversation": True},
        "light.beispiel": {"conversation": True},
        "person.beispiel": {"conversation": False},
        "sensor.beispiel": {"cloud.alexa": True},
    }
    register = {"switch.beispiel": {
        "name": "Beispielschalter",
        "device_id": "geraet-a",
        "entity_category": "config",
        "device_class": None,
        "original_device_class": "outlet",
        "aliases": ["Testschalter", None],
        "disabled_by": "user",
        "hidden_by": None,
    }}
    geraete = {"geraet-a": {"area_id": "labor"}}
    bereiche = {"labor": {"name": "Testlabor"}}
    zustaende = {"light.beispiel": {
        "attributes": {"friendly_name": "Musterleuchte", "device_class": "example"},
        "state": "unavailable",
    }}

    leuchte, schalter = entitaeten_aufbereiten(freigaben, register, geraete, bereiche, zustaende)

    assert leuchte == {
        "entity_id": "light.beispiel", "name": "Musterleuchte", "domain": "light",
        "device_class": "example", "entity_category": None, "area_id": None, "area": None,
        "state": "unavailable", "aliases": None, "disabled": None, "disabled_by": None,
        "hidden": None, "hidden_by": None,
    }
    assert schalter == {
        "entity_id": "switch.beispiel", "name": "Beispielschalter", "domain": "switch",
        "device_class": "outlet", "entity_category": "config", "area_id": "labor", "area": "Testlabor",
        "state": None, "aliases": ["Testschalter", None], "disabled": True, "disabled_by": "user",
        "hidden": False, "hidden_by": None,
    }


def test_diagnose_ordnet_optionen_nur_bei_eindeutigem_subentry_zu():
    subentry = {"subentry_id": "eintrag-a", "subentry_type": "conversation", "title": "Beispielagent"}
    mehrdeutig = {**subentry, "subentry_id": "eintrag-b"}
    diagnose_eintrag = {
        "subentry_type": "conversation", "title": "Beispielagent",
        "data": {"model": "modell:test", "prompt": "**REDACTED**", "think": False, "max_history": 0},
    }
    diagnose = {"data": {"subentries": [diagnose_eintrag]}}

    assert diagnose_optionen(diagnose, subentry, [subentry]) == {
        "model": "modell:test", "think": False, "max_history": 0,
    }
    assert diagnose_optionen(diagnose, subentry, [subentry, mehrdeutig]) == {}
    diagnose_eintrag["subentry_id"] = "eintrag-b"
    assert diagnose_optionen(diagnose, subentry, [subentry]) == {}


@pytest.mark.parametrize("schritt", ["set_options", "unbekannt"])
def test_formular_wird_auch_bei_unerwartetem_schritt_verworfen(schritt):
    aufrufe = []

    class BeispielHA:
        def http_json(self, pfad, *, methode, daten=None):
            aufrufe.append((methode, pfad, daten))
            if methode == "POST":
                return {
                    "type": "form", "step_id": schritt, "flow_id": "beispiel-flow",
                    "data_schema": [
                        {"name": "prompt", "description": {"suggested_value": "  Beispiel\n"}},
                        {"name": "think", "suggested_value": False},
                        {"name": "llm_hass_api", "suggested_value": []},
                        {"name": "model", "default": "anderes-modell:test"},
                        {"name": "api_key", "suggested_value": "Platzhalter"},
                    ],
                }

    if schritt == "set_options":
        assert ollama_formular_lesen(BeispielHA(), "eintrag-a", "untereintrag-a") == {
            "prompt": "  Beispiel\n", "think": False, "llm_hass_api": [],
        }
    else:
        with pytest.raises(Lesefehler, match="Unerwarteter Schritt"):
            ollama_formular_lesen(BeispielHA(), "eintrag-a", "untereintrag-a")

    assert aufrufe == [
        ("POST", FORMULAR_PFAD, {"handler": ["eintrag-a", "conversation"], "subentry_id": "untereintrag-a"}),
        ("DELETE", f"{FORMULAR_PFAD}/beispiel-flow", None),
    ]


def test_uebersicht_behaelt_wortlaut_und_markiert_fehlende_felder():
    prompt = "  Äußerung\n```\n{{ beispiel }}\n```\n"
    bestand = {
        "erfasst_am": "2000-01-01T00:00:00+00:00",
        "entitaeten_gesamt": 1,
        "nach_domaene": {"sensor": 1},
        "entitaeten": [{
            "entity_id": "sensor.beispiel", "name": "A | B\n<Messung>", "area": "Labor",
            "domain": "sensor", "device_class": "temperature", "entity_category": "diagnostic", "state": "0",
        }],
        "pipeline_liste": {"pipelines": [{"name": "Beispielpipeline", "prefer_local_intents": False}]},
        "fehlende_zielpipelines": [],
        "ollama_agenten": [{
            "pipelines": [{"id": "pipeline-a", "name": "Beispielpipeline"}],
            "optionen": {"prompt": prompt, "think": False},
            "quellen": {"prompt": "reconfigure_formular", "think": "diagnose"},
            "fehlende_felder": ["model"], "prompt_zeichen": len(prompt), "hinweise": [],
        }],
    }

    markdown = uebersicht(bestand, "bestand-beispiel.json")

    assert "| sensor | 1 |" in markdown
    assert r"| sensor.beispiel | A \| B<br>&lt;Messung&gt; | Labor | sensor |" in markdown
    assert "| Beispielpipeline | — | — | false | — | — |" in markdown
    assert f"({len(prompt)} Zeichen, reconfigure_formular)" in markdown
    assert f"````\n{prompt}\n````" in markdown
    assert "Nicht lesbar waren `model`." in markdown
