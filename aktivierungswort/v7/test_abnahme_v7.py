"""Prüft Abnahme und Exportwert ohne TFLite oder Merkmalsberechnung."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aktivierungswort.v7 import abnahme_v7 as abnahme

v6 = abnahme.v6


def dauer(bis, anzahl=1):
    return v6.Dauerergebnis(2, 1, tuple(anzahl if c < bis else 0 for c in v6.CUTOFFS))


def test_kleinster_cutoff_gegen_v6_097_auf_beiden_mengen():
    alt = {"nachrichten": dauer(0.98), "dinner": dauer(0.97)}
    neu = {"nachrichten": dauer(0.99), "dinner": dauer(0.86)}
    assert abnahme.waehle_cutoff(alt, neu) == 0.86
    neu["nachrichten"] = dauer(0.99, 2)
    assert abnahme.waehle_cutoff(alt, neu) == 0.99
    neu["dinner"] = dauer(1.0)
    assert abnahme.waehle_cutoff(alt, neu) is None


@pytest.mark.parametrize(("grenze", "cutoff"), [(0.92, "0.92"), (1.0, "0.99")])
def test_abnahme_mit_bericht_und_cutoff(tmp_path, monkeypatch, grenze, cutoff):
    bericht, auswahl = tmp_path / "bericht.md", tmp_path / "cutoff"
    args = ["--aus", str(bericht), "--cutoff-aus", str(auswahl)]
    for name in ("v5", "v6", "v7"):
        args += [f"--daten-{name}", str(tmp_path / name)]
    for name in abnahme.MODELLE:
        modell = tmp_path / f"{name}.tflite"
        modell.touch()
        args += [f"--{name}", str(modell)]
    (tmp_path / "v5" / "test_fern" / "raum").mkdir(parents=True)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setitem(sys.modules, "abnahme_v5", SimpleNamespace(
        Model=lambda p, stride: Path(p).stem, STRIDE=3, clipfeat=lambda p: 0.985))
    monkeypatch.setitem(sys.modules, "mmap_ninja.ragged", SimpleNamespace(RaggedMmap=lambda p: [[1]]))
    monkeypatch.setattr(v6, "dauermerkmale", lambda pfade: ([], 1.0))
    def wavs(ordner, *, leer_erlaubt=False):
        if leer_erlaubt and grenze == 1 and "sprecher_a" in ordner.parts:
            return []
        return [ordner / "clip.wav"] * (2 if ordner.is_relative_to(tmp_path / "v7") else 1)

    monkeypatch.setattr(v6, "wav_dateien", wavs)
    monkeypatch.setattr(v6, "echtes_raster", lambda a, v, d, r, *args: {s: {"raum": p * 3} for s, p in r.items()})

    def auswerten(modell, clips, raster, spuren):
        dauerwerte = {s: dauer(0) for s in spuren}
        if modell == "v7":
            dauerwerte["dinner"] = dauer(grenze)
        return v6.Ergebnis(clips, raster, dauerwerte)

    monkeypatch.setattr(v6, "auswerten", auswerten)
    abnahme.main(args)
    text = bericht.read_text(encoding="utf-8")
    assert auswahl.read_text().strip() == cutoff
    assert ("Regel nicht erfüllt" in text) == (grenze == 1.0)
    assert f"v7 @ {cutoff} (gewählt)" in text
    if grenze == 1:
        assert "| sprecher_a | v6 @ 0.97 | – (n=0) | – (n=0) | 2 (n=2) |" in text
        assert "| gesamt | v6 @ 0.97 | 100.0% (n=2) | 100.0% (n=6) | 4 (n=4) |" in text
    else:
        assert "| gesamt | v6 @ 0.97 | 100.0% (n=4) | 100.0% (n=12) | 4 (n=4) |" in text
    assert "| sprecher_b | v2 @ 0.99 | 0.0% (n=2) | 0.0% (n=6) | 0 (n=2) |" in text
    assert "| gesamt | v7 @ 0.98 | 100.0% (n=2) | 100.0% (n=6) |" in text
