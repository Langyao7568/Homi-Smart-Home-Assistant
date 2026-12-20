"""Abnahme und Fehlstartbericht mit synthetischen Ergebnissen."""

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aktivierungswort.v8 import abnahme_v8 as abnahme
from aktivierungswort.v8 import fehlstarts_v7 as analyse

v6 = abnahme.v6


def dauer(bis, n=1, stunden=1.0):
    return v6.Dauerergebnis(1, stunden, tuple(n if c < bis else 0 for c in v6.CUTOFFS))


def test_dinner_absolut_null_nachrichten_relativ_zu_v6_097():
    alt = {"nachrichten": dauer(0.98), "dinner": dauer(1.0, 3)}
    neu = {"nachrichten": dauer(1.0, 2, 2.0), "dinner": dauer(0.8)}
    assert abnahme.waehle_cutoff(alt, neu) == 0.80
    neu["dinner"] = dauer(0.91)
    assert abnahme.waehle_cutoff(alt, neu) == 0.91
    neu["nachrichten"] = dauer(0.99, 2, 1.0)
    assert abnahme.waehle_cutoff(alt, neu) == 0.99
    neu["dinner"] = dauer(1.0)
    assert abnahme.waehle_cutoff(alt, neu) is None
    neu.update(dinner=dauer(0), nachrichten=dauer(1, 2))
    assert abnahme.waehle_cutoff(alt, neu) is None


@pytest.mark.parametrize(("grenze", "cutoff"), [(0.92, "0.92"), (0.99, "0.99"), (1.0, "0.99")])
def test_abnahme_vergleich_und_exportwert(tmp_path, monkeypatch, grenze, cutoff):
    monkeypatch.setattr(abnahme, "HIER", tmp_path)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setenv("ARBEIT", str(tmp_path))
    (tmp_path / "test_fern/raum").mkdir(parents=True)
    for name in ("v6", "v7", "v8"):
        export = tmp_path / f"export_{name}"
        export.mkdir()
        (export / "hey_homi.tflite").touch()
    monkeypatch.setitem(sys.modules, "abnahme_v5", SimpleNamespace(
        Model=lambda p, stride: Path(p).parent.name, STRIDE=3, clipfeat=lambda p: 0.985))
    monkeypatch.setitem(sys.modules, "mmap_ninja.ragged", SimpleNamespace(RaggedMmap=lambda p: [[1]]))
    monkeypatch.setattr(v6, "dauermerkmale", lambda pfade: ([], 1.0))

    def wavs(ordner, *, leer_erlaubt=False):
        if leer_erlaubt:
            assert ordner.is_relative_to(v6.HIER.parent / "v7/daten_v7")
            if "sprecher_b" in ordner.parts:
                return []
        return [ordner / "clip.wav"]

    def raster(arbeit, v5, daten, rufe, *args):
        assert daten == tmp_path / "daten_v8"
        return {s: {"raum": p * 3} for s, p in rufe.items()}

    def auswerten(modell, clips, raster, spuren):
        dauerwerte = {s: dauer(0) for s in spuren}
        if modell == "export_v8":
            dauerwerte["dinner"] = dauer(grenze)
        elif modell == "export_v7":
            dauerwerte["nachrichten"] = dauer(1, 2)
        return v6.Ergebnis(clips, raster, dauerwerte)

    monkeypatch.setattr(v6, "wav_dateien", wavs)
    monkeypatch.setattr(v6, "echtes_raster", raster)
    monkeypatch.setattr(v6, "auswerten", auswerten)
    auswahl = tmp_path / "cutoff"
    abnahme.main(["--daten-v5", str(tmp_path), "--cutoff-aus", str(auswahl)])
    text = (tmp_path / "ABNAHME_v8.md").read_text(encoding="utf-8")
    assert auswahl.read_text().strip() == cutoff
    assert ("Regel nicht erfüllt" in text) == (grenze == 1.0)
    oben = text.split("## Tablet-Aufnahmen")[0]
    assert "| v6 @ 0.99 | 0.0% (n=1) | 0.0% (n=3) |" in oben
    assert "| v7 @ 0.99 | 0.0% (n=1) | 0.0% (n=3) | 2.00 FA/h (2 in " in oben
    assert f"| v8 @ {cutoff} (gewählt) |" in oben
    assert "v2 @" not in text
    assert "| sprecher_b | v8 @ 0.98 | – (n=0) | – (n=0) |" in text
    assert "| gesamt | v8 @ 0.98 | 100.0% (n=1) | 100.0% (n=3) |" in text
    tablet = text.split("## Tablet-Aufnahmen")[1].split("## Bisherige")[0]
    for modell in abnahme.MODELLE:
        for c in {"0.97", "0.98", "0.99", cutoff}:
            assert tablet.count(f"| gesamt | {modell} @ {c} |") == 1
    assert "## Tablet v7 nach Raumbedingung" in text and "## Echte Rufe v6 nach Raumbedingung" in text


def test_fehlstarts_anlauf_sperrzeit_und_hoechstwert():
    werte = np.zeros(51)
    werte[0] = 1.0
    werte[24:27] = [0.98, 0.981, 1.0]
    werte[49] = 0.985
    assert list(analyse.stellen(werte, 0.97, 25)) == [(24, 1.0), (49, 0.985)]
    assert list(analyse.stellen(werte, 0.98, 25)) == [(25, 1.0)]
    assert list(analyse.stellen(werte, 0.99, 25)) == [(26, 1.0)]


def test_bericht_zeitbezug_und_transkript_nur_bei_audio(monkeypatch):
    spur = np.zeros(31)
    spur[24:26] = [0.995, 1.0]
    v5 = SimpleNamespace(STRIDE=3, FENSTER=5, COOLDOWN=25, kurve=lambda *_: spur)
    spek = np.zeros((105, 40))
    spuren = [("dinner_party_eval [0]", spek, None), ("test_negativ/a.wav", spek, Path("a.wav"))]

    def whisper(stellen):
        assert len(stellen) == 1 and stellen[0][0] == "a.wav" and stellen[0][1] == pytest.approx(0.89)
        return {stellen[0]: "eins | zwei\nund drei"}

    monkeypatch.setattr(analyse, "whisper_windows", whisper)
    text = analyse.bericht(spuren, SimpleNamespace(input_feature_slices=3), v5)
    for c in analyse.CUTOFFS:
        assert f"dinner_party_eval [0] | {c} | 0.89 | 1.000000 | –" in text
        assert fr"test_negativ/a.wav | {c} | 0.89 | 1.000000 | eins \| zwei und drei" in text


def test_whisper_bekommt_drei_sekunden_auch_am_rand(tmp_path, monkeypatch):
    from aktivierungswort.v6 import schneide_aufnahme

    monkeypatch.setattr(analyse, "WAVS", tmp_path)
    audio = np.arange(80000, dtype=np.float32) / 80000
    sf.write(tmp_path / "spur.wav", audio, 16000, subtype="FLOAT")
    erwartet = iter([audio[:48000], audio[8000:56000], audio[-48000:]])

    def transcribe(x, **kwargs):
        np.testing.assert_array_equal(x, next(erwartet))
        assert kwargs["language"] == "de"
        return [SimpleNamespace(text="Beispiel")], None

    monkeypatch.setattr(schneide_aufnahme, "_whisper_modell", lambda: SimpleNamespace(transcribe=transcribe))
    assert analyse.transkribiere([("spur.wav", zeit) for zeit in (0.2, 2.0, 4.9)]) == ["Beispiel"] * 3
