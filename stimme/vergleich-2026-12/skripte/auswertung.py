"""Auswertung der gespeicherten PCM-Dateien in den beiden lokalen Umgebungen."""
import csv
import difflib
import json
from pathlib import Path
import re
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vergleich import lokal, PROBEN, ROH, ROOT, SAETZE, VARIANTEN, WHISPER


def norm(text):
    return re.sub(r"[^\wäöüß ]", " ", text.lower()).split()


def proben():
    import numpy as np
    for name in VARIANTEN:
        for i in ([1, 3] if name == "cosyvoice3-cpu" else range(5)):
            key = f"{name}-satz{i}"
            daten = json.loads((ROH / (key + ".json")).read_text(encoding="utf-8"))
            with wave.open(str(PROBEN / (key + ".wav"))) as w:
                assert w.getnchannels() == 1 and w.getsampwidth() == 2
                sr = w.getframerate()
                x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
            assert sr == daten["rate_hz"] and len(x) / sr == daten["audio_s"]
            assert np.std(x) > 0.0001 and daten["rtf"] == daten["gesamt_s"] / daten["audio_s"]
            assert 0 < daten["erstes_audio_s"] <= daten["gesamt_s"]
            assert (daten["geraet"] == "GPU") == bool(daten["vram_mib"])
            assert daten["variante"] == name and daten["satz"] == f"satz{i}"
            yield key, daten, x, sr, SAETZE[i]


def tonhoehen():
    import numpy as np
    import parselmouth
    werte = {}
    for key, _, x, sr, _ in proben():
        pitch = parselmouth.Sound(x.astype(np.float64), sampling_frequency=sr).to_pitch_ac(
            time_step=0.01, pitch_floor=120, pitch_ceiling=1200)
        f = pitch.selected_array["frequency"]
        hz = float(np.median(f[f > 0]))
        assert 120 <= hz <= 1200
        werte[key] = hz
        print(key, round(hz, 1))
    (ROH / "median.json").write_text(json.dumps(werte, indent=2), encoding="utf-8")


def whisper():
    import numpy as np
    from faster_whisper import WhisperModel
    assert all((WHISPER / f).is_file() for f in ("model.bin", "tokenizer.json", "config.json"))
    modell = WhisperModel(str(WHISPER), device="cpu", compute_type="int8",
                          cpu_threads=16, local_files_only=True)
    median = json.loads((ROH / "median.json").read_text(encoding="utf-8"))
    zeilen = []
    for key, daten, x, sr, soll in proben():
        y = np.interp(np.arange(0, len(x), sr / 16000), np.arange(len(x)), x).astype(np.float32)
        segmente, _ = modell.transcribe(y, language="de", beam_size=1)
        erkannt = " ".join(s.text.strip() for s in segmente)
        treffer = difflib.SequenceMatcher(None, norm(soll), norm(erkannt)).ratio()
        daten.update(median_hz=median[key], whisper_treffer=treffer, soll=soll, erkannt=erkannt)
        print(key, round(treffer, 3), erkannt, flush=True)
        zeilen.append({k: round(v, 6) if isinstance(v, float) else v for k, v in daten.items()})
    with (ROOT / "ergebnisse.tsv").open("w", encoding="utf-8", newline="") as out:
        tsv = csv.DictWriter(out, fieldnames=zeilen[0].keys(), delimiter="\t", lineterminator="\n")
        tsv.writeheader()
        tsv.writerows(zeilen)


if __name__ == "__main__":
    lokal()
    {"median": tonhoehen, "whisper": whisper}[sys.argv[1]]()
