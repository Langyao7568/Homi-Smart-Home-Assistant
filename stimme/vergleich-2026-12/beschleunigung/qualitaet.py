"""Stufe-2-Auswertung. Transkript nur bei identischem WAV-Hash wiederverwenden."""
import argparse
import csv
import difflib
import hashlib
import json
from pathlib import Path
import re
from statistics import mean
import subprocess
import sys
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent
TEMP = ROOT/".laufzeit"
AUSWAHL = (0, 3, 6, 7, 14, 16)
PROBEN = tuple(sorted((*AUSWAHL, 2)))  # Nur Antwort 2 löst die Kommatrennung aus.
KLANG = ("q4", "q5", "q6", "codec", "ref3", "komma")
KURZTEST = KLANG + ("pipeline", "kombi2")
BOX_KLANG = ("q4-nativ", "q5-nativ")  # Aufnahmen aus der Box-Reihe, 8 Kerne, Wiederholung 1
WHISPER_JSON = TEMP/"whisper.json"


def lesen(wav):
    with wave.open(str(wav), "rb") as f:
        assert (f.getnchannels(), f.getsampwidth()) == (1, 2)
        return np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(np.float32)/32768, f.getframerate()


def pegel(x, sr):
    import soxr
    y = soxr.resample(x, sr, 44100, quality="HQ").astype(float)
    y *= 10**(-23/20) / np.sqrt(np.mean(y*y))
    assert np.max(np.abs(y)) < 1
    z = np.rint(y*32768).astype("<i2")
    assert abs(20*np.log10(np.sqrt(np.mean((z.astype(float)/32768)**2)))+23) < .001
    return z


def f0(x, rate):
    import parselmouth
    pitch = parselmouth.Sound(x.astype(float), sampling_frequency=rate).to_pitch_ac(
        time_step=.01, pitch_floor=120, pitch_ceiling=1200)
    f = pitch.selected_array["frequency"]
    return f[f > 0]


def norm(s):
    return re.sub(r"[^\wäöüß ]", " ", s.lower()).split()


def whisper():
    from faster_whisper import WhisperModel

    sys.path.insert(0, str(ROOT.parent/"runde2/skripte"))
    from start import WHISPER as modell
    assert (modell/"model.bin").is_file()
    model = WhisperModel(str(modell), device="cpu", compute_type="int8",
                         cpu_threads=4, num_workers=1, local_files_only=True)
    texte = json.loads(WHISPER_JSON.read_bytes())
    for sha, relpath in json.loads((TEMP/"offen.json").read_bytes()).items():
        wav = ROOT/relpath
        assert hashlib.sha256(wav.read_bytes()).hexdigest() == sha
        x, sr = lesen(wav)
        y = np.interp(np.arange(0, len(x), sr/16000), np.arange(len(x)), x).astype(np.float32)
        seg, _ = model.transcribe(y, language="de", beam_size=1)
        texte[sha] = " ".join(s.text.strip() for s in seg)
        WHISPER_JSON.write_text(json.dumps(texte, ensure_ascii=False), encoding="utf8")


def quellen(proben=False, rampe_nativ=False, box=False):
    from prototyp import RAMPE_NATIV

    # Alle unterschiedlichen Signale je Variante und Text prüfen. Dazu immer die Basis.
    basis = TEMP/"basis-4-last-1" if rampe_nativ or box else ROOT.parent/"cpu-allein/.laufzeit/qwen06-4-last-1"
    for i in (PROBEN if proben or rampe_nativ or box else range(18)):
        yield "Basis", i, basis/f"satz{i:02}.wav"
    if box:
        for name in BOX_KLANG:
            for i in PROBEN:
                yield name, i, TEMP/f"{name}-8-8k-1"/f"satz{i:02}.wav"
        return
    if proben or rampe_nativ:
        for name in (RAMPE_NATIV if rampe_nativ else KURZTEST):
            for i in PROBEN:
                yield name, i, TEMP/"hoerprobe"/name/f"satz{i:02}.wav"
        return
    for file in sorted((ROOT/"messdaten").glob("*.json")):
        if file.stem.startswith("belastet-"):
            continue
        data = json.loads(file.read_bytes())
        for row in data["messungen"]:
            i = row["satz"]
            yield data["engine"], i, TEMP/file.stem/f"satz{i:02}.wav"


def auswerten(beste, interpreter, proben=False, rampe_nativ=False, box=False):
    from messen import ANTWORTEN, server
    from profil import tabelle
    from prototyp import RAMPE_NATIV
    from ruhe import warten

    proben = proben or rampe_nativ or box
    titel = "klang-rampe-nativ" if rampe_nativ else "klang-box" if box else "kurztest"
    if box:
        labels = {name: f"{j}-{name.lower()}" for j, name in enumerate(("Basis", *BOX_KLANG), 1)}
    elif rampe_nativ:
        labels = {name: f"{j}-{name.lower()}" for j, name in enumerate(("Basis", *RAMPE_NATIV), 1)}
    elif proben:
        labels = {name: name for name in KLANG}
    else:
        labels = {"Basis": "Basis"}
        if beste and beste != "Basis":
            labels[beste] = "Beste-"+beste
    texte = json.loads(WHISPER_JSON.read_bytes()) if WHISPER_JSON.exists() else {}
    with (ROOT.parent/"stufe2/sprache.tsv").open(encoding="utf-8-sig") as file:
        alt = {x["sha256"]: x for x in csv.DictReader(file, delimiter="\t") if x["variante"] == "qwen06-empfohlen"}
    texte.update({k: v["erkannt"] for k, v in alt.items()})
    quellen_map = {}
    offen = {}
    basis_pcm = {}
    pcm = {}
    for name, i, wav in quellen(proben, rampe_nativ, box):
        sha = hashlib.sha256(wav.read_bytes()).hexdigest()
        if sha not in pcm:
            with wave.open(str(wav), "rb") as f:
                assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, 24000)
                pcm[sha] = hashlib.sha256(f.readframes(f.getnframes())).digest()
        if name == "Basis":
            basis_pcm[i] = pcm[sha]
        quellen_map.setdefault((name, i, sha), wav)
        if sha not in texte:
            offen[sha] = str(wav.relative_to(ROOT))
    if offen:
        if not interpreter:
            raise ValueError("Für neue Aufnahmen --python mit Whisper-Interpreter angeben")
        WHISPER_JSON.write_text(json.dumps(texte), encoding="utf8")
        (TEMP/"offen.json").write_text(json.dumps(offen), encoding="utf8")
        if not proben:
            warten("Whisper")
        subprocess.run([interpreter, "-B", "-X", "utf8", __file__, "--whisper"], check=True,
                       creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        texte = json.loads(WHISPER_JSON.read_bytes())
    rows, audio, werte = [], {}, {}
    if beste:
        assert beste in {n for n, _, _ in quellen_map}
    for (name, i, sha), wav in quellen_map.items():
        if sha not in werte:
            x, sr = lesen(wav)
            z = pegel(x, sr)
            p10, p90 = np.percentile(f0(z.astype(float)/32768, 44100), [10, 90])
            werte[sha] = round(float(np.median(f0(x, sr))), 3), round(float(12*np.log2(p90/p10)), 4)
        median, spanne = werte[sha]
        soll = " ".join(server.take_sentences(ANTWORTEN[i], final=True)[0])
        ratio = difflib.SequenceMatcher(None, norm(soll), norm(texte[sha])).ratio()
        if name == "Basis":
            assert (median, spanne, round(ratio, 6)) == tuple(float(alt[sha][k]) for k in ("median_hz","spanne_ht","whisper"))
        rows.append(dict(variante=name, satz=i, median_hz=median, spanne_ht=spanne,
                         whisper=round(ratio, 6), pcm_gleich=int(pcm[sha] == basis_pcm[i]),
                         soll=soll, erkannt=texte[sha], sha256=sha))
        if i in AUSWAHL and name in labels:
            audio.setdefault((name, i), wav)
    tabelle(titel+"-sprache" if proben else "sprache", rows)
    gruppen = []
    for name in sorted(set(r["variante"] for r in rows)):
        auswahl = [("proben", PROBEN)] if proben else [
            ("kurz", range(15)), ("lang", range(15,18)), ("alle", range(18))]
        for gruppe, indices in auswahl:
            teil = [r for r in rows if r["variante"] == name and r["satz"] in indices]
            assert set(r["satz"] for r in teil) == set(indices)
            gruppen.append(dict(variante=name, gruppe=gruppe, signale=len(teil),
                                pcm_gleich=sum(x["pcm_gleich"] for x in teil),
                                volltreffer=sum(x["whisper"] == 1 for x in teil),
                                **{k: round(mean(mean(x[k] for x in teil if x["satz"] == i)
                                                 for i in indices), 5) for k in ("whisper","median_hz","spanne_ht")}))
    tabelle(titel if proben else "qualitaet", gruppen)
    ziel = ROOT/"vergleich"
    if rampe_nativ:
        ziel /= "rampe-nativ"
    if box:
        ziel /= "box"
    ziel.mkdir(exist_ok=True, parents=True)
    for (name, i), wav in audio.items():
        z = pegel(*lesen(wav))
        label = labels[name]
        with wave.open(str(ziel/f"satz{i:02}-{label}.wav"), "wb") as w:
            w.setparams((1, 2, 44100, 0, "NONE", "NONE"))
            w.writeframes(z.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modus = parser.add_mutually_exclusive_group()
    modus.add_argument("--whisper", action="store_true")
    modus.add_argument("--proben", action="store_true", help="Nur ungetaktete Hörproben, ohne Lastprüfung")
    modus.add_argument("--rampe-nativ", action="store_true", help="Native Rampen mit archivierter Basis vergleichen")
    modus.add_argument("--box", action="store_true", help="q4/q5 nativ aus der Box-Reihe mit der Basis vergleichen")
    parser.add_argument("--beste")
    parser.add_argument("--python")
    args = parser.parse_args()
    if args.whisper:
        whisper()
    else:
        if args.proben or args.rampe_nativ or args.box:
            import psutil
            psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        auswerten(args.beste, args.python, args.proben, args.rampe_nativ, args.box)
