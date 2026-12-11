"""Tests für die Zusammenstellung mit synthetischen Dateien im Temp-Ordner."""

import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aktivierungswort.v6 import daten_training_v6 as daten  # noqa: E402


@pytest.fixture
def quellen(tmp_path):
    gruppen_v5 = {
        "positiv": ("v5s_003_00.wav", "v5s_004_00.wav"),
        "positiv_fern": ("fern_v5s_003_00.wav",),
        "negativ": ("v5n_003_00.wav",),
        "negativ_homi": ("homi_piper_0010.wav", "homi_piper_0011.wav"),
        "test_fern/4m_leise_still": ("raumclip.wav",),
        "test_positiv": ("ruf.wav",),
        "test_hart": ("hart.wav",),
        "test_negativ": ("sprache.wav",),
        "test_extra/tief": ("clip.wav",),
    }
    gruppen_v6 = {
        "daten/positiv": ("klon_r1_003_b.wav", "klon_r1_004.wav"),
        "daten/negativ": ("klon_r1_013.wav",),
        "daten/test_positiv": ("klon_r1_005.wav",),
        "daten/test_hart": ("klon_r1_005.wav",),
        "echt/positiv": ("ruf_03.wav",),
        "echt/test_positiv": ("ruf_06.wav",),
        "echt/negativ_hart": ("hart.wav",),
        "echt/negativ": ("sprache.wav",),
    }

    def befuellen(basis, gruppen):
        for ordner, clips in gruppen.items():
            ziel = basis / ordner
            ziel.mkdir(parents=True)
            for name in clips:
                pfad = ziel / name
                pfad.write_bytes(pfad.relative_to(tmp_path).as_posix().encode())

    v5, v6 = tmp_path / "v5", tmp_path / "v6"
    befuellen(v5, gruppen_v5)
    for sprecher in daten.SPRECHER:
        befuellen(v6 / sprecher, gruppen_v6)
    return v5, v6


def test_klassen_praefixe_und_heldout(quellen):
    training, messung, mengen = daten.zusammenstellung(*quellen)
    assert sum(mengen.values()) == 14
    assert sum(map(len, messung.values())) == 15
    assert {e.name for e in training if e.klasse == "negative"} == {
        "v5n_v5n_003_00.wav", "v5nh_homi_piper_0010.wav", "v5nh_homi_piper_0011.wav",
        "v6an_klon_r1_013.wav", "v6bn_klon_r1_013.wav",
    }
    assert {e.name for e in training if e.fernfeld} == {
        "fern_v6a_klon_r1_003_b.wav", "fern_v6a_klon_r1_004.wav", "fern_v6ea_ruf_03.wav",
        "fern_v6b_klon_r1_003_b.wav", "fern_v6b_klon_r1_004.wav", "fern_v6eb_ruf_03.wav",
    }
    assert {e.name for e in training if e.heldout} == {
        "v5p_v5s_003_00.wav", "v5pf_fern_v5s_003_00.wav", "v5n_v5n_003_00.wav", "v5nh_homi_piper_0010.wav",
        "v6a_klon_r1_003_b.wav", "fern_v6a_klon_r1_003_b.wav", "v6an_klon_r1_013.wav",
        "v6b_klon_r1_003_b.wav", "fern_v6b_klon_r1_003_b.wav", "v6bn_klon_r1_013.wav",
    }
    assert {e.quelle for e in training}.isdisjoint(p for gruppe in messung.values() for p in gruppe)
    daten.pruefe_testtrennung(training, messung)


def test_gleiche_quellnamen_in_verschiedenen_klassen_bleiben_eindeutig(quellen):
    v5, v6 = quellen
    (v5 / "negativ" / "v5s_003_00.wav").write_bytes(b"Anderer v5-Clip")
    (v6 / "sprecher_a" / "daten" / "negativ" / "klon_r1_004.wav").write_bytes(b"Anderer Klon-Clip")

    training, _, _ = daten.zusammenstellung(*quellen)
    namen = {e.name for e in training}
    assert {"v5p_v5s_003_00.wav", "v5n_v5s_003_00.wav", "v6a_klon_r1_004.wav", "v6an_klon_r1_004.wav"} <= namen


@pytest.mark.parametrize("gruppe", ["v5", "echt", "klon", "raster"])
def test_sha256_faengt_identische_daten_unter_anderem_namen(quellen, gruppe):
    v5, v6 = quellen
    echte_negativdatei = v6 / "sprecher_b" / "echt" / "negativ" / "sprache.wav"
    klon_testdatei = v6 / "sprecher_b" / "daten" / "test_hart" / "klon_r1_005.wav"
    raster = v6 / "messung" / "sprecher_a" / "4m_leise_still" / "rasterclip.wav"
    raster.parent.mkdir(parents=True)
    messdatei = {"v5": v5 / "test_extra" / "tief" / "clip.wav", "echt": echte_negativdatei,
                 "klon": klon_testdatei, "raster": raster}[gruppe]
    messdatei.write_bytes((v5 / "positiv" / "v5s_003_00.wav").read_bytes())

    training, messung, _ = daten.zusammenstellung(*quellen)
    with pytest.raises(ValueError, match=r"SHA-256-Überschneidung.*v5s_003_00\.wav"):
        daten.pruefe_testtrennung(training, messung)


def test_namenskollision_wird_vor_dem_kopieren_erkannt(quellen, monkeypatch):
    v5, _ = quellen
    original = daten.pflicht_wavs

    def mit_kollision(ordner, **kwargs):
        dateien = original(ordner, **kwargs)
        if ordner == v5 / "positiv":
            dateien.append(ordner / "V5S_003_00.wav")
        return dateien

    monkeypatch.setattr(daten, "pflicht_wavs", mit_kollision)
    with pytest.raises(ValueError, match="Dateinamen-Kollision"):
        daten.zusammenstellung(*quellen)


def test_trockenlauf_schreibt_nichts(quellen, tmp_path, monkeypatch, capsys):
    v5, v6 = quellen
    ziel = tmp_path / "arbeit" / "daten"
    vorher = set(tmp_path.rglob("*"))
    monkeypatch.setenv("TROCKEN", "1")

    daten.main(["--v5-daten", str(v5), "--v6-daten", str(v6), "--ziel", str(ziel)])

    assert set(tmp_path.rglob("*")) == vorher
    ausgabe = capsys.readouterr().out
    assert "15 positive (davon 6 neue Fernfeld), 5 negative; HELDOUT 10" in ausgabe
    assert "Messdateien: 15" in ausgabe
    assert "SHA-256-Testtrennung bestanden (14 Trainingsquellen)" in ausgabe


def test_raum_und_hintergrund_sind_nach_v5_aufgeteilt(tmp_path):
    rirs = tmp_path / "mit_rirs"
    musik = tmp_path / "fma_16k"
    rirs.mkdir()
    musik.mkdir()
    for n in range(235):
        (rirs / f"rir_{n:03d}.wav").touch()
    for n in range(45):
        (musik / f"musik_{n:03d}.wav").touch()
    erwartet = sorted(rirs.glob("*.wav"))
    random.Random(55).shuffle(erwartet)

    assert daten.raumaufteilung(tmp_path) == (erwartet[:230], erwartet[230:])
    musik_train, musik_test = daten.musikaufteilung(tmp_path)
    alle = sorted(musik.glob("*.wav"))
    assert musik_train == alle[:35] + alle[40:]
    assert musik_test == alle[35:40]


def test_generierte_duplikate_werden_vor_der_freigabe_geprueft(quellen, tmp_path, monkeypatch):
    training, messung, _ = daten.zusammenstellung(*quellen)
    train_hashes, mess_hashes = daten.pruefe_testtrennung(training, messung)
    messdatei = next(iter(messung.values()))[0]
    ziel = tmp_path / "arbeit" / "daten"
    monkeypatch.setattr(daten, "raumaufteilung", lambda arbeit: ([], []))
    monkeypatch.setattr(daten, "musikaufteilung", lambda arbeit: ([], []))
    monkeypatch.setattr(daten, "bereitstelle_links", lambda *args: None)

    def fernfeld_mit_ueberschneidung(eintraege, staging, rirs, musik):
        for eintrag in eintraege:
            if eintrag.fernfeld:
                (staging / eintrag.klasse / eintrag.name).write_bytes(messdatei.read_bytes())

    monkeypatch.setattr(daten, "erzeuge_fernfeld", fernfeld_mit_ueberschneidung)
    with pytest.raises(ValueError, match="SHA-256-Überschneidung"):
        daten.bereitstellen(ziel, tmp_path, training, train_hashes, mess_hashes, vorhanden=False)
    assert not ziel.exists()
