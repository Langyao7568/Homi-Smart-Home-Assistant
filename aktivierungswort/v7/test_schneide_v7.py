"""Synthetische Tablet-Signale ohne Whisper-Modell."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aktivierungswort.v6 import schneide_aufnahme as v6
from aktivierungswort.v7 import schneide_v7 as schnitt
from aktivierungswort.v7.zuordnung import Aufnahme, SPRECHER, lese_zuordnung

RATE = v6.RATE
BEFEHLE = ["Hey Homi, Licht an"]


def woerter(text):
    return [v6.Wort(0.2 + i * 0.3, 0.5 + i * 0.3, w, v6.norm(w)) for i, w in enumerate(text.split())]


def test_nullpausen_und_kurze_wortpause():
    ton = np.full(RATE // 4, 0.03)
    ruf = np.r_[ton, np.zeros(1600), ton]
    pause = np.zeros(RATE // 2)
    audio = np.r_[pause, ruf, pause, ruf / 5, pause]
    (a, b), (c, d) = schnitt.segmente(audio, "rufe")
    assert a < RATE // 2 and b <= c and d > len(audio) - RATE // 2
    assert np.count_nonzero(audio[a:b]) == np.count_nonzero(audio[c:d]) == 2 * len(ton)
    assert len(schnitt.segmente(audio, "befehl")) == 1
    assert not schnitt.segmente(np.zeros(3 * RATE), "rufe")


@pytest.mark.parametrize("anruf", ["Hey", "Hallo", "Ey", "Hei"])
def test_ruf_mit_v6_rand(anruf):
    x = np.r_[np.zeros(3200), np.ones(9600), np.zeros(4800)]
    clips, grund = schnitt.aufteilen(x, woerter(f"{anruf} Homi"), "rufe", BEFEHLE)
    assert not grund
    np.testing.assert_array_equal(clips["positiv"], x[800:15200])


@pytest.mark.parametrize("text", ["Hey", "Hallo", "Hei unklar", "Ey …", "Hey Homi ja", "unklar", "… …"])
def test_unsicherer_ruf_bis_zum_letzten_sprachframe(text):
    x = np.r_[np.zeros(3200), np.ones(6400), np.zeros(1600), np.ones(6400), np.zeros(6400)]
    clips, grund = schnitt.aufteilen(x, woerter(text), "rufe", BEFEHLE)
    assert not grund and set(clips) == {"positiv"}
    np.testing.assert_array_equal(clips["positiv"], x[800:20000])


@pytest.mark.parametrize("dauer, gueltig", [(0.69, False), (0.7, True), (2.2, True), (2.21, False)])
def test_dauer_des_gesamten_rufabschnitts(dauer, gueltig):
    x = np.ones(round(RATE * dauer))
    clips, grund = schnitt.aufteilen(x, woerter("Hey"), "rufe", BEFEHLE)
    assert ("positiv" in clips) == gueltig
    assert bool(grund) != gueltig


def test_stille_ist_kein_ruf():
    clips, grund = schnitt.aufteilen(np.zeros(RATE), woerter("Hey Homi"), "rufe", BEFEHLE)
    assert not clips and "Sprache" in grund


@pytest.mark.parametrize("text", ["Hoi", "Homi", "Hey Homi Hey Homi", "Herr Homi", "Licht an", ""])
def test_unklar_oder_mehrfach(text):
    clips, grund = schnitt.aufteilen(np.ones(2 * RATE), woerter(text), "rufe", BEFEHLE)
    assert not clips and grund


def test_befehl_ohne_ueberschneidung_auch_bei_ueberlappenden_wortzeiten():
    x = np.r_[np.ones(12800), -np.ones(RATE)]
    w = woerter(BEFEHLE[0])
    w[2] = v6.Wort(0.76, 1.1, "Licht", "licht")
    clips, grund = schnitt.aufteilen(x, w, "befehl", BEFEHLE)
    assert not grund and np.all(clips["positiv"] == 1) and np.all(clips["negativ"] == -1)
    x[12800:] = 0
    clips, grund = schnitt.aufteilen(x, w, "befehl", BEFEHLE)
    assert set(clips) == {"positiv"} and "still" in grund


def test_befehl_ohne_ruf_ist_nur_negativ():
    for text in ("Licht an", "Homi Licht an", "… Homi Licht an", "… Licht an"):
        w = woerter(text)
        x = np.arange(2 * RATE)
        clips, grund = schnitt.aufteilen(x, w, "befehl", BEFEHLE)
        assert set(clips) == {"negativ"} and grund == "Befehl ohne Ruf"
        assert clips["negativ"][0] == round(w[-2].start * RATE)
    for text in ("Hoi", "Homi", "… …", "Licht Homi an"):
        clips, grund = schnitt.aufteilen(np.ones(RATE), woerter(text), "befehl", BEFEHLE)
        assert not clips and grund


@pytest.mark.parametrize("text", ["hey unklar Licht an", "… ey … Licht an", "hey … … an"])
def test_unsicherer_ruf_bis_zum_ersten_befehlswort(text):
    w = woerter(text)
    start = next(t.start for t in w if t.laut in ("hey", "ey"))
    grenze = round(next(t.start for t in w if t.laut in ("licht", "an")) * RATE)
    x = np.r_[np.ones(grenze), -np.ones(RATE)]
    clips, grund = schnitt.aufteilen(x, w, "befehl", BEFEHLE)
    assert not grund
    assert np.all(clips["positiv"] == 1) and np.all(clips["negativ"] == -1)
    assert len(clips["positiv"]) == grenze - round((start - v6.RAND) * RATE)


@pytest.mark.parametrize("pegel", [0, 0.2])
def test_energiegrenze_ohne_sicheres_befehlswort(pegel):
    x = np.r_[np.ones(RATE), np.full(3200, pegel), -np.ones(RATE)]
    clips, grund = schnitt.aufteilen(x, woerter("Hey … unklar"), "befehl", BEFEHLE)
    assert set(clips) == {"positiv"} and "kein sicheres Befehlswort" in grund
    np.testing.assert_array_equal(clips["positiv"], x[800:17600])


def test_abgleich_ueber_abschnittsgrenzen():
    soll = ["Hey Homi mach das Licht an", "Hey Homi mach die Musik leiser", "Hey Homi gute Nacht"]
    texte = [woerter(t) for t in ("Hey … mach das Licht an", "Hey Homi", "mach die …", "leiser", "gute Nacht")]
    treffer = list(schnitt._abgleich(texte, soll))
    assert [set(t.values()) for t in treffer] == [{0}, set(), {1}, {1}, {2}]


def test_doppelbefehl_mit_pause_und_cache(tmp_path, monkeypatch):
    a = Aufnahme("test.m4a", SPRECHER[0], "2m", "befehl", "test")
    soll = ["Hey Homi mach es wärmer", "Hey Homi gute Nacht"]
    text = "hey unklar mach es wärmer hey homie gute nacht"
    # 300 ms Pause: ein Whisper-Abschnitt, aber zwei getrennte Rufe.
    x = np.r_[np.full(12800, 0.2), np.full(14400, -0.2), np.zeros(4800),
              np.full(9600, 0.3), np.full(9600, -0.3)]
    sf.write(tmp_path / a.datei, x, RATE, format="WAV")
    aufrufe = []

    def transkribiere(audio, **kwargs):
        aufrufe.append(len(audio))
        words = [SimpleNamespace(word=w.text, start=w.start + 0.3 * (i >= 5), end=w.ende + 0.3 * (i >= 5))
                 for i, w in enumerate(woerter(text))]
        return [SimpleNamespace(text=text, words=words)], None

    monkeypatch.setattr(v6, "_whisper_modell", lambda: SimpleNamespace(transcribe=transkribiere))
    daten, bericht = tmp_path / "daten", tmp_path / "bericht.md"
    for _ in range(2):
        schnitt.schneide(tmp_path, {a.kennung: a}, soll, daten, bericht)
    assert aufrufe == [len(x)]
    inhalt = bericht.read_text(encoding="utf-8")
    assert inhalt.count("| geteilt |") == 2 and "1.85–" in inhalt
    assert "2 Rufe, 2 Befehlsteile, 0 verworfen" in inhalt
    for klasse, faktor in (("positiv", 1), ("negativ", -1)):
        clips = sorted((daten / a.sprecher / "echt" / a.ziel(klasse)).glob("*.wav"))
        assert len(clips) == 2
        for p, pegel in zip(clips, [0.2, 0.3]):
            signal, _ = sf.read(p)
            assert np.allclose(signal[signal != 0], faktor * pegel, atol=0.0001)


def test_schnitt_cache_bericht_und_rollentrennung(tmp_path, monkeypatch):
    daten, bericht = tmp_path / "daten", tmp_path / "schnitt.md"
    aufnahmen = {}
    for i, s in enumerate(SPRECHER):
        for j, rolle in enumerate(("train", "test")):
            a = Aufnahme(f"quelle{i}{j}.m4a", s, f"{j+1}m", "befehl", rolle)
            aufnahmen[a.kennung] = a
            ton = np.full(22000, 0.1 * (i + 1) + j * 0.01)
            sf.write(tmp_path / a.datei, np.tile(np.r_[ton, np.zeros(RATE)], 3), RATE, format="WAV")

    aufrufe = []

    def transkribiere(audio, **kwargs):
        assert kwargs["word_timestamps"] and not kwargs["vad_filter"]
        aufrufe.append(len(audio))
        text = ["Hoi unbekannt", BEFEHLE[0], "Ey unbekannt Licht an"][len(aufrufe) % 3]
        words = [SimpleNamespace(word=w.text, start=w.start, end=w.ende) for w in woerter(text)]
        return [SimpleNamespace(text=text, words=words)], None

    monkeypatch.setattr(v6, "_whisper_modell", lambda: SimpleNamespace(transcribe=transkribiere))
    schnitt.schneide(tmp_path, aufnahmen, BEFEHLE, daten, bericht)
    monkeypatch.setattr(v6, "_whisper_modell", lambda: pytest.fail("Cache wurde nicht benutzt"))
    schnitt.schneide(tmp_path, aufnahmen, BEFEHLE, daten, bericht)
    assert len(aufrufe) == 12
    for s in SPRECHER:
        assert len(list((daten / "hoerprobe").glob(f"{s}_*.wav"))) == 3
        echt = daten / s / "echt"
        for k in ("positiv", "negativ", "test_positiv", "test_negativ", "verworfen"):
            dateien = list((echt / k).glob("*.wav"))
            assert len(dateien) == 2
            for p in dateien:
                info = sf.info(p)
                assert info.samplerate == RATE and info.channels == 1 and info.subtype == "PCM_16"
                if k != "verworfen":
                    assert ("_2m_" in p.name) == k.startswith("test_")
    text = bericht.read_text(encoding="utf-8")
    assert text.count("2 Rufe, 2 Befehlsteile, 1 verworfen") == 4
    assert "| Regel |" in text and text.count("| Befehlsabgleich |") == 4
    assert "hoi …" in text and "kein eindeutiger Ruf" in text and "unbekannt" not in text


def test_zusaetzliche_unsichere_hoerproben_je_sprecher(tmp_path, monkeypatch):
    daten, bericht = tmp_path / "daten", tmp_path / "schnitt.md"
    aufnahmen = {}
    texte = ["Hey Homi"] * 4 + ["Hey unklar", "unbekannt", "Ey unklar", "Hey", "Hoi"]
    for i, s in enumerate(SPRECHER):
        a = Aufnahme(f"quelle{i}.m4a", s, "2m", "rufe", "train")
        aufnahmen[a.kennung] = a
        ton = np.full(RATE, 0.1 * (i + 1))
        sf.write(tmp_path / a.datei, np.tile(np.r_[ton, np.zeros(RATE)], len(texte)), RATE, format="WAV")

    folge = iter(texte * len(SPRECHER))

    def transkribiere(*args):
        text = next(folge)
        return text, [dict(wort=w.text, start=w.start, ende=w.ende) for w in woerter(text)]

    monkeypatch.setattr(v6, "_transkribiere_abschnitt", transkribiere)
    schnitt.schneide(tmp_path, aufnahmen, BEFEHLE, daten, bericht)
    for s in SPRECHER:
        nummern = {int(p.stem.split("_")[-1]) for p in (daten / "hoerprobe").glob(f"{s}_*.wav")}
        assert len(nummern & {1, 2, 3, 4}) == len(nummern & {5, 6, 7, 8}) == 3
        assert (daten / s / "echt" / "verworfen" / f"{s}_2m_rufe_09.wav").is_file()
    text = bericht.read_text(encoding="utf-8")
    assert text.count("| sicher |") == text.count("| unsicheres Homi |") == 8
    assert text.count("abgebrochener Ruf (hoi)") == 2
    assert "unklar" not in text and "unbekannt" not in text


def test_doppelte_quelle_mit_verschiedenen_rollen(tmp_path):
    a = dict(datei="test.m4a", sprecher="sprecher_a", abstand="2m", art="rufe", rolle="test")
    pfad = tmp_path / "zuordnung.json"
    pfad.write_text(json.dumps({"dateien": [a, dict(a, rolle="train", abstand="1m")]}))
    with pytest.raises(ValueError, match="Doppelte Zuordnung"):
        lese_zuordnung(pfad)
