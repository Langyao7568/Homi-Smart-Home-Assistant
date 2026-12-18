"""Nur die benötigten offiziellen GitHub-Archive und HF-GGUFs holen."""
import hashlib
from pathlib import Path
import zipfile

import requests

ROOT = Path(__file__).resolve().parents[1]
HF = "2921b8821772b0bd10a04456863d21abf9d2f283"
REPO = "Zyphra/ZONOS3-Mini"
ARCHIVE = [(REPO, "77a3bafdeb2eb2b99d1c15d2bf3339b6062bfc74", "z"),
           ("ggml-org/ggml", "a05c9922613c6a2230dbb1d0de679519ecafb4f0", "z/servers/ggml/ggml")]


def laden(url, name, sha=None):
    dst = ROOT / name
    dst.parent.mkdir(exist_ok=True, parents=True)
    if not dst.exists():
        part = dst.with_suffix(".part")
        with requests.get(url, stream=True, timeout=90) as r:
            if not r.ok:
                raise RuntimeError(f"{name} HTTP {r.status_code}")
            with part.open("wb") as w:
                for block in r.iter_content(2**20):
                    w.write(block)
        part.replace(dst)
    with dst.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    print(name, dst.stat().st_size, digest, flush=True)
    if sha and sha != digest:
        raise ValueError(name)
    return dst


for repo, rev, ziel in ARCHIVE:
    datei = laden(f"https://codeload.github.com/{repo}/zip/{rev}", ".laufzeit/" + repo.split("/")[1]+".zip")
    with zipfile.ZipFile(datei) as zipf:
        for entry in zipf.infolist():
            pfad = entry.filename.partition("/")[2]
            if entry.is_dir() or (repo == REPO and not pfad.startswith((
                    "servers/ggml/", "model/src/zonos3/registries/", "servers/api/openapi.json",
                    "assets/laci_heads/zonos3_mini_heads_de.json", "LICENSE"))):
                continue
            dst = ROOT / ziel / pfad
            assert dst.resolve().is_relative_to(ROOT / ziel)
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                dst.write_bytes(zipf.read(entry))
j = requests.get(f"https://huggingface.co/api/models/{REPO}/revision/{HF}?blobs=true",timeout=30).json()
for file in j["siblings"]:
    name = file["rfilename"]
    if name in ("gguf/backbone-ptq.gguf", "gguf/backbone-ptq-edit.gguf",
                "gguf/spk-encoder.gguf", "gguf/zac-keep2.gguf"):
        laden(f"https://huggingface.co/{REPO}/resolve/{HF}/{name}", name, file["lfs"]["sha256"])
