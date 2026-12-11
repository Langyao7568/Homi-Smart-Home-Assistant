# -*- coding: utf-8 -*-
"""TTS -> STT Ruecklesetest. Token aus Umgebungsvariable HA_TOKEN, wird nie ausgegeben."""
import json, os, sys, time, urllib.request, urllib.error, concurrent.futures
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "werkzeuge"))
from lokal import lokaler_wert

HA = lokaler_wert("HA_URL").rstrip("/")
TOK = os.environ["HA_TOKEN"]
OUT = os.path.dirname(os.path.abspath(__file__))


def post_json(path, obj, timeout=120):
    req = urllib.request.Request(HA + path, data=json.dumps(obj).encode("utf-8"),
                                 headers={"Authorization": "Bearer " + TOK, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def tts(text, cache=False):
    t0 = time.perf_counter()
    info = post_json("/api/tts_get_url", {
        "engine_id": "tts.homi_stimme", "message": text, "language": "de", "cache": cache,
        "options": {"voice": "homi-de1", "preferred_format": "wav", "preferred_sample_rate": 16000,
                    "preferred_sample_channels": 1, "preferred_sample_bytes": 2}})
    t_url = time.perf_counter() - t0
    req = urllib.request.Request(HA + info["path"], headers={"Authorization": "Bearer " + TOK})
    t1 = time.perf_counter()
    first = None
    data = b""
    with urllib.request.urlopen(req, timeout=180) as r:
        while True:
            chunk = r.read(4096)
            if not chunk:
                break
            if first is None:
                first = time.perf_counter() - t1
            data += chunk
    total = time.perf_counter() - t1
    return data, t_url, first, total


def wav_seconds(data):
    # 16 kHz, mono, 16 bit; Header grob 44 Byte
    return max(0, len(data) - 44) / 32000.0


def stt(data):
    req = urllib.request.Request(HA + "/api/stt/stt.faster_whisper", data=data, headers={
        "Authorization": "Bearer " + TOK,
        "X-Speech-Content": "format=wav; codec=pcm; sample_rate=16000; bit_rate=16; channel=1; language=de"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=180) as r:
        res = json.loads(r.read().decode("utf-8"))
    return res.get("text"), res.get("result"), time.perf_counter() - t0


def run(case_id, text, do_stt=True, cache=False):
    row = {"id": case_id, "text": text}
    try:
        data, t_url, first, total = tts(text, cache)
        row.update(bytes=len(data), audio_s=round(wav_seconds(data), 2), t_url=round(t_url, 2),
                   t_first=None if first is None else round(first, 2), t_total=round(total, 2))
        with open(os.path.join(OUT, "tts_%s.wav" % case_id), "wb") as f:
            f.write(data)
        if do_stt and len(data) > 44:
            txt, res, t_stt = stt(data)
            row.update(stt=txt, stt_result=res, t_stt=round(t_stt, 2))
    except urllib.error.HTTPError as e:
        row["error"] = "HTTP %s %s" % (e.code, e.read()[:200].decode("utf-8", "replace"))
    except Exception as e:  # noqa
        row["error"] = "%s: %s" % (type(e).__name__, e)
    print(json.dumps(row, ensure_ascii=False), flush=True)
    return row


if __name__ == "__main__":
    cases = json.load(open(sys.argv[1], encoding="utf-8"))
    rows = []
    for c in cases:
        if c.get("parallel"):
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
                futs = [ex.submit(run, c["id"] + "_" + str(i), t) for i, t in enumerate(c["parallel"])]
                rows += [f.result() for f in futs]
        else:
            for n in range(c.get("repeat", 1)):
                cid = c["id"] + ("_%d" % n if c.get("repeat", 1) > 1 else "")
                rows.append(run(cid, c["text"], c.get("stt", True), c.get("cache", False)))
    json.dump(rows, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
