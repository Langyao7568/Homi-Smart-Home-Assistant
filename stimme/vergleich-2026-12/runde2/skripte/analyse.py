"""Tonhöhe, Whisper, Lautheitsabgleich, Validierung und Berichtstabellen."""
import csv
import difflib
import hashlib
import json
from pathlib import Path
import re
import secrets
from statistics import mean
import string
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from start import (alt, ROOT, ROH, PROBEN, SAETZE, REF2, QWEN, ZONOS, VARIANTEN,
                   WHISPER, BLIND, LACI, lesen, schreiben, lokal)
from auswertung import norm

TEST = ROOT / "blind"
KEY = ROOT / "aufloesung.csv"
BEW = TEST / "bewertung.csv"
SPALTEN = ["datei", "natuerlich 1-5", "klingt_nach_homi 1-5", "betonung 1-5", "fehler"]
TSV = ROOT / "ergebnisse.tsv"


def reihe():
    for name in VARIANTEN:
        for i in ([3] if name.endswith("-4t") else range(15)):
            key = f"{name}-satz{i}"
            daten = json.loads((ROH / (key+".json")).read_text(encoding="utf8"))
            x, sr = lesen(PROBEN / (key+".wav"))
            assert sr == daten["rate_hz"] and len(x)/sr == daten["audio_s"]
            assert daten["variante"] == name and daten["satz"] == f"satz{i}"
            yield key, daten, x, sr, SAETZE[i]


def median():
    import numpy as np
    import parselmouth

    def f0(x, sr):
        pitch = parselmouth.Sound(x.astype(np.float64), sampling_frequency=sr).to_pitch_ac(
            time_step=.01, pitch_floor=120, pitch_ceiling=1200)
        f = pitch.selected_array["frequency"]
        return float(np.median(f[f > 0])) if (f > 0).any() else ""

    werte = {key: f0(x, sr) for key, _, x, sr, _ in reihe()}
    for ref in (alt.REF, REF2):
        x, sr = lesen(alt.KORPUS / "wav" / (ref+".wav"))
        werte[ref] = f0(x, sr)
        print(ref, len(x)/sr, werte[ref])
    (ROH / "median.json").write_text(json.dumps(werte, indent=2), encoding="utf8")


def score(soll, erkannt):
    return difflib.SequenceMatcher(None, norm(soll), norm(erkannt)).ratio()


def rund(wert):
    return round(wert, 6) if isinstance(wert, float) else wert


def whisper():
    import numpy as np
    from faster_whisper import WhisperModel
    modell = WhisperModel(str(WHISPER), device="cpu", compute_type="int8",
                          cpu_threads=16, local_files_only=True)
    hz = json.loads((ROH / "median.json").read_text(encoding="utf8"))
    cache = ROH / "whisper.json"
    texte = json.loads(cache.read_text(encoding="utf8")) if cache.exists() else {}
    zeilen = []
    for key, d, x, sr, soll in reihe():
        digest = hashlib.sha256((PROBEN/(key+".wav")).read_bytes()).hexdigest()
        if digest not in texte:
            y = np.interp(np.arange(0, len(x), sr/16000), np.arange(len(x)), x).astype(np.float32)
            segmente, _ = modell.transcribe(y, language="de", beam_size=1)
            texte[digest] = " ".join(s.text.strip() for s in segmente)
            cache.write_text(json.dumps(texte, ensure_ascii=False, indent=2), encoding="utf8")
        erkannt = texte[digest]
        d.update(median_hz=hz[key], whisper_treffer=score(soll, erkannt), soll=soll, erkannt=erkannt)
        d["sha256"] = digest
        print(key, rund(d["whisper_treffer"]), erkannt, flush=True)
        zeilen.append({k: rund(v) for k, v in d.items() if not isinstance(v, list)})
    with TSV.open("w", encoding="utf8", newline="") as out:
        tsv = csv.DictWriter(out, fieldnames=zeilen[0].keys(), delimiter="\t", lineterminator="\n")
        tsv.writeheader()
        tsv.writerows(zeilen)


def rms(x):
    import numpy as np
    return np.sqrt(np.mean(x.astype(np.float64)**2))


def normiert():
    import numpy as np
    import soxr
    alle = {}
    for name in BLIND:
        for i in range(15):
            x, sr = lesen(PROBEN / f"{name}-satz{i}.wav")
            if sr != 44100:
                x = soxr.resample(x, sr, 44100, quality="HQ")
            alle[name, i] = x.astype(np.float64) / rms(x)
    ziel = min(10**(-23/20), .97/max(np.max(np.abs(x)) for x in alle.values()))
    print("Zielpegel", 20*np.log10(ziel), "dBFS RMS")
    return {k: v*ziel for k, v in alle.items()}


def blind():
    TEST.mkdir(exist_ok=True)
    if BEW.exists():
        with BEW.open(encoding="utf-8-sig", newline="") as f:
            if any(any(z[1:]) for z in list(csv.reader(f))[1:]):
                raise ValueError("Bewertungen vorhanden. Vor Neulauf Blindtest und Schlüssel sichern.")
    if KEY.exists():
        with KEY.open(encoding="utf-8-sig", newline="") as f:
            # Auch mit dem ursprünglichen Schlüssel bleiben alle Dateinamen erhalten.
            wechsel = {"zonos3-cpu": "zonos3-laci"}
            namen = {(wechsel.get(z["variante"], z["variante"]), int(z["datei"][4:6])): z["datei"]
                     for z in csv.DictReader(f)}
        assert set(namen) == {(v, i) for v in BLIND for i in range(15)}
        assert all(re.fullmatch(r"satz\d\d-[a-z]{4}\.wav", n) for n in namen.values())
    else:
        namen = {}
        codes = set()
        for i in range(15):
            for v in BLIND:
                while True:
                    code = "".join(secrets.choice(string.ascii_lowercase) for _ in range(4))
                    if code not in codes:
                        break
                codes.add(code)
                namen[v, i] = f"satz{i:02}-{code}.wav"
    audio = normiert()
    with KEY.open("w", encoding="utf8", newline="") as k, BEW.open("w", encoding="utf8", newline="") as b:
        key, bew = csv.writer(k), csv.writer(b)
        key.writerow(["datei", "variante"])
        bew.writerow(SPALTEN)
        for (v, i), datei in sorted(namen.items(), key=lambda item: item[1]):
            schreiben(TEST / datei, audio[v, i], 44100)
            key.writerow([datei, v])
            bew.writerow([datei, "", "", "", ""])


def pruefen():
    import numpy as np
    assert len(SAETZE) == 15 and alt.SAETZE == SAETZE[:5]
    assert alt.referenz() == "Hersteller sollten verpflichtet werden, für Geräte, die am Internet hängen, jahrelang Sicherheitsupdates bereitzustellen."
    hz = json.loads((ROH / "median.json").read_text(encoding="utf8"))
    for ref in (alt.REF, REF2):
        assert 120 <= hz[ref] <= 1200
        assert any(l.startswith(ref+"\t1.000\t") for l in (alt.KORPUS/"whisper.tsv").read_text(encoding="utf8").splitlines())
    clip, sr = lesen(alt.KORPUS / "wav" / (REF2+".wav"))
    assert 5 <= len(clip)/sr <= 9
    transkript = next(l.split("\t", 2)[2] for l in (alt.KORPUS/"whisper.tsv").read_text(encoding="utf8").splitlines()
                      if l.startswith(REF2+"\t"))
    assert transkript.endswith(("?", "!")) and not set(norm(transkript)) & set(norm(" ".join(SAETZE)))
    with TSV.open(encoding="utf8", newline="") as f:
        zeilen = list(csv.DictReader(f, delimiter="\t"))
    wavs = {p.stem for p in PROBEN.glob("*.wav")}
    tonbeginn = {}
    for z, (key, d, x, sr, soll) in zip(zeilen, reihe(), strict=True):
        wavs.remove(key)
        for k, v in d.items():
            if not isinstance(v, list):
                assert z[k] == str(rund(v)), (key, k)
        assert z["soll"] == soll and float(z["whisper_treffer"]) == rund(score(soll, z["erkannt"]))
        assert z["sha256"] == hashlib.sha256((PROBEN/(key+".wav")).read_bytes()).hexdigest()
        assert float(z["median_hz"]) == rund(hz[key]) and 120 <= hz[key] <= 1200
        assert d["rtf"] == d["gesamt_s"]/d["audio_s"]
        t, n = d["blockzeiten_s"], d["samples"]
        assert 0 < t[0] == d["erstes_audio_s"] <= t[-1] <= d["gesamt_s"]
        assert t == sorted(t) and len(t) == len(n) == d["chunks"] and sum(n) == len(x)
        assert min(n) > 0 and d["block1_s"] == n[0]/sr
        assert (d["variante"] == QWEN) == bool(d["vram_mib"])
        if d["quelle"] == "Runde 1":
            assert (PROBEN/(key+".wav")).read_bytes() == (alt.PROBEN/(key+".wav")).read_bytes()
        else:
            assert d["ram_mib"] > 0
        if d["variante"] in ZONOS:
            assert len(t) > 1 or d["variante"] in LACI
            assert d["abstand12_s"] == (t[1]-t[0] if len(t) > 1 else "")
            puffer = max(t[k]-t[0]-sum(n[:k])/sr for k in range(len(t)))
            assert puffer == d["zusatzpuffer_s"] and (puffer == 0) == (d["lueckenlos"] == "ja")
            # Erstes 10-ms-Fenster ab −40 dBFS RMS bei lückenloser Wiedergabe.
            assert sr == 44100
            fenster = x[:len(x)//441*441].reshape(-1, 441)
            beginn = np.flatnonzero(np.mean(fenster**2, axis=1) >= 1e-4)[0]
            tonbeginn[d["variante"], d["satz"]] = (t[0] + puffer) * 1000 + beginn * 10
        else:
            assert t == [d["gesamt_s"]]
    assert not wavs and len(zeilen) == 121
    audio = normiert()
    with KEY.open(encoding="utf8", newline="") as f:
        mapping = list(csv.DictReader(f))
    with BEW.open(encoding="utf8", newline="") as f:
        bew = list(csv.reader(f))
    assert bew[0] == SPALTEN and [r[0] for r in bew[1:]] == [r["datei"] for r in mapping]
    assert len({r["datei"][7:11] for r in mapping}) == 45
    assert {p.name for p in TEST.iterdir()} == {r["datei"] for r in mapping} | {BEW.name}
    for r in mapping:
        datei = r["datei"]
        assert re.fullmatch(r"satz\d\d-[a-z]{4}\.wav", datei)
        x, sr = lesen(TEST/datei)
        soll = audio.pop((r["variante"], int(datei[4:6])))
        assert sr == 44100 and np.max(np.abs(soll-x)) <= .5/32768
        assert abs(rms(x)-rms(soll)) < 1e-6 and np.max(np.abs(x)) < .98
    assert not audio and len(mapping) == 45
    print("Geprüft", len(zeilen), "Messwerte und WAVs,", len(mapping), "Blindproben")
    for vorher, nachher in zip(("zonos3-cpu", "zonos3-ref2"), LACI, strict=True):
        a, b = [np.array([tonbeginn[v, f"satz{i}"] for i in range(15)]) for v in (vorher, nachher)]
        print(nachher, f"ab −40 dBFS RMS: {a.mean():.1f} → {b.mean():.1f} ms, später bei {sum(b > a)}/15")
    for v in VARIANTEN:
        for a,b in [(0,4),(5,14)]:
            g = [z for z in zeilen if z["variante"] == v and a <= int(z["satz"][4:]) <= b]
            if not g:
                continue
            felder = [v, f"{a}–{b}" if len(g)>1 else "3", str(len(g))]
            for k in ("erstes_audio_s","abstand12_s","gesamt_s","audio_s","rtf","ram_mib","vram_mib","median_hz","whisper_treffer"):
                w = [float(z[k]) for z in g if z[k]]
                stellen = 1 if k.endswith(("_mib","_hz")) else 3
                felder.append(f"{mean(w):.{stellen}f}".replace(".",",") if w else "–")
            felder.append(str(sum(z["lueckenlos"]=="ja" for z in g)) if v in ZONOS else "–")
            print("| " + " | ".join(felder) + " |")


if __name__ == "__main__":
    lokal(sys.argv[1])
    {"median": median, "whisper": whisper, "blind": blind, "pruefen": pruefen}[sys.argv[1]]()
