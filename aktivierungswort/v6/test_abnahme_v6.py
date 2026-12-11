import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import abnahme_v6
from abnahme_v6 import CUTOFFS, Dauerergebnis, Ergebnis, bericht, waehle_cutoff
from daten_training_v6 import raumaufteilung


def dauer(n, stunden, anzahl):
    return Dauerergebnis(n, stunden, (anzahl,) * len(CUTOFFS))


def test_waehlt_kleinsten_cutoff_der_beide_referenzraten_einhaelt():
    referenz = {"nachrichten": dauer(2, 1, 3), "dinner": dauer(1, 5, 1)}
    neu = {
        "nachrichten": Dauerergebnis(2, 1, (4,) * 2 + (3,) * (len(CUTOFFS) - 2)),
        "dinner": Dauerergebnis(1, 5, (2,) * 4 + (1,) * (len(CUTOFFS) - 4)),
    }
    assert waehle_cutoff(referenz, neu) == 0.84


def test_findet_keinen_cutoff_der_beide_referenzraten_einhaelt():
    referenz = {"nachrichten": dauer(2, 1, 0), "dinner": dauer(1, 10, 0)}
    neu = {"nachrichten": dauer(2, 1, 0), "dinner": dauer(1, 10, 1)}
    assert waehle_cutoff(referenz, neu) is None


def test_dauermessung_rechnet_streamingrate_in_anzahl_und_audiozeit_um(monkeypatch):
    def raten(kurven, cutoffs, cooldown, *, stride, step_s):
        assert cutoffs == CUTOFFS and cooldown == 25 and stride == 3 and step_s == 0.01
        stunden = sum(map(len, kurven)) * stride * step_s / 3600
        return [3 / stunden] * len(cutoffs)

    monkeypatch.setitem(sys.modules, "numpy", SimpleNamespace(array=tuple))
    monkeypatch.setitem(sys.modules, "abnahme_v5", SimpleNamespace(
        STRIDE=3, COOLDOWN=25, compute_false_accepts_per_hour=raten, kurve=lambda _m, s: s
    ))
    ergebnis = abnahme_v6.auswerten(None, {}, {}, {"probe": ([range(80), range(55)], 0.002)})
    assert ergebnis.dauer["probe"] == dauer(2, 0.002, 3)
    assert ergebnis.dauer["probe"].pro_stunde(0) == 1500
    with pytest.raises(ValueError, match="Keine Streaming-Vorhersagen"):
        abnahme_v6.auswerten(None, {}, {}, {"probe": ([[]], 0.002)})


@pytest.fixture
def ergebnis():
    clips = {
        s: {"echt_positiv": [0.99] * 4, "echt_hart": [0.0], "klon_positiv": [0.99], "klon_hart": [0.0]}
        for s in ("sprecher_a", "sprecher_b")
    }
    raster = {s: {"2m_normal_still": [0.99] * 4} for s in clips}
    clips["v5"] = {"trocken": [0.99], "hart": [0.0]}
    raster["v5"] = {"2m_normal_still": [0.99]}
    spuren = {
        "sprecher_a": dauer(2, 0.25, 2),
        "sprecher_b": dauer(4, 0.75, 4),
        "nachrichten": dauer(2, 1, 1),
        "dinner": dauer(1, 3, 0),
    }
    return Ergebnis(clips, raster, spuren)


def test_bericht_zeigt_stichproben_und_summiert_sprachdauer(ergebnis):
    text = bericht({m: ergebnis for m in ("v2", "v5", "v6")}, 0.98)
    assert "| gesamt | v6 @ 0.98 | 100.0% (n=8) | 100.0% (n=8) | 0.0% (n=2) | 6 (6.00/h, n=6," in text
    assert text.count("| gesamt | v6 @ 0.98 |") == 1
    assert "Gewählter Cutoff: v6 0.98" in text
    assert "Auf v5-Niveau oder besser" in text
    assert "Regel nicht erfüllt" not in text


def test_abnahme_schreibt_vollstaendigen_bericht_und_export_cutoff_beim_rueckfall(tmp_path, monkeypatch, ergebnis):
    berichtsdatei = tmp_path / "ABNAHME_v6.md"
    cutoff_datei = tmp_path / "cutoff"
    cutoff_datei.touch()
    (tmp_path / "test_fern" / "2m_normal_still").mkdir(parents=True)
    argv = ["abnahme_v6.py", "--daten-v5", str(tmp_path), "--daten-v6", str(tmp_path),
            "--aus", str(berichtsdatei), "--cutoff-aus", str(cutoff_datei)]
    for name in abnahme_v6.MODELLE:
        pfad = tmp_path / f"{name}.tflite"
        pfad.touch()
        argv.extend([f"--{name}", str(pfad)])
    monkeypatch.setattr(sys, "argv", argv)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setenv("ARBEIT", str(tmp_path))
    monkeypatch.setitem(sys.modules, "abnahme_v5", SimpleNamespace(
        Model=lambda pfad, *, stride: Path(pfad).stem, STRIDE=3, clipfeat=lambda pfad: pfad
    ))
    monkeypatch.setitem(sys.modules, "mmap_ninja.ragged", SimpleNamespace(RaggedMmap=lambda _pfad: [[0.0]]))
    monkeypatch.setattr(abnahme_v6, "wav_dateien", lambda ordner: [ordner / "probe.wav"])
    monkeypatch.setattr(abnahme_v6, "echtes_raster", lambda *_: {
        s: {"2m_normal_still": [tmp_path / "probe.wav"]} for s in abnahme_v6.SPRECHER
    })
    monkeypatch.setattr(abnahme_v6, "dauermerkmale", lambda _pfade: ([], 1.0))
    v6 = Ergebnis(ergebnis.clips, ergebnis.raster, ergebnis.dauer | {"dinner": dauer(1, 3, 3)})
    monkeypatch.setattr(abnahme_v6, "auswerten", lambda modell, *_: v6 if modell == "v6" else ergebnis)

    abnahme_v6.main()

    assert cutoff_datei.read_text(encoding="utf-8") == "0.99\n"
    text = berichtsdatei.read_text(encoding="utf-8")
    assert "**Regel nicht erfüllt, Rückfall-Cutoff 0.99**" in text
    assert "| gesamt | v6 @ 0.99 |" in text
    assert "| Gruppe | Abstand · Pegel · Hintergrund |" in text
    assert "| v6 @ 0.99 | 1.00 | 1.00 |" in text
    assert "| 0.99 | +0.00 Pp. | +0.00 Pp. | +0.00 Pp. | Auf v5-Niveau oder besser |" in text


def test_echtes_raster_verwendet_nur_testressourcen_und_messordner(tmp_path, monkeypatch):
    arbeit, v5, v6 = (tmp_path / name for name in ("arbeit", "v5", "v6"))
    raum = arbeit / "mit_rirs"
    musik = arbeit / "fma_16k"
    for ordner, n in ((raum, 231), (musik, 6)):
        ordner.mkdir(parents=True)
        for i in range(n):
            (ordner / f"{i:03}.wav").touch()
    alt = v6 / "messung" / "echt_fern" / "alt.wav"
    alt.parent.mkdir(parents=True)
    alt.touch()
    training = v6 / "sprecher_a" / "echt" / "positiv" / "ruf.wav"
    training.parent.mkdir(parents=True)
    training.write_bytes(b"TRAINING")
    rufe = {s: [v6 / s / "echt" / "test_positiv" / "ruf.wav"] for s in abnahme_v6.SPRECHER}
    news = v5 / "test_negativ" / "nachrichten_qwen.wav"
    _, testraeume = raumaufteilung(arbeit)

    def kette(audio, rir, _hall, _pegel, hintergrund, snr, _rng):
        assert rir in testraeume
        assert snr == 10.0
        assert hintergrund in (None, news, tuple(sorted(musik.glob("*.wav"))[1:]))
        return str(audio).encode()

    monkeypatch.setitem(sys.modules, "numpy", SimpleNamespace(concatenate=tuple))
    monkeypatch.setitem(sys.modules, "soundfile", SimpleNamespace(write=lambda p, a, *_args, **_kw: p.write_bytes(a)))
    monkeypatch.setitem(sys.modules, "fernfeld_v5", SimpleNamespace(
        ABSTAND={"2m": 1}, PEGEL={"normal": 0}, RATE=16000, kette=kette
    ))
    monkeypatch.setattr(abnahme_v6, "audio_lesen", Path)

    raster = abnahme_v6.echtes_raster(arbeit, v5, v6, rufe)

    for sprecher, bedingungen in raster.items():
        assert set(bedingungen) == {"2m_normal_still", "2m_normal_tv", "2m_normal_spiel"}
        for bedingung, pfade in bedingungen.items():
            assert pfade == [v6 / "messung" / "echt_fern" / sprecher / bedingung / "ruf.wav"]
            assert pfade[0].read_bytes() == str(rufe[sprecher][0]).encode()
    assert training.read_bytes() == b"TRAINING"
    assert not alt.exists()
