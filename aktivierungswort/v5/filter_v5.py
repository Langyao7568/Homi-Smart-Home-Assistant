"""Prueft und schneidet das v5-Material mit Whisper (CPU, Wort-Zeitstempel). Fortsetzbar ueber Cache.

- rufe/befehle: nur behalten, wenn Whisper "<kurzes Wort> <Homi-aehnlich>" hoert; Schnitt vom Anfang des
  ersten bis 0,08 s nach dem Ende des zweiten Worts (bei Befehlen faellt der Befehl damit weg).
- hart/nachrichten: verwerfen, wenn darin versehentlich "Hey Homi" zu hoeren ist.
Ausgabe <out>/daten: positiv/, negativ/, test_positiv/, test_hart/, test_negativ/nachrichten_qwen.wav, BERICHT_filter.md
Aufruf: F:\\whisper-mess\\.venv\\Scripts\\python.exe filter_v5.py --out <v5-ordner>
"""
import argparse
import csv
import json
import re
import shutil
from pathlib import Path

import numpy as np
import soundfile as sf

RATE = 16000
HOMI = re.compile(r"^h?[oöu]+h?m+b?(i|ie|y|ey|e|ih)$")
ANRUF = re.compile(r"^(hey|hei|he|hej|hai|hi|i|eh|ey|ei|hä|herr|her|hui|hy|hry|hee|hie)$")
MODELL = r"F:\whisper-mess\modelle\whisper-large-v3-turbo-german-ct2"


def norm(w: str) -> str:
    return re.sub(r"[^a-zäöüß]", "", w.lower())


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path, required=True)
    args = a.parse_args()
    from faster_whisper import WhisperModel
    m = WhisperModel(MODELL, device="cpu", compute_type="int8", cpu_threads=24)
    cache_pfad = args.out / "whisper_cache.json"
    cache = json.loads(cache_pfad.read_text(encoding="utf-8")) if cache_pfad.exists() else {}
    zeilen = list(csv.DictReader((args.out / "manifest.csv").open(encoding="utf-8")))
    d = args.out / "daten"
    for teil in ("positiv", "negativ", "test_positiv", "test_hart", "test_negativ"):
        shutil.rmtree(d / teil, ignore_errors=True); (d / teil).mkdir(parents=True)
    zahl = {k: [0, 0] for k in ("rufe", "befehle", "hart", "nachrichten")}
    news_test, beispiele = [], []
    for i, z in enumerate(zeilen):
        pfad = args.out / z["datei"]
        if not pfad.exists():
            continue
        audio, r = sf.read(str(pfad), dtype="float32")
        if z["art"] == "nachrichten":
            cache.setdefault(z["datei"], [])
        if z["datei"] not in cache:
            seg, _ = m.transcribe(audio, language="de", beam_size=1, word_timestamps=True, vad_filter=False,
                                  condition_on_previous_text=False)
            cache[z["datei"]] = [(w.word, w.start, w.end) for s in seg for w in (s.words or [])]
            if len(cache) % 200 == 0:
                cache_pfad.write_text(json.dumps(cache), encoding="utf-8")
                print(i, "/", len(zeilen), flush=True)
        worte = [(norm(w), s, e) for w, s, e in cache[z["datei"]] if norm(w)]
        art, test = z["art"], z["test"] == "1"
        zahl[art][0] += 1
        treffer = next((j for j in range(1, len(worte)) if HOMI.match(worte[j][0]) and ANRUF.match(worte[j - 1][0])), None)
        if art in ("rufe", "befehle"):
            if treffer is None:
                continue
            a0, e1 = worte[treffer - 1][1], worte[treffer][2]
            stueck = audio[max(0, int((a0 - 0.12) * RATE)): int((e1 + 0.08) * RATE)]
            if not 0.45 <= len(stueck) / RATE <= 2.0:
                continue
            stueck = np.pad(stueck, (int(0.2 * RATE), int(0.2 * RATE)))
            name = Path(z["datei"]).stem + ("_b" if art == "befehle" else "") + ".wav"
            sf.write(d / ("test_positiv" if test else "positiv") / name, stueck, RATE, subtype="PCM_16")
            zahl[art][1] += 1
            if len(beispiele) < 15 and art == "befehle":
                beispiele.append(f"{z['text']} -> {' '.join(w for w, _, _ in worte)}")
        else:
            if treffer is not None:
                continue
            if art == "nachrichten" and test:
                news_test += [audio, np.zeros(int(0.6 * RATE), dtype=np.float32)]
            else:
                ziel = "test_hart" if (test and art == "hart") else "negativ"
                sf.write(d / ziel / Path(z["datei"]).name, audio, RATE, subtype="PCM_16")
            zahl[art][1] += 1
    cache_pfad.write_text(json.dumps(cache), encoding="utf-8")
    if news_test:
        sf.write(d / "test_negativ" / "nachrichten_qwen.wav", np.concatenate(news_test), RATE, subtype="PCM_16")
    bericht = ["# Filter v5", "", "| Art | erzeugt | behalten |", "|---|---|---|"]
    bericht += [f"| {k} | {v[0]} | {v[1]} ({v[1] / max(v[0], 1):.0%}) |" for k, v in zahl.items()]
    bericht += ["", "Ordner: " + ", ".join(f"{t} {len(list((d / t).glob('*.wav')))}" for t in
                                          ("positiv", "test_positiv", "negativ", "test_hart", "test_negativ")),
                "", "Beispiele Befehle (Text -> Whisper):", *(f"- {b}" for b in beispiele)]
    (d / "BERICHT_filter.md").write_text("\n".join(bericht) + "\n", encoding="utf-8")
    print("\n".join(bericht))


if __name__ == "__main__":
    main()
