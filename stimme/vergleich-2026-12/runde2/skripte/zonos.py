"""Lokaler ggml-Server. Jede HTTP-Chunk-Grenze entspricht einem PCM-Block."""
import base64
import hashlib
import os
from pathlib import Path
import re
import subprocess
import time

import numpy as np
import soxr
import urllib3

from start import alt, lesen, TEMP, LACI


def zonos(name, ref, messen):
    backbone = Path("gguf/backbone-ptq.gguf")
    extra = []
    if name in LACI:
        backbone = Path("gguf/backbone-ptq-edit.gguf")
        heads = Path("z/assets/laci_heads/zonos3_mini_heads_de.json")
        for path, sha in [(backbone, "7e23d261e2cef3cbbbaa33f43fbe683acb393a157ac672f2de04858aef21011f"),
                          (heads, "5029f11f7a75c02f68229f87f774e0440dc7bc98c091e8086828a1645d200645")]:
            with path.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != sha:
                    raise ValueError(f"SHA-256 stimmt nicht: {path}")
        extra = ["--laci-heads", f"de={heads}"]
    x, rate = lesen(alt.KORPUS / "wav" / (ref+".wav"))
    pcm = TEMP / "referenz.npy"
    emb = TEMP / "stimme.npy"
    np.save(pcm, soxr.resample(x, rate, 44100, quality="HQ"))
    subprocess.run([Path.cwd()/"build/spk-encoder-cli.exe", "gguf/spk-encoder.gguf", "--audio", pcm, emb, "--cpu"],
                   check=True)
    assert np.load(emb).shape == (192,)
    daten = dict(language="de", seed=7, stream=True, stream_decode="prefix", text_normalization=False,
                 speaker_mode="embedding",
                 speaker_embedding_name="stimme.npy", speaker_embedding_base64=base64.b64encode(emb.read_bytes()).decode())
    if name in LACI:
        daten.update(laci=True, short_text="auto")
    log = TEMP / (name + ".log")
    # Backbone und ZAC laufen gleichzeitig in zwei getrennten ggml-Pools.
    pool = str(int(os.environ["OMP_NUM_THREADS"]) // 2)
    env = dict(os.environ, OMP_NUM_THREADS=pool, ZAC_THREADS=pool)
    with log.open("wb") as out:
        proc = subprocess.Popen([Path.cwd()/"build/zonos3-server.exe", backbone, "--cpu", *extra,
                                 "--batch", "1", "--zac-threads", "1", "--port", "0",
                                 "--studio-projects-dir", TEMP / "studio"], stdout=out, stderr=out, env=env)
    try:
        for _ in range(600):
            status = log.read_text(encoding="utf8", errors="replace")
            port = re.search(r"listening on http://[\d.]+:(\d+)", status)
            if port:
                break
            if proc.poll() is not None:
                raise RuntimeError(status[-1500:])
            time.sleep(.1)
        assert port and "backend = CPU" in status and "CPU threads "+pool in status, status
        with urllib3.HTTPConnectionPool("localhost", int(port[1]), timeout=120, retries=False) as http:
            if name in LACI:
                caps = http.request("GET", "/v2/capabilities", redirect=False).json()
                assert "de" in caps["laci_languages"] and "\ue004" in caps["pause_tokens"]["markers"]
                print(name, caps["laci_languages"], caps["pause_tokens"], flush=True)

            def synthese(text):
                with http.request("POST", "/v2/generate", json=dict(daten, text=text),
                                  preload_content=False, redirect=False) as r:
                    if r.status != 200:
                        raise ValueError(r.status, r.read()[:500])
                    assert r.chunked and r.headers["X-Audio-Format"] == "float32"
                    assert r.headers["X-Audio-Channels"] == "1" and r.headers["X-Seed"] == "7"
                    rate = int(r.headers["X-Audio-Sample-Rate"])
                    for block in r.read_chunked(amt=None):
                        yield np.frombuffer(block, "<f4"), rate
            messen(name, synthese, server=proc)
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait()
