"""Lesezugriff auf Hilfsfunktionen und Eingaben der Vorrunden."""
import os
from pathlib import Path
import sys
import json
import csv
import hashlib

ROOT = Path(__file__).resolve().parent
R2 = ROOT.parent/"runde2"
TEMP = ROOT/".laufzeit"
ROH = ROOT/"messdaten"
PEGEL = TEMP/"pegel"
ALT = ("piper-B", "qwen17-korpusref")
NEU = ("qwen06-gpu", "qwen06-cpu", "qwen06-cpu-4t")
AUSWAHL = (0, 3, 6, 7, 14)
if not __debug__ or not sys.dont_write_bytecode or Path.cwd() != ROOT or not Path(os.environ["TEMP"]).is_relative_to(TEMP):
    raise RuntimeError("Aus runde3 mit lokal.ps1 und -I -B starten, ohne -O")


def offline(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
        raise PermissionError("Offline-Messung")


sys.addaudithook(offline)
sys.path.insert(0, str(R2/"skripte"))
from start import SAETZE, lesen, schreiben, alt, WHISPER
from analyse import rms, rund, score


def nummern(name):
    return [3] if name.endswith("-4t") else range(15)


def original(name, i):
    if name in ALT:
        return R2/"proben"/f"{name}-satz{i}.wav"
    return ROOT/"proben"/name/f"satz{i:02}.wav"


def zeilen(path, sep=","):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=sep))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def speichern(path, daten):
    path.write_text(json.dumps(daten, indent=2, ensure_ascii=False), encoding="utf8")


def ton(x, sr):
    import numpy as np
    # Bei 22,05 kHz abwechselnd 220 und 221 Samples, ohne Zeitdrift.
    grenzen = np.arange((len(x)*100+sr-1)//sr)*sr//100
    leistung = np.add.reduceat(x.astype(float)**2, grenzen)/np.diff(np.append(grenzen, len(x)))
    return int(np.flatnonzero(leistung >= 1e-4)[0])*10
