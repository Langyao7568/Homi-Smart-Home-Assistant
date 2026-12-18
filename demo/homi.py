"""Ausschließlich Assist-Pipeline, TTS-Abruf und lesende Zustandsabfragen."""

import json
import os
import re
from time import perf_counter
from urllib.parse import urlsplit

import requests
from websockets.sync.client import connect

from waechter import waechter
from werkzeuge.lokal import ha_websocket_url, lokaler_wert

SAETZE = {getattr(waechter, k): k for k in dir(waechter)
          if k.startswith(("ANTWORT_", "ERSATZ_")) and isinstance(getattr(waechter, k), str)}
ATTRIBUTE = ("brightness", "color_temp_kelvin", "rgb_color", "volume_level",
             "percentage", "temperature", "current_position", "hvac_mode")


def zustand(zeilen):
    return {s["entity_id"]: (s["state"], *(s["attributes"].get(k) for k in ATTRIBUTE))
            for s in zeilen if s["entity_id"].split(".")[0] not in
            {"sensor", "binary_sensor", "event", "sun", "time", "date", "datetime"}
            and s["attributes"].get("device_class") != "timestamp"
            and not re.match(r"^\d{4}-\d\d-\d\dT\d\d:", s["state"])}


def ereignis(e, runde, zeit):
    typ, data = e["type"], e.get("data") or {}
    if typ == "stt-end":
        runde["text"] = data["stt_output"]["text"]
        zeit["text"] = perf_counter()
    elif typ == "intent-progress":
        delta = data.get("chat_log_delta") or {}
        for call in delta.get("tool_calls") or []:
            runde["werkzeuge"].append({"werkzeug": call["tool_name"],
                                       "argumente": call.get("tool_args", {})})
    elif typ == "intent-end":
        out = data["intent_output"]
        runde["antwort"] = out["response"]["speech"]["plain"]["speech"]
        zeit["antwort"] = perf_counter()
        regel = SAETZE.get(runde["antwort"])
        runde["waechter"] = ["Satz entspricht " + regel if regel else "Eingriff nicht feststellbar"]
        return out.get("conversation_id")
    elif typ == "tts-end":
        zeit["tts"] = perf_counter()
        return data["tts_output"]["url"]
    elif typ == "error":
        raise RuntimeError("Fehler in der Assist-Pipeline.")


def sende_audio(ws, handler, pcm):
    prefix = bytes([handler])
    for offset in range(0, len(pcm), 3200):
        ws.send(prefix + pcm[offset:offset+3200])
    ws.send(prefix)


class Homi:
    def __init__(self):
        self.url = lokaler_wert("HA_URL").rstrip("/")
        self.ws_url = ha_websocket_url()
        self.token = os.environ.get("HA_TOKEN")
        if not self.token:
            raise SystemExit("HA_TOKEN fehlt.")
        self.namen = {urlsplit(self.url).hostname}
        self.neu()

    def neu(self):
        self.conversation_id = None

    def _lesen(self, pfad):
        # Auch eine präparierte TTS-URL darf den Token nicht an Dritte leiten.
        teile = urlsplit(pfad)
        if teile.scheme or teile.netloc or not pfad.startswith("/api/") or "\\" in pfad:
            raise ValueError("Ungültiger Audio-Pfad")
        with requests.Session() as s:
            s.trust_env = False
            r = s.get(self.url + pfad, headers={"Authorization": "Bearer " + self.token},
                      timeout=(5, 60), allow_redirects=False)
            if r.status_code != 200:
                raise RuntimeError("Abruf fehlgeschlagen")
            return r.content

    def snapshot(self):
        zeilen = json.loads(self._lesen("/api/states"))
        for s in zeilen:
            if s["entity_id"].startswith("person."):
                self.namen.update(s["attributes"].get("friendly_name", "").split())
                self.namen.update(s["entity_id"].split(".")[1].split("_"))
        return zustand(zeilen)

    def durchlauf(self, runde, zeit, pcm):
        audio_pfad = None
        with connect(self.ws_url, proxy=None, max_size=8_000_000) as ws:
            def lesen():
                return json.loads(ws.recv(timeout=90))

            if lesen()["type"] != "auth_required":
                raise RuntimeError("WebSocket nicht bereit")
            ws.send(json.dumps({"type": "auth", "access_token": self.token}))
            if lesen()["type"] != "auth_ok":
                raise RuntimeError("Anmeldung fehlgeschlagen")
            ws.send(json.dumps({"type": "assist_pipeline/pipeline/list", "id": 1}))
            liste = lesen()["result"]["pipelines"]
            pipeline, = [p["id"] for p in liste if p["name"].casefold() == "homi"]
            run = {"type": "assist_pipeline/run", "id": 2, "pipeline": pipeline,
                   "start_stage": "stt" if pcm else "intent", "end_stage": "tts",
                   "input": {"sample_rate": 16000} if pcm else {"text": runde["text"]}}
            if self.conversation_id:
                run["conversation_id"] = self.conversation_id
            ws.send(json.dumps(run))
            while True:
                m = lesen()
                if m.get("id") != 2:
                    continue
                if m["type"] == "result":
                    if not m.get("success"):
                        raise RuntimeError("Pipeline abgelehnt")
                    continue
                e = m["event"]
                wert = ereignis(e, runde, zeit)
                if e["type"] == "run-start" and pcm:
                    sende_audio(ws, e["data"]["runner_data"]["stt_binary_handler_id"], pcm)
                elif e["type"] == "intent-end":
                    self.conversation_id = wert
                elif e["type"] == "tts-end":
                    audio_pfad = wert
                elif e["type"] == "run-end":
                    break
        if not audio_pfad or not runde.get("antwort"):
            raise RuntimeError("Keine Sprachausgabe")
        return self._lesen(audio_pfad)
