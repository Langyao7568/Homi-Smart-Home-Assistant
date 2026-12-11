"""Schneidet und prueft die echten Tablet-Aufnahmen fuer "Hey Homi" v5.

Eingang:  homi/aktivierungswort/echt/roh/   (beliebige Formate, z. B. m4a/mp3/wav vom Tablet-Rekorder)
Namensschema (Gross/klein egal):
  <person>_<nah|mittel|weit>[_<n>].<endung>   Positive, z. B. person_a_nah.m4a, person_b_weit_2.m4a
  neg_<buero|tv|homi|...>[_<n>].<endung>       Hintergrund ohne "Hey Homi", z. B. neg_tv.m4a

Ausgang (alles 16 kHz mono 16 bit):
  echt/positiv/<datei>_NN.wav      ein Ruf je Datei (0,25 s Rand)
  echt/negativ/<datei>_NNNN.wav    3-s-Stuecke der Hintergrundaufnahmen (nur Trainingsteil)
  echt/test_negativ/<datei>.wav    die letzten 20 % jeder Hintergrundaufnahme am Stueck (nur Abnahme)
  echt/HELDOUT_echt.txt            jeder 5. Ruf jeder Aufnahme (20 %) -> nur Abnahme, nie Training
  echt/BERICHT_schnitt.md          Pegel, Laenge, erkannte Rufe, Warnungen je Datei

Aufruf (WSL, leicht):  /root/hey_homi/.venv/bin/python echt_schneiden.py "/mnt/f/EZ Tech & Solutions/homi/aktivierungswort/echt"
"""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

RATE = 16000
FRAME = 320                      # 20 ms
POS_RE = re.compile(r"^(?P<person>[a-z0-9]+)_(?P<abstand>nah|mittel|weit)(_\d+)?$")
NEG_RE = re.compile(r"^neg_(?P<art>[a-z0-9]+)(_\d+)?$")


def lade(pfad: Path) -> np.ndarray:
    roh = subprocess.run(["ffmpeg", "-v", "error", "-i", str(pfad), "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(roh, dtype=np.int16).astype(np.float32) / 32768.0


def db(x: float) -> float:
    return 20 * np.log10(max(x, 1e-9))


def rufe_finden(audio: np.ndarray):
    """Energie-basierte Segmentierung: Abschnitte 0,35-2,2 s ueber Rauschboden + Schwelle."""
    n = len(audio) // FRAME
    rms = np.sqrt(np.mean(audio[: n * FRAME].reshape(n, FRAME) ** 2, axis=1) + 1e-12)
    pegel = 20 * np.log10(rms)
    boden, hoch = np.percentile(pegel, 20), np.percentile(pegel, 97)
    schwelle = boden + max(6.0, (hoch - boden) * 0.35)
    aktiv = pegel > schwelle
    segmente, start, luecke = [], None, 0
    for i, a in enumerate(aktiv):
        if a:
            if start is None:
                start = i
            luecke = 0
        elif start is not None:
            luecke += 1
            if luecke > 15:          # 300 ms Pause beendet einen Ruf
                segmente.append((start, i - luecke + 1)); start, luecke = None, 0
    if start is not None:
        segmente.append((start, n))
    rufe, zu_lang = [], 0
    for a, b in segmente:
        dauer = (b - a) * FRAME / RATE
        if dauer < 0.35:
            continue
        if dauer > 2.2:
            zu_lang += 1
            continue
        rufe.append((a * FRAME, b * FRAME))
    return rufe, zu_lang, boden, hoch


def main():
    basis = Path(sys.argv[1])
    roh = basis / "roh"
    for teil in ("positiv", "negativ", "test_negativ"):
        (basis / teil).mkdir(parents=True, exist_ok=True)
        for alt in (basis / teil).glob("*.wav"):
            alt.unlink()
    heldout, zeilen, warnungen = [], [], []
    summe = {"pos": 0, "pos_test": 0, "neg_s": 0.0, "neg_test_s": 0.0}
    for datei in sorted(p for p in roh.iterdir() if p.is_file()):
        stamm = datei.stem.lower().replace(" ", "_").replace("-", "_")
        audio = lade(datei)
        dauer = len(audio) / RATE
        spitze = float(np.max(np.abs(audio))) if len(audio) else 0.0
        uebersteuert = float(np.mean(np.abs(audio) > 0.98)) * 100
        rms_db = db(float(np.sqrt(np.mean(audio ** 2)))) if len(audio) else -99
        if m := POS_RE.match(stamm):
            rufe, zu_lang, boden, hoch = rufe_finden(audio)
            rand = int(0.25 * RATE)
            for k, (a, b) in enumerate(rufe):
                name = f"echt_{stamm}_{k:02d}.wav"
                sf.write(basis / "positiv" / name, audio[max(0, a - rand): b + rand], RATE, subtype="PCM_16")
                if k % 5 == 4:
                    heldout.append(name)
            summe["pos"] += len(rufe); summe["pos_test"] += sum(1 for k in range(len(rufe)) if k % 5 == 4)
            art = f"positiv {m['person']}/{m['abstand']}"
            info = f"{len(rufe)} Rufe" + (f", {zu_lang} zu lange Abschnitte verworfen" if zu_lang else "")
            if not 12 <= len(rufe) <= 25:
                warnungen.append(f"{datei.name}: {len(rufe)} Rufe erkannt (erwartet 15-20) – Pausen zu kurz oder zu leise?")
            if hoch - boden < 10:
                warnungen.append(f"{datei.name}: Rufe nur {hoch - boden:.0f} dB über Grundrauschen – sehr leise/weit")
        elif NEG_RE.match(stamm):
            schnitt = int(len(audio) * 0.8)
            train, test = audio[:schnitt], audio[schnitt:]
            sf.write(basis / "test_negativ" / f"echt_{stamm}.wav", test, RATE, subtype="PCM_16")
            stueck = 3 * RATE
            for k in range(len(train) // stueck):
                sf.write(basis / "negativ" / f"echt_{stamm}_{k:04d}.wav", train[k * stueck:(k + 1) * stueck], RATE,
                         subtype="PCM_16")
            summe["neg_s"] += len(train) / RATE; summe["neg_test_s"] += len(test) / RATE
            art, info = "negativ", f"{len(train) // stueck} Stücke à 3 s, {len(test) / RATE / 60:.1f} min Abnahme"
            if dauer < 5 * 60:
                warnungen.append(f"{datei.name}: nur {dauer / 60:.1f} min – für Hintergrund lieber ≥ 20 min")
        else:
            warnungen.append(f"{datei.name}: Name passt nicht zum Schema, übersprungen")
            continue
        if spitze < 0.05:
            warnungen.append(f"{datei.name}: sehr leise (Spitze {db(spitze):.0f} dBFS)")
        if uebersteuert > 0.1:
            warnungen.append(f"{datei.name}: übersteuert ({uebersteuert:.2f} % der Samples am Anschlag)")
        zeilen.append(f"| {datei.name} | {art} | {dauer:.0f} s | {rms_db:.0f} / {db(spitze):.0f} dBFS | {info} |")
    (basis / "HELDOUT_echt.txt").write_text("\n".join(heldout) + "\n", encoding="utf-8")
    bericht = ["# Schnittbericht echte Aufnahmen", "",
               f"Positive: {summe['pos']} Rufe, davon {summe['pos_test']} zurückgehalten (Abnahme).",
               f"Hintergrund: {summe['neg_s'] / 60:.1f} min Training, {summe['neg_test_s'] / 60:.1f} min Abnahme.", "",
               "| Datei | Art | Länge | Pegel RMS / Spitze | Ergebnis |", "|---|---|---|---|---|", *zeilen, "",
               "## Warnungen", *(f"- {w}" for w in warnungen or ["keine"])]
    (basis / "BERICHT_schnitt.md").write_text("\n".join(bericht) + "\n", encoding="utf-8")
    print("\n".join(bericht))


if __name__ == "__main__":
    main()
