import json

import pytest

from pipeline_stt import (
    PipelineError,
    build_update_message,
    changed_fields,
    find_pipelines,
    websocket_url,
    write_backup,
)


@pytest.fixture
def pipeline():
    return {
        "id": "pipeline-a",
        "name": "Küche",
        "language": "de",
        "stt_engine": "stt.bisher",
        "stt_language": "de-DE",
        "conversation_engine": "conversation.beispiel",
        "conversation_language": "de",
        "tts_engine": "tts.beispiel",
        "tts_voice": None,
        "prefer_local_intents": False,
        "future_field": {"options": ["a", "b"], "enabled": True},
    }


def test_update_message_copies_all_fields_except_id(pipeline):
    original = json.loads(json.dumps(pipeline))
    message = build_update_message(pipeline, "stt.neu", request_id=5)

    fields = {key: value for key, value in original.items() if key != "id"}
    fields["stt_engine"] = "stt.neu"
    assert message == {
        "id": 5,
        "type": "assist_pipeline/pipeline/update",
        "pipeline_id": "pipeline-a",
        **fields,
    }
    assert pipeline == original


def test_update_message_preserves_null_stt_language(pipeline):
    pipeline["stt_language"] = None

    assert build_update_message(pipeline, "stt.neu", 1)["stt_language"] is None


def test_field_comparison_accepts_expected_stt_engine(pipeline):
    expected = {**pipeline, "stt_engine": "stt.neu"}
    actual = {**expected, "future_field": {"enabled": True, "options": ["a", "b"]}}

    assert changed_fields(expected, actual) == []


def test_field_comparison_finds_changed_added_and_removed_fields(pipeline):
    expected = {**pipeline, "stt_engine": "stt.neu"}
    actual = {**pipeline, "stt_language": "de", "new_field": None}
    del actual["tts_voice"]

    assert changed_fields(expected, actual) == [
        "new_field",
        "stt_engine",
        "stt_language",
        "tts_voice",
    ]


@pytest.mark.parametrize(
    "actual",
    [
        {"prefer_local_intents": 0},
        {"future_field": {"options": ["b", "a"], "enabled": True}},
        {"future_field": {"options": ["a", "b"], "enabled": 1}},
    ],
)
def test_field_comparison_finds_type_and_nested_value_changes(pipeline, actual):
    assert changed_fields(pipeline, {**pipeline, **actual}) == list(actual)


def test_find_pipelines_matches_exact_names_in_requested_order(pipeline):
    other = {**pipeline, "id": "pipeline-b", "name": "Flur"}
    similar = {**pipeline, "id": "pipeline-c", "name": "Küche 2"}
    same_name = {**pipeline, "id": "pipeline-d"}

    assert find_pipelines(
        [pipeline, other, similar, same_name], ["Flur", "Küche", "Flur"]
    ) == [other, pipeline, same_name]


@pytest.mark.parametrize("name", ["küche", "Küch", "Küche ", "Anderer Name"])
def test_find_pipelines_rejects_unknown_names(pipeline, name):
    with pytest.raises(PipelineError, match="Unbekannter Pipeline-Name"):
        find_pipelines([pipeline], ["Küche", name])


@pytest.mark.parametrize(
    ("base_url", "expected"),
    [
        ("http://homeassistant.local:8123/", "ws://homeassistant.local:8123/api/websocket"),
        ("https://example.test", "wss://example.test/api/websocket"),
    ],
)
def test_websocket_url_uses_api_path_and_matching_scheme(base_url, expected):
    assert websocket_url(base_url) == expected


def test_backup_keeps_full_response_as_utf8(tmp_path, pipeline):
    reply = {
        "id": 1,
        "type": "result",
        "success": True,
        "result": {"pipelines": [pipeline], "preferred_pipeline": "pipeline-a"},
    }
    path = tmp_path / "backup.json"
    path.write_text("{}", encoding="utf-8")

    write_backup(path, reply)

    assert "Küche".encode("utf-8") in path.read_bytes()
    assert json.loads(path.read_text(encoding="utf-8")) == reply
    assert list(tmp_path.iterdir()) == [path]
