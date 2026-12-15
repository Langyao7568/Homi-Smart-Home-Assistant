from ast import literal_eval
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from jinja2 import StrictUndefined
from jinja2.sandbox import ImmutableSandboxedEnvironment

from gen_automationen import entwurf


START = datetime(2026, 12, 10, 12, 30, 45, 123456, tzinfo=timezone.utc)


@pytest.fixture
def automations(tmp_path, monkeypatch):
    beispiel = Path(__file__).resolve().parents[3] / "zuhause" / "beispiel.toml"
    datei = tmp_path / "zuhause.toml"
    datei.write_text(beispiel.read_text(encoding="utf-8").replace("Hey Homi", "Hallo Stern"), encoding="utf-8")
    monkeypatch.setenv("HOMI_ZUHAUSE", str(datei))
    return yaml.safe_load(entwurf())


@pytest.fixture
def templates():
    return ImmutableSandboxedEnvironment(undefined=StrictUndefined)


def render(templates, template, **values):
    return templates.from_string(template).render(values).strip()


@pytest.mark.parametrize(
    ("presence", "mute", "expected_action", "expected_targets"),
    [
        (("off", "off"), ("off", "off"), "switch.turn_on", [0, 1]),
        (("off", "off"), ("on", "off"), "switch.turn_on", [1]),
        (("off", "off"), ("on", "on"), None, []),
        (("off", "off"), ("unavailable", "off"), "switch.turn_on", [1]),
        (("on", "off"), ("on", "on"), "switch.turn_off", [0, 1]),
        (("off", "on"), ("on", "on"), "switch.turn_off", [0, 1]),
        (("on", "unknown"), ("on", "off"), "switch.turn_off", [0]),
        (("on", "off"), ("off", "unavailable"), None, []),
        (("off", "unavailable"), ("on", "off"), None, []),
        (("unknown", "off"), ("off", "off"), None, []),
        (("unknown", "unavailable"), ("off", "off"), None, []),
    ],
)
def test_mikrofone(automations, templates, presence, mute, expected_action, expected_targets):
    automation = automations[0]
    values = automation["variables"].copy()
    entity_states = dict(zip(values["anwesenheit"] + values["mikrofone"], presence + mute))
    templates.globals["states"] = entity_states.__getitem__
    templates.tests["is_state"] = lambda entity, state: entity_states[entity] == state
    variables, condition, action = automation["actions"]
    for key, template in variables["variables"].items():
        values[key] = literal_eval(render(templates, template, **values))

    should_run = literal_eval(render(templates, condition["value_template"], **values))
    assert should_run is bool(expected_action)
    if should_run:
        assert render(templates, action["action"], **values) == expected_action
        targets = literal_eval(render(templates, action["target"]["entity_id"], **values))
        assert targets == [values["mikrofone"][index] for index in expected_targets]


def test_anwesenheit_neustart_und_tablet_wieder_online(automations):
    automation = automations[0]
    presence, start, reconnect = automation["triggers"]
    assert presence["entity_id"] == automation["variables"]["anwesenheit"]
    assert presence["to"] is None
    assert start == {"trigger": "homeassistant", "event": "start"}
    assert reconnect["entity_id"] == automation["variables"]["mikrofone"]
    assert reconnect["from"] == ["unknown", "unavailable"]
    assert reconnect["to"] == ["on", "off"]


@pytest.mark.parametrize(
    ("source", "expected"),
    [("quelle_a", "A"), ("quelle_b", "B"), ("andere_quelle", ""), (None, "")],
)
def test_mitschrift_start(automations, templates, source, expected):
    automation = automations[1]
    values = automation["variables"].copy()
    sources = dict(zip(values["mikrofone"], ["quelle_a", "quelle_b"]))
    templates.globals["device_id"] = sources.get
    templates.globals["as_local"] = lambda date: date.astimezone(timezone(timedelta(hours=1)))
    data = {"device_id": source} if source else {}
    data["wake_word"] = automation["triggers"][0]["event_data"]["wake_word"]
    event = SimpleNamespace(data=data, time_fired=START)
    values["trigger"] = SimpleNamespace(event=event)
    values["tablet"] = render(templates, values["tablet"], **values)
    assert values["tablet"] == expected

    [condition] = automation["conditions"]
    assert literal_eval(render(templates, condition["value_template"], **values)) is bool(expected)
    if expected:
        [add] = automation["actions"]
        assert render(templates, add["data"]["item"], **values) == (
            f"2026-12-10 13:30:45 · Tablet {expected} · Hallo Stern"
        )
        assert render(templates, add["data"]["description"], **values).splitlines() == [
            "Sprache folgte · unbekannt",
            "Erkannter Text · —",
            f"Start (UTC) · {START.isoformat()}",
        ]


def test_nur_start_des_aktivierungsworts_schreibt_eintrag(automations):
    _, start, result = automations
    assert start["triggers"] == [
        {
            "trigger": "event",
            "event_type": "esphome.kiosk_satellite_voice",
            "event_data": {"event_type": "started", "reason": "voice", "wake_word": "Hallo Stern"},
        }
    ]
    assert result["triggers"] == [{"trigger": "event", "event_type": "homi_weckwort_ergebnis"}]
    [add] = start["actions"]
    [update] = result["actions"]
    assert add["action"] == "todo.add_item"
    assert update["action"] == "todo.update_item"
    assert add["target"] == update["target"]


@pytest.mark.parametrize(
    ("speech", "text", "expected_speech", "expected_text"),
    [
        (True, "  Licht an\nbitte. ", "ja", "Licht an bitte."),
        (True, "  ", "ja", "—"),
        (False, None, "nein", "—"),
        (False, "Geraeusch als Text", "nein", "Geraeusch als Text"),
        (None, "Licht an", "unbekannt", "Licht an"),
        (None, None, "unbekannt", "—"),
        ("false", 42, "unbekannt", "—"),
    ],
)
def test_mitschrift_ergebnis(automations, templates, speech, text, expected_speech, expected_text):
    automation = automations[2]
    data = {"eintrag": "beispiel_eintrag", "start_utc": START.isoformat()}
    if speech is not None:
        data["sprache_folgte"] = speech
    if text is not None:
        data["text"] = text
    trigger = SimpleNamespace(event=SimpleNamespace(data=data))
    [condition] = automation["conditions"]
    assert literal_eval(render(templates, condition["value_template"], trigger=trigger))

    [update] = automation["actions"]
    assert render(templates, update["data"]["item"], trigger=trigger) == data["eintrag"]
    assert render(templates, update["data"]["description"], trigger=trigger).splitlines() == [
        f"Sprache folgte · {expected_speech}",
        f"Erkannter Text · {expected_text}",
        f"Start (UTC) · {START.isoformat()}",
    ]


@pytest.mark.parametrize(
    "data",
    [{}, {"eintrag": "beispiel_eintrag"}, {"eintrag": "  ", "start_utc": START.isoformat()}],
)
def test_mitschrift_ignoriert_ergebnis_ohne_eintrag_oder_start(automations, templates, data):
    [condition] = automations[2]["conditions"]
    trigger = SimpleNamespace(event=SimpleNamespace(data=data))
    assert not literal_eval(render(templates, condition["value_template"], trigger=trigger))
