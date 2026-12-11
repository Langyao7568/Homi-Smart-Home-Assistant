"""Lokale Tests für v6 mit synthetischen Wortzeiten und Audiosignalen."""

import builtins
import csv
import hashlib
import json
import re
import runpy
import subprocess
import sys
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from os import getpid
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aktivierungswort.v6.texte_v6 import (  # noqa: E402
    BEFEHLE, HARTE_NEGATIVE, RUFE, lese_vorlesetext, textlisten, validiere_sprecher,
)

RATE = 16000
V6 = Path(__file__).resolve().parent
VORLESETEXTE = {
    "sprecher_a": V6.parent / "aufnahmen" / "VORLESETEXT.md",
    "sprecher_b": V6.parent / "aufnahmen" / "VORLESETEXT-2.md",
}
TESTZEILEN = {3, 6, 9, 12}
MANIFEST_SPALTEN = ["datei", "art", "stimme", "test", "text", "beschreibung"]


@pytest.fixture
def vorlesetext():
    return lese_vorlesetext(VORLESETEXTE["sprecher_a"])


def synthetische_wortzeiten(vorlesetext):
    woerter = []
    zeit = 0.6

    def spreche(text, pause, wortdauer=0.28, wortluecke=0.04):
        nonlocal zeit
        anfang = len(woerter)
        for wort in text.split():
            woerter.append({"start": zeit, "ende": zeit + wortdauer, "wort": wort})
            zeit += wortdauer + wortluecke
        zeit += pause
        return slice(anfang, len(woerter))

    for satz in vorlesetext.teil1:
        spreche(satz.replace("Bäcker", "Becker"), 0.28, wortdauer=0.36)
    ende_teil1 = len(woerter)
    zeit += 1.50
    for zeile in vorlesetext.teil2:
        spreche(zeile.replace("Donnerstag", "Donerstag"), 0.42)
    ende_teil2 = len(woerter)
    zeit += 1.50

    rufe = {}
    for nr, ruf in enumerate(vorlesetext.teil3, 1):
        if nr == 3:
            spreche("Hey Homi!", 0.07)
            ruf = "Hei Homi!"
        if nr == 7:
            spreche(ruf, 2.0)
            ruf = ruf.replace("Büro", "Buro")
        if nr == 8:
            spreche("Hey Hommi, wie wird", 0.07)
        rufe[nr] = spreche(ruf, 2.0)
        if nr == 8:
            spreche("Hey Romy.", 2.0)
    zeit += 1.50

    negative = {
        nr: spreche(text, 1.1)
        for nr, text in enumerate(vorlesetext.teil4, 1)
    }
    return woerter, ende_teil1, ende_teil2, rufe, negative


@pytest.fixture
def aufnahme(vorlesetext):
    return synthetische_wortzeiten(vorlesetext)


@pytest.fixture(autouse=True)
def keine_modelle(monkeypatch):
    importiere = builtins.__import__

    def importiere_ohne_modelle(name, *args, **kwargs):
        if name.split(".", 1)[0] in {"faster_whisper", "qwen_tts", "torch"}:
            pytest.fail(f"Unerwarteter Modellimport im Test: {name}")
        return importiere(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", importiere_ohne_modelle)


@pytest.fixture
def schneider(keine_modelle, monkeypatch):
    from aktivierungswort.v6 import schneide_aufnahme

    aufnahme_teile = schneide_aufnahme._aufnahme_teile
    quellen = {}

    def erfasse_quellen(*args, **kwargs):
        teile = aufnahme_teile(*args, **kwargs)
        quellen.clear()
        for teil in teile:
            abschnitte = []
            gruppe = []
            for wort in teil.woerter:
                # Die bisherigen Testtranskripte haben künstlich kurze Pausen.
                if gruppe and wort.start - gruppe[-1].ende > 0.08:
                    abschnitte.append(gruppe)
                    gruppe = []
                gruppe.append(wort)
            if gruppe:
                abschnitte.append(gruppe)
            sha256 = hashlib.sha256(teil.quelle.pfad.read_bytes()).hexdigest()
            quellen[sha256] = (teil.quelle.audio, abschnitte)
        return teile

    def vad_mock(audio):
        quellton, abschnitte = next(quelle for quelle in quellen.values()
                                    if np.shares_memory(audio, quelle[0]))
        offset = (audio.ctypes.data - quellton.ctypes.data) // audio.itemsize
        grenzen = ((round(gruppe[0].start * RATE) - offset,
                    round(gruppe[-1].ende * RATE) - offset) for gruppe in abschnitte)
        return [(max(0, a), min(len(audio), b)) for a, b in grenzen if b > 0 and a < len(audio)]

    def whisper_abschnitt_mock(_audio, sha256, _out, anfang, ende, _modell):
        _, abschnitte = quellen[sha256]
        mitte = (anfang + ende) / (2 * RATE)
        gruppe = min(abschnitte, key=lambda g: abs((g[0].start + g[-1].ende) / 2 - mitte))
        start = anfang / RATE
        return " ".join(w.text for w in gruppe), [
            {"start": w.start - start, "ende": w.ende - start, "wort": w.text} for w in gruppe
        ]

    monkeypatch.setattr(schneide_aufnahme, "_aufnahme_teile", erfasse_quellen)
    monkeypatch.setattr(schneide_aufnahme, "_vad_abschnitte", vad_mock)
    monkeypatch.setattr(schneide_aufnahme, "_transkribiere_abschnitt", whisper_abschnitt_mock)
    return schneide_aufnahme


@pytest.fixture
def erzeuger(keine_modelle):
    from aktivierungswort.v6 import erzeuge_v6

    return erzeuge_v6


def test_parser_fuer_beide_vorlesetexte():
    a, b = map(lese_vorlesetext, VORLESETEXTE.values())
    assert len(a.teil1) > 4 and len(b.teil1) > 4
    assert a.teil1[0].startswith("Heute Morgen")
    assert b.teil1[0].startswith("Gestern Abend")
    assert len(a.teil2) == len(b.teil2) == 6
    assert a.teil2[1] == "Wirklich? Das hätte ich nicht gedacht!"
    assert b.teil2[1] == "Moment, das stimmt so nicht!"
    assert len(a.teil3) == len(b.teil3) == 12
    assert a.teil3[:6] == b.teil3[:6] == (
        "Hey Homi.", "Hey Homi?", "Hey Homi!", "Hey Homi.", "Hey Homi,", "Heeey Homi.",
    )
    assert all(text_a != text_b for text_a, text_b in zip(a.teil3[6:], b.teil3[6:]))
    assert all("(" not in text and ")" not in text for text in a.teil3 + b.teil3)
    assert a.teil4 == b.teil4 == (
        "Hey Romy.", "Hey Tommy.", "Hey Mami.", "Okay, komm mit.", "Hallo Naomi.",
        "Heu holen.", "Hey, wo bist du?", "Honig.", "Sei so lieb.", "Heimweg.",
    )


@pytest.mark.parametrize("sprecher", VORLESETEXTE)
def test_textlisten_zweckbindung(sprecher):
    vorlesetext = lese_vorlesetext(VORLESETEXTE[sprecher])
    rufe, befehle, harte_negative = textlisten(vorlesetext)
    assert set(RUFE + vorlesetext.teil3[:6]) <= set(rufe)
    assert set(BEFEHLE + vorlesetext.teil3[6:]) <= set(befehle)
    assert set(HARTE_NEGATIVE + vorlesetext.teil4) <= set(harte_negative)
    assert all(re.search(r"\bho+m+i(?:e)?\b", text.lower().replace("ho-mi", "homi"))
               for text in rufe + befehle)
    assert all(not re.search(r"\bhey[\W_]+homi\b", text, flags=re.IGNORECASE)
               for text in harte_negative)


def test_erzeugung_beschraenkt_auf_textlisten(tmp_path, erzeuger, vorlesetext):
    argumente = ["--out", str(tmp_path), "--sprecher", "sprecher_a",
                 "--vorlesetext", str(VORLESETEXTE["sprecher_a"]), "--trocken"]
    with pytest.raises(SystemExit) as fehler:
        erzeuger.main([*argumente, "--text", "Freier Text."])
    assert fehler.value.code == 2
    referenz = erzeuger.Referenz("sprecher_a", 1, tmp_path / "dummy.wav", "Synthetische Testreferenz.")
    erlaubter_clip, = erzeuger.erstelle_plan([referenz], 1, 0, 0, vorlesetext)
    with pytest.raises(ValueError, match="Textlisten"):
        erzeuger.erzeuge_clips(tmp_path, [replace(erlaubter_clip, text="Freier Text.")], vorlesetext)


@pytest.mark.parametrize("teil, erster_text", [
    ("teil3", "Hallo, guten Morgen."),
    ("teil4", "Hey Homi."),
])
def test_erzeugungsplan_prueft_zweckbindung(erzeuger, vorlesetext, teil, erster_text):
    erweitert = replace(vorlesetext, **{teil: (erster_text, *getattr(vorlesetext, teil)[1:])})
    with pytest.raises(ValueError):
        erzeuger.erstelle_plan([], 1, 1, 1, erweitert)


@pytest.mark.parametrize("sprecher", ["sprecher_A", "sprecher_ab", "../sprecher_a", "sprecher_a\n"])
def test_ungueltiger_sprecher_wird_abgewiesen(sprecher):
    with pytest.raises(ValueError):
        validiere_sprecher(sprecher)


def test_dateien_enthalten_keinen_alten_sprechernamen():
    alter_name = "mari" "ella"
    treffer = [
        pfad.name for pfad in (*sorted(V6.glob("*.py")), V6 / "LIESMICH.md")
        if alter_name in pfad.read_text(encoding="utf-8").casefold()
    ]
    assert treffer == []


def test_finde_rufe_mit_wiederholungen_und_nachbarwoertern(aufnahme, schneider, vorlesetext):
    woerter, _, _, rufe, _ = aufnahme
    ergebnis = schneider.finde_rufe(woerter, vorlesetext)
    assert [nr for nr, _, _, _ in ergebnis] == list(range(1, 13))
    for nr, start, ende, text in ergebnis:
        i = rufe[nr].start
        assert text == " ".join(w["wort"] for w in woerter[i:i + 2])
        assert start == pytest.approx(max(woerter[i - 1]["ende"], woerter[i]["start"] - 0.15))
        assert ende == pytest.approx(min(woerter[i + 2]["start"], woerter[i + 1]["ende"] + 0.15))
        assert "Romy" not in text


def test_finde_negative(aufnahme, schneider, vorlesetext):
    woerter, _, _, _, negative = aufnahme
    ergebnis = schneider.finde_negative(woerter, vorlesetext)
    assert [name for name, _, _, _ in ergebnis] == list(vorlesetext.teil4)
    for nr, (_, start, ende, text) in enumerate(ergebnis, 1):
        phrase = woerter[negative[nr]]
        assert text == " ".join(w["wort"] for w in phrase)
        assert start == pytest.approx(phrase[0]["start"] - 0.15)
        assert ende == pytest.approx(phrase[-1]["ende"] + 0.15)

    ohne_vierte_zeile = woerter[:negative[4].start] + woerter[negative[4].stop:]
    assert [name for name, *_ in schneider.finde_negative(ohne_vierte_zeile, vorlesetext)] == [
        text for nr, text in enumerate(vorlesetext.teil4, 1) if nr != 4
    ]


def test_finde_referenzen_an_satzgrenzen(aufnahme, schneider, vorlesetext):
    woerter, ende_teil1, _, _, _ = aufnahme
    fliess = woerter[:ende_teil1]
    ergebnis = schneider.finde_referenzen(woerter, vorlesetext)
    assert len(ergebnis) == 3
    vorheriges_ende = 0.0
    for start, ende, text in ergebnis:
        assert vorheriges_ende <= start < ende <= fliess[-1]["ende"]
        assert 8.0 <= ende - start <= 14.0
        i = next(i for i, wort in enumerate(fliess) if wort["start"] == pytest.approx(start))
        j = next(j for j, wort in enumerate(fliess) if wort["ende"] == pytest.approx(ende))
        assert i == 0 or fliess[i - 1]["wort"].endswith((".", "!", "?"))
        assert fliess[j]["wort"].endswith((".", "!", "?"))
        assert text == " ".join(wort["wort"] for wort in fliess[i:j + 1])
        vorheriges_ende = ende


def test_schnitt_sprecher_b_mit_whisper_cache_und_pcm_ausgabe(tmp_path, schneider, monkeypatch):
    sprecher = "sprecher_b"
    vorlesepfad = VORLESETEXTE[sprecher]
    vorlesetext = lese_vorlesetext(vorlesepfad)
    woerter, _, ende_teil2, _, negative = synthetische_wortzeiten(vorlesetext)
    out = tmp_path / "daten"
    sprecherordner = out / sprecher
    quelle = tmp_path / "testsignal.wav"
    whisper_laeufe = []
    transkript = [
        SimpleNamespace(start=wort["start"], end=wort["ende"], word=wort["wort"])
        for wort in woerter
    ]

    def transkribiere(audio, **optionen):
        whisper_laeufe.append(optionen)
        assert optionen["word_timestamps"] is True
        assert audio.ndim == 1
        return [SimpleNamespace(words=transkript)], None

    importiere = builtins.__import__

    def importiere_whisper_mock(name, *args, **kwargs):
        if name == "faster_whisper":
            return SimpleNamespace(
                WhisperModel=lambda *_args, **_kwargs: SimpleNamespace(transcribe=transkribiere),
            )
        return importiere(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", importiere_whisper_mock)
    eingangsrate = 32000
    dauer = woerter[-1]["ende"] + 0.5
    t = np.arange(round(dauer * eingangsrate)) / eingangsrate
    sprache_ende = woerter[ende_teil2 - 1]["ende"]
    sprache_dauer = sprache_ende - woerter[0]["start"]
    pegel = np.where(t < sprache_ende + 0.1, 0.12, 0.30)
    audio = pegel * np.sin(2 * np.pi * 440 * t)
    audio += np.random.default_rng(42).uniform(-0.02, 0.02, size=len(t))
    _, start, ende, _ = schneider.finde_rufe(woerter, vorlesetext)[2]
    audio[int(start * eingangsrate) - 80:round(ende * eingangsrate) + 80] = 0
    sf.write(quelle, np.column_stack((0.9 * audio, 1.1 * audio)), eingangsrate, subtype="PCM_16")

    argumente = [str(quelle), "--out", str(out), "--sprecher", sprecher,
                 "--vorlesetext", str(vorlesepfad)]
    schneider.main(argumente)
    assert len(whisper_laeufe) == 1
    assert set(out.iterdir()) == {sprecherordner}
    cache = sprecherordner / "aufnahme_whisper_cache.json"
    cachedaten = json.loads(cache.read_text(encoding="utf-8"))
    assert cachedaten["woerter"] == woerter
    echt = sprecherordner / "echt"
    referenzen = sprecherordner / "referenzen"
    ausgaben = {
        "positiv": {f"{sprecher}_ruf_{nr:02d}.wav" for nr in range(1, 13) if nr not in TESTZEILEN},
        "test_positiv": {f"{sprecher}_ruf_{nr:02d}.wav" for nr in TESTZEILEN},
        "negativ_hart": {f"{sprecher}_neg_{nr:02d}.wav" for nr in range(1, 11)},
    }
    for ordner, namen in ausgaben.items():
        assert {pfad.name for pfad in (echt / ordner).glob("*.wav")} == namen
    assert {pfad.name for pfad in referenzen.iterdir()} == {
        f"{sprecher}_ref_{nr}.{endung}" for nr in range(1, 4) for endung in ("wav", "txt")
    }
    for pfad in out.rglob("*.wav"):
        info = sf.info(pfad)
        assert (info.samplerate, info.channels, info.subtype) == (RATE, 1, "PCM_16")
    for nr, (_, _, text) in enumerate(schneider.finde_referenzen(woerter, vorlesetext), 1):
        assert (referenzen / f"{sprecher}_ref_{nr}.txt").read_text(encoding="utf-8").strip() == text

    sprache = sorted((echt / "negativ").glob("*.wav"))
    assert len(sprache) == int(np.ceil(sprache_dauer / 3))
    for pfad in sprache:
        assert re.fullmatch(rf"{sprecher}_sprache_\d{{4}}\.wav", pfad.name)
        signal, _ = sf.read(pfad)
        assert len(signal) == 3 * RATE
        assert 0.05 < np.max(np.abs(signal)) < 0.25

    bericht = echt / "BERICHT_schnitt.md"
    bericht_text = bericht.read_text(encoding="utf-8")
    assert "dBFS" in bericht_text and "Hei Homi!" in bericht_text
    assert f"{sprecher}_ruf_03.wav" in bericht_text
    assert re.search(r"still|leise", bericht_text, flags=re.IGNORECASE)

    # Der zweite Schnitt meldet den fehlenden Eintrag und entfernt dessen alte Datei.
    cachedaten["woerter"] = woerter[:negative[4].start] + woerter[negative[4].stop:]
    cache.write_text(json.dumps(cachedaten, ensure_ascii=False), encoding="utf-8")
    schneider.main(argumente)
    assert len(whisper_laeufe) == 1
    assert not (echt / "negativ_hart" / f"{sprecher}_neg_04.wav").exists()
    assert re.search(r"Fehlende Zeilen \(Teil 4\):.*\b4\b", bericht.read_text(encoding="utf-8"))


def schreibe_ogg_opus(pfad, signal, rate, av):
    with av.open(str(pfad), mode="w") as datei:
        strom = datei.add_stream("libopus", rate=rate)
        strom.layout = "mono"
        strom.bit_rate = 18000
        frame = av.AudioFrame.from_ndarray(signal[None, :], format="fltp", layout="mono")
        frame.sample_rate = rate
        for paket in strom.encode(frame):
            datei.mux(paket)
        for paket in strom.encode(None):
            datei.mux(paket)


def schreibe_mp4_aac(pfad, dauer, av):
    rate = 48000
    zeit = np.arange(round(dauer * rate)) / rate
    signal = np.stack((0.4 * np.sin(2 * np.pi * 440 * zeit),
                       0.2 * np.sin(2 * np.pi * 880 * zeit))).astype(np.float32)
    with av.open(str(pfad), mode="w") as datei:
        strom = datei.add_stream("aac", rate=rate)
        strom.layout = "stereo"
        strom.bit_rate = 128000
        frame = av.AudioFrame.from_ndarray(signal, format="fltp", layout="stereo")
        frame.sample_rate = rate
        frame.pts = 0
        frame.time_base = Fraction(1, rate)
        for paket in strom.encode(frame):
            datei.mux(paket)
        for paket in strom.encode(None):
            datei.mux(paket)


def schreibe_cache(quelle, cache, woerter):
    sha256 = hashlib.sha256(quelle.read_bytes()).hexdigest()
    cache.mkdir(parents=True, exist_ok=True)
    (cache / f"{sha256}.json").write_text(
        json.dumps({"sha256": sha256, "woerter": woerter}, ensure_ascii=False), encoding="utf-8",
    )


def berichtszeile(bericht, datei):
    zeile, = [z for z in bericht.splitlines() if z.startswith(f"| {datei} |")]
    return [feld.strip() for feld in zeile.strip("|").split("|")]


@pytest.mark.parametrize(("endung", "reihenfolge"), [
    ("ogg", (1, 2, 3, 4)),
    ("ogg", (3, 4, 1, 2)),
    ("wav", (3, 4, 1, 2)),
], ids=["opus", "opus-vertauscht", "wav-vertauscht"])
def test_schnitt_mehrerer_dateien_mit_teilcaches(tmp_path, schneider, aufnahme, endung, reihenfolge):
    if endung == "ogg":
        av = pytest.importorskip("av", reason="PyAV fehlt für den OGG/Opus-Test")
        try:
            av.Codec("libopus", "w")
        except av.codec.codec.UnknownCodecError:
            pytest.skip("Der Opus-Encoder libopus fehlt in PyAV")

    woerter, ende_teil1, ende_teil2, _, negative = aufnahme
    sprecher = "sprecher_a"
    out = tmp_path / "daten"
    sprecherordner = out / sprecher
    quellordner = tmp_path / "quellen"
    quellordner.mkdir()
    (quellordner / "notiz.txt").write_text("Kein Audio", encoding="utf-8")
    grenzen = [0, ende_teil1, ende_teil2, negative[1].start, len(woerter)]
    eingangsrate = 48000
    pfade, dauern, lokal = {}, {}, {}
    for nr, teil in enumerate(reihenfolge, 1):
        pfad = quellordner / f"aufnahme_{nr:02d}.{endung}"
        pfade[teil] = pfad
        a, b = grenzen[teil - 1:teil + 1]
        versatz = woerter[a]["start"] - 0.6
        lokal[teil] = [
            {"start": round(w["start"] - versatz, 2), "ende": round(w["ende"] - versatz, 2),
             "wort": w["wort"]}
            for w in woerter[a:b]
        ]
        dauern[teil] = lokal[teil][-1]["ende"] + 0.5
        t = np.arange(round(dauern[teil] * eingangsrate)) / eingangsrate
        signal = (0.25 * np.sin(2 * np.pi * (300 + 50 * teil) * t)).astype(np.float32)
        if endung == "ogg":
            schreibe_ogg_opus(pfad, signal, eingangsrate, av)
        else:
            sf.write(pfad, signal, eingangsrate, subtype="PCM_16")
        schreibe_cache(pfad, sprecherordner / "aufnahme_whisper_cache", lokal[teil])

    optionen = ["--sprecher", sprecher, "--out", str(out),
                "--vorlesetext", str(VORLESETEXTE[sprecher])]
    schneider.main([str(quellordner), *optionen])
    echt = sprecherordner / "echt"
    referenzen = sprecherordner / "referenzen"
    assert len(list(echt.glob("*/*_ruf_*.wav"))) == 12
    assert len(list((echt / "negativ_hart").glob("*.wav"))) == 10
    assert len(list(referenzen.glob("*.wav"))) == len(list(referenzen.glob("*.txt"))) == 3
    berichtspfad = echt / "BERICHT_schnitt.md"
    bericht = berichtspfad.read_text(encoding="utf-8")
    gesamtdauer = sum(dauern.values()) + 3 * 1.5
    assert re.search(rf"Gesamtdauer[^\n]*{re.escape(f'{gesamtdauer:.2f}')} s", bericht)

    for teil, pfad in pfade.items():
        _, dauer, codec, rate, kanaele, bitrate, pegel, zuordnung, quote = berichtszeile(
            bericht, pfad.name,
        )
        assert float(dauer.removesuffix(" s")) == pytest.approx(dauern[teil], abs=0.01)
        assert codec == ("opus" if endung == "ogg" else "pcm_s16le")
        assert (rate, kanaele, pegel) == ("48000 Hz", "1", "0.00 %")
        assert float(bitrate.removesuffix(" kbit/s")) > 0
        assert zuordnung == f"Teil {teil}"
        assert 60 < float(quote.removesuffix(" %")) <= 100

    for teil, datei, woerter_clip in [
        (3, f"echt/positiv/{sprecher}_ruf_01.wav", lokal[3][:2]),
        (4, f"echt/negativ_hart/{sprecher}_neg_01.wav", lokal[4][:2]),
    ]:
        start = woerter_clip[0]["start"] - 0.15
        ende = woerter_clip[-1]["ende"] + 0.15
        offset = sum(dauern[n] + 1.5 for n in range(1, teil))
        _, _, _, quelle, quellzeit, gesamtzeit, _ = berichtszeile(bericht, datei)
        assert quelle == pfade[teil].name
        assert quellzeit == f"{start:.2f}–{ende:.2f} s"
        assert gesamtzeit == f"{start + offset:.2f}–{ende + offset:.2f} s"

        clip, rate = sf.read(sprecherordner / datei)
        quelle = schneider.lade(pfade[teil])
        assert rate == RATE
        assert clip == pytest.approx(quelle[round(start * RATE):round(ende * RATE)], abs=1 / 32768)

    _, _, _, quelle, *_ = berichtszeile(bericht, f"referenzen/{sprecher}_ref_1.wav")
    assert quelle == pfade[1].name
    sprachquellen = {
        z.strip("|").split("|")[3].strip()
        for z in bericht.splitlines() if z.startswith(f"| echt/negativ/{sprecher}_sprache_")
    }
    assert sprachquellen == {pfade[1].name, pfade[2].name}

    schneider.main([*(str(pfade[nr]) for nr in reversed(reihenfolge)), *optionen])
    assert berichtspfad.read_text(encoding="utf-8") == bericht


def test_schnitt_mit_stereo_aac_mp4_und_kurzer_unklarer_aufnahme(tmp_path, schneider, aufnahme):
    av = pytest.importorskip("av", reason="PyAV fehlt für den MP4/AAC-Test")
    try:
        av.Codec("aac", "w")
    except av.codec.codec.UnknownCodecError:
        pytest.skip("Der AAC-Encoder fehlt in PyAV")

    sprecher = "sprecher_a"
    out = tmp_path / "daten"
    sprecherordner = out / sprecher
    cache = sprecherordner / "aufnahme_whisper_cache"
    quellordner = tmp_path / "quellen"
    quellordner.mkdir()
    mehrteilig = quellordner / "aufnahme_01.mp4"
    kurz = quellordner / "aufnahme_02.mp4"

    woerter, _, ende_teil2, _, _ = aufnahme
    versatz = woerter[ende_teil2]["start"] - 0.6
    teil_3_und_4 = [
        {"start": w["start"] - versatz, "ende": w["ende"] - versatz, "wort": w["wort"]}
        for w in woerter[ende_teil2:]
    ]
    unklarer_text = "Quarz kristallisiert unter Druck."
    unklare_woerter = [
        {"start": 0.6 + i * 0.32, "ende": 0.88 + i * 0.32, "wort": wort}
        for i, wort in enumerate(unklarer_text.split())
    ]
    schreibe_mp4_aac(mehrteilig, teil_3_und_4[-1]["ende"] + 0.5, av)
    schreibe_mp4_aac(kurz, 5, av)
    schreibe_cache(mehrteilig, cache, teil_3_und_4)
    schreibe_cache(kurz, cache, unklare_woerter)

    audio = schneider.lade(kurz)
    assert audio.ndim == 1 and len(audio) / RATE == pytest.approx(5, abs=0.03)
    # Beide Frequenzen behalten beim Mitteln genau den halben Eingangspegel.
    spektrum = np.abs(np.fft.rfft(audio[RATE:2 * RATE])) * 2 / RATE
    assert spektrum[[440, 880]] == pytest.approx([0.2, 0.1], abs=0.008)

    schneider.main([str(quellordner), "--sprecher", sprecher, "--out", str(out),
                    "--vorlesetext", str(VORLESETEXTE[sprecher])])
    echt = sprecherordner / "echt"
    bericht = (echt / "BERICHT_schnitt.md").read_text(encoding="utf-8")
    for pfad, zuordnung in [(mehrteilig, "Teil 3+4"), (kurz, "unklar")]:
        felder = berichtszeile(bericht, pfad.name)
        assert felder[2:5] == ["aac", "48000 Hz", "2"]
        assert felder[7] == zuordnung
    kurz_dauer = berichtszeile(bericht, kurz.name)[1]
    assert float(kurz_dauer.removesuffix(" s")) == pytest.approx(5, abs=0.03)
    assert f"- {kurz.name} – {unklarer_text}" in bericht.splitlines()

    rufe = list(echt.glob("*/*_ruf_*.wav"))
    negative = list((echt / "negativ_hart").glob("*.wav"))
    assert len(rufe) == 12 and len(negative) == 10
    for pfad in rufe + negative:
        felder = berichtszeile(bericht, pfad.relative_to(sprecherordner).as_posix())
        assert felder[3] == mehrteilig.name
        info = sf.info(pfad)
        assert (info.samplerate, info.channels, info.subtype) == (RATE, 1, "PCM_16")


def test_whisper_cache_wird_je_datei_geschrieben_und_erneuert(tmp_path, schneider, monkeypatch):
    sprecher = "sprecher_a"
    out = tmp_path / "daten"
    erste = tmp_path / "erste.wav"
    zweite = tmp_path / "zweite.wav"
    cache = out / sprecher / "aufnahme_whisper_cache"
    erwartete_woerter = {
        pegel: [{"start": 0.6, "ende": 0.88, "wort": "Hey"},
                {"start": 0.92, "ende": 1.20, "wort": wort}]
        for pegel, wort in [(0.125, "Homi."), (0.25, "Romy."), (0.375, "Tommy.")]
    }
    modellaufrufe = []

    def lade_whisper_mock(*_args, **_optionen):
        transkriptionen = []
        modellaufrufe.append(transkriptionen)

        def transkribiere(audio, **optionen):
            assert audio.shape == (2 * RATE,)
            assert optionen["word_timestamps"] is True
            pegel = float(audio[0])
            transkriptionen.append(pegel)
            woerter = [
                SimpleNamespace(start=w["start"], end=w["ende"], word=w["wort"])
                for w in erwartete_woerter[pegel]
            ]
            return [SimpleNamespace(words=woerter)], None

        return SimpleNamespace(transcribe=transkribiere)

    importiere = builtins.__import__

    def importiere_whisper_mock(name, *args, **kwargs):
        if name == "faster_whisper":
            return SimpleNamespace(WhisperModel=lade_whisper_mock)
        return importiere(name, *args, **kwargs)

    def pruefe_cache(quelle, pegel):
        sha256 = hashlib.sha256(quelle.read_bytes()).hexdigest()
        pfad = cache / f"{sha256}.json"
        assert json.loads(pfad.read_text(encoding="utf-8")) == {
            "sha256": sha256, "woerter": erwartete_woerter[pegel],
        }
        return pfad

    sf.write(erste, np.full(2 * RATE, 0.125), RATE, subtype="PCM_16")
    sf.write(zweite, np.full(2 * RATE, 0.25), RATE, subtype="PCM_16")
    argumente = [str(erste), str(zweite), "--sprecher", sprecher, "--out", str(out),
                 "--vorlesetext", str(VORLESETEXTE[sprecher])]
    with monkeypatch.context() as mock:
        mock.setattr(builtins, "__import__", importiere_whisper_mock)
        schneider.main(argumente)
        assert modellaufrufe == [[0.125, 0.25]]
        pruefe_cache(erste, 0.125)
        alter_cache = pruefe_cache(zweite, 0.25)

        sf.write(zweite, np.full(2 * RATE, 0.375), RATE, subtype="PCM_16")
        schneider.main(argumente)
        assert modellaufrufe == [[0.125, 0.25], [0.375]]
        pruefe_cache(erste, 0.125)
        assert pruefe_cache(zweite, 0.375) != alter_cache

    # Ohne Whisper-Mock greift wieder die Import-Sperre der Fixture.
    schneider.main(argumente)
    schneider.main([str(erste), *argumente[2:]])
    einzelcache = out / sprecher / "aufnahme_whisper_cache.json"
    assert json.loads(einzelcache.read_text(encoding="utf-8"))["woerter"] == erwartete_woerter[0.125]
    pruefe_cache(erste, 0.125).unlink()
    schneider.main(argumente)
    pruefe_cache(erste, 0.125)


def test_lade_mit_ffmpeg_wenn_pyav_fehlt(tmp_path, schneider, monkeypatch):
    quelle = tmp_path / "pegel.wav"
    rate = 32000
    nativ = np.tile(np.array([1.2, -1.0, 0.5, -0.3], dtype="<f4"), rate // 2)
    mono = np.full(RATE, 0.1, dtype="<f4")
    sf.write(quelle, nativ.reshape(-1, 2), rate, subtype="FLOAT")
    importiere = builtins.__import__
    befehle = []

    def ohne_pyav(name, *args, **kwargs):
        if name == "av":
            raise ModuleNotFoundError("PyAV fehlt", name=name)
        return importiere(name, *args, **kwargs)

    def ffmpeg_mock(befehl, *, check, capture_output):
        befehle.append(befehl[0])
        assert check and capture_output and str(quelle) in befehl
        if befehl[0] == "ffprobe":
            roh = json.dumps({"streams": [{"codec_name": "pcm_f32le", "sample_rate": str(rate),
                                           "channels": 2, "bit_rate": str(rate * 2 * 32)}]}).encode()
        else:
            assert befehl[0] == "ffmpeg" and befehl[-3:] == ["-f", "f32le", "-"]
            if "-ar" in befehl:
                assert befehl[-7:-3] == ["-af", "pan=mono|c0=0.5*c0+0.5*c1", "-ar", str(RATE)]
                roh = mono.tobytes()
            else:
                assert "-af" not in befehl and "-ac" not in befehl
                roh = nativ.tobytes()
        return SimpleNamespace(stdout=roh)

    monkeypatch.setattr(builtins, "__import__", ohne_pyav)
    monkeypatch.setattr(subprocess, "run", ffmpeg_mock)
    daten = schneider.lade(quelle, mit_daten=True)
    assert (daten.codec, daten.abtastrate, daten.kanaele) == ("pcm_f32le", rate, 2)
    assert (daten.dauer, daten.bitrate, daten.pegelanteil) == (1, rate * 2 * 32, 0.5)
    assert np.array_equal(daten.audio, mono)
    assert befehle == ["ffprobe", "ffmpeg", "ffmpeg"]
    befehle.clear()
    assert np.array_equal(schneider.lade(quelle), mono)
    assert befehle == ["ffprobe", "ffmpeg"]


def test_ueberpegel_wird_gemeldet_und_pcm_skaliert(tmp_path, schneider, vorlesetext):
    quelle = tmp_path / "pegel.wav"
    pegel = np.array([1.2, -1.2, 0.6, -0.6, 0.2, -0.2, 0.1, -0.1], dtype=np.float32)
    audio = np.resize(pegel, 2 * RATE)
    sf.write(quelle, audio, RATE, subtype="FLOAT")
    woerter = [
        {"start": 0.6, "ende": 0.88, "wort": "Hey"},
        {"start": 0.92, "ende": 1.20, "wort": "Homi."},
    ]
    sprecher = "sprecher_a"
    sprecherordner = tmp_path / sprecher
    sprecherordner.mkdir()
    (sprecherordner / "aufnahme_whisper_cache.json").write_text(
        json.dumps({"sha256": hashlib.sha256(quelle.read_bytes()).hexdigest(), "woerter": woerter}),
        encoding="utf-8",
    )

    schneider.schneide(quelle, tmp_path, sprecher, vorlesetext)
    echt = sprecherordner / "echt"
    clip, = echt.glob("*/*_ruf_*.wav")
    signal, rate = sf.read(clip)
    assert sf.info(clip).subtype == "PCM_16"
    assert rate == RATE
    assert np.max(np.abs(signal)) == pytest.approx(0.95, abs=1 / 32768)
    soll = audio[round(0.45 * RATE):round(1.35 * RATE)] * (0.95 / 1.2)
    np.testing.assert_allclose(signal, soll, rtol=0, atol=1 / 32768)

    bericht = (echt / "BERICHT_schnitt.md").read_text(encoding="utf-8")
    assert berichtszeile(bericht, quelle.name)[6] == "25.00 %"
    warnungen = bericht.split("## Warnungen", 1)[1]
    assert quelle.name in warnungen and "25.00 %" in warnungen
    assert clip.name in warnungen and "auf Spitze 0,95 skaliert" in warnungen


@pytest.mark.parametrize("sprecher", VORLESETEXTE)
def test_trocken_plan_ist_deterministisch_und_v5_kompatibel(tmp_path, monkeypatch, capsys, sprecher):
    sprecherordner = tmp_path / sprecher
    referenzen = sprecherordner / "referenzen"
    referenzen.mkdir(parents=True)
    for nr in (2, 1):
        pfad = referenzen / f"{sprecher}_ref_{nr}.wav"
        sf.write(pfad, np.zeros(800, dtype=np.float32), RATE, subtype="PCM_16")
        pfad.with_suffix(".txt").write_text("Synthetische Testreferenz.", encoding="utf-8")

    def kein_externer_prozess(*args, **kwargs):
        pytest.fail("Der Trockenlauf darf keinen externen Prozess starten")

    monkeypatch.setattr(subprocess, "run", kein_externer_prozess)
    argumente = [
        str(V6 / "erzeuge_v6.py"), "--out", str(tmp_path), "--sprecher", sprecher,
        "--vorlesetext", str(VORLESETEXTE[sprecher]), "--trocken",
        "--rufe", "7", "--befehle", "5", "--hart", "3",
    ]
    monkeypatch.setattr(sys, "argv", argumente)

    def lauf():
        try:
            runpy.run_path(argumente[0], run_name="__main__")
        except SystemExit as ausgang:
            assert ausgang.code in (None, 0)

    lauf()
    manifest = sprecherordner / "manifest.csv"
    erster_plan = manifest.read_bytes()
    lauf()
    assert manifest.read_bytes() == erster_plan
    assert "30 Clips" in capsys.readouterr().out
    with manifest.open(encoding="utf-8", newline="") as datei:
        leser = csv.DictReader(datei)
        assert leser.fieldnames == MANIFEST_SPALTEN
        zeilen = list(leser)

    assert len({z["datei"] for z in zeilen}) == len(zeilen) == 30
    assert all(z["stimme"] in {f"{sprecher}_r1", f"{sprecher}_r2"} for z in zeilen)
    vorlesetext = lese_vorlesetext(VORLESETEXTE[sprecher])
    texte = dict(zip(("rufe", "befehle", "hart"), textlisten(vorlesetext)))
    for nr in (1, 2):
        stimme = f"{sprecher}_r{nr}"
        plan = [z for z in zeilen if z["stimme"] == stimme]
        assert Counter(z["art"] for z in plan) == {"rufe": 7, "befehle": 5, "hart": 3}
        assert [z["test"] for z in plan] == ["0", "0", "0", "0", "1"] * 3
        for z in plan:
            assert re.fullmatch(rf"roh/{z['art']}/{stimme}_\d{{3}}\.wav", z["datei"])
            assert z["text"] in texte[z["art"]]
            assert re.search(r"\btempo (?:0\.9|1\.0|1\.1)\b", z["beschreibung"])
    assert set(tmp_path.iterdir()) == {sprecherordner}
    assert list((sprecherordner / "roh").rglob("*.wav")) == []


@pytest.mark.parametrize("faktor", [0.9, 1.0, 1.1])
def test_zeitstreckung_haelt_grundfrequenz(faktor, erzeuger):
    frequenz = 263.0
    signal = np.sin(2 * np.pi * frequenz * np.arange(RATE) / RATE).astype(np.float32)
    gestreckt = erzeuger.zeitstrecken(signal, RATE, faktor)
    assert len(gestreckt) == pytest.approx(len(signal) / faktor, abs=1)
    fenster = np.hanning(len(gestreckt))
    frequenzen = np.fft.rfftfreq(len(gestreckt), 1 / RATE)
    spitze = np.argmax(np.abs(np.fft.rfft(gestreckt * fenster)))
    assert frequenzen[spitze] == pytest.approx(frequenz, rel=0.03)


def test_ollama_sperre_vor_systemabfragen(tmp_path, monkeypatch, erzeuger):
    sperre = tmp_path / "OLLAMA_BELEGT.txt"
    sperre.touch()

    def kein_externer_prozess(*args, **kwargs):
        pytest.fail("Die Ollama-Sperre muss vor dem externen Prozess greifen")

    monkeypatch.setattr(subprocess, "run", kein_externer_prozess)
    with pytest.raises(RuntimeError, match=r"OLLAMA_BELEGT\.txt"):
        erzeuger.pruefe_sperre([sperre])


@pytest.mark.parametrize(("pid_versatz", "kommando", "blockiert"), [
    pytest.param(0, ["python.exe", "v6/erzeuge_v6.py"], False, id="eigener-prozess"),
    pytest.param(-1, ["timeout", "20000", "python.exe", "v6/erzeuge_v6.py"], False, id="elternprozess"),
    pytest.param(-2, ["bash", "-c", "python.exe v6/erzeuge_v6.py --out v6/test"], False, id="bash-vorfahre"),
    pytest.param(1, ["python.exe", "v5/erzeuge_v5.py"], True, id="fremde-erzeugung-v5"),
    pytest.param(1, ["python.exe", "v6/erzeuge_v6.py"], True, id="fremde-erzeugung-v6"),
    pytest.param(1, ["bash", "-c", "python.exe v6/erzeuge_v6.py --out v6/test"], True, id="fremde-bash"),
    pytest.param(1, ["bash", "nacht_v5.sh"], True, id="fremder-nachtlauf"),
    pytest.param(1, ["python", "train.py"], True, id="fremdes-training"),
    pytest.param(1, ["python.exe", "train_v5.py"], True, id="training-v5"),
    pytest.param(1, ["bash", "trainieren.sh"], True, id="trainieren"),
    pytest.param(1, ["bash", "trainieren_v.sh"], True, id="trainieren-v"),
    pytest.param(1, ["python.exe", "training/merkmale.py"], True, id="trainingspfad"),
    pytest.param(1, ["python.exe", r"TRAINING\merkmale.py"], True, id="trainingspfad-windows"),
    pytest.param(1, ["powershell.exe", "ConstrainedLanguage"], False, id="constrained-language"),
    pytest.param(1, ["python.exe", "Constraint"], False, id="constraint"),
    pytest.param(1, ["python.exe", "restrained"], False, id="restrained"),
    pytest.param(1, [
        "powershell.exe", "-NoProfile", "-NoExit", "-Command",
        "try { if ($ExecutionContext.SessionState.LanguageMode -ne 'FullLanguage') "
        "{ throw 'ConstrainedLanguage' } } catch {}",
    ], False, id="powershell-desktop"),
    pytest.param(1, ["python.exe", "messe_test.py"], True, id="fremde-messung"),
])
def test_prozesssperre(pid_versatz, kommando, blockiert, monkeypatch, erzeuger):
    eigene_pid = getpid()
    vorfahren = [SimpleNamespace(pid=eigene_pid - 1), SimpleNamespace(pid=eigene_pid - 2)]
    prozess = SimpleNamespace(info={"pid": eigene_pid + pid_versatz, "name": kommando[0], "cmdline": kommando})
    monkeypatch.setitem(sys.modules, "psutil", SimpleNamespace(
        Process=lambda: SimpleNamespace(parents=lambda: vorfahren),
        process_iter=lambda _felder: [prozess],
    ))
    gpu_abfragen = []
    monkeypatch.setattr(erzeuger, "gpu_frei", lambda *werte: gpu_abfragen.append(werte))

    if blockiert:
        with pytest.raises(RuntimeError, match="Eine andere Erzeugung"):
            erzeuger.pruefe_sperre(sperrdateien=())
        assert gpu_abfragen == []
    else:
        erzeuger.pruefe_sperre(sperrdateien=())
        assert len(gpu_abfragen) == 1


@pytest.mark.parametrize("belegt, frei, blockiert", [
    (10, 8, False),
    (16, 8, False),
    (18, 8, True),
    (18, 6, False),
])
def test_gpu_sperre_vergleicht_freien_vram(belegt, frei, blockiert, monkeypatch, erzeuger):
    monkeypatch.setitem(sys.modules, "psutil", SimpleNamespace(
        Process=lambda: SimpleNamespace(parents=lambda: ()),
        process_iter=lambda _felder: (),
    ))
    monkeypatch.setattr(erzeuger, "gpu_belegt_bytes", lambda: belegt * 1024**3)

    if blockiert:
        with pytest.raises(RuntimeError, match="VRAM"):
            erzeuger.pruefe_sperre(sperrdateien=(), vram_gesamt_gb=24, vram_frei_gb=frei)
    else:
        erzeuger.pruefe_sperre(sperrdateien=(), vram_gesamt_gb=24, vram_frei_gb=frei)
