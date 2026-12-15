"""Liest die lokalen Einstellungen ohne Zugangsdaten."""

from __future__ import annotations

import json
import os
from dataclasses import fields
from pathlib import Path

# Auf dem Wächter kann lokal.py als einzelne Datei liegen.
if not Path(__file__).with_name("zuhause.py").is_file():
    lade_zuhause = None
elif __package__:
    from .zuhause import Zuhause, lade_zuhause, zuhause_pfad
else:
    from zuhause import Zuhause, lade_zuhause, zuhause_pfad


_DATEI = Path(__file__).resolve().parents[1] / "homi.lokal.json"


def lese_lokal_json(pfad: Path) -> dict:
    try:
        einstellungen = json.loads(pfad.read_text(encoding="utf-8-sig"))
    except ValueError:
        raise SystemExit("homi.lokal.json konnte nicht gelesen werden. Siehe homi.lokal.beispiel.json.") from None
    if not isinstance(einstellungen, dict):
        raise SystemExit("homi.lokal.json muss ein JSON-Objekt sein. Siehe homi.lokal.beispiel.json.")
    return einstellungen


def _bisherige_werte(zuhause: Zuhause) -> dict[str, str | None]:
    werte = {feld.name.upper(): getattr(zuhause.anschluss, feld.name) for feld in fields(zuhause.anschluss)}
    for mensch in zuhause.menschen:
        kurzname = mensch.kurzname.upper()
        werte[f"PERSON_{kurzname}_ENTITAET"] = mensch.person_entitaet
        werte[f"HANDY_{kurzname}_DIENST"] = mensch.notify_dienst
    for satellit in zuhause.satelliten:
        werte[f"TABLET_{satellit.kurzname.upper()}_DIENST"] = satellit.notify_dienst
    return werte


def lokaler_wert(name: str) -> str:
    umgebung = name if name == "HA_URL" else f"HOMI_{name}"
    wert = os.environ.get(umgebung, "")
    if wert.strip():
        return wert

    if lade_zuhause is not None:
        try:
            zuhause = lade_zuhause(zuhause_pfad(_DATEI.parent))
        except FileNotFoundError:
            pass
        except OSError:
            raise SystemExit("Die Zuhause-Beschreibung konnte nicht gelesen werden.") from None
        except ValueError as fehler:
            raise SystemExit(f"Fehler in der Zuhause-Beschreibung: {fehler}") from None
        else:
            wert = _bisherige_werte(zuhause).get(name)
            if wert is not None:
                return wert

    try:
        wert = lese_lokal_json(_DATEI).get(name)
    except FileNotFoundError:
        wert = None
    except OSError:
        raise SystemExit("homi.lokal.json konnte nicht gelesen werden. Siehe homi.lokal.beispiel.json.") from None
    if isinstance(wert, str) and wert.strip():
        return wert
    raise SystemExit(
        f"Einstellung {name} fehlt. Setze {umgebung} oder ergänze zuhause/zuhause.toml. "
        "Als Rückweg dient homi.lokal.json laut homi.lokal.beispiel.json."
    )


def ha_websocket_url() -> str:
    url = lokaler_wert("HA_URL").rstrip("/")
    if not url.lower().startswith(("http://", "https://")):
        raise SystemExit("HA_URL muss mit http:// oder https:// beginnen. Siehe homi.lokal.beispiel.json.")
    return "ws" + url[4:] + "/api/websocket"
