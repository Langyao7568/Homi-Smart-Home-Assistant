"""Nur deutsche Klongewichte und den gemeinsamen JSON-Tokenizer laden."""
import hashlib
import os
from pathlib import Path

import requests

ZIEL = Path(__file__).resolve().parents[1] / ".laufzeit/pocket"
REV = "64d365c78d353ddeadadf12dd2a2baaeeb7ae602"
DATEIEN = {
    "german/model.safetensors": (219029196, "3b6702b36f4387735031226cc012f7b90a7a13e6bee4d3b0ce3929736e5e150a"),
    "german_24l/model.safetensors": (672178676, "580b9077400c48a801e130d972e5e603f29d4263a65df1a5fa115b185d89aeff"),
    "german/tokenizer.json": (245966, "301669c38c68dbde14598f126b748cc201e980be"),
}


def laden(name, groesse, soll):
    datei = ZIEL / "languages" / name
    datei.parent.mkdir(parents=True, exist_ok=True)
    teil = datei.with_suffix(".part")
    if not datei.exists() and (not teil.exists() or teil.stat().st_size < groesse):
        start = teil.stat().st_size if teil.exists() else 0
        token = Path(os.environ["HF_TOKEN_PATH"]).read_text(encoding="utf8").strip()
        headers = {"Authorization": "Bearer " + token}
        if start:
            headers["Range"] = f"bytes={start}-"
        url = f"https://huggingface.co/kyutai/pocket-tts/resolve/{REV}/languages/{name}"
        try:
            with requests.get(url, headers=headers, stream=True, timeout=90) as r:
                if r.status_code != (206 if start else 200):
                    raise RuntimeError(f"{name} HTTP {r.status_code}")
                with teil.open("ab") as out:
                    for block in r.iter_content(2**20):
                        if out.tell() + len(block) > groesse:
                            raise ValueError(name)
                        out.write(block)
        except requests.RequestException as exc:
            raise RuntimeError(name, type(exc).__name__) from None
    quelle = datei if datei.exists() else teil
    with quelle.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    # Kleine Dateien sind in Git direkt als Blob gespeichert.
    ist = sha if len(soll) == 64 else hashlib.sha1(f"blob {groesse}\0".encode() + quelle.read_bytes()).hexdigest()
    if quelle.stat().st_size != groesse or ist != soll:
        raise ValueError(f"Prüfsumme oder Größe falsch: {name}")
    if quelle == teil:
        teil.replace(datei)
    print(name, groesse, sha, flush=True)


if __name__ == "__main__":
    for pfad, daten in DATEIEN.items():
        laden(pfad, *daten)

