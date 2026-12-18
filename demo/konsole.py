import argparse
import os
import socket
import subprocess
import time
from contextlib import contextmanager, ExitStack
from pathlib import Path

from .audio import Erkennung, Stimme, pcm16, wav
from .homi import Homi
from .praxis.agent import Praxis
from .schutz import oeffentlich

DEMO = Path(__file__).resolve().parent
LOKAL = "127.0.0.1"


def parameter():
    p = argparse.ArgumentParser()
    p.add_argument("--modus", choices=("homi", "praxis"), required=True)
    p.add_argument("--modell", default="gemma4:12b-it-qat")
    p.add_argument("--stimme", type=Path,
                   default=DEMO.parent / "stimme/leicht/paket/de_DE-homi-medium.onnx")
    p.add_argument("--host", default=LOKAL)
    p.add_argument("--port", type=int, default=10399)
    p.add_argument("--root", type=Path, default=Path(r"F:\whisper-mess\zuhoeren-root"))
    p.add_argument("--faster-whisper", type=Path)
    return p


def erreichbar(host, port):
    try:
        with socket.create_connection((host, port), timeout=.3):
            return True
    except OSError:
        return False


@contextmanager
def dienst(befehl, host, port):
    if erreichbar(host, port):
        yield
        return
    env = {k: v for k, v in os.environ.items() if k not in ("HA_TOKEN", "HA_URL")}
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", OLLAMA_HOST=LOKAL)
    proc = subprocess.Popen(befehl, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ende = time.monotonic() + 100
        while not erreichbar(host, port):
            if proc.poll() is not None or time.monotonic() >= ende:
                raise RuntimeError(f"Lokaler Dienst auf Port {port} nicht bereit.")
            time.sleep(.5)
        yield
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)


@contextmanager
def dienste(o):
    with ExitStack() as stack:
        if o.modus == "praxis":
            stack.enter_context(dienst(["ollama", "serve"], LOKAL, 11434))
            if not o.faster_whisper and o.host in (LOKAL, "localhost"):
                modelle = o.root / "modelle"
                # Gleicher Dienst wie stimme/zuhoeren/start.ps1, nur lokal und ohne Textlog.
                stack.enter_context(dienst([
                    o.root / ".venv/Scripts/python.exe", "-B", o.root / "dienst/server.py",
                    "--uri", f"tcp://{LOKAL}:{o.port}",
                    "--modell", modelle / "whisper-large-v3-turbo",
                    "--cpu-modell", modelle / "faster-whisper-large-v3-turbo",
                    "--selbstpruefung-min", "0"], LOKAL, o.port))
        yield


def dauer(start, ende):
    return round((ende - start) * 1000, 1)


class Konsole:
    def __init__(self, o, ordner=DEMO / "laufzeit"):
        self.modus = o.modus
        if self.modus == "homi":
            self.agent = Homi()
        else:
            self.agent = Praxis(ordner, o.modell)
            self.stimme = Stimme(o.stimme)
            self.stt = Erkennung(o)

    def runde(self, text="", pcm=None, start=None):
        zeit = {"start": start or time.perf_counter()}
        r = {"text": text, "werkzeuge": [], "waechter": []}
        if not pcm:
            zeit["text"] = zeit["start"]
        if self.modus == "homi":
            audio = self.agent.durchlauf(r, zeit, pcm)
            bloecke = [wav(pcm16(audio))]
        else:
            if pcm:
                r["text"] = self.stt.erkennen(pcm)
                zeit["text"] = time.perf_counter()
            if not r["text"]:
                raise ValueError("Keine Sprache erkannt")
            r["antwort"], r["werkzeuge"], r["waechter"] = self.agent.antwort(r["text"])
            zeit["antwort"] = time.perf_counter()
            bloecke = self.stimme.sprechen(r["antwort"])
        r["ms"] = {
            "aufnahme_text": dauer(zeit["start"], zeit["text"]) if pcm else None,
            "text_antwort": dauer(zeit["text"], zeit["antwort"]),
        }
        if "tts" in zeit:
            r["ms"]["antwort_tts_ende"] = dauer(zeit["antwort"], zeit["tts"])
        for i, block in enumerate(bloecke):
            if i == 0:
                jetzt = time.perf_counter()
                r["ms"].update(antwort_audio=dauer(zeit["antwort"], jetzt),
                               gesamt=dauer(zeit["start"], jetzt))
                yield oeffentlich(r, self.agent.namen), block
            else:
                yield None, block
