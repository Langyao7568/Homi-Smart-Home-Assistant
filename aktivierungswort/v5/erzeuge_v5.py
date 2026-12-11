"""Erzeugt das Sprachmaterial fuer "Hey Homi" v5 mit dem lokalen Qwen3-TTS auf PC 1 (GPU). Fortsetzbar.

Phase 1 (VoiceDesign): je Stimme eine Referenz aus Beschreibung (Geschlecht, Alter, Lage, Akzent, Sprechstil).
Phase 2 (Base-Klon):   je Sprechstimme 8 Rufe, 5 Saetze mit Befehl, 4 aehnlich klingende Saetze;
                       je Nachrichtenstimme 14 Nachrichtensaetze.
Ausgabe: <out>/roh/<art>/<stimme>_<nn>.wav (16 kHz mono PCM16) und <out>/manifest.csv
Aufruf:  <Qwen-venv>\python.exe erzeuge_v5.py --out <ordner> [--stimmen 240] [--nachrichten 50]
"""
import argparse
import csv
import gc
import os
import random
import sys
import time
from math import gcd
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from texte_v5 import BEFEHLE, HARTE_NEGATIVE, NACHRICHTEN, REF_TEXT, RUFE, nachrichtenplan, stimmplan  # noqa: E402

MODELLE = Path(r"F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\models")
RATE = 16000
NEWS_REF = "Guten Abend, meine Damen und Herren. Hier sind die Nachrichten des Tages."


def nach16k(w, rate):
    from scipy.signal import resample_poly
    x = np.asarray(w, dtype=np.float32)
    if x.ndim == 2:
        x = x.mean(axis=int(x.shape[0] > x.shape[1]))
    if rate != RATE:
        g = gcd(rate, RATE)
        x = resample_poly(x, RATE // g, rate // g).astype(np.float32)
    spitze = float(np.max(np.abs(x))) if x.size else 0.0
    if spitze < 0.005 or not np.isfinite(x).all():
        raise ValueError("still oder ungueltig")
    return x * (0.7 / spitze)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--stimmen", type=int, default=240)
    a.add_argument("--nachrichten", type=int, default=50)
    args = a.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel
    torch.backends.cudnn.enabled = False

    stimmen, news = stimmplan(args.stimmen), nachrichtenplan(args.nachrichten)
    ref_dir = args.out / "referenzen"; ref_dir.mkdir(parents=True, exist_ok=True)
    for art in ("rufe", "befehle", "hart", "nachrichten"):
        (args.out / "roh" / art).mkdir(parents=True, exist_ok=True)

    # Plan: (art, stimme, nummer, text) - deterministisch, damit Fortsetzen dieselben Dateien meint
    plan = []
    for s in stimmen:
        rng = random.Random(s["seed"])
        plan += [("rufe", s, k, t) for k, t in enumerate(rng.sample(RUFE, 8))]
        plan += [("befehle", s, k, t) for k, t in enumerate(rng.sample(BEFEHLE, 5))]
        plan += [("hart", s, k, t) for k, t in enumerate(rng.sample(HARTE_NEGATIVE, 4))]
    for s in news:
        rng = random.Random(s["seed"])
        plan += [("nachrichten", s, k, t) for k, t in enumerate(rng.sample(NACHRICHTEN, 14))]
    ziel = lambda art, s, k: args.out / "roh" / art / f"{s['name']}_{k:02d}.wav"
    fehlend = [p for p in plan if not ziel(p[0], p[1], p[2]).exists()]
    print(f"Plan {len(plan)} Clips, fehlend {len(fehlend)}", flush=True)

    # Manifest (vollstaendig neu, damit es immer zum Plan passt)
    with (args.out / "manifest.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["datei", "art", "stimme", "test", "text", "beschreibung"])
        for art, s, k, t in plan:
            w.writerow([f"roh/{art}/{s['name']}_{k:02d}.wav", art, s["name"], int(s["test"]), t, s["beschreibung"]])
    if not fehlend:
        return

    def lade(name):
        return Qwen3TTSModel.from_pretrained(str(MODELLE / f"Qwen3-TTS-12Hz-1.7B-{name}"), device_map="cuda:0",
                                             dtype=torch.bfloat16, attn_implementation="sdpa", local_files_only=True)

    brauche = {p[1]["name"]: p[1] for p in fehlend}
    neue = [s for s in brauche.values() if not (ref_dir / f"{s['name']}.wav").exists()]
    if neue:
        d = lade("VoiceDesign")
        for i, s in enumerate(neue):
            text = NEWS_REF if s["name"].startswith("v5n") else REF_TEXT
            for versuch in range(4):
                torch.manual_seed(s["seed"] + versuch)
                with torch.inference_mode():
                    wav, r = d.generate_voice_design(text=text, instruct=s["beschreibung"], language="German",
                                                     temperature=0.78, max_new_tokens=260)
                try:
                    x = nach16k(wav[0], r)
                    if 2.5 < len(x) / RATE < 15:
                        sf.write(ref_dir / f"{s['name']}.wav", x, RATE, subtype="PCM_16"); break
                except ValueError:
                    pass
            if i % 20 == 0:
                print(f"Referenz {i + 1}/{len(neue)} {s['name']}", flush=True)
        del d; gc.collect(); torch.cuda.empty_cache()

    b = lade("Base")
    start, fertig, aktuell, prompt = time.time(), 0, None, None
    for art, s, k, text in fehlend:
        ref = ref_dir / f"{s['name']}.wav"
        if not ref.exists():
            continue
        if aktuell != s["name"]:
            with torch.inference_mode():
                prompt = b.create_voice_clone_prompt(ref_audio=str(ref),
                                                     ref_text=NEWS_REF if s["name"].startswith("v5n") else REF_TEXT)
            aktuell = s["name"]
        grenze = 260 if art == "nachrichten" else 110
        for versuch in range(3):
            torch.manual_seed(s["seed"] * 31 + k * 7 + versuch)
            with torch.inference_mode():
                wav, r = b.generate_voice_clone(text=text, voice_clone_prompt=prompt, language="German",
                                                temperature=random.Random(k + versuch).choice((0.7, 0.8, 0.9)),
                                                max_new_tokens=grenze)
            try:
                x = nach16k(wav[0], r)
                if len(x) / RATE < grenze / 12.5 - 0.2:     # nicht am Token-Limit abgeschnitten
                    tmp = ziel(art, s, k).with_suffix(".tmp.wav")
                    sf.write(tmp, x, RATE, subtype="PCM_16"); tmp.replace(ziel(art, s, k)); break
            except ValueError:
                pass
        fertig += 1
        if fertig % 100 == 0:
            rate = fertig / (time.time() - start) * 60
            print(f"{fertig}/{len(fehlend)} Clips, {rate:.1f}/min, Rest ca. {(len(fehlend) - fertig) / rate:.0f} min",
                  flush=True)
    print("fertig", flush=True)


if __name__ == "__main__":
    main()
