"""Lokale, einmalige Momentaufnahme des Dienstes. Muss vor dem ersten Lauf vorliegen."""
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIENST = ROOT.parents[1] / "dienst"
ZIEL = ROOT / ".laufzeit/dienst"

if __name__ == "__main__":
    ZIEL.mkdir()
    for name in ("server", "qwen06", "test_client", "zahlen_de", "ton_webhook", "tonhoehe"):
        shutil.copyfile(DIENST / (name+".py"), ZIEL / (name+".py"))
    shutil.copytree(DIENST/"vendor", ZIEL/"vendor", ignore=shutil.ignore_patterns("__pycache__"))
    (ROOT/"dienststand.json").write_text(json.dumps({
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ZIEL.glob("*.py"))
    }, indent=2), encoding="utf8")
