"""Kleine synthetische Spektrogramme. Weder echte Daten noch ein Modell werden geladen."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aktivierungswort.v6.test_daten_training_v6 import quellen  # noqa: F401
from aktivierungswort.v7.test_daten_training_v7 import eingang  # noqa: F401
from aktivierungswort.v8 import daten_training_v8 as daten
from aktivierungswort.v8 import mining_v7 as mining


class MiniMmap(list):
    def __init__(self, pfad):
        super().__init__(np.load(Path(pfad) / "daten.npy"))

    @staticmethod
    def from_generator(out_dir, sample_generator, batch_size, verbose=False):
        ziel = Path(out_dir)
        ziel.mkdir(parents=True)
        np.save(ziel / "daten.npy", list(sample_generator))


@pytest.fixture
def arbeit(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "mmap_ninja.ragged", SimpleNamespace(RaggedMmap=MiniMmap))
    monkeypatch.delenv("HART_NEGATIV_ANTEIL", raising=False)
    monkeypatch.delenv("TROCKEN", raising=False)
    monkeypatch.setattr(daten, "HIER", tmp_path)
    basis = (tmp_path / "arbeit").resolve()
    for i, quelle in enumerate((*mining.QUELLEN, "v7s/features/positive", "features/positive"), 1):
        for split in ("training", "validation", "testing"):
            pfad = basis / quelle / split / "unterordner/quelle_mmap"
            MiniMmap.from_generator(pfad, [np.arange(210 * 40, dtype=np.uint16).reshape(210, 40) + i], 1)
    MiniMmap.from_generator(basis / daten.DINNER, [np.full((231, 40), 120, dtype=np.uint16)], 1)
    (basis / "export_v7").mkdir()
    (basis / "export_v7/hey_homi.tflite").write_bytes(b"Beispiel")
    return basis


def modell(*ausgaben):
    return SimpleNamespace(model=Mock(), input_feature_slices=3, predict_spectrogram=Mock(side_effect=ausgaben))


def test_alle_fenster_mit_grenzwerten_und_reset(arbeit):
    quellen = mining.lade_quellen(arbeit)
    assert len(quellen) == 5
    assert {q.split("/training/")[0] for q in quellen} == {
        "negative_datasets/speech", "negative_datasets/dinner_party", "negative_datasets/no_speech",
        "features/negative", "v7s/features/negative"}
    werte = [[0.49, 0.5, 0.9, 0.96 + i / 100] + [0.0] * 66 for i in range(5)]
    m = modell(*werte)
    funde, zahlen = mining.suche(m, quellen)
    assert m.model.reset_all_variables.call_count == len(quellen)
    assert len(funde) == 15
    assert all(s == mining.Statistik(70, 3, 2) for s in zahlen.values())
    assert {f.ende for f in funde} == {6, 9, 12}
    assert sorted(f.wert for f in funde)[:5] == [0.5] * 5


@pytest.mark.parametrize("aenderung", ["modell", "pfad", "laenge", "kaputt", "unvollstaendig", "fremder_fund"])
def test_cache_nur_bei_passendem_modell_und_quellen(arbeit, monkeypatch, aenderung):
    quellen = mining.lade_quellen(arbeit)
    pfad = next(iter(quellen))
    tflite = arbeit / "export_v7/hey_homi.tflite"
    cache = arbeit / "v8s/mining_funde.json"
    model = Mock(side_effect=lambda *a, **kw: modell(*([[0.7] * 70] * 6)))
    monkeypatch.setitem(sys.modules, "microwakeword.inference", SimpleNamespace(Model=model))
    funde, zahlen = mining.funde_mit_cache(tflite, quellen, cache)
    assert len(funde) == 350
    assert mining.funde_mit_cache(tflite, dict(reversed(quellen.items())), cache) == (funde, zahlen)
    assert model.call_count == 1
    if aenderung == "modell":
        tflite.write_bytes(b"BEISPIEL")
    elif aenderung == "pfad":
        quellen[pfad.replace("quelle_mmap", "anders_mmap")] = quellen.pop(pfad)
    elif aenderung == "laenge":
        quellen[pfad].append(quellen[pfad][0])
    elif aenderung == "kaputt":
        cache.write_text("{")
    else:
        inhalt = json.loads(cache.read_text())
        if aenderung == "fremder_fund":
            inhalt["funde"][0][1] = daten.DINNER
        else:
            inhalt["funde"].pop()
        cache.write_text(json.dumps(inhalt))
    neu = mining.funde_mit_cache(tflite, quellen, cache)
    assert mining.funde_mit_cache(tflite, quellen, cache) == neu
    assert model.call_count == 2


def test_nachfuellen_bis_zum_limit_ohne_kuenstliche_nullzeile_zu_zaehlen():
    pfad = "negative_datasets/speech/training/quelle_mmap"
    zeilen = np.arange(1, 211, dtype=np.uint16)[:, None] * np.ones((1, 40), dtype=np.uint16)
    quellen = {pfad: [zeilen, zeilen % 19 + 1, zeilen % 20 + 1]}
    funde = [mining.Fund(wert, pfad, spur, ende) for wert, spur, ende in
             [(1.0, 0, 99), (0.99, 1, 102), (0.95, 2, 102), (0.94, 0, 204), (0.93, 0, 210)]]
    top, verworfen = mining.auswahl(funde[::-1], quellen, 0.5, limit=2)
    assert mining.LIMIT == 20000 and top == funde[2:4]
    assert verworfen == {"negative_datasets/speech": 2}


@pytest.mark.parametrize(("anteil", "werte"), [(None, [1, .99, .8, .7]), ("0.25", [1, .8, .7, .6]),
                                               ("0", [.8, .7, .6, .5]), ("1", [1, .99, .98, .97])])
def test_gemeinsame_obergrenze_und_globale_rangfolge(arbeit, monkeypatch, anteil, werte):
    if anteil is not None:
        monkeypatch.setenv("HART_NEGATIV_ANTEIL", anteil)
    _, grenze = daten.pruefe_konfiguration(arbeit)
    quellen = mining.lade_quellen(arbeit)
    sprache, dinner, geraeusch, basis, v7 = quellen
    funde = [mining.Fund(w, p, 0, ende) for w, p, ende in [
        (1, basis, 204), (.99, v7, 207), (.98, basis, 210), (.97, v7, 210),
        (.8, sprache, 204), (.7, dinner, 204), (.6, geraeusch, 204), (.5, sprache, 210)]]
    top, verworfen = mining.auswahl(funde[::-1], quellen, grenze, limit=4)
    assert [f.wert for f in top] == werte
    assert not verworfen


@pytest.mark.parametrize("wert", ["-0.01", "1.01", "nan", "inf", "falsch"])
def test_ungueltiger_anteil(arbeit, monkeypatch, wert):
    monkeypatch.setenv("HART_NEGATIV_ANTEIL", wert)
    with pytest.raises(ValueError):
        daten.pruefe_konfiguration(arbeit)


def test_clip_endet_am_treffer_und_hat_die_trainingslaenge():
    spek = np.arange(220 * 40, dtype=np.uint16).reshape(220, 40)
    frueh = mining.clip(spek, 6)
    assert frueh.shape == (204, 40) and frueh.dtype == np.float32
    assert not frueh[:-6].any()
    np.testing.assert_array_equal(frueh[-6:], spek[:6] * 0.0390625)
    skaliert = spek.astype(np.float32)
    np.testing.assert_array_equal(mining.clip(skaliert, 213), skaliert[9:213])


@pytest.fixture
def vorbereitet(arbeit, eingang):
    training, _, _ = daten.v7.zusammenstellung(*eingang)
    ziel = arbeit / "v7s/daten"
    for e in training:
        pfad = ziel / e.klasse / e.name
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_bytes(e.name.encode() if e.fernfeld else e.quelle.read_bytes())
    (ziel / "HELDOUT.txt").write_text(daten.v6.heldout_datei(training), encoding="utf-8")
    return ["--arbeit", str(arbeit), "--v5-daten", str(eingang[0]), "--v6-daten", str(eingang[1]),
            "--v7-daten", str(eingang[2]), "--zuordnung", str(eingang[3])]


def test_trocken_prueft_mengen_und_schreibt_nichts(arbeit, vorbereitet, monkeypatch, capsys):
    monkeypatch.setenv("TROCKEN", "1")
    monkeypatch.setenv("HART_GEWICHT", "4.5")
    vorher = set(arbeit.rglob("*"))
    daten.main(vorbereitet)
    assert vorher == set(arbeit.rglob("*"))
    text = capsys.readouterr().out
    assert "Gewicht 4.5" in text and "SHA-256-Testtrennung bestanden" in text
    assert "Trennprüfung der Trainingsquellen bestanden" in text and "noch nicht vorhanden" in text
    assert all(f"Mining-Quelle {q}: 1 Spektrogramme" in text for q in mining.QUELLEN)


def test_konstanter_treffer_in_messspur_wird_ersetzt(arbeit, vorbereitet, monkeypatch, tmp_path):
    pfad = mining.mmap_pfade(arbeit, mining.QUELLEN[0])[0]
    konstant = MiniMmap(arbeit / daten.DINNER)[0][:210]
    sprache = np.arange(210 * 40, dtype=np.uint16).reshape(210, 40)
    np.save(pfad / "daten.npy", [konstant, sprache])
    m = modell(*([0.0] * 69 + [wert] for wert in (1.0, 0.9, 0, 0, 0, 0)))
    monkeypatch.setitem(sys.modules, "microwakeword.inference", SimpleNamespace(Model=Mock(return_value=m)))
    daten.main(vorbereitet)
    ziel = arbeit / "v8s/features/hart_v7"
    assert [e["fund"]["spur"] for e in json.loads((ziel / "herkunft.json").read_text())] == [1]
    text = (tmp_path / "MINING_v7.md").read_text(encoding="utf-8")
    assert "| negative_datasets/speech | 140 | 2 | 2 | 1 | 1 |" in text
    assert "| v7s/features/negative | 70 | 0 | 0 | 0 | 0 |" in text


def test_nur_zu_kurze_funde_brechen_mit_bericht_ab(arbeit, vorbereitet, monkeypatch, tmp_path, capsys):
    m = modell(*([[1.] + [0.] * 69] * 5))
    monkeypatch.setitem(sys.modules, "microwakeword.inference", SimpleNamespace(Model=Mock(return_value=m)))
    with pytest.raises(SystemExit) as fehler:
        daten.main(vorbereitet)
    assert fehler.value.code == 1 and "Kein geeignetes Fenster" in capsys.readouterr().err
    assert not (arbeit / "v8s/features/hart_v7").exists()
    text = (tmp_path / "MINING_v7.md").read_text(encoding="utf-8")
    assert all(f"| {q} | 70 | 1 | 1 | 1 | 0 |" in text for q in mining.QUELLEN)


def test_diagnose_bei_informativer_kopie_und_neustart_aus_cache(
        arbeit, vorbereitet, monkeypatch, tmp_path, capsys):
    pfad = mining.mmap_pfade(arbeit, mining.QUELLEN[0])[0]
    spur = MiniMmap(pfad)[0]
    messung = arbeit / daten.DINNER / "daten.npy"
    original = np.load(messung)
    np.save(messung, [np.pad(spur[:102], ((7, 12), (0, 0)))])
    m = modell([0.] * 33 + [0.75] + [0.] * 36, *([[0.] * 70] * 4))
    model = Mock(return_value=m)
    monkeypatch.setitem(sys.modules, "microwakeword.inference", SimpleNamespace(Model=model))
    ziel = arbeit / "v8s/features/hart_v7"
    with pytest.raises(SystemExit) as fehler:
        daten.main(vorbereitet)
    assert fehler.value.code == 1 and not ziel.exists()
    assert (arbeit / "v8s/mining_funde.json").is_file()
    meldung = capsys.readouterr().err.removeprefix("v8-Datenprüfung fehlgeschlagen: ").strip()
    assert "SHA-256-Überschneidung hart_v7 mit dinner_party_eval" in meldung
    assert f"Index 0, Quelle {pfad.relative_to(arbeit).as_posix()}, Spur 0, Ende 102, Wert 0.75" in meldung
    std = np.std(mining.clip(spur, 102), dtype=np.float64)
    assert f"verschiedene Zeilen 102, Standardabweichung {std:.6g}, Nullauffüllung 50.00%" in meldung
    assert "dinner_party_eval [0] Zeilen [7, 109)" in meldung
    bericht = tmp_path / "MINING_v7.md"
    assert meldung in bericht.read_text(encoding="utf-8")
    # Auch ein Cache-Treffer muss die Trennung erneut prüfen.
    with pytest.raises(SystemExit):
        daten.main(vorbereitet)
    assert meldung in capsys.readouterr().err
    np.save(messung, original)
    daten.main(vorbereitet)
    assert model.call_count == 1 and ziel.is_dir()
    assert "Überschneidung" not in bericht.read_text(encoding="utf-8")


def test_diagnose_nennt_erste_zehn_clipindizes_nur_einmal(arbeit):
    quellen = mining.lade_quellen(arbeit)
    pfad = next(iter(quellen))
    spur = quellen[pfad][0]
    funde = [mining.Fund(.9, pfad, 0, ende) for ende in range(210, 177, -3)]
    with pytest.raises(mining.Ueberschneidung) as fehler:
        mining.speichern(arbeit / "v8s/features/hart_v7", funde, quellen, [np.vstack([spur, spur])])
    meldung = str(fehler.value)
    assert "(11 Clips)" in meldung and meldung.count("- Index ") == 10
    assert "Index 0," in meldung and "Index 9," in meldung and "Index 10," not in meldung
    assert "dinner_party_eval [0] Zeilen [6, 210)" in meldung


def test_trocken_prueft_auch_bereits_gespeicherte_funde(arbeit, vorbereitet, monkeypatch, capsys):
    quellen = mining.lade_quellen(arbeit)
    ziel = arbeit / "v8s/features/hart_v7"
    fund = mining.Fund(0.94, next(iter(quellen)), 0, 207)
    mining.speichern(ziel, [fund], quellen, MiniMmap(arbeit / daten.DINNER))
    capsys.readouterr()
    monkeypatch.setenv("TROCKEN", "1")
    daten.main(vorbereitet)
    assert "hart_v7: 1 Clips, Quellpfade und SHA-256 geprüft" in capsys.readouterr().out
    meta = ziel / "herkunft.json"
    meta.write_text(meta.read_text().replace(fund.pfad, daten.DINNER))
    with pytest.raises(SystemExit) as fehler:
        daten.main(vorbereitet)
    assert fehler.value.code == 1 and "Unzulässige Herkunft" in capsys.readouterr().err


def test_falsche_eingabelaenge_abgelehnt(arbeit):
    config = arbeit / "trained_models/hey_homi_v7/training_config.yaml"
    config.parent.mkdir(parents=True)
    config.write_text("spectrogram_length: 150\nstride: 3\nwindow_step_ms: 10\n")
    with pytest.raises(ValueError, match="Trainingskonfiguration"):
        daten.pruefe_konfiguration(arbeit)


@pytest.mark.parametrize("gruppe", ["v5", "test_positiv", "test_negativ"])
def test_wav_unter_anderem_namen_in_v7s_gesperrt(arbeit, eingang, vorbereitet, gruppe):
    test = eingang[0] / "test_negativ" if gruppe == "v5" else eingang[2] / "sprecher_a/echt" / gruppe
    kopie = next((arbeit / "v7s/daten/negative").glob("*.wav"))
    kopie.write_bytes(next(test.glob("*.wav")).read_bytes())
    with pytest.raises(ValueError, match="SHA-256-Überschneidung"):
        daten.pruefe_wavs(arbeit, *eingang)


@pytest.mark.parametrize("pfad", [daten.DINNER, "v5/test_negativ/quelle_mmap",
                                 "v7/sprecher_a/echt/test_positiv/ruf.wav",
                                 "v7/sprecher_b/echt/test_negativ/befehl.wav",
                                 "features/negative/testing/unterordner/quelle_mmap"])
def test_hart_nur_mit_geprueftem_trainingspfad(arbeit, pfad):
    quellen = mining.lade_quellen(arbeit)
    ziel = arbeit / "v8s/features/hart_v7"
    dinner = MiniMmap(arbeit / daten.DINNER)
    fund = mining.Fund(0.94, next(iter(quellen)), 0, 207)
    mining.speichern(ziel, [fund], quellen, dinner)
    meta = ziel / "herkunft.json"
    herkunft = json.loads(meta.read_text())
    herkunft[0]["fund"]["pfad"] = pfad
    meta.write_text(json.dumps(herkunft))
    with pytest.raises(ValueError, match="Unzulässige Herkunft"):
        mining.pruefe_hart(ziel, quellen, dinner)


def test_kopie_der_messspur_und_eines_ausschnitts_gesperrt(arbeit):
    quellen = mining.lade_quellen(arbeit)
    quelle = next(iter(quellen))
    spur = quellen[quelle][0]
    with pytest.raises(ValueError, match="SHA-256.*dinner_party_eval"):
        mining.pruefe_spuren(quellen, [spur.copy()])
    ziel = arbeit / "v8s/features/hart_v7"
    fund = mining.Fund(0.94, quelle, 0, 207)
    dinner = [np.pad(spur[3:207], ((7, 21), (0, 0)))]
    with pytest.raises(ValueError, match="SHA-256.*dinner_party_eval"):
        mining.speichern(ziel, [fund], quellen, dinner)
    assert not ziel.exists()
    # Nach dem Abbruch neu aufbauen und die gespeicherten Werte erneut prüfen.
    dinner = MiniMmap(arbeit / daten.DINNER)
    mining.speichern(ziel, [fund], quellen, dinner)
    hart = MiniMmap(ziel / mining.MMAP)
    hart[0][0, 0] += 1
    np.save(ziel / mining.MMAP / "daten.npy", hart)
    with pytest.raises(ValueError, match="SHA-256.*Quelle"):
        mining.pruefe_hart(ziel, quellen, dinner)


def test_versteckter_testordner_in_training_gesperrt(arbeit):
    (arbeit / "features/negative/training/test_negativ").mkdir()
    with pytest.raises(ValueError, match="Quellpfad"):
        mining.lade_quellen(arbeit)


@pytest.mark.parametrize("wert", ["0", "-1", "nan", "inf", "8;andere=1"])
def test_ungueltiges_gewicht(arbeit, monkeypatch, wert):
    monkeypatch.setenv("HART_GEWICHT", wert)
    with pytest.raises(ValueError):
        daten.pruefe_konfiguration(arbeit)
