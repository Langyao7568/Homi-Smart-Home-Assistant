import json
from pathlib import Path


CONFIG_PATH = Path(__file__).with_name("timer_ende.json")
CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def test_rest_config():
    assert CONFIG.keys() == {
        "id", "alias", "description", "triggers", "conditions", "actions", "mode"
    }
    assert CONFIG["id"] == "homi_tablet_timer_ende"
    assert CONFIG["alias"] == "Homi Tablet: Timer abgelaufen"
    description = CONFIG["description"]
    assert isinstance(description, str)
    assert "2026-12-10" in description
    assert CONFIG["conditions"] == []
    assert CONFIG["mode"] == "single"


def test_trigger_matches_only_tablet_timer_finished():
    assert CONFIG["triggers"] == [
        {
            "trigger": "event",
            "event_type": "timer.finished",
            "event_data": {"entity_id": "timer.homi_tablet_timer"},
        }
    ]


def test_switches_view_before_announcement_and_continues_on_error():
    actions = CONFIG["actions"]
    assert actions == [
        {
            "action": "select.select_option",
            "target": {"entity_id": "select.hey_homi_dashboard_view"},
            "data": {"option": "dashboard-homi/gesicht"},
            "continue_on_error": True,
        },
        {
            "action": "assist_satellite.announce",
            "target": {"entity_id": "assist_satellite.hey_homi_assist_satellit"},
            "data": {"message": "Dein Timer ist abgelaufen."},
        },
    ]
    assert actions[0]["continue_on_error"] is True


def test_only_expected_entity_ids():
    entity_ids = []

    def collect_entity_ids(obj):
        if "entity_id" in obj:
            entity_ids.append(obj["entity_id"])
        return obj

    json.loads(CONFIG_PATH.read_text(encoding="utf-8"), object_hook=collect_entity_ids)

    assert len(entity_ids) == 3
    assert set(entity_ids) == {
        "timer.homi_tablet_timer",
        "select.hey_homi_dashboard_view",
        "assist_satellite.hey_homi_assist_satellit",
    }
