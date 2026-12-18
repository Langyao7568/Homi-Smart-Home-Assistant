import json
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from jinja2 import StrictUndefined
from jinja2.sandbox import ImmutableSandboxedEnvironment

import einspielen
import lokal


SATZ, PERSON_A, PERSON_B = (
    json.loads((einspielen.ORDNER / f"{kennung}.json").read_text(encoding="utf-8"))
    for kennung in einspielen.AUTOMATIONS_IDS
)
VORLAGEN = ImmutableSandboxedEnvironment(undefined=StrictUndefined)
JETZT = datetime(2026, 12, 11, 12, tzinfo=timezone.utc)
LOKALE_WERTE = {
    "HANDY_A_DIENST": "notify.beispiel_a",
    "HANDY_B_DIENST": "notify.beispiel_b",
    "PERSON_A_ENTITAET": "person.beispiel_a",
    "PERSON_B_ENTITAET": "person.beispiel_b",
}
DREISSIG_EINTRAEGE = [f"Artikel {nummer}" for nummer in range(1, 31)]
DREISSIG_ZEILEN = "\n".join(f"• {eintrag}" for eintrag in DREISSIG_EINTRAEGE)


def rendern(vorlage, kontext):
    return VORLAGEN.from_string(vorlage).render(kontext)


@pytest.fixture(autouse=True)
def ohne_netzwerk(monkeypatch):
    def netzwerk_verboten(*args, **kwargs):
        pytest.fail("Der Test darf keine Netzwerkverbindung öffnen.")

    monkeypatch.setattr(einspielen, "HTTPConnection", netzwerk_verboten)
    monkeypatch.setattr(einspielen, "HTTPSConnection", netzwerk_verboten)


@pytest.fixture
def lokale_datei(monkeypatch, tmp_path):
    datei = tmp_path / "homi.lokal.json"
    datei.write_text(json.dumps(LOKALE_WERTE), encoding="utf-8")
    monkeypatch.setattr(lokal, "_DATEI", datei)
    for schluessel in LOKALE_WERTE:
        monkeypatch.delenv(f"HOMI_{schluessel}", raising=False)
    monkeypatch.delenv("HA_URL", raising=False)
    monkeypatch.delenv("HA_TOKEN", raising=False)
    return datei


@pytest.mark.parametrize("automation", [SATZ, PERSON_A, PERSON_B])
def test_api_format_und_listenabruf(automation):
    assert automation.keys() == {"id", "alias", "description", "triggers", "conditions", "actions", "mode"}
    assert automation["actions"][0] == {
        "action": "todo.get_items",
        "target": {"entity_id": "todo.einkaufsliste"},
        "data": {"status": "needs_action"},
        "response_variable": "listenstand",
    }
    assert automation["actions"][1] == SATZ["actions"][1]


def test_satz_automation():
    assert SATZ["id"] == "homi_satz_einkaufsliste_handy"
    assert SATZ["alias"] == "Homi Satz: Einkaufsliste aufs Handy"
    assert SATZ["triggers"] == [
        {
            "trigger": "conversation",
            "command": [
                "[bitte] (schick|schicke|sende) [mir|uns] [bitte] [die|meine|unsere] einkaufsliste "
                "[aufs|auf das|auf mein|ans] [handy|telefon|iphone]",
                "einkaufsliste aufs handy",
                "einkaufsliste (schicken|senden)",
            ],
        }
    ]
    assert SATZ["conditions"] == []
    assert SATZ["mode"] == "queued"
    _, _, verzweigung = SATZ["actions"]
    assert len(verzweigung["if"]) == 1
    assert verzweigung["if"][0]["condition"] == "template"
    assert verzweigung["then"] == [{"set_conversation_response": "Die Einkaufsliste ist leer."}]
    handy_a, handy_b, antwort = verzweigung["else"]
    assert handy_a["action"] == "notify.HANDY_A"
    assert handy_b["action"] == "notify.HANDY_B"
    assert handy_a["continue_on_error"] is True
    assert handy_b["continue_on_error"] is True
    assert antwort.keys() == {"set_conversation_response"}


@pytest.mark.parametrize("person, automation", [("A", PERSON_A), ("B", PERSON_B)])
def test_abgang_und_empfaenger(person, automation):
    assert automation["id"] == f"homi_einkaufsliste_beim_gehen_{person.lower()}"
    assert automation["alias"] == f"Homi: Einkaufsliste beim Verlassen (Person {person})"
    assert automation["triggers"] == [
        {
            "trigger": "state",
            "id": f"person_{person.lower()}_gegangen",
            "entity_id": f"person.PERSON_{person}",
            "from": "home",
            "to": "not_home",
            "for": {"minutes": 2},
        }
    ]
    anzahl, sperre = automation["conditions"]
    assert anzahl == {"condition": "numeric_state", "entity_id": "todo.einkaufsliste", "above": 0}
    assert sperre["condition"] == "template"
    assert automation["mode"] == "single"
    _, _, listenpruefung, meldung = automation["actions"]
    assert listenpruefung["condition"] == "template"
    assert meldung["action"] == f"notify.HANDY_{person}"
    assert meldung.keys() == {"action", "data"}


@pytest.mark.parametrize(
    "eintraege, nachricht, antwort",
    [
        ([], "", "Die Einkaufsliste ist leer."),
        (["Brot"], "• Brot", "Ich habe die Einkaufsliste mit einem Eintrag aufs Handy geschickt."),
        (
            ["Zucker", "Brot", "Zucker"],
            "• Zucker\n• Brot\n• Zucker",
            "Ich habe die Einkaufsliste mit 3 Einträgen aufs Handy geschickt.",
        ),
        (
            ['Äpfel & Öl "mild" <bio>', "Crème brûlée\r\n(alternativ: süß)", "Schoko \\ Nüsse 🥜"],
            '• Äpfel & Öl "mild" <bio>\n• Crème brûlée (alternativ: süß)\n• Schoko \\ Nüsse 🥜',
            "Ich habe die Einkaufsliste mit 3 Einträgen aufs Handy geschickt.",
        ),
        (
            DREISSIG_EINTRAEGE,
            DREISSIG_ZEILEN,
            "Ich habe die Einkaufsliste mit 30 Einträgen aufs Handy geschickt.",
        ),
        (
            DREISSIG_EINTRAEGE + [f"Artikel {nummer}" for nummer in range(31, 1001)],
            DREISSIG_ZEILEN + "\n… und 970 weitere",
            "Ich habe die Einkaufsliste mit 1000 Einträgen aufs Handy geschickt.",
        ),
    ],
)
def test_titel_text_und_sprachantwort(eintraege, nachricht, antwort):
    listenstand = {
        "todo.einkaufsliste": {
            "items": [
                {"summary": eintrag, "status": "needs_action", "uid": f"eintrag-{nummer}"}
                for nummer, eintrag in enumerate(eintraege, 1)
            ]
        }
    }
    kontext = {"listenstand": listenstand}
    for name, vorlage in SATZ["actions"][1]["variables"].items():
        wert = rendern(vorlage, kontext)
        # HA übernimmt die gerenderte Anzahl als Zahl.
        kontext[name] = int(wert) if name == "anzahl" else wert

    assert kontext["titel"] == f"Einkaufsliste ({len(eintraege)})"
    assert kontext["nachricht"] == nachricht

    verzweigung = SATZ["actions"][2]
    ist_leer = rendern(verzweigung["if"][0]["value_template"], kontext) == "True"
    assert ist_leer == (not eintraege)
    *meldungen, antwort_schritt = verzweigung["then" if ist_leer else "else"]
    assert rendern(antwort_schritt["set_conversation_response"], kontext) == antwort
    assert len(meldungen) == (0 if ist_leer else 2)

    for automation in (PERSON_A, PERSON_B):
        listenpruefung, abgangsmeldung = automation["actions"][2:]
        darf_senden = rendern(listenpruefung["value_template"], kontext) == "True"
        assert darf_senden == bool(eintraege)
        if darf_senden:
            meldungen.append(abgangsmeldung)

    for meldung in meldungen:
        assert {key: rendern(vorlage, kontext) for key, vorlage in meldung["data"].items()} == {
            "title": f"Einkaufsliste ({len(eintraege)})",
            "message": nachricht,
        }


@pytest.mark.parametrize("sekunden, erlaubt", [(None, True), (10799, False), (10800, True), (10801, True)])
def test_sperre_von_drei_stunden(sekunden, erlaubt):
    zuletzt = None if sekunden is None else JETZT - timedelta(seconds=sekunden)
    kontext = {"this": {"attributes": {"last_triggered": zuletzt}}, "now": lambda: JETZT}
    for automation in (PERSON_A, PERSON_B):
        sperre = automation["conditions"][1]["value_template"]
        assert rendern(sperre, kontext).strip() == str(erlaubt)


def test_dry_run_loest_lokale_werte_auf(lokale_datei, capsys):
    einspielen.main(["--dry-run"])
    ausgabe = capsys.readouterr().out
    assert not einspielen.PLATZHALTER.search(ausgabe)
    satz, person_a, person_b = json.loads(ausgabe)
    assert [automation["id"] for automation in (satz, person_a, person_b)] == list(einspielen.AUTOMATIONS_IDS)
    assert [schritt["action"] for schritt in satz["actions"][2]["else"][:2]] == [
        LOKALE_WERTE["HANDY_A_DIENST"], LOKALE_WERTE["HANDY_B_DIENST"]
    ]
    assert person_a["triggers"][0]["entity_id"] == LOKALE_WERTE["PERSON_A_ENTITAET"]
    assert person_b["triggers"][0]["entity_id"] == LOKALE_WERTE["PERSON_B_ENTITAET"]
    assert person_a["actions"][-1]["action"] == LOKALE_WERTE["HANDY_A_DIENST"]
    assert person_b["actions"][-1]["action"] == LOKALE_WERTE["HANDY_B_DIENST"]


def test_dry_run_stoppt_bei_unbekanntem_platzhalter(lokale_datei, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(einspielen, "ORDNER", tmp_path)
    for automation in (SATZ, PERSON_A, PERSON_B):
        datei = tmp_path / f"{automation['id']}.json"
        inhalt = json.dumps(automation)
        if automation is PERSON_B:
            inhalt = inhalt.replace('"notify.HANDY_B"', '"notify.HANDY_B_UNBEKANNT"')
        datei.write_text(inhalt, encoding="utf-8")

    with pytest.raises(SystemExit, match="enthält noch einen Platzhalter"):
        einspielen.main(["--dry-run"])
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("wert", [None, "person.PERSON_A"])
def test_dry_run_stoppt_bei_fehlender_person(lokale_datei, wert, capsys):
    lokale_datei.write_text(json.dumps({**LOKALE_WERTE, "PERSON_A_ENTITAET": wert}), encoding="utf-8")
    with pytest.raises(SystemExit, match="PERSON_A_ENTITAET"):
        einspielen.main(["--dry-run"])
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("argumente", [[], ["--aus"]])
def test_cli_verlangt_eindeutigen_modus(argumente):
    with pytest.raises(SystemExit) as fehler:
        einspielen.main(argumente)
    assert fehler.value.code == 2


def test_post_verwendet_jeweils_die_automations_id(lokale_datei, monkeypatch, capsys):
    monkeypatch.setenv("HA_URL", "https://HA-ADRESSE/ha/")
    monkeypatch.setenv("HA_TOKEN", "synthetischer-testwert")
    verbindung = Mock()
    verbindung.getresponse.return_value.status = 200
    verbindung.getresponse.return_value.read.return_value = b'{"result": "ok"}'
    http = Mock(return_value=verbindung)
    monkeypatch.setattr(einspielen, "HTTPSConnection", http)

    automationen = einspielen.lade_automationen()
    einspielen.speichere_automationen(automationen)

    assert verbindung.request.call_count == len(automationen)
    http.assert_called_with("ha-adresse", None, timeout=15)
    for aufruf, automation in zip(verbindung.request.call_args_list, automationen):
        assert aufruf.args == ("POST", f"/ha/api/config/automation/config/{automation['id']}")
        assert json.loads(aufruf.kwargs["body"]) == automation
        assert aufruf.kwargs["headers"]["Authorization"] == "Bearer synthetischer-testwert"
    assert "synthetischer-testwert" not in capsys.readouterr().out
