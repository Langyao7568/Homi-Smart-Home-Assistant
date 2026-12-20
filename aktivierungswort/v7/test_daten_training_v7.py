"""Prüft die Datenzusammenstellung mit kleinen lokalen Beispieldateien."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aktivierungswort import v5
from aktivierungswort.v6.test_daten_training_v6 import quellen  # noqa: F401
from aktivierungswort.v7 import daten_training_v7 as daten


@pytest.fixture
def eingang(quellen, tmp_path):
    basis = tmp_path / "v7"
    zuordnung = tmp_path / "zuordnung.json"
    dateien = []
    for s in daten.SPRECHER:
        for rolle, abstand in (("train", "1m"), ("test", "2m")):
            name = f"{s}_{abstand}_befehl"
            dateien.append(dict(datei=name + ".m4a", sprecher=s, abstand=abstand, art="befehl", rolle=rolle))
            for klasse in ("positiv", "negativ"):
                ordner = basis / s / "echt" / (klasse if rolle == "train" else "test_" + klasse)
                ordner.mkdir(parents=True)
                for nr in (3, 4):
                    pfad = ordner / f"{name}_{nr:02}.wav"
                    pfad.write_bytes(pfad.relative_to(basis).as_posix().encode())
    zuordnung.write_text(json.dumps({"dateien": dateien}))
    return (*quellen, basis, zuordnung)


def test_praefixe_varianten_und_validierung(eingang):
    training, messung, _ = daten.zusammenstellung(*eingang)
    daten.v6.pruefe_testtrennung(training, messung)
    assert sum(e.fernfeld for e in training if "v6" in e.name) == 6
    assert sum(len(v) for k, v in messung.items() if k.startswith("v7/")) == 8
    for s in daten.SPRECHER:
        echt = eingang[2] / s / "echt"
        for nr in ("03", "04"):
            name = f"{s}_1m_befehl_{nr}.wav"
            gruppe = [e for e in training if e.quelle == echt / "positiv" / name]
            assert len(gruppe) == 6 and sum(e.fernfeld for e in gruppe) == 5
            assert all(e.name.startswith(f"v7e{s[-1]}_") for e in gruppe)
            negativ, = [e for e in training if e.quelle == echt / "negativ" / name]
            assert negativ.klasse == "negative" and not negativ.fernfeld
            assert all(e.heldout == (nr == "03") for e in [*gruppe, negativ])


@pytest.mark.parametrize("klasse", ["positiv", "negativ"])
def test_testquelle_im_training_trotz_anderem_hash(eingang, klasse):
    pfad = eingang[2] / "sprecher_a" / "echt" / klasse / "sprecher_a_2m_befehl_01.wav"
    pfad.write_bytes(b"fremder Clip")
    with pytest.raises(ValueError, match="Rolle"):
        daten.zusammenstellung(*eingang)


def test_verschobene_testquelle_in_v5(eingang):
    probe = next((eingang[2] / "sprecher_a" / "echt" / "test_positiv").glob("*.wav"))
    probe.rename(eingang[0] / "positiv" / probe.name)
    with pytest.raises(ValueError, match="Rolle test"):
        daten.zusammenstellung(*eingang)


def test_ohne_rufe_fuer_einen_sprecher(eingang):
    for s in daten.SPRECHER:
        for probe in (eingang[2] / s / "echt" / "test_positiv").glob("*.wav"):
            probe.unlink()
        if s == "sprecher_a":
            _, messung, _ = daten.zusammenstellung(*eingang)
            assert messung["v7/sprecher_a/echt/test_positiv"] == []
    with pytest.raises(ValueError, match="Keine Tablet-Testrufe"):
        daten.zusammenstellung(*eingang)


@pytest.mark.parametrize("klasse", ["test_positiv", "test_negativ"])
def test_testhash_in_aelterer_trainingsmenge(eingang, klasse):
    probe = next((eingang[2] / "sprecher_b" / "echt" / klasse).glob("*.wav"))
    (eingang[0] / "positiv" / "anderer_name.wav").write_bytes(probe.read_bytes())
    training, messung, _ = daten.zusammenstellung(*eingang)
    with pytest.raises(ValueError, match="SHA-256"):
        daten.v6.pruefe_testtrennung(training, messung)


def test_fuenf_unterschiedliche_raeume_und_reproduzierbare_pegel(eingang, tmp_path, monkeypatch):
    training, _, _ = daten.zusammenstellung(*eingang)
    gruppe = [e for e in training if e.name.startswith("v7ea_") and e.name.endswith("_03.wav")]
    ziel = tmp_path / "positive"
    ziel.mkdir()
    original, = [e for e in gruppe if not e.fernfeld]
    sf.write(ziel / original.name, np.full(800, 0.1), 16000)
    spuren = []
    for i in range(7):
        spur = tmp_path / f"spur{i}.wav"
        sf.write(spur, np.full(800, (i+1) / 10), 16000)
        spuren.append(spur)
    aufrufe = []

    def kette(x, raum, abstand, pegel, hg, snr, rng):
        aufrufe.append((raum[0], abstand, pegel, hg is None, snr, rng.random()))
        return x * raum[0]

    ff = SimpleNamespace(ABSTAND={"nah": 0.3, "mittel": 1.0, "fern": 2.2}, kette=kette, RATE=16000)
    monkeypatch.setattr(v5, "fernfeld_v5", ff, raising=False)
    for _ in range(2):
        daten.v6.erzeuge_fernfeld(gruppe, tmp_path, spuren[:6], spuren[6:])
    assert len(list(ziel.glob("*.wav"))) == 6
    assert len(aufrufe) == 10 and aufrufe[:5] == aufrufe[5:]
    assert [len(set(spalte)) for spalte in zip(*aufrufe)][:4] == [5, 3, 5, 2]
