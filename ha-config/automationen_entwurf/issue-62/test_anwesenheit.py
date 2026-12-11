from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from jinja2 import StrictUndefined
from jinja2.sandbox import ImmutableSandboxedEnvironment


CONFIG_PATH = Path(__file__).with_name("anwesenheit.yaml")
EPOCH = datetime.fromtimestamp(0, tz=timezone.utc)
ONE_SECOND = timedelta(seconds=1)


class States(dict):
    def __call__(self, entity_id):
        entity = self.get(entity_id)
        return entity.state if entity is not None else "unknown"


class Presence:
    """Render the configured templates as Home Assistant receives tracker events."""

    def __init__(self, variables, binary_sensor, evidence):
        self.variables = variables
        [sensor] = evidence["sensor"]
        self.router_id = variables["router_tracker"]
        self.gps_id = variables["gps_tracker"]
        self.evidence_id = sensor["default_entity_id"]
        self.triggers = evidence["triggers"]
        self.now = EPOCH
        self.states = States()
        assert "delay_on" not in binary_sensor
        assert "delay_off" not in binary_sensor

        env = ImmutableSandboxedEnvironment(undefined=StrictUndefined)
        env.globals.update(states=self.states, now=lambda: self.now)
        self.presence_template = env.from_string(binary_sensor["state"])
        self.evidence_template = env.from_string(sensor["state"])

    def advance(self, **duration):
        self.now += timedelta(**duration)

    def report_router(self, state):
        previous = self.states.get(self.router_id)
        old_state = previous.state if previous is not None else None
        if old_state == state:
            return
        current = SimpleNamespace(state=state, last_changed=self.now)
        self.states[self.router_id] = current
        for trigger in self.triggers:
            if (
                trigger["trigger"] == "state"
                and trigger["entity_id"] == self.router_id
                and trigger.get("from", old_state) == old_state
                and trigger.get("to", state) == state
            ):
                self.update_evidence(platform="state", to_state=current)

    def report_gps(self, state):
        previous = self.states.get(self.gps_id)
        last_changed = (
            previous.last_changed
            if previous is not None and previous.state == state
            else self.now
        )
        self.states[self.gps_id] = SimpleNamespace(
            state=state,
            last_reported=self.now,
            last_updated=last_changed,
            last_changed=last_changed,
        )

    def start(self):
        for trigger in self.triggers:
            if trigger["trigger"] == "homeassistant" and trigger["event"] == "start":
                self.update_evidence(platform="homeassistant")

    def update_evidence(self, **trigger):
        result = self.evidence_template.render(trigger=trigger).strip()
        self.states[self.evidence_id] = SimpleNamespace(state=result)

    @property
    def is_home(self):
        result = self.presence_template.render(self.variables).strip().lower()
        assert result in {"true", "false"}
        return result == "true"


@pytest.fixture(params=["person_a", "person_b"])
def presence(request):
    blocks = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))["template"]
    [main] = [
        block
        for block in blocks
        if any(
            sensor["default_entity_id"] == f"binary_sensor.anwesenheit_{request.param}"
            for sensor in block.get("binary_sensor", [])
        )
    ]
    [binary_sensor] = main["binary_sensor"]
    variables = main["variables"]
    [evidence] = [
        block
        for block in blocks
        if any(
            sensor["default_entity_id"] == variables["wlan_trennung"]
            for sensor in block.get("sensor", [])
        )
    ]
    return Presence(variables, binary_sensor, evidence)


def test_nachts_zuhause_bei_alter_gps_meldung(presence):
    presence.report_router("not_home")
    presence.advance(minutes=1)
    presence.report_gps("home")
    presence.advance(hours=8)
    assert presence.is_home


@pytest.mark.parametrize(
    ("duration", "expected"),
    [
        pytest.param(timedelta(minutes=5), True, id="noch-zuhause"),
        pytest.param(timedelta(minutes=15) - ONE_SECOND, True, id="vor-frist"),
        pytest.param(timedelta(minutes=15), False, id="ab-frist"),
        pytest.param(timedelta(minutes=16), False, id="weg"),
    ],
)
def test_router_verlaesst_wlan_nach_gps_meldung(presence, duration, expected):
    presence.report_router("home")
    presence.report_gps("home")
    presence.advance(minutes=1)
    presence.report_router("not_home")
    presence.now += duration
    assert presence.is_home is expected


@pytest.mark.parametrize("gps", ["not_home", "Testzone"])
def test_gps_meldet_weg(presence, gps):
    presence.report_router("not_home")
    presence.report_gps(gps)
    assert not presence.is_home


@pytest.mark.parametrize("gps", ["unknown", "unavailable", None])
def test_ohne_gps_entscheidet_router(presence, gps):
    if gps is not None:
        presence.report_gps(gps)
    presence.report_router("home")
    assert presence.is_home

    presence.report_router("not_home")
    presence.advance(minutes=5)
    assert presence.is_home
    presence.advance(minutes=11)
    assert not presence.is_home


def test_rueckkehr_sofort_trotz_gps_weg(presence):
    presence.report_router("not_home")
    presence.report_gps("not_home")
    assert not presence.is_home

    presence.advance(seconds=1)
    presence.report_router("home")
    assert presence.is_home


@pytest.mark.parametrize("minutes_after_departure", [0, 16])
def test_identische_gps_meldung_zaehlt_neu(presence, minutes_after_departure):
    presence.report_router("home")
    presence.report_gps("home")
    presence.advance(minutes=1)
    presence.report_router("not_home")
    presence.advance(minutes=minutes_after_departure)
    if minutes_after_departure:
        assert not presence.is_home
    presence.report_gps("home")
    presence.advance(minutes=16)
    assert presence.is_home


def test_router_unterbrechung_macht_nachweis_ungueltig(presence):
    presence.report_router("home")
    presence.report_gps("home")
    presence.advance(minutes=1)
    presence.report_router("not_home")
    presence.advance(minutes=5)
    presence.report_router("unavailable")
    presence.advance(minutes=1)
    presence.report_router("not_home")
    presence.advance(minutes=16)
    assert presence.is_home

    presence.report_gps("unknown")
    assert not presence.is_home
    presence.report_router("unavailable")
    assert presence.is_home
    presence.advance(minutes=1)
    presence.report_router("not_home")
    presence.advance(minutes=5)
    assert presence.is_home


def test_neustart_erzeugt_keinen_wlan_nachweis(presence):
    presence.report_router("home")
    presence.report_gps("home")
    presence.advance(minutes=1)
    presence.report_router("not_home")
    presence.advance(minutes=16)
    assert not presence.is_home

    # Der bisherige Nachweis kann wiederhergestellt werden. Der Router bekommt
    # beim Anlegen einen neuen Zeitstempel, ohne vorher home gemeldet zu haben.
    presence.states.pop(presence.router_id)
    presence.report_router("not_home")
    presence.advance(minutes=16)
    assert presence.is_home
    presence.start()
    assert presence.states(presence.evidence_id) == "unknown"
    assert presence.is_home

    presence.report_router("home")
    presence.advance(minutes=1)
    presence.report_router("not_home")
    presence.advance(minutes=16)
    assert not presence.is_home


def test_neustart_startet_router_frist_ohne_gps_neu(presence):
    presence.report_gps("unknown")
    presence.report_router("not_home")
    presence.advance(minutes=16)
    assert not presence.is_home

    presence.states.pop(presence.router_id)
    assert presence.is_home
    presence.report_router("not_home")
    presence.start()
    assert presence.is_home
    presence.advance(minutes=16)
    assert not presence.is_home
