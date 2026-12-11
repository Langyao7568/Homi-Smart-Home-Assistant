"""Live-Messung "Hey Homi" am Büro-Tablet (vorher/nachher vergleichbar). Nur lesend.

Zaehlt Zuhör-Starts von sensor.hey_homi_voice_satellite in einem Zeitfenster und ordnet jedem Start den
Whisper-Text der Assist-Pipeline zu (+/- 15 s), damit man echte Rufe von Fehlausloesern unterscheiden kann.

  treffer: Ruf-Test. Pro Block (Person + Platz) ruft man 20x "Hey Homi, wie spät ist es?" mit je ~8 s Abstand.
           Trefferquote = Starts im Block / 20.
  fehl:    Ruhige Messung (>= 8 h, normaler Betrieb inkl. TV und Homi-Ansagen, niemand ruft absichtlich).
           Jeder Start zaehlt als Fehlausloeser; der Whisper-Text zeigt, was ihn ausgeloest hat.

Aufruf (Windows):  uv run --with websockets python live_messung.py treffer 2026-12-10T19:00 2026-12-10T19:05 [--rufe 20]
                   uv run --with websockets python live_messung.py fehl    2026-12-10T22:00 2026-12-11T07:00
Zeiten in Ortszeit. Token aus der Benutzer-Umgebungsvariable HA_TOKEN (wird nie ausgegeben).
"""
import argparse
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
SENSOR = "sensor.hey_homi_voice_satellite"
TOKEN = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "HA_TOKEN")[0]


async def abfragen(von: dt.datetime, bis: dt.datetime):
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
                    return r["result"]

        hist = await rufe({"type": "history/history_during_period", "start_time": von.astimezone(dt.timezone.utc).isoformat(),
                           "end_time": bis.astimezone(dt.timezone.utc).isoformat(), "entity_ids": [SENSOR],
                           "significant_changes_only": False, "minimal_response": True, "no_attributes": True})
        starts = [dt.datetime.fromtimestamp(x.get("lu", x.get("lc", 0))) for x in hist.get(SENSOR, []) if x["s"] == "listening"]
        starts = [s for s in starts if von <= s <= bis]
        texte = []
        for p in (await rufe({"type": "assist_pipeline/pipeline/list"}))["pipelines"]:
            for r in (await rufe({"type": "assist_pipeline/pipeline_debug/list", "pipeline_id": p["id"]}))["pipeline_runs"]:
                t = dt.datetime.fromisoformat(r["timestamp"]).astimezone().replace(tzinfo=None)
                if von - dt.timedelta(seconds=15) <= t <= bis + dt.timedelta(seconds=15):
                    d = await rufe({"type": "assist_pipeline/pipeline_debug/get", "pipeline_id": p["id"],
                                    "pipeline_run_id": r["pipeline_run_id"]})
                    stt = [e["data"].get("stt_output", {}).get("text", "") for e in d.get("events", []) if e["type"] == "stt-end"]
                    texte.append((t, (stt[0] if stt else "(kein Text)").strip()))
        return starts, texte


def main():
    a = argparse.ArgumentParser()
    a.add_argument("art", choices=["treffer", "fehl"])
    a.add_argument("von"); a.add_argument("bis")
    a.add_argument("--rufe", type=int, default=20)
    args = a.parse_args()
    von, bis = dt.datetime.fromisoformat(args.von), dt.datetime.fromisoformat(args.bis)
    starts, texte = asyncio.run(abfragen(von, bis))
    for s in starts:
        nah = [x for t, x in texte if abs((t - s).total_seconds()) <= 15]
        print(s.strftime("%d.%m. %H:%M:%S"), "|", nah[0] if nah else "(kein Pipeline-Lauf gefunden)")
    if args.art == "treffer":
        print(f"\nTreffer: {len(starts)} von {args.rufe} = {min(len(starts), args.rufe) / args.rufe:.0%}"
              + ("  (mehr Starts als Rufe -> Fehlausloeser dabei, Texte pruefen)" if len(starts) > args.rufe else ""))
    else:
        h = (bis - von).total_seconds() / 3600
        print(f"\nFehlausloeser: {len(starts)} in {h:.1f} h = {len(starts) / h:.2f} pro Stunde "
              f"(= 1 pro {h / len(starts):.1f} h)" if starts else f"\nFehlausloeser: 0 in {h:.1f} h")
        print("Hinweis: Ein absichtlicher Ruf im Fenster muss von Hand abgezogen werden (Text enthaelt dann den Befehl).")


if __name__ == "__main__":
    main()
