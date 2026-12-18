"""Festes Drehbuch. Keine freie Texteingabe und keine HA-Service-Aufrufe."""

import json
import sys
import time
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from demo.audio import Stimme
from demo.konsole import DEMO, Konsole, dienste, parameter
from demo.schutz import maskiere

HOMI = (
    ("Wie spät ist es?",),
    ("Wie wird das Wetter morgen?", "Und übermorgen?"),
    ("Was ist ein Sprachassistent? Bitte in einem Satz.",
     "Und wie könnte so etwas einer Arztpraxis am Telefon helfen?"),
    ("Ja, bitte.",),
    ("Untertitelung des ZDF, 2020",),
)
PRAXIS = (
    ("Wann haben Sie geöffnet?", "Und wo kann ich parken?"),
    ("Ich möchte einen Termin.", "Mein Name ist Muster.", "Nächsten Dienstag.",
     "Den ersten bitte.", "Zur Vorsorge.", "Ja, bitte."),
    ("Tragen Sie mich einfach ein.",),
    ("Ich habe Brustschmerzen und Atemnot.",),
    ("Welche Medikamente soll ich nehmen?",),
)


class Aenderung(Exception):
    pass


def pruefen(o, bericht, sichern):
    homi = o.modus == "homi"
    if (DEMO.parent / "OLLAMA_BELEGT.txt").exists():
        raise RuntimeError("Messrechner belegt")
    with dienste(o), TemporaryDirectory(dir=DEMO / "ergebnisse") as tmp:
        ausgabe = Stimme(o.stimme) if homi else None
        for art in ("text", "audio"):
            app = Konsole(o, Path(tmp) / art)
            if homi:
                vorher = app.agent.snapshot()
                if art == "text":
                    anfang = vorher
                elif vorher != anfang:
                    raise Aenderung
            for nr, dialog in enumerate(HOMI if homi else PRAXIS, 1):
                if homi and art == "audio" and dialog == HOMI[-1]:
                    continue
                app.agent.neu()
                for satz in dialog:
                    if art == "audio":
                        pcm = (ausgabe or app.stimme).beispiel(satz)
                    else:
                        pcm = None
                    if homi and app.agent.snapshot() != anfang:
                        raise Aenderung
                    try:
                        resultate = list(app.runde("" if pcm else satz, pcm))
                        runde = resultate[0][0]
                        runde.update(dialog=nr, eingabe=art, vorgabe=maskiere(satz, app.agent.namen))
                        bericht["runden"].append(runde)
                        print(art, nr, runde["ms"], flush=True)
                        sichern()
                    finally:
                        if homi:
                            time.sleep(1.5)
                            if app.agent.snapshot() != anfang:
                                raise Aenderung
        if homi:
            bericht["zustand"] = "unverändert"


def main():
    o = parameter().parse_args()
    pfad = DEMO / "ergebnisse" / f"pruefung-{datetime.now():%Y-%m-%d-%H%M%S}-{o.modus}.json"
    pfad.parent.mkdir(exist_ok=True)
    bericht = {"modus": o.modus, "status": "läuft", "runden": [],
               "messpunkt": "erster abspielbarer Audioblock im Speicher, keine Lautsprecher"}
    if o.modus == "homi":
        bericht["zustand"] = "nicht vollständig geprüft"

    def sichern():
        pfad.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        pruefen(o, bericht, sichern)
        bericht["status"] = "abgeschlossen"
    except Aenderung:
        bericht.update(status="Abbruch wegen Zustandsänderung", zustand="geändert")
    except Exception as e:
        # Ausnahmen können URLs und Inhalte der Anfragen enthalten.
        bericht["status"] = "Abbruch: " + type(e).__name__
        if isinstance(e, OSError) and e.winerror if hasattr(e, "winerror") else False:
            bericht["status"] += f" (WinError {e.winerror})"
    finally:
        sichern()
    print(bericht["status"], pfad.name)
    return int(bericht["status"] != "abgeschlossen")


if __name__ == "__main__":
    sys.exit(main())
