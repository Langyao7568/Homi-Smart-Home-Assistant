from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path

import pytest

import anweisung
from bestand import FORMULAR_PFAD, FORMULAR_VERSION


DIAGNOSE_PFAD = "/api/diagnostics/config_entry/eintrag-a"
ZIEL = {"config_entry_id": "eintrag-a", "subentry_id": "untereintrag-a"}


class BeispielHA:
    def __init__(self, lokal):
        self.lokal = lokal
        self.werte = {
            "prompt": "Vorher\r\n{{ beispiel }}",
            "model": "modell:test",
            "llm_hass_api": [],
            "max_history": 0,
            "num_ctx": 4096,
            "think": False,
            "keep_alive": -1,
            "weiteres_feld": {"liste": ["Beispiel", None]},
        }
        self.pipeline_agenten = ["conversation.beispiel", "conversation.beispiel"]
        self.zusatzschema = []
        self.formular_nachher = {}
        self.diagnose_vorher = {}
        self.diagnose_nachher = {}
        self.neuladen = 0
        self.aufrufe = []
        self.offene_flows = set()
        self.abgaben = []
        self.sicherungen_beim_absenden = []

    def lesen(self, befehl, **felder):
        if befehl == "assist_pipeline/pipeline/list":
            return {"pipelines": [
                {"name": "Homi", "conversation_engine": self.pipeline_agenten[0]},
                {"name": "Homi Nacht", "conversation_engine": self.pipeline_agenten[1]},
                {"name": "Beispiel", "conversation_engine": "conversation.zweiter_agent"},
            ]}
        if befehl == "config/entity_registry/list":
            return [
                {"entity_id": "conversation.beispiel", "platform": "ollama",
                 "config_entry_id": "eintrag-a", "config_subentry_id": "untereintrag-a"},
                {"entity_id": "conversation.zweiter_agent", "platform": "ollama",
                 "config_entry_id": "eintrag-a", "config_subentry_id": "untereintrag-b"},
            ]
        if befehl == "config_entries/get":
            assert felder == {"domain": "ollama"}
            return [{"entry_id": "eintrag-a"}]
        assert befehl == "config_entries/subentries/list"
        assert felder == {"entry_id": "eintrag-a"}
        return [
            {"subentry_id": "untereintrag-a", "subentry_type": "conversation", "title": "Beispielagent"},
            {"subentry_id": "untereintrag-b", "subentry_type": "conversation", "title": "Zweiter Beispielagent"},
        ]

    def http_json(self, pfad, *, methode="GET", daten=None):
        self.aufrufe.append((methode, pfad))
        if pfad == DIAGNOSE_PFAD:
            assert methode == "GET"
            optionen = {feld: wert for feld, wert in self.werte.items() if feld != "prompt"}
            if self.abgaben:
                optionen.update(self.diagnose_nachher)
            else:
                del optionen["keep_alive"]
                optionen.update(self.diagnose_vorher)
            return {"data": {"subentries": [
                {"subentry_type": "conversation", "title": "Zweiter Beispielagent", "data": {}},
                {"subentry_type": "conversation", "title": "Beispielagent", "data": deepcopy(optionen)},
            ]}}
        if pfad == FORMULAR_PFAD:
            assert methode == "POST"
            assert daten == {"handler": ["eintrag-a", "conversation"], "subentry_id": "untereintrag-a"}
            if self.abgaben and self.neuladen:
                self.neuladen -= 1
                return {"type": "abort", "reason": "entry_not_loaded"}
            flow_id = f"beispiel-flow-{len(self.aufrufe)}"
            self.offene_flows.add(f"{FORMULAR_PFAD}/{flow_id}")
            werte = self.werte | (self.formular_nachher if self.abgaben else {})
            schema = [
                {"name": feld, "description": {"suggested_value": wert}}
                for feld, wert in werte.items() if feld not in ("keep_alive", "think")
            ]
            schema.extend([
                {"name": "keep_alive", "default": werte["keep_alive"]},
                {"name": "think", "suggested_value": werte["think"], "default": True},
                *self.zusatzschema,
            ])
            return {"flow_id": flow_id, "type": "form", "step_id": "set_options", "data_schema": deepcopy(schema)}

        self.offene_flows.remove(pfad)
        if methode == "DELETE":
            assert daten is None
            return None
        assert methode == "POST"
        self.sicherungen_beim_absenden.append(len(list(self.lokal.glob("anweisung-vorher-*.json"))))
        self.abgaben.append(deepcopy(daten))
        self.werte = deepcopy(daten)
        for feld in ("max_history", "num_ctx", "keep_alive"):
            self.werte[feld] = float(self.werte[feld])
        return {"type": "abort", "reason": "reconfigure_successful"}


@pytest.fixture
def ha(monkeypatch, tmp_path):
    monkeypatch.setenv("HOMI_ZUHAUSE", str(Path(__file__).resolve().parents[3] / "zuhause" / "beispiel.toml"))
    attrappe = BeispielHA(tmp_path / "lokal")

    @contextmanager
    def verbinden():
        yield attrappe, FORMULAR_VERSION

    monkeypatch.setattr(anweisung, "ha_verbindung", verbinden)
    monkeypatch.setattr(anweisung, "LOKAL", attrappe.lokal)
    return attrappe


@pytest.fixture
def prompt_datei(tmp_path):
    datei = tmp_path / "anweisung.txt"
    datei.write_bytes("Neu\r\n  {{ beispiel }}\r\n".encode("utf-8"))
    return datei


def test_dry_run_liest_und_verwirft_ohne_datei_zu_schreiben(ha, prompt_datei, capsys):
    prompt = ha.werte["prompt"]
    ha.zusatzschema = [{"name": "unbekannt"}]
    prompt_datei.write_bytes((prompt + "\r\n").encode("utf-8"))

    assert anweisung.main(["--dry-run", "--datei", str(prompt_datei)]) == 0

    assert capsys.readouterr() == (f"{len(prompt)} {len(prompt)} 1\n", "")
    assert ha.aufrufe == [("POST", FORMULAR_PFAD), ("DELETE", f"{FORMULAR_PFAD}/beispiel-flow-1")]
    assert not ha.lokal.exists()


def test_ausfuehren_sichert_und_uebernimmt_alle_anderen_felder(ha, prompt_datei, capsys):
    vorher = deepcopy(ha.werte)

    assert anweisung.main(["--ausfuehren", "--datei", str(prompt_datei)]) == 0

    assert ha.abgaben == [{**vorher, "prompt": "Neu\r\n  {{ beispiel }}"}]
    (sicherung,) = ha.lokal.glob("anweisung-vorher-*.json")
    assert json.loads(sicherung.read_text(encoding="utf-8")) == {**ZIEL, "formular": vorher}
    assert ha.sicherungen_beim_absenden == [1]
    assert ha.aufrufe == [
        ("POST", FORMULAR_PFAD), ("GET", DIAGNOSE_PFAD),
        ("POST", f"{FORMULAR_PFAD}/beispiel-flow-1"),
        ("POST", FORMULAR_PFAD), ("DELETE", f"{FORMULAR_PFAD}/beispiel-flow-4"), ("GET", DIAGNOSE_PFAD),
    ]
    assert not ha.offene_flows
    ausgabe = capsys.readouterr()
    assert sicherung.name in ausgabe.out
    assert "{{ beispiel }}" not in ausgabe.out
    assert not ausgabe.err


def test_unbestimmbares_feld_verhindert_absenden(ha, prompt_datei, capsys):
    ha.zusatzschema = [{"name": "unbekannt"}]

    assert anweisung.main(["--ausfuehren", "--datei", str(prompt_datei)]) == 1

    assert "keinen sicher bestimmbaren aktuellen Wert" in capsys.readouterr().err
    assert not ha.abgaben
    assert not ha.offene_flows
    assert not ha.lokal.exists()


def test_sicherungsfehler_verhindert_absenden(ha, prompt_datei, monkeypatch, capsys):
    def schreiben_fehlt(*_):
        raise OSError("Details aus der Attrappe")

    monkeypatch.setattr(anweisung, "atomar_schreiben", schreiben_fehlt)

    assert anweisung.main(["--ausfuehren", "--datei", str(prompt_datei)]) == 1

    assert capsys.readouterr() == ("", "Datei- oder Verbindungsfehler.\n")
    assert not ha.abgaben
    assert not ha.offene_flows


@pytest.mark.parametrize("abweichung", [{"llm_hass_api": ["fehlend"]}, {"ausserhalb_des_formulars": 1}])
def test_diagnose_schuetzt_bestehende_werte_vor_dem_absenden(ha, prompt_datei, capsys, abweichung):
    ha.diagnose_vorher = abweichung

    assert anweisung.main(["--ausfuehren", "--datei", str(prompt_datei)]) == 1

    assert "vorher Optionen" in capsys.readouterr().err
    assert not ha.abgaben
    assert not ha.offene_flows


@pytest.mark.parametrize(
    ("quelle", "feld", "wert", "meldung"),
    [
        ("formular_nachher", "prompt", "Anderer Text", "vom Solltext"),
        ("formular_nachher", "keep_alive", 0, "Andere Formularwerte"),
        ("diagnose_nachher", "think", 0, "Diagnoseoptionen"),
        ("diagnose_nachher", "weiteres_feld", None, "Diagnoseoptionen"),
    ],
)
def test_abweichungen_nach_absenden_sind_fehler(ha, prompt_datei, capsys, quelle, feld, wert, meldung):
    getattr(ha, quelle)[feld] = wert

    assert anweisung.main(["--ausfuehren", "--datei", str(prompt_datei)]) == 1

    assert meldung in capsys.readouterr().err
    assert len(ha.abgaben) == 1
    assert not ha.offene_flows
    assert ha.aufrufe.count(("GET", DIAGNOSE_PFAD)) == 2
    assert len(list(ha.lokal.glob("anweisung-vorher-*.json"))) == 1


def test_pruefung_wartet_auf_neuladen(ha, prompt_datei, monkeypatch):
    ha.neuladen = 1
    pausen = []
    monkeypatch.setattr(anweisung, "sleep", pausen.append)

    assert anweisung.main(["--ausfuehren", "--datei", str(prompt_datei)]) == 0

    assert len(pausen) == 1
    assert len(ha.abgaben) == 1
    assert not ha.offene_flows


def test_zurueck_stellt_prompt_wieder_her_und_behaelt_aktuelle_optionen(ha, prompt_datei):
    alter_prompt = ha.werte["prompt"]
    assert anweisung.main(["--ausfuehren", "--datei", str(prompt_datei)]) == 0
    (sicherung,) = ha.lokal.glob("anweisung-vorher-*.json")
    ha.werte["max_history"] = 17
    vor_rueckweg = deepcopy(ha.werte)

    assert anweisung.main(["--zurueck", str(sicherung)]) == 0

    assert ha.abgaben[-1] == {**vor_rueckweg, "prompt": alter_prompt}
    assert ha.sicherungen_beim_absenden == [1, 2]
    assert not ha.offene_flows


def test_zurueck_akzeptiert_keine_sicherung_fuer_anderen_agenten(ha, tmp_path):
    sicherung = tmp_path / "sicherung.json"
    sicherung.write_text(json.dumps({**ZIEL, "subentry_id": "untereintrag-b", "formular": ha.werte}), encoding="utf-8")

    assert anweisung.main(["--zurueck", str(sicherung)]) == 1

    assert not ha.aufrufe


def test_verschiedene_agenten_in_zielpipelines_verhindern_formularzugriff(ha, prompt_datei):
    ha.pipeline_agenten[1] = "conversation.zweiter_agent"

    assert anweisung.main(["--ausfuehren", "--datei", str(prompt_datei)]) == 1

    assert not ha.aufrufe


def test_rand_leerraum_wird_vor_absenden_abgelehnt(ha, prompt_datei, capsys):
    prompt_datei.write_bytes(b"Neu\n\n")

    assert anweisung.main(["--ausfuehren", "--datei", str(prompt_datei)]) == 1

    assert "Rand-Leerraum" in capsys.readouterr().err
    assert not ha.abgaben
    assert not ha.offene_flows


@pytest.mark.parametrize(
    ("inhalt", "erwartet"),
    [
        ("Grüße\n", "Grüße"),
        ("  Grüße  \r\n", "  Grüße  "),
        ("Grüße\r", "Grüße"),
        ("Grüße\r\n{{ beispiel }}\n\n", "Grüße\r\n{{ beispiel }}\n"),
        ("Grüße\r\n{{ beispiel }}\r\n\r\n", "Grüße\r\n{{ beispiel }}\r\n"),
        ("  Grüße  ", "  Grüße  "),
        ("", ""),
    ],
)
def test_datei_lesen_entfernt_genau_ein_abschliessendes_zeilenende(prompt_datei, inhalt, erwartet):
    prompt_datei.write_bytes(inhalt.encode("utf-8"))
    assert anweisung.datei_lesen(prompt_datei) == erwartet
