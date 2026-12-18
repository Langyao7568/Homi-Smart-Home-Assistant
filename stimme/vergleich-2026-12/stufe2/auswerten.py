"""Offline-Transkripte, unveränderte Dienstproben, Pegelkopien und Messwertprüfung."""

import csv
import difflib
import hashlib
import json
import re
import shutil
import sys
import wave
from pathlib import Path
from statistics import mean

import numpy as np

ROOT = Path(__file__).resolve().parent
TEMP = ROOT / ".laufzeit"
VARIANTEN = {"qwen06-empfohlen": "qwen06-8-auto-frei", "piper-B": "piper-8-0-frei"}
AUSWAHL = (0, 3, 6, 7, 14)


def lesen(path):
    with wave.open(str(path), "rb") as wav:
        assert wav.getnchannels() == 1 and wav.getsampwidth() == 2
        pcm = wav.readframes(wav.getnframes())
        assert len(pcm) == wav.getnframes()*2
        return pcm, wav.getframerate()


def original(name, i):
    return TEMP / VARIANTEN[name] / f"satz{i:02}.wav"


def whisper(modell):
    from faster_whisper import WhisperModel

    assert modell.is_dir()
    model = WhisperModel(str(modell), device="cpu", compute_type="int8",
                         cpu_threads=16, local_files_only=True)
    texte = {}
    for name in VARIANTEN:
        for i in range(18):
            wav = original(name, i)
            pcm, sr = lesen(wav)
            x = np.frombuffer(pcm, "<i2").astype(np.float32)/32768
            y = np.interp(np.arange(0, len(x), sr/16000), np.arange(len(x)), x).astype(np.float32)
            seg, _ = model.transcribe(y, language="de", beam_size=1)
            text = " ".join(s.text.strip() for s in seg)
            texte[hashlib.sha256(wav.read_bytes()).hexdigest()] = text
            print(name, i, text, flush=True)
    (TEMP / "whisper.json").write_text(json.dumps(texte, ensure_ascii=False), encoding="utf8")


def norm(s):
    return re.sub(r"[^\wäöüß ]", " ", s.lower()).split()


def proben():
    import soxr
    from messen import ANTWORTEN
    from server import take_sentences
    from tonlage import f0

    texte = json.loads((TEMP / "whisper.json").read_bytes())
    for directory in ("proben", "vergleich"):
        (ROOT / directory).mkdir(exist_ok=True)
    rows = []
    for name in VARIANTEN:
        for i, text in enumerate(ANTWORTEN):
            wav = original(name, i)
            pcm, sr = lesen(wav)
            x = np.frombuffer(pcm, "<i2").astype(np.float32)/32768
            median = np.median(f0(x, sr))
            y = soxr.resample(x, sr, 44100, quality="HQ").astype(float)
            y *= 10**(-23/20) / np.sqrt(np.mean(y*y))
            assert np.max(np.abs(y)) < 1, (name, i)
            z = np.rint(y*32768).astype("<i2")
            pegel = z.astype(float)/32768
            assert abs(np.sqrt(np.mean(pegel**2))-10**(-23/20)) < 1e-6
            p10, p90 = np.percentile(f0(pegel, 44100), [10, 90])
            if i < 15 and name.startswith("qwen06"):
                shutil.copyfile(wav, ROOT / "proben" / wav.name)
            if i in AUSWAHL:
                with wave.open(str(ROOT / "vergleich" / f"satz{i:02}-{name}.wav"), "wb") as w:
                    w.setparams((1, 2, 44100, 0, "NONE", "NONE"))
                    w.writeframes(z.tobytes())
            sha = hashlib.sha256(wav.read_bytes()).hexdigest()
            soll = " ".join(take_sentences(text, final=True)[0])
            ist = texte[sha]
            ratio = difflib.SequenceMatcher(None, norm(soll), norm(ist)).ratio()
            rows.append(dict(variante=name, satz=i, median_hz=round(median, 3),
                             spanne_ht=round(12*np.log2(p90/p10), 4), whisper=round(ratio, 6),
                             soll=soll, erkannt=ist, sha256=sha))
        for group in (rows[-18:-3], rows[-3:]):
            print(name, len(group), *(round(mean(z[k] for z in group), 4)
                                       for k in ("median_hz", "spanne_ht", "whisper")))
    tabelle("sprache", rows)


def tabelle(name, rows):
    with (ROOT / f"{name}.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def zeiten():
    from messen import ANTWORTEN, signal

    rows = []
    for path in sorted((ROOT / "messdaten").glob("*.json")):
        d = json.loads(path.read_bytes())
        gruppe = d["messungen"]
        assert [x["satz"] for x in gruppe] == list(range(len(ANTWORTEN)))
        for x in gruppe:
            pcm, rate = lesen(TEMP / path.stem / f"satz{x['satz']:02}.wav")
            if d["engine"] == "qwen06":
                assert (pcm, rate) == lesen(original("qwen06-empfohlen", x["satz"]))
            times, lengths = x["zeiten_s"], x["samples"]
            assert rate == x["rate"] and min(lengths) > 0 and times == sorted(times)
            assert 0 < times[0] <= times[-1] <= x["gesamt_s"]
            assert signal(pcm, rate, times, lengths).items() <= x.items()
            assert abs(x["unterlauf_s"] - max(t-times[0]-sum(lengths[:k])/rate
                                              for k, t in enumerate(times))) < 1e-7
            rows.append(dict(lauf=path.stem, eingabe=ANTWORTEN[x["satz"]], chunks=len(times),
                             **{k: round(v, 6) for k, v in x.items() if not isinstance(v, list)}))
        print(path.stem, "CPU Dienst, Last, System, RAM max",
              round(100*sum(x["cpu_s"] for x in gruppe)/sum(x["gesamt_s"] for x in gruppe)/d["logisch"], 1),
              round(d["last_prozent"], 1), d["system_prozent"], round(max(x["ram_mib"] for x in gruppe)))
        for g in (gruppe, gruppe[:15], gruppe[15:]):
            print(len(g), "Chunk/Ton/max ms", *(round(1000*mean(x[k] for x in g))
                  for k in ("chunk_s", "ton_s")), round(1000*max(x["ton_s"] for x in g)),
                  "unter 1 s, lückenlos, beides", sum(x["ton_s"] < 1 for x in g),
                  sum(not x["luecken"] for x in g), sum(x["ton_s"] < 1 and not x["luecken"] for x in g),
                  "Lücken, Summe, max je Antwort ms", sum(x["luecken"] for x in g),
                  round(1000*sum(x["unterlauf_s"] for x in g)), round(1000*max(x["unterlauf_s"] for x in g)),
                  "Gesamt, Audio, RTF", *(round(mean(x[k] for x in g), 3) for k in ("gesamt_s", "audio_s")),
                  round(sum(x["gesamt_s"] for x in g)/sum(x["audio_s"] for x in g), 3))
    tabelle("ergebnisse", rows)


if __name__ == "__main__":
    if sys.argv[1:2] == ["whisper"]:
        whisper(Path(sys.argv[2]))
    else:
        zeiten()
        proben()
