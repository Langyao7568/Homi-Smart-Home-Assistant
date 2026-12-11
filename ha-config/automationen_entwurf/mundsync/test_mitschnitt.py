from datetime import datetime
import json

import pytest
from websockets.sync import client

import mitschnitt


TOKEN = "synthetischer-test-token"
VOICE = "esphome.kiosk_satellite_voice"
ENTITY = "sensor.beispiel"


def event(event_type, data, time_fired="2025-01-02T03:04:05.123456+02:00"):
    return {"event_type": event_type, "data": data, "time_fired": time_fired}


def test_format_line_uses_local_time_and_escapes_payload():
    fired = datetime.fromisoformat("2025-01-02T03:04:05.123456+02:00")
    first_fired = datetime.fromisoformat("2025-01-02T01:04:03.873456+00:00")
    payload = {
        "device_id": "beispiel-geraet",
        "phase": "start\nstop",
        "nested": [{"device_id": "beispiel-geraet", "value": f"Test {TOKEN}"}],
    }
    record = mitschnitt.make_record(VOICE, payload, fired, first_fired, TOKEN)

    local_time = fired.astimezone().strftime("%H:%M:%S") + ".123"
    assert mitschnitt.format_line(record) == (
        f'{local_time}  +1.250s  {VOICE}  '
        r'{"phase": "start\nstop", "nested": [{"value": "Test [entfernt]"}]}'
    )
    assert payload["device_id"] == "beispiel-geraet"


@pytest.mark.parametrize("event_type", ["anderes_ereignis", "state_changed"])
def test_select_data_filters_unknown_types_and_entities(event_type):
    assert mitschnitt.select_data(
        event(event_type, {"entity_id": "sensor.anders"}), {VOICE}, {ENTITY}
    ) is None


@pytest.mark.parametrize("old_state,new_state", [(None, "on"), ("off", "on"), ("on", None)])
def test_select_data_keeps_only_state_values(old_state, new_state):
    def state(value):
        if value is not None:
            return {"state": value, "attributes": {"name": "Beispiel"}}
        return None

    raw_event = event("state_changed", {
        "entity_id": ENTITY,
        "old_state": state(old_state),
        "new_state": state(new_state),
        "device_id": "beispiel-geraet",
    })

    assert mitschnitt.select_data(raw_event, {VOICE}, {ENTITY}) == {
        "entity_id": ENTITY, "old_state": old_state, "new_state": new_state,
    }
    assert mitschnitt.select_data(raw_event, {VOICE, "state_changed"}, set()) is None


class FakeWebsocket:
    def __init__(self, messages):
        self.messages = iter(messages)
        self.sent = []
        self.timeouts = []
        self.closed = False
        self.timed_out = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True

    def recv(self, timeout):
        assert timeout > 0
        self.timeouts.append(timeout)
        message = next(self.messages, None)
        if message is None:
            self.timed_out = True
            raise TimeoutError
        return json.dumps(message)

    def send(self, message):
        self.sent.append(json.loads(message))


def result(request_id):
    return {"type": "result", "id": request_id, "success": True}


def test_main_records_only_selected_events_and_closes(monkeypatch, tmp_path, capsys):
    ignored = event("state_changed", {"entity_id": "sensor.anders"})
    voice = event(
        "beispiel.start", {"device_id": "beispiel-geraet", "text": TOKEN},
        "2025-01-02T03:04:08.100000+02:00",
    )
    state_change = event(
        "state_changed",
        {"entity_id": ENTITY, "old_state": {"state": "off"}, "new_state": {"state": "on"}},
        "2025-01-02T03:04:09.125000+02:00",
    )
    websocket = FakeWebsocket([
        {"type": "auth_required"},
        {"type": "auth_ok"},
        result(1),
        {"type": "event", "id": 3, "event": ignored},
        {"type": "event", "id": 1, "event": voice},
        result(2),
        result(3),
        {"type": "event", "id": 3, "event": state_change},
    ])

    def connect(url, *, ping_interval, logger, **kwargs):
        assert url == "wss://example.test/api/websocket"
        assert ping_interval is None
        assert logger.disabled
        return websocket

    monkeypatch.setattr(client, "connect", connect)
    monkeypatch.setenv("HA_URL", "https://example.test")
    monkeypatch.setenv("HA_TOKEN", TOKEN)
    path = tmp_path / "mitschnitt.jsonl"

    assert mitschnitt.main([
        "--sekunden", "5", "--event", "beispiel.start", "--event", "beispiel.ende",
        "--event", "state_changed", "--entity", ENTITY, "--entity", "sensor.zweites_beispiel",
        "--aus", str(path),
    ]) == 0
    assert websocket.sent == [
        {"type": "auth", "access_token": TOKEN},
        {"id": 1, "type": "subscribe_events", "event_type": "beispiel.start"},
        {"id": 2, "type": "subscribe_events", "event_type": "beispiel.ende"},
        {"id": 3, "type": "subscribe_events", "event_type": "state_changed"},
    ]
    assert websocket.timed_out and websocket.closed
    captured = capsys.readouterr()
    jsonl = path.read_text(encoding="utf-8")
    records = [json.loads(line) for line in jsonl.splitlines()]
    assert [record["elapsed_seconds"] for record in records] == [0, 1.025]
    assert [record["event_type"] for record in records] == ["beispiel.start", "state_changed"]
    assert records[0]["data"] == {"text": "[entfernt]"}
    assert records[1]["data"] == {"entity_id": ENTITY, "old_state": "off", "new_state": "on"}
    assert captured.out.splitlines() == [mitschnitt.format_line(record) for record in records]
    assert captured.err == ""
    for output in (captured.out, jsonl):
        assert TOKEN not in output
        assert "device_id" not in output


def test_main_uses_default_url_event_and_duration(monkeypatch, capsys):
    websocket = FakeWebsocket([
        {"type": "auth_required"}, {"type": "auth_ok"}, result(1), result(2),
    ])

    def connect(url, **kwargs):
        assert url == "ws://homeassistant.local:8123/api/websocket"
        return websocket

    monkeypatch.setattr(client, "connect", connect)
    monkeypatch.setenv("HA_TOKEN", TOKEN)
    monkeypatch.delenv("HA_URL", raising=False)
    clock = iter([100.0, 100.0, 101.0, 190.0])
    monkeypatch.setattr(mitschnitt, "monotonic", lambda: next(clock))

    assert mitschnitt.main([]) == 0
    assert websocket.sent[1:] == [
        {"id": 1, "type": "subscribe_events", "event_type": VOICE},
        {"id": 2, "type": "subscribe_events", "event_type": "state_changed"},
    ]
    assert websocket.timeouts == [10, 10, 90, 89]
    assert not websocket.timed_out
    assert websocket.closed
    assert capsys.readouterr().out == ""


def test_capture_stops_at_deadline_during_ignored_traffic(monkeypatch, capsys):
    websocket = FakeWebsocket([
        result(1), result(2),
        {"type": "event", "event": event("state_changed", {"entity_id": ENTITY})},
        {"type": "event", "event": event(VOICE, {"phase": "start"})},
    ])
    clock = iter([100.0, 100.1, 100.2, 100.9, 101.0])
    monkeypatch.setattr(mitschnitt, "monotonic", lambda: next(clock))

    mitschnitt.capture(websocket, [VOICE], set(), 1, TOKEN, None)

    assert not websocket.timed_out
    assert capsys.readouterr().out == ""


def test_main_does_not_echo_auth_error(monkeypatch, capsys):
    websocket = FakeWebsocket([
        {"type": "auth_required"},
        {"type": "auth_invalid", "message": TOKEN},
    ])
    monkeypatch.setattr(client, "connect", lambda *args, **kwargs: websocket)
    monkeypatch.setenv("HA_TOKEN", TOKEN)

    assert mitschnitt.main([]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Fehler: Home Assistant hat die Authentifizierung abgelehnt.\n"
    assert websocket.sent == [{"type": "auth", "access_token": TOKEN}]
    assert websocket.closed
