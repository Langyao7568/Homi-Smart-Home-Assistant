"""Integrität der Messreihe prüfen und Mittelwerte als Markdown ausgeben."""
import csv
import difflib
import json
from pathlib import Path
from statistics import mean
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parent))
from auswertung import norm
from vergleich import (KORPUS, PROBEN, REF, ROH, ROOT, SAETZE, VARIANTEN,
                       WAV, referenz)


def pruefen():
    assert len(SAETZE) == 5
    assert SAETZE[:4] == (KORPUS.parent / "vergleich.txt").read_text(encoding="utf-8").splitlines()
    with wave.open(str(WAV)) as w:
        assert 6 <= w.getnframes() / w.getframerate() <= 10
    assert not set(norm(referenz())).intersection(norm(" ".join(SAETZE)))
    assert any(z.startswith(REF + "\t1.000\t") for z in
               (KORPUS / "whisper.tsv").read_text(encoding="utf-8").splitlines())

    with (ROOT / "ergebnisse.tsv").open(encoding="utf-8", newline="") as f:
        zeilen = list(csv.DictReader(f, delimiter="\t"))
    erwartet = {f"{v}-satz{i}" for v in VARIANTEN
                for i in ([1, 3] if v == "cosyvoice3-cpu" else range(5))}
    assert len(zeilen) == len(erwartet) == 27
    assert erwartet == {p.stem for p in PROBEN.glob("*.wav")}
    for z in zeilen:
        key = z["variante"] + "-" + z["satz"]
        erwartet.remove(key)
        roh = json.loads((ROH / (key + ".json")).read_text(encoding="utf-8"))
        for k, v in roh.items():
            assert z[k] == str(round(v, 6) if isinstance(v, float) else v)
        with wave.open(str(PROBEN / (key + ".wav"))) as w:
            assert w.getsampwidth() == 2 and w.getnchannels() == 1
            assert w.getframerate() == int(z["rate_hz"])
            assert len(w.readframes(w.getnframes())) == 2 * w.getnframes()
            assert round(w.getnframes() / w.getframerate(), 6) == float(z["audio_s"])
        assert z["soll"] == SAETZE[int(z["satz"][-1])]
        score = difflib.SequenceMatcher(None, norm(z["soll"]), norm(z["erkannt"])).ratio()
        assert float(z["whisper_treffer"]) == round(score, 6)
        assert 120 <= float(z["median_hz"]) <= 1200
        if z["variante"] != "cosyvoice3-stream":
            assert z["erstes_audio_s"] == z["gesamt_s"]
    assert not erwartet
    return zeilen


def tabelle(zeilen):
    for name in VARIANTEN:
        gruppe = [z for z in zeilen if z["variante"] == name]
        spalten = [name, gruppe[0]["geraet"], str(len(gruppe))]
        for feld, stellen in (("erstes_audio_s", 3), ("gesamt_s", 3), ("audio_s", 3),
                              ("rtf", 3), ("vram_mib", 1), ("median_hz", 1),
                              ("whisper_treffer", 3)):
            werte = [float(z[feld]) for z in gruppe if z[feld]]
            spalten.append(f"{mean(werte):.{stellen}f}".replace(".", ",") if werte else "–")
        print("| " + " | ".join(spalten) + " |")


if __name__ == "__main__":
    tabelle(pruefen())
