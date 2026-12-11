"""Spracherkennung von Home-Assistant-Assist-Pipelines verwalten."""

from __future__ import annotations

import argparse
from itertools import count
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit, urlunsplit

if TYPE_CHECKING:
    from websockets.sync.client import ClientConnection


DEFAULT_HA_URL = "http://homeassistant.local:8123"
LIST_COMMAND = "assist_pipeline/pipeline/list"
UPDATE_COMMAND = "assist_pipeline/pipeline/update"
LIST_FIELDS = (
    "id",
    "name",
    "language",
    "stt_engine",
    "stt_language",
    "conversation_engine",
    "tts_engine",
)
JsonObject = dict[str, Any]


class PipelineError(Exception):
    """Ein Fehler, der im CLI ausgegeben werden kann."""


def find_pipelines(pipelines: list[JsonObject], names: list[str]) -> list[JsonObject]:
    """Löse alle angeforderten Namen exakt auf, bevor Updates möglich sind."""
    selected = []
    for name in dict.fromkeys(names):
        matches = [pipeline for pipeline in pipelines if pipeline["name"] == name]
        if not matches:
            raise PipelineError(f"Unbekannter Pipeline-Name: {name!r}")
        selected.extend(matches)
    return selected


def build_update_message(
    pipeline: JsonObject, engine: str, request_id: int
) -> JsonObject:
    """Übernimm alle Pipeline-Felder und ersetze die STT-Engine."""
    message = {key: value for key, value in pipeline.items() if key != "id"}
    message.update(
        id=request_id,
        type=UPDATE_COMMAND,
        pipeline_id=pipeline["id"],
        stt_engine=engine,
    )
    return message


def changed_fields(expected: JsonObject, actual: JsonObject) -> list[str]:
    """Ermittle abweichende, fehlende und hinzugekommene JSON-Felder."""
    return sorted(
        field
        for field in expected.keys() | actual.keys()
        if field not in expected
        or field not in actual
        or json.dumps(expected[field], sort_keys=True)
        != json.dumps(actual[field], sort_keys=True)
    )


def websocket_url(ha_url: str) -> str:
    """Ermittle die WebSocket-URL aus der Home-Assistant-Basis-URL."""
    parts = urlsplit(ha_url)
    schemes = {"http": "ws", "https": "wss", "ws": "ws", "wss": "wss"}
    if parts.scheme not in schemes or not parts.hostname or parts.username is not None:
        raise PipelineError("HA_URL muss eine gültige URL ohne Zugangsdaten sein.")
    return urlunsplit((schemes[parts.scheme], parts.netloc, "/api/websocket", "", ""))


def receive_message(websocket: ClientConnection) -> JsonObject:
    message = json.loads(websocket.recv(timeout=15))
    if not isinstance(message, dict):
        raise PipelineError("Unerwartetes WebSocket-Nachrichtenformat.")
    return message


def authenticate(websocket: ClientConnection, token: str) -> None:
    if receive_message(websocket).get("type") != "auth_required":
        raise PipelineError("Home Assistant hat keine Authentifizierung angefordert.")
    websocket.send(json.dumps({"type": "auth", "access_token": token}))
    if receive_message(websocket).get("type") != "auth_ok":
        raise PipelineError("Home Assistant hat die Authentifizierung abgelehnt.")


def request(websocket: ClientConnection, message: JsonObject) -> JsonObject:
    websocket.send(json.dumps(message))
    reply = receive_message(websocket)
    if reply.get("type") != "result" or reply.get("id") != message["id"]:
        raise PipelineError(f"Unerwartete Antwort auf {message['type']}.")
    if reply.get("success") is not True:
        raise PipelineError(f"Home Assistant hat {message['type']} abgelehnt.")
    return reply


def write_backup(path: Path, reply: JsonObject) -> None:
    """Sichere die vollständige Antwort und ersetze die Zieldatei atomar."""
    file = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    temporary_path = Path(file.name)
    try:
        with file:
            json.dump(reply, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def run_command(args: argparse.Namespace, websocket: ClientConnection) -> None:
    request_ids = count(1)
    reply = request(websocket, {"id": next(request_ids), "type": LIST_COMMAND})
    if args.command == "backup":
        write_backup(args.file, reply)
        return

    result = reply["result"]
    pipelines = result["pipelines"]
    if args.command == "list":
        listing = {
            "pipelines": [
                {field: pipeline.get(field) for field in LIST_FIELDS}
                for pipeline in pipelines
            ],
            "preferred_pipeline": result["preferred_pipeline"],
        }
        print(json.dumps(listing, indent=2))
        return

    for pipeline in find_pipelines(pipelines, args.name):
        message = build_update_message(pipeline, args.engine, next(request_ids))
        readback = {"id": next(request_ids), "type": LIST_COMMAND}
        if args.dry_run:
            print(json.dumps(message))
            continue

        request(websocket, message)
        updated = request(websocket, readback)["result"]["pipelines"]
        current = next((p for p in updated if p["id"] == pipeline["id"]), None)
        if current is None:
            raise PipelineError(f"Pipeline {pipeline['name']!r} fehlt nach dem Update.")
        expected = {**pipeline, "stt_engine": args.engine}
        differences = changed_fields(expected, current)
        if differences:
            fields = ", ".join(differences)
            raise PipelineError(f"Pipeline {pipeline['name']!r} weicht ab: {fields}")
        print(f"STT-Engine für {pipeline['name']!a} gesetzt und geprüft.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Vor einer Umstellung lässt sich der Stand mit 'backup DATEI' sichern. "
            "Der alte Wert von stt_engine steht in der Sicherung unter result.pipelines. "
            "Eine Entity lässt sich mit 'set-stt' erneut setzen. Bei null kann die "
            "Spracherkennung in Home Assistant wieder deaktiviert werden."
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="Pipelines und bevorzugte Pipeline anzeigen.")
    backup = commands.add_parser("backup", help="Vollständige API-Antwort sichern.")
    backup.add_argument("file", metavar="DATEI", type=Path)
    update = commands.add_parser("set-stt", help="STT-Engine einer Pipeline umstellen.")
    update.add_argument("--name", metavar="NAME", action="append", required=True)
    update.add_argument("--engine", metavar="ENTITY", required=True)
    update.add_argument("--dry-run", action="store_true", help="Nur Updates anzeigen.")
    args = parser.parse_args(argv)

    token = os.environ.get("HA_TOKEN")
    if not token:
        print("Fehler: HA_TOKEN ist nicht gesetzt.", file=sys.stderr)
        return 1

    try:
        from websockets.exceptions import WebSocketException
        from websockets.sync.client import connect
    except ImportError:
        print("Fehler: Das Paket websockets (ab Version 11) fehlt.", file=sys.stderr)
        return 1

    try:
        url = websocket_url(os.environ.get("HA_URL", DEFAULT_HA_URL))
        with connect(url, open_timeout=10) as websocket:
            authenticate(websocket, token)
            run_command(args, websocket)
    except PipelineError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    except (OSError, WebSocketException, ValueError, KeyError, TypeError) as error:
        print(f"Fehler bei der Ausführung ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
