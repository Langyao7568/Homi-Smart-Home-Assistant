"""Abnahme aus runde3, mit lokal.ps1 und dem Qwen-Python -I -B -X utf8."""
from pathlib import Path
import json
import re
from statistics import mean
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from basis import (ROOT, ROH, ALT, NEU, R2, TEMP, PEGEL, SAETZE, AUSWAHL, original, nummern,
                   zeilen, lesen, digest, rms, score, rund, ton)


def bestand():
    vorher = ROOT/"vorher.sha256"
    assert digest(vorher) == "fca2fc03e250d636512d9ed11768b04aa77e5a33a5aca8ecdf50d4886fa396b0"
    pfade = [R2/p for p in ("ergebnisse.tsv", "ki-bewertung.csv", "blind/bewertung.csv")]
    nachher = []
    for line, p in zip(vorher.read_text(encoding="utf16").splitlines(), pfade, strict=True):
        sha, name = line.split("  ")
        assert Path(name).resolve() == p and digest(p).upper() == sha, name
        nachher.append(line)
    (ROOT/"nachher.sha256").write_text("\n".join(nachher)+"\n", encoding="utf16")
    assert vorher.read_bytes() == (ROOT/"nachher.sha256").read_bytes()
    print("SHA-256 vorher = nachher für alle drei Vorgaben.")
    for z in json.loads((R2/".laufzeit/mos/vorher.json").read_bytes()):
        assert digest(R2/z["datei"]).upper() == z["sha256"]
    print("Auch der bestehende R2-Prüfbestand einschließlich der WAVs stimmt.")


def dateien():
    for key in ("base","gguf"):
        info = json.loads((TEMP/f"{key}.json").read_bytes())
        for d in info["siblings"]:
            path = ROOT/"modelle"/key/d["rfilename"]
            if key == "gguf" and path.name not in ("qwen-talker-0.6b-base-Q8_0.gguf","qwen-tokenizer-12hz-F32.gguf"):
                continue
            if path.suffix in (".safetensors", ".gguf"):
                assert digest(path) == d["lfs"]["sha256"]
    print("Vier Modellgewichte gegen HF-LFS geprüft.")
    muster = re.compile(rb"hf_[a-zA-Z0-9]{30,}")
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        assert p.name.lower() not in ("token", "stored_tokens", ".netrc", "_netrc"), p
        with p.open("rb") as f:
            rest = b""
            while block := f.read(2**22):
                data = rest+block
                if b"hf_" in data and muster.search(data):
                    raise ValueError("Tokenmuster in Datei", p)
                rest = data[-64:]
    print("Keine Token-Datei und kein HF-Tokenmuster gefunden.")


def pruefen():
    alt = zeilen(R2/"ergebnisse.tsv", "\t")
    ki = {(z["variante"], z["satz"]):z for z in zeilen(R2/"ki-bewertung.csv")}
    daten = zeilen(ROOT/"ergebnisse.tsv", "\t")
    assert list(daten[0])[:len(alt[0])] == list(alt[0])
    erwartet = {(name, i) for name in (*ALT, *NEU) for i in nummern(name)}
    assert len(SAETZE) == 15 and len(daten) == len(erwartet) == 61
    assert {original(v,i) for v,i in erwartet if v in NEU} == set((ROOT/"proben").rglob("*.wav"))
    kopien = {}
    hz, texte, mos = [json.loads((ROH/(s+".json")).read_bytes()) for s in ("median","whisper","mos")]
    for z in daten:
        name, satz = z["variante"], z["satz"]
        i = int(satz[4:])
        erwartet.remove((name,i))
        key = f"{name}-{satz}"
        wav = original(name, i)
        x, sr = lesen(wav)
        assert z["sha256"] == digest(wav) and SAETZE[i] == z["soll"]
        assert sr == int(z["rate_hz"]) and rund(len(x)/sr) == float(z["audio_s"])
        assert rund(score(z["soll"], z["erkannt"])) == float(z["whisper_treffer"])
        assert 120 <= float(z["median_hz"]) <= 1200
        assert all(0 < float(z[k]) < 6 for k in ("utmosv2","nisqa_tts","dnsmos_ovrl"))
        assert 0 < float(z["spannweite_halbtoene"]) < 40
        if name in ALT:
            a, = [a for a in alt if (a["variante"],a["satz"]) == (name,satz)]
            assert a.items() <= z.items()
            b = ki[name, satz].copy()
            kopien[name, i] = R2/"blind"/b.pop("datei")
            b["median_pegel_hz"] = b.pop("median_hz")
            assert b.items() <= z.items()
            start = float(z["erstes_audio_s"])
        else:
            kopien[name, i] = PEGEL/(key+".wav")
            d = json.loads((ROH/(key+".json")).read_bytes())
            assert all(z[k] == str(rund(v)) for k,v in (d|mos[key]).items() if not isinstance(v, list))
            assert z["erkannt"] == texte[z["sha256"]] and float(z["median_hz"]) == rund(hz[key])
            assert d["ram_mib"] > 0 and d["rtf"] == d["gesamt_s"]/d["audio_s"]
            t, n = d["blockzeiten_s"], d["samples"]
            assert len(t) == len(n) == d["chunks"] and min(n)>0 and sum(n)==len(x)
            assert t == sorted(t) and 0 < t[0] == d["erstes_audio_s"] <= t[-1] <= d["gesamt_s"]
            assert d["block1_s"] == n[0]/sr
            start = t[0]
            if name == NEU[0]:
                assert d["geraet"] == "GPU" and d["vram_mib"]>0 and t == [d["gesamt_s"]]
                assert not any(z[k] for k in ("lueckenlos","abstand12_s","zusatzpuffer_s","threads"))
            else:
                assert d["geraet"] == "CPU" and not d["vram_mib"]
                assert d["threads"] == (4 if name.endswith("-4t") else 8)
                assert t[1]-t[0] == d["abstand12_s"]
                puffer = max(t[k]-t[0]-sum(n[:k])/sr for k in range(len(n)))
                assert d["zusatzpuffer_s"] == puffer and d["lueckenlos"] == ("nein" if puffer else "ja")
                start += puffer
        assert int(z["stille_original_ms"]) == ton(x,sr)
        assert float(z["erster_ton_s"]) == rund(start+ton(x,sr)/1000)
        y, rate = lesen(kopien[name,i])
        assert rate == 44100 and abs(rms(y)-10**(-23/20)) < 1e-6 and np.max(np.abs(y)) < 1
        laut = [t for t in range(0,len(y),441) if rms(y[t:t+441]) >= .01]
        dauer = (min(laut[-1]+441,len(y))-laut[0])/44100
        assert int(z["stille_anfang_ms"]) == laut[0]//441*10 and rund(dauer) == float(z["sprechdauer_s"])
        silben = [12,9,22,29,29,4,4,11,10,7,4,8,10,14,2][i]
        assert int(z["silben_soll"]) == silben and rund(silben/dauer) == float(z["silben_pro_s"])
    assert not erwartet
    beste = "qwen06-cpu"
    soll = {ROOT/"vergleich"/f"satz{i:02}-{v}.wav":kopien[v,i] for v in (*ALT,beste) for i in AUSWAHL}
    assert set(soll) == set((ROOT/"vergleich").iterdir()) and len(soll) == 15
    assert all(digest(p) == digest(q) for p,q in soll.items())
    print("61 Zeilen, 30 Altwerte, 31 neue Originale, alle Blockzeiten und 15 Pegelkopien geprüft.", beste)
    return daten


def tabellen(daten):
    for keys in ("erstes_audio_s abstand12_s zusatzpuffer_s erster_ton_s gesamt_s audio_s rtf ram_mib vram_mib",
                 "median_hz spannweite_halbtoene stille_anfang_ms sprechdauer_s silben_pro_s whisper_treffer utmosv2 nisqa_tts dnsmos_ovrl"):
        print(keys)
        for v in (*ALT,*NEU):
            for ab in (0,5):
                g = [z for z in daten if z["variante"]==v and int(z["satz"][4:])>=ab]
                if not g:
                    continue
                felder = [v, f"{ab}–14" if len(g)>1 else "3"]
                for k in keys.split():
                    werte = [float(z[k]) for z in g if z[k]]
                    n = 1 if k.endswith(("_hz","_mib","_ms")) else 2 if k in ("spannweite_halbtoene","silben_pro_s") else 3
                    felder.append(f"{mean(werte):.{n}f}".replace(".",",") if werte else "–")
                print("| "+" | ".join(felder)+" |")


def praxis(daten):
    import parselmouth
    gruppe = [z for z in daten if z["variante"] == "qwen06-cpu"]
    for vorlauf in (.26, .30):
        assert all(float(z["zusatzpuffer_s"]) <= vorlauf for z in gruppe)
        zeiten = [float(z["erstes_audio_s"])+vorlauf+int(z["stille_original_ms"])/1000 for z in gruppe]
        print("Fester Vorlauf", vorlauf, "Mittel", mean(zeiten), "Maximum", max(zeiten),
              "unter 1 s", sum(t < 1 for t in zeiten))
    for v in (*ALT, *NEU[:2]):
        for i in [5, 6]:
            x, sr = lesen(original(v,i))
            f = parselmouth.Sound(x.astype(float), sampling_frequency=sr).to_pitch_ac(
                time_step=.01, pitch_floor=120, pitch_ceiling=1200).selected_array["frequency"]
            print(v, i, "F0 nach stimmhaften Fünfteln", [round(float(np.median(t))) for t in np.array_split(f[f>0],5)])


if __name__ == "__main__":
    bestand()
    daten = pruefen()
    tabellen(daten)
    praxis(daten)
    dateien()
