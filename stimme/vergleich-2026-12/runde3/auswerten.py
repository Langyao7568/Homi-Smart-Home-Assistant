"""Lokales Whisper, Pegelkopien, MOS und Zusammenführung mit Runde 2."""
from pathlib import Path
import sys
import csv
import json
import os
import shutil
import types

sys.path.insert(0, str(Path(__file__).resolve().parent))
from basis import (ROOT, TEMP, R2, ROH, ALT, NEU, PEGEL, AUSWAHL, WHISPER, SAETZE, nummern,
                   original, lesen, schreiben, speichern, zeilen, score, digest, rms, rund, ton)


def proben():
    for name in NEU:
        for i in nummern(name):
            yield name, i, f"{name}-satz{i}", original(name, i)


def transkripte():
    import numpy as np
    from faster_whisper import WhisperModel
    modell = WhisperModel(str(WHISPER), device="cpu", compute_type="int8",
                          cpu_threads=16, local_files_only=True)
    texte = {}
    for _, i, key, wav in proben():
        x, sr = lesen(wav)
        y = np.interp(np.arange(0, len(x), sr/16000), np.arange(len(x)), x).astype(np.float32)
        seg, _ = modell.transcribe(y, language="de", beam_size=1)
        text = " ".join(s.text.strip() for s in seg)
        texte[digest(wav)] = text
        print(key, rund(score(SAETZE[i], text)), text)
    speichern(ROH/"whisper.json", texte)


def pegel():
    import numpy as np
    import soxr
    import parselmouth
    PEGEL.mkdir(exist_ok=True)
    hz = {}
    for _, i, key, wav in proben():
        x, sr = lesen(wav)
        pitch = parselmouth.Sound(x.astype(float), sampling_frequency=sr).to_pitch_ac(
            time_step=.01, pitch_floor=120, pitch_ceiling=1200)
        f = pitch.selected_array["frequency"]
        hz[key] = float(np.median(f[f > 0]))
        y = soxr.resample(x, sr, 44100, quality="HQ")
        y = y.astype(float)/rms(y)*10**(-23/20)
        assert np.max(np.abs(y)) < 1, (key, np.max(np.abs(y)))
        schreiben(PEGEL/(key+".wav"), y, 44100)
    speichern(ROH/"median.json", hz)


def mos():
    # Das originale lokal.py würde alle Cachepfade nach Runde 2 umbiegen.
    # Nur die von utmos und bewerten importierten Namen bereitstellen.
    os.environ.update(OMP_NUM_THREADS="6", MKL_NUM_THREADS="6", OPENBLAS_NUM_THREADS="1",
                      MPLBACKEND="Agg", TORCH_FORCE_WEIGHTS_ONLY_LOAD="1")
    pfad = R2/".laufzeit/mos"
    lokal = types.ModuleType("lokal")
    lokal.BASIS, lokal.BLIND, lokal.ROOT = pfad, PEGEL, ROOT
    lokal.AUSGABE, lokal.VARIANTEN, lokal.zeilen = None, NEU, zeilen

    def pruefsumme(p, soll):
        assert digest(p) == soll
        return p

    def signal(p):
        x, sr = lesen(p)
        assert sr == 44100 and abs(rms(x)-10**(-23/20)) < 1e-6
        return x

    lokal.pruefsumme, lokal.lesen = pruefsumme, signal
    sys.modules["lokal"] = lokal
    sys.path[:0] = [str(pfad), str(pfad/"ut"), str(pfad/"nis")]
    if sys.argv[1] == "utmos":
        import utmos
        utmos.torch.set_num_interop_threads(1)
        modell = utmos.laden()
        daten = {}
        for _, _, key, _ in proben():
            daten[key] = utmos.bewerten(modell, PEGEL/(key+".wav"))
            print(key, daten[key])
        speichern(ROH/"utmos.json", daten)
    else:
        import bewerten as b
        nis = b.nisqa()
        dns = b.dns_session()
        ut = json.loads((ROH/"utmos.json").read_bytes())
        daten = {}
        for _, i, key, _ in proben():
            name = key+".wav"
            x = signal(PEGEL/name)
            werte = b.merkmale(x, sum(map(int, b.SILBEN[i])))
            werte["median_pegel_hz"] = werte.pop("median_hz")
            werte.update(utmosv2=ut[key], nisqa_tts=float(nis[name]), dnsmos_ovrl=b.dnsmos(dns, x))
            daten[key] = werte
            print(key, werte["nisqa_tts"], werte["dnsmos_ovrl"])
        speichern(ROH/"mos.json", daten)


def zusammen():
    alt = zeilen(R2/"ergebnisse.tsv", "\t")
    ki = {(z["variante"], z["satz"]):z for z in zeilen(R2/"ki-bewertung.csv")}
    hz, texte, werte = [json.loads((ROH/(s+".json")).read_bytes()) for s in ("median","whisper","mos")]
    alle = []
    kopien = {}
    for name in (*ALT, *NEU):
        for i in nummern(name):
            satz = f"satz{i}"
            key = f"{name}-{satz}"
            wav = original(name, i)
            x, sr = lesen(wav)
            if name in ALT:
                d, = [z.copy() for z in alt if (z["variante"], z["satz"]) == (name, satz)]
                a = ki[name, satz]
                kopien[name, i] = R2/"blind"/a["datei"]
                d.update({k:v for k,v in a.items() if k != "datei" and k not in d})
                d["median_pegel_hz"] = a["median_hz"]
            else:
                d = json.loads((ROH/(key+".json")).read_bytes())
                kopien[name, i] = PEGEL/(key+".wav")
                sha = digest(wav)
                d.update(median_hz=hz[key], whisper_treffer=score(SAETZE[i], texte[sha]),
                         soll=SAETZE[i], erkannt=texte[sha], sha256=sha, **werte[key])
            assert digest(wav) == d["sha256"]
            d["stille_original_ms"] = ton(x, sr)
            d["erster_ton_s"] = float(d["erstes_audio_s"])+float(d["zusatzpuffer_s"] or 0)+d["stille_original_ms"]/1000
            alle.append({k:rund(v) for k,v in d.items() if not isinstance(v, list)})
    with (ROOT/"ergebnisse.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=alle[0].keys(), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(alle)

    # Auswahl nach Sichtung der Transkripte, Latenzen und F0-Spannen, siehe LIESMICH.
    beste = "qwen06-cpu"
    print("Hörvergleich", beste)
    (ROOT/"vergleich").mkdir(exist_ok=True)
    for name in (*ALT, beste):
        for i in AUSWAHL:
            shutil.copyfile(kopien[name, i], ROOT/"vergleich"/f"satz{i:02}-{name}.wav")


if __name__ == "__main__":
    {"whisper": transkripte, "pegel": pegel, "utmos": mos, "mos": mos, "tabelle": zusammen}[sys.argv[1]]()
