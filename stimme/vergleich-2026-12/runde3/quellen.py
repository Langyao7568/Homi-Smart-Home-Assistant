"""Öffentliche Metadaten und geprüfte Dateien. Keine Zugangsdaten."""
from pathlib import Path
import hashlib
import json
import sys
import shutil
import requests

CACHE = Path(".laufzeit")
BASE = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"
PORT = "ServeurpersoCom/qwentts.cpp"
QWEN = "QwenLM/Qwen3-TTS"
GGUF = "Serveurperso/Qwen3-TTS-GGUF"
REV = {"base": "5d83992436eae1d760afd27aff78a71d676296fc",
       "gguf": "b7ee2e8c7459c3bea99da23e3d178125a7d1713c",
       "port": "f7e9ad57e01b2fb6a3f55785d683e09a19cc0153",
       "qwen": "022e286b98fbec7e1e916cb940cdf532cd9f488e"}
session = requests.Session()
session.trust_env = False


def laden(url, pfad, size=None, sha=None):
    pfad.parent.mkdir(exist_ok=True, parents=True)
    teil = pfad.with_name(pfad.name+".part")
    if not pfad.exists():
        start = teil.stat().st_size if teil.exists() and size else 0
        headers = {"Range": f"bytes={start}-"} if start else {}
        try:
            with session.get(url, stream=True, headers=headers, timeout=90) as r:
                if r.status_code != (206 if start else 200):
                    raise RuntimeError(pfad, r.status_code)
                with teil.open("ab" if start else "wb") as out:
                    for block in r.iter_content(2**20):
                        if out.tell()+len(block) > (size or 50_000_000):
                            raise ValueError(pfad)
                        out.write(block)
        except requests.RequestException as e:
            raise RuntimeError(pfad, type(e).__name__) from None
    quelle = pfad if pfad.exists() else teil
    with quelle.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    n = quelle.stat().st_size
    if size:
        ist = digest if len(sha)==64 else hashlib.sha1(f"blob {n}\0".encode()+quelle.read_bytes()).hexdigest()
        assert size == n and sha == ist, (pfad, n, ist)
    if quelle == teil:
        teil.replace(pfad)
    print(pfad, n, digest, flush=True)
    return pfad


def meta(name, url):
    return json.loads(laden(url, CACHE/(name+".json")).read_bytes())


def modell(repo, key, namen=None):
    info = meta(key, f"https://huggingface.co/api/models/{repo}/revision/{REV[key]}?blobs=true")
    assert info["sha"] == REV[key]
    print(info["sha"], info.get("cardData", {}).get("license"))
    for d in info["siblings"]:
        name = d["rfilename"]
        print(name, d["size"])
        if namen and name in namen:
            assert ".." not in name and not Path(name).is_absolute()
            ziel = Path("modelle")/key/name
            sha = d.get("lfs", {}).get("sha256", d["blobId"])
            if name == "speech_tokenizer/model.safetensors" and not ziel.exists():
                lokal = Path(sys.executable).parents[2]/"models/Qwen3-TTS-12Hz-1.7B-Base"/name
                with lokal.open("rb") as f:
                    if hashlib.file_digest(f, "sha256").hexdigest() == sha:
                        print("Lokale Kopie", name)
                        ziel.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(lokal, ziel)
            laden(f"https://huggingface.co/{repo}/resolve/{info['sha']}/{name}", ziel, d["size"], sha)


if __name__ == "__main__":
    if sys.argv[1] == "info":
        modell(BASE, "base")
        print(meta("pypi","https://pypi.org/pypi/qwen-tts/json")["info"]["version"])
        for repo, key in [(PORT,"port"),(QWEN,"qwen")]:
            rev = meta(key, f"https://api.github.com/repos/{repo}/commits/{REV[key]}")["sha"]
            assert rev == REV[key]
            print(rev)
            laden(f"https://codeload.github.com/{repo}/zip/{rev}", CACHE/(key+".zip"))
    elif sys.argv[1] == "base":
        modell(BASE, "base", [x["rfilename"] for x in json.loads((CACHE/"base.json").read_bytes())["siblings"]
                              if x["rfilename"].endswith((".safetensors",".txt",".json"))])
    elif sys.argv[1] == "gguf":
        modell(GGUF, "gguf", ["qwen-talker-0.6b-base-Q8_0.gguf","qwen-tokenizer-12hz-F32.gguf"])
