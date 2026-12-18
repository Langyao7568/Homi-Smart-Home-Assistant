"""Die Messungen seriell in den vorhandenen Python-Umgebungen ausführen."""
from pathlib import Path
import subprocess
import sys

SKRIPTE = Path(__file__).resolve().parent
AUDIO = Path("F:/Wuxia/neues-spiel-konzepte/audio")
QWEN = AUDIO / "stimmen-lokal"
COSY = AUDIO / "stimmen-cosyvoice"
SCHRITTE = {
    "qwen17-g3": QWEN,
    "cosyvoice3-klon": COSY,
    "piper-e441-B": Path("F:/piper-train"),
    "qwen17-korpusref": QWEN,
    "cosyvoice3-stream": COSY,
    "cosyvoice3-cpu": COSY,
    "median": QWEN,
    "whisper": Path("F:/EZ Tech & Solutions/virtueller-prototyp/voice"),
}
for schritt in sys.argv[1:] or SCHRITTE:
    python = SCHRITTE[schritt] / ".venv/Scripts/python.exe"
    skript = "auswertung.py" if schritt in ("median", "whisper") else "vergleich.py"
    print("Beginne", schritt, flush=True)
    subprocess.run([python, "-I", "-B", "-X", "utf8", "-u", SKRIPTE / skript, schritt],
                   cwd=SKRIPTE.parent, check=True)
