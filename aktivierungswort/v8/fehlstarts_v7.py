"""Lokalisiert Fehlstarts auf den beiden Dauermessungen. Schreibt ausschließlich den Bericht."""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aktivierungswort.v6 import abnahme_v6 as v6

HIER = Path(__file__).resolve().parent
WAVS = v6.V5 / "daten_v5/daten/test_negativ"
DINNER = "negative_datasets/dinner_party_eval/testing_ambient/dipco_u01_ch1_mmap"
CUTOFFS = (0.97, 0.98, 0.99)


def stellen(werte, cutoff, cooldown):
    # Wie compute_false_accepts_per_hour: auch am Spuranfang läuft der Zähler ab.
    frei_ab = cooldown - 1
    for i in np.flatnonzero(np.asarray(werte, dtype=float) > cutoff):
        if i >= frei_ab:
            frei_ab = int(i) + cooldown
            yield int(i), float(max(werte[i:frei_ab]))


def ausschnitt(pfad, sekunden):
    import soundfile as sf

    with sf.SoundFile(pfad) as spur:
        if spur.samplerate != 16000 or spur.channels != 1:
            raise ValueError(f"Mono mit 16 kHz erwartet: {pfad}")
        laenge = 3 * spur.samplerate
        start = round(sekunden * spur.samplerate) - laenge // 2
        spur.seek(max(0, min(start, len(spur) - laenge)))
        return spur.read(laenge, dtype="float32", fill_value=0)


def transkribiere(auftraege):
    from aktivierungswort.v6.schneide_aufnahme import _whisper_modell

    modell = _whisper_modell()
    texte = []
    for name, zeit in auftraege:
        if Path(name).name != name or not name.endswith(".wav"):
            raise ValueError("Keine v5-Messdatei")
        segmente, _ = modell.transcribe(ausschnitt(WAVS / name, zeit), language="de", beam_size=5,
                                        vad_filter=False, condition_on_previous_text=False)
        texte.append(" ".join(s.text.strip() for s in segmente))
    return texte


def whisper_windows(stellen):
    if not stellen:
        return {}
    # Das lokale faster-whisper und das deutsche Modell liegen im Windows-System wie beim v7-Schnitt.
    skript = subprocess.check_output(["wslpath", "-w", str(Path(__file__).resolve())], text=True).strip()
    lauf = subprocess.run(["/mnt/f/whisper-mess/.venv/Scripts/python.exe", "-X", "utf8", skript, "--whisper"],
                          input=json.dumps(stellen), stdout=subprocess.PIPE, check=True, encoding="utf-8")
    return dict(zip(stellen, json.loads(lauf.stdout), strict=True))


def bericht(spuren, modell, v5):
    zeilen = []
    audio = {}
    for name, spek, wav in spuren:
        werte = v5.kurve(modell, spek)
        # Rechter Rand des letzten 30-ms-Analysefensters im gleitenden Mittel.
        vorlauf = v5.FENSTER - 1 if len(spek) >= modell.input_feature_slices + (v5.FENSTER - 1) * v5.STRIDE else 0
        for c in CUTOFFS:
            treffer = list(stellen(werte, c, v5.COOLDOWN))
            if not treffer:
                zeilen.append((name, c, None, None, None))
            for i, spitze in treffer:
                ende = modell.input_feature_slices + (i + vorlauf) * v5.STRIDE
                zeit = (ende - 1) * 0.01 + 0.03
                key = (wav.name, zeit) if wav else None
                if key:
                    audio[key] = None
                zeilen.append((name, c, zeit, spitze, key))

    texte = whisper_windows(list(audio))
    text = ["# Fehlstarts „Hey Homi“ v7", "",
            "Zeit ab Spurbeginn beim Überschreiten des Cutoffs. Höchstwert im anschließenden Sperrintervall "
            "einschließlich der Auslösung. Nur v5 hat Audio für die 3-Sekunden-Transkripte.", "",
            "| Datei / Spur | Cutoff | Zeitpunkt (s) | Höchstwert | Transkript |", "|---|---|---|---|---|"]
    for name, c, zeit, spitze, key in zeilen:
        werte = f"{zeit:.2f} | {spitze:.6f}" if zeit is not None else "kein Fehlstart | –"
        wortlaut = " ".join(texte.get(key, "").split()).replace("|", r"\|")
        text.append(f"| {name} | {c:.2f} | {werte} | {wortlaut or '–'} |")
    return "\n".join(text) + "\n"


def main():
    from mmap_ninja.ragged import RaggedMmap
    from aktivierungswort.v5 import abnahme_v5 as v5

    arbeit = Path(os.environ.get("ARBEIT", "/root/hey_homi"))
    modell = v5.Model(str(arbeit / "export_v7/hey_homi.tflite"), stride=v5.STRIDE)

    def spuren():
        dinner = RaggedMmap(str(arbeit / DINNER))
        for i in range(len(dinner)):
            yield f"{DINNER} [{i}]", dinner[i], None
        for pfad in v6.wav_dateien(WAVS):
            audio, rate = v5.sf.read(pfad, dtype="float32")
            if rate != v5.RATE or audio.ndim != 1 or not len(audio):
                raise ValueError(f"Mono mit 16 kHz erwartet: {pfad}")
            yield f"v5/test_negativ/{pfad.name}", v5.feat(audio), pfad

    v6.schreibe_atomar(HIER / "FEHLSTARTS_v7.md", bericht(spuren(), modell, v5))


if __name__ == "__main__":
    if sys.argv[1:] == ["--whisper"]:
        print(json.dumps(transkribiere(json.load(sys.stdin))))
    else:
        main()
