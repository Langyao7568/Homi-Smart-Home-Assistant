"""Liest die lokalen Einstellungen ohne Zugangsdaten."""

import json
import os
from pathlib import Path


_DATEI = Path(__file__).resolve().parents[1] / "homi.lokal.json"


def lokaler_wert(name: str) -> str:
    umgebung = name if name == "HA_URL" else f"HOMI_{name}"
    wert = os.environ.get(umgebung, "")
    if wert.strip():
        return wert

    try:
        einstellungen = json.loads(_DATEI.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        einstellungen = {}
    except (OSError, ValueError):
        raise SystemExit("homi.lokal.json konnte nicht gelesen werden. Siehe homi.lokal.beispiel.json.") from None
    if not isinstance(einstellungen, dict):
        raise SystemExit("homi.lokal.json muss ein JSON-Objekt sein. Siehe homi.lokal.beispiel.json.")

    wert = einstellungen.get(name)
    if isinstance(wert, str) and wert.strip():
        return wert
    raise SystemExit(
        f"Einstellung {name} fehlt. Setze {umgebung} oder trage den Wert laut "
        "homi.lokal.beispiel.json in homi.lokal.json ein."
    )


def ha_websocket_url() -> str:
    url = lokaler_wert("HA_URL").rstrip("/")
    if not url.lower().startswith(("http://", "https://")):
        raise SystemExit("HA_URL muss mit http:// oder https:// beginnen. Siehe homi.lokal.beispiel.json.")
    return "ws" + url[4:] + "/api/websocket"
