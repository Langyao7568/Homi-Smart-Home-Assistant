"""Home-Assistant-Ereignisse für die Fehlersuche am Mundsync mitschneiden."""

from __future__ import annotations

import argparse
from contextlib import nullcontext
from datetime import datetime
import json
import logging
from math import isfinite
import os
from pathlib import Path
import sys
from time import monotonic
from typing import TYPE_CHECKING, Any, TextIO
from urllib.parse import urlsplit, urlunsplit

if TYPE_CHECKING:
    from websockets.sync.client import ClientConnection


DEFAULT_HA_URL = "http://homeassistant.local:8123"
DEFAULT_EVENT = "esphome.kiosk_satellite_voice"
STATE_CHANGED = "state_changed"
JsonObject = dict[str, Any]


class MitschnittError(Exception):
    """Fehler mit einer Meldung ohne Daten vom Server."""


def websocket_url(ha_url: str) -> str:
    parts = urlsplit(ha_url)
    schemes = {"http": "ws", "https": "wss", "ws": "ws", "wss": "wss"}
    if parts.scheme not in schemes or not parts.hostname or parts.username is not None:
        raise MitschnittError("HA_URL muss eine gültige URL ohne Zugangsdaten sein.")
    return urlunsplit((schemes[parts.scheme], parts.netloc, "/api/websocket", "", ""))


def select_data(
    event: JsonObject, event_types: set[str], entities: set[str]
) -> JsonObject | None:
    event_type = event["event_type"]
    if event_type == STATE_CHANGED:
        data = event["data"]
        entity_id = data.get("entity_id")
        if entity_id in entities:
            return {
                "entity_id": entity_id,
                "old_state": (data.get("old_state") or {}).get("state"),
                "new_state": (data.get("new_state") or {}).get("state"),
            }
    elif event_type in event_types:
        return event["data"]
    return None


def clean_data(value: Any, token: str) -> Any:
    """Entferne Geräte-IDs und schwärze den Token, falls er in Daten auftaucht."""
    if isinstance(value, dict):
        return {
            key.replace(token, "[entfernt]"): clean_data(item, token)
            for key, item in value.items()
            if key != "device_id"
        }
    if isinstance(value, list):
        return [clean_data(item, token) for item in value]
    if isinstance(value, str):
        return value.replace(token, "[entfernt]")
    return value


def make_record(
    event_type: str, data: JsonObject, fired: datetime, first_fired: datetime, token: str
) -> JsonObject:
    return {
        "time": fired.astimezone().time().isoformat(timespec="milliseconds"),
        "elapsed_seconds": round((fired - first_fired).total_seconds(), 3),
        "event_type": event_type.replace(token, "[entfernt]"),
        "data": clean_data(data, token),
    }


def format_line(record: JsonObject) -> str:
    event_type = json.dumps(record["event_type"])[1:-1]
    data = json.dumps(record["data"])
    return f"{record['time']}  {record['elapsed_seconds']:+.3f}s  {event_type}  {data}"


def receive_message(websocket: ClientConnection, timeout: float) -> JsonObject:
    message = json.loads(websocket.recv(timeout=timeout))
    if not isinstance(message, dict):
        raise MitschnittError("Unerwartetes WebSocket-Nachrichtenformat.")
    return message


def authenticate(websocket: ClientConnection, token: str) -> None:
    if receive_message(websocket, 10).get("type") != "auth_required":
        raise MitschnittError("Home Assistant hat keine Authentifizierung angefordert.")
    websocket.send(json.dumps({"type": "auth", "access_token": token}))
    if receive_message(websocket, 10).get("type") != "auth_ok":
        raise MitschnittError("Home Assistant hat die Authentifizierung abgelehnt.")


def capture(
    websocket: ClientConnection,
    event_types: list[str],
    entities: set[str],
    duration: float,
    token: str,
    output: TextIO | None,
) -> None:
    subscriptions = dict.fromkeys([*event_types, STATE_CHANGED])
    pending = set()
    deadline = monotonic() + duration
    for request_id, event_type in enumerate(subscriptions, start=1):
        message = {"id": request_id, "type": "subscribe_events", "event_type": event_type}
        websocket.send(json.dumps(message))
        pending.add(request_id)

    selected_types = set(event_types)
    first_fired = None
    while (remaining := deadline - monotonic()) > 0:
        try:
            message = receive_message(websocket, remaining)
        except TimeoutError:
            break

        message_type = message.get("type")
        if message_type == "result" and message.get("id") in pending:
            if message.get("success") is not True:
                raise MitschnittError("Home Assistant hat ein Ereignisabonnement abgelehnt.")
            pending.remove(message["id"])
        elif message_type == "event":
            event = message["event"]
            data = select_data(event, selected_types, entities)
            if data is None:
                continue

            fired = datetime.fromisoformat(event["time_fired"])
            if fired.utcoffset() is None:
                raise MitschnittError("time_fired enthält keine Zeitzone.")
            if first_fired is None:
                first_fired = fired

            record = make_record(event["event_type"], data, fired, first_fired, token)
            print(format_line(record), flush=True)
            if output is not None:
                print(json.dumps(record), file=output, flush=True)

    if pending:
        raise MitschnittError("Home Assistant hat die Ereignisabonnements nicht bestätigt.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sekunden", metavar="N", type=float, default=90,
        help="Mitschnittdauer in Sekunden (Standard: 90).",
    )
    parser.add_argument(
        "--event", metavar="TYP", action="append",
        help=f"Ereignistyp, mehrfach möglich (Standard: {DEFAULT_EVENT}).",
    )
    parser.add_argument(
        "--entity", metavar="ID", action="append", default=[],
        help="Entität für state_changed, mehrfach möglich.",
    )
    parser.add_argument(
        "--aus", metavar="DATEI", type=Path,
        help="Zusätzlich in eine neue JSON-Lines-Datei schreiben.",
    )
    args = parser.parse_args(argv)
    if not isfinite(args.sekunden) or args.sekunden <= 0:
        parser.error("--sekunden muss eine positive, endliche Zahl sein.")

    token = os.environ.get("HA_TOKEN")
    if not token:
        print("Fehler: HA_TOKEN ist nicht gesetzt.", file=sys.stderr)
        return 1

    try:
        from websockets.exceptions import WebSocketException
        from websockets.sync.client import connect
    except ImportError:
        print("Fehler: Das Paket websockets (ab Version 15) fehlt.", file=sys.stderr)
        return 1

    # WebSocket-Debuglogs können den Inhalt der Auth-Nachricht enthalten.
    logger = logging.Logger(__name__)
    logger.disabled = True

    try:
        url = websocket_url(os.environ.get("HA_URL", DEFAULT_HA_URL))
        with connect(
            url, open_timeout=10, close_timeout=1, ping_interval=None, logger=logger
        ) as websocket:
            authenticate(websocket, token)
            output_file = args.aus.open("x", encoding="utf-8") if args.aus else nullcontext()
            with output_file as output:
                capture(
                    websocket, args.event or [DEFAULT_EVENT], set(args.entity),
                    args.sekunden, token, output,
                )
    except KeyboardInterrupt:
        return 130
    except MitschnittError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    except FileExistsError:
        print("Fehler: Die Ausgabedatei existiert bereits.", file=sys.stderr)
        return 1
    except TimeoutError:
        print("Fehler: Zeitlimit beim Verbindungsaufbau oder bei der Anmeldung.", file=sys.stderr)
        return 1
    except (OSError, WebSocketException, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Fehler beim Mitschnitt ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
