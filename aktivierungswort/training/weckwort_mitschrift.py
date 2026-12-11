"""Ergaenzt die Weckwort-Mitschrift (todo.homi_weckwort_mitschrift) um den Whisper-Text des folgenden Laufs.

Das Tablet-Ereignis enthaelt nur Wort und Slot. Den erkannten Text gibt es nur im Assist-Pipeline-Debug von HA,
und der haelt nur die letzten Laeufe im Speicher (bis zum HA-Neustart). Deshalb regelmaessig ausfuehren.
Eintraege mit schon ergaenztem Text werden uebersprungen. Gibt am Ende die Liste aus.
Aufruf (Windows): uv run --with websockets python weckwort_mitschrift.py
"""
import asyncio
import datetime as dt
import json
import sys
import winreg
from pathlib import Path

import websockets

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "werkzeuge"))
from lokal import ha_websocket_url

HA = ha_websocket_url()
LISTE = "todo.homi_weckwort_mitschrift"
TOKEN = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "HA_TOKEN")[0]


async def main():
    async with websockets.connect(HA, max_size=2 ** 26) as ws:
        await ws.recv()
        await ws.send(json.dumps({"type": "auth", "access_token": TOKEN})); await ws.recv()
        n = 0

        async def rufe(msg):
            nonlocal n
            n += 1
            await ws.send(json.dumps({"id": n, **msg}))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == n:
                    return r.get("result")

        laeufe = []
        for p in (await rufe({"type": "assist_pipeline/pipeline/list"}))["pipelines"]:
            for r in (await rufe({"type": "assist_pipeline/pipeline_debug/list", "pipeline_id": p["id"]}))["pipeline_runs"]:
                laeufe.append((dt.datetime.fromisoformat(r["timestamp"]).astimezone().replace(tzinfo=None), p["id"], r["pipeline_run_id"]))
        antwort = await rufe({"type": "execute_script", "sequence": [
            {"action": "todo.get_items", "target": {"entity_id": LISTE}, "response_variable": "x"},
            {"stop": "", "response_variable": "x"}]})
        eintraege = antwort["response"][LISTE]["items"]
        for e in sorted(eintraege, key=lambda x: x["summary"]):
            text = ""
            if "whisper:" not in (e.get("description") or ""):
                zeit = dt.datetime.strptime(e["summary"][:19], "%Y-%m-%d %H:%M:%S")
                passend = [l for l in laeufe if 0 <= (l[0] - zeit).total_seconds() <= 15]
                if passend:
                    d = await rufe({"type": "assist_pipeline/pipeline_debug/get", "pipeline_id": passend[0][1],
                                    "pipeline_run_id": passend[0][2]})
                    stt = [ev["data"].get("stt_output", {}).get("text", "") for ev in d["events"] if ev["type"] == "stt-end"]
                    text = (stt[0] if stt else "(kein Text)").strip()
                    await rufe({"type": "call_service", "domain": "todo", "service": "update_item",
                                "target": {"entity_id": LISTE},
                                "service_data": {"item": e["uid"], "description": (e.get("description") or "") + f"\nwhisper: {text}"}})
            else:
                text = e["description"].split("whisper:", 1)[1].strip()
            print(e["summary"], "|", text or "(Lauf nicht mehr im Speicher)")


asyncio.run(main())
