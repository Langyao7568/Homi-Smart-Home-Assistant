import json
import re
from ast import literal_eval
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import StrictUndefined
from jinja2.sandbox import ImmutableSandboxedEnvironment


DIRECTORY = Path(__file__).parent
BEFORE = json.loads((DIRECTORY / "vorher.json").read_text(encoding="utf-8"))
AFTER = json.loads((DIRECTORY / "nachher.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
FIRST_LAYER = {
    "Count": 1,
    "1-Code": "HMS_0C00_0300_0003_000B",
    "1-Error": "Überprüfung der ersten Schicht: Bitte warten Sie einen Moment.",
    "1-Severity": "common",
}


def from_json(value, default):
    try:
        return json.loads(value)
    except ValueError:
        return default


def render_run(
    config, trigger_id, *, attributes=None, initial=None, previous="off", lock=None
):
    """Render conditions, variables and service data in automation order."""
    source = next(trigger for trigger in config["triggers"] if trigger["id"] == trigger_id)
    attributes = attributes or {}

    def state_attr(entity_id, attribute):
        assert entity_id == source["entity_id"]
        return attributes.get(attribute)

    def states(entity_id):
        assert entity_id == "input_text.homi_drucker_sperre"
        return json.dumps(lock or {})

    env = ImmutableSandboxedEnvironment(undefined=StrictUndefined)
    env.globals.update(state_attr=state_attr, states=states, now=lambda: NOW)
    env.filters.update(
        from_json=from_json,
        to_json=json.dumps,
        regex_replace=lambda value, pattern, replacement: re.sub(pattern, replacement, value),
    )
    trigger = SimpleNamespace(
        id=trigger_id,
        entity_id=source["entity_id"],
        from_state=SimpleNamespace(state=previous) if previous is not None else None,
        to_state=SimpleNamespace(
            state=source["to"], attributes=initial if initial is not None else attributes
        ),
    )
    context = {"trigger": trigger}

    def render(template):
        return env.from_string(template).render(context).strip()

    calls = []
    for step in (*config["conditions"], *config["actions"]):
        if "condition" in step:
            if render(step["value_template"]).lower() != "true":
                break
        elif "variables" in step:
            for name, template in step["variables"].items():
                value = render(template)
                # Home Assistant parses rendered dictionary variables back into dicts.
                context[name] = literal_eval(value) if value.startswith("{") else value
        else:
            data = {key: render(template) for key, template in step["data"].items()}
            calls.append((step["action"], data))
    return calls


def test_rest_shape_and_triggers():
    assert AFTER.keys() == BEFORE.keys()
    for key in ("id", "alias", "conditions", "mode", "max"):
        assert AFTER[key] == BEFORE[key]
    assert AFTER["description"] == BEFORE["description"] + " Fix Issue #60."

    expected_triggers = [
        {**trigger, "for": {"seconds": 30}} if trigger["id"].endswith("|hms") else trigger
        for trigger in BEFORE["triggers"]
    ]
    assert AFTER["triggers"] == expected_triggers
    assert AFTER["actions"][-4:] == BEFORE["actions"][-4:]


@pytest.mark.parametrize("severity", ["common", "info"])
def test_hms_hint_does_not_announce_or_set_lock(severity):
    attributes = {**FIRST_LAYER, "1-Severity": severity}
    assert render_run(AFTER, "X1C|hms", attributes=attributes) == []


def test_serious_hms_uses_current_error_and_first_sentence():
    attributes = {
        "Count": 1,
        "1-Severity": "SeRiOuS",
        "1-Error": "  Der Druckkopf ist\n blockiert. Bitte prüfen Sie die Führung.  ",
    }
    calls = render_run(AFTER, "X1C|hms", attributes=attributes, initial=FIRST_LAYER)
    assert calls[-1] == ("script.homi_drucker_meldung", {
        "drucker": "X1C",
        "grund": "meldet: Der Druckkopf ist blockiert.",
    })


@pytest.mark.parametrize(
    ("severities", "expected_number"),
    [
        (("common", "FATAL"), 2),
        (("serious", "fatal"), 2),
        (("fatal", "serious"), 1),
        (("fatal", "fatal"), 1),
    ],
)
def test_hms_selects_first_entry_with_highest_severity(severities, expected_number):
    attributes = {"Count": len(severities)}
    for number, severity in enumerate(severities, start=1):
        attributes[f"{number}-Severity"] = severity
        attributes[f"{number}-Error"] = f"Fehlertext {number}. Weitere Details."

    calls = render_run(AFTER, "X2D|hms", attributes=attributes)
    assert calls[-1] == ("script.homi_drucker_meldung", {
        "drucker": "X2D",
        "grund": f"meldet: Fehlertext {expected_number}.",
    })


def test_hms_fault_without_error_text_still_announces():
    calls = render_run(AFTER, "X2D|hms", attributes={"Count": 1, "1-Severity": "fatal"})
    assert calls[-1] == ("script.homi_drucker_meldung", {
        "drucker": "X2D",
        "grund": "meldet einen HMS-Fehler",
    })


@pytest.mark.parametrize("printer", ["X1C", "X2D"])
@pytest.mark.parametrize("kind", ["failed", "pause", "druckfehler"])
def test_other_announcements_match_original(printer, kind):
    trigger_id = f"{printer}|{kind}"
    original = render_run(BEFORE, trigger_id)
    assert original[-1][0] == "script.homi_drucker_meldung"
    assert render_run(AFTER, trigger_id) == original


@pytest.mark.parametrize("previous", ["offline", "unknown", "unavailable", None])
@pytest.mark.parametrize("kind", ["hms", "failed", "pause", "druckfehler"])
def test_reconnection_does_not_announce(kind, previous):
    attributes = {"Count": 1, "1-Severity": "fatal", "1-Error": "Druckkopf blockiert."}
    assert render_run(AFTER, f"X1C|{kind}", previous=previous, attributes=attributes) == []


def test_hms_obeys_per_printer_lock():
    attributes = {"Count": 1, "1-Severity": "serious", "1-Error": "Druckkopf blockiert."}
    now = int(NOW.timestamp())
    lock = {"X1C": now - 120, "X2D": now}
    assert render_run(AFTER, "X1C|hms", attributes=attributes, lock=lock) == []

    lock["X1C"] -= 1
    calls = render_run(AFTER, "X1C|hms", attributes=attributes, lock=lock)
    assert calls[0][0] == "input_text.set_value"
    assert json.loads(calls[0][1]["value"]) == {"X1C": now, "X2D": now}
    assert calls[-1][0] == "script.homi_drucker_meldung"
