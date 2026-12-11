"""Prüft den Schnitt mit gemockten Sprachabschnitten und kurzen Transkripten."""

import sys
from copy import copy
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aktivierungswort.v6 import schneide_aufnahme as schneider  # noqa: E402


RATE = schneider.RATE
VORLESETEXTE = Path(__file__).resolve().parents[1] / "aufnahmen"


def _woerter(text, start, ende):
    woerter = text.split()
    schritt = (ende - start) / len(woerter)
    return [SimpleNamespace(word=wort, start=start + nr * schritt,
                            end=start + (nr + 0.85) * schritt)
            for nr, wort in enumerate(woerter)]


def _abschnitt(start, ende, text):
    return start, ende, _woerter(text, start + 0.06, ende - 0.06)


class Schnittsimulation:
    def __init__(self, tmp_path, monkeypatch):
        self.tmp_path = tmp_path
        self.quellen = {}
        self.whisper_laeufe = []
        self.vad_laeufe = []
        monkeypatch.setattr(schneider, "lade", self.lade)
        monkeypatch.setattr(schneider, "_vad_abschnitte", self.vad)
        monkeypatch.setattr(schneider, "_whisper_modell", lambda: self)

    def quelle(self, name, dauer, gesamttext, abschnitte=()):
        pfad = self.tmp_path / name
        pfad.write_bytes(name.encode())
        # Lineare Pegel lassen den Ursprung eines Arraysausschnitts exakt erkennen.
        marker = 0.125 * (len(self.quellen) + 1)
        audio = marker + np.arange(round(dauer * RATE), dtype=np.float32) * 2 ** -23
        codec = "aac" if pfad.suffix == ".mp4" else "opus"
        quelle = schneider.Audioquelle(pfad, audio, dauer, codec, RATE, 1, 18000, 0)
        self.quellen[pfad] = (quelle, marker, gesamttext, abschnitte)
        return pfad, audio

    def lade(self, pfad, *, mit_daten=False):
        quelle, *_ = self.quellen[pfad]
        return quelle if mit_daten else quelle.audio

    def bereich(self, audio):
        for quelle, marker, _, _ in self.quellen.values():
            anfang = round((float(audio[0]) - marker) * 2 ** 23)
            ende = anfang + audio.size
            if 0 <= anfang < ende <= quelle.audio.size:
                np.testing.assert_array_equal(audio, quelle.audio[anfang:ende])
                return quelle.pfad, anfang, ende
        pytest.fail("Der Audioausschnitt gehört zu keiner Testquelle")

    def vad(self, audio):
        pfad, anfang, ende = self.bereich(audio)
        self.vad_laeufe.append(pfad)
        return [(max(s, anfang) - anfang, min(e, ende) - anfang)
                for start, end, _ in self.quellen[pfad][3]
                for s, e in [(round(start * RATE), round(end * RATE))]
                if s < ende and e > anfang]

    def transcribe(self, audio, **optionen):
        assert optionen["word_timestamps"] is True
        pfad, anfang, ende = self.bereich(audio)
        quelle, _, gesamttext, abschnitte = self.quellen[pfad]
        self.whisper_laeufe.append((pfad, anfang / RATE, ende / RATE))
        if anfang == 0 and ende == quelle.audio.size:
            woerter = gesamttext
        else:
            woerter, = [woerter for s, e, woerter in abschnitte
                        if 0 <= round(s * RATE) - anfang <= round(0.3 * RATE)
                        and 0 <= ende - round(e * RATE) <= round(0.3 * RATE)]
        offset = anfang / RATE
        wortzeiten = [SimpleNamespace(word=w.word, start=w.start - offset, end=w.end - offset)
                      for w in woerter]
        text = " ".join(w.word for w in woerter)
        return [SimpleNamespace(text=text, words=wortzeiten)], None


def _bericht(tmp_path, sprecher):
    echt = tmp_path / "daten" / sprecher / "echt"
    return echt, (echt / "BERICHT_schnitt.md").read_text(encoding="utf-8")


def _clipzeile(bericht, dateiname):
    zeile, = [z for z in bericht.splitlines()
              if z.startswith("| ") and z.split(" | ")[0].endswith(f"/{dateiname}")]
    return [feld.strip() for feld in zeile.strip("|").split("|")]


def _zuordnungszeilen(bericht):
    return bericht.split("## Zuordnung der VAD-Abschnitte", 1)[1].split("\n## ", 1)[0].splitlines()


def test_vad_schnitt_sprecher_a_mit_geteilter_zeile_und_gemurmel(tmp_path, monkeypatch):
    sprecher = "sprecher_a"
    vorlage = schneider.lese_vorlesetext(VORLESETEXTE / "VORLESETEXT.md")
    rufe = [text.replace("Homi", "Homie") for text in vorlage.teil3]
    zeile9 = rufe[8].split(maxsplit=2)
    grenzen = [(0.5, 1.3), (1.7, 2.7), (3.7, 4.5), (6.2, 7.3), (8.8, 9.6), (10.5, 12.0),
               (13.5, 15.6), (16.2, 18.0), (18.4, 19.2), (19.6, 22.7), (23.2, 25.9),
               (26.2, 27.9), (28.2, 30.9), (31.22, 31.85)]
    texte = [*rufe[:8], " ".join(zeile9[:2]), zeile9[2], *rufe[9:], "Äh, das war's wohl."]
    abschnitte = [_abschnitt(s, e, text) for (s, e), text in zip(grenzen, texte, strict=True)]
    # Der alte Ganzdatei-Lauf lässt die sechs alleinstehenden Rufe aus.
    gesamttext = [*_woerter("Unklarer Satz vor der ersten Erkennung.", 0.6, 4.0),
                  *(wort for _, _, woerter in abschnitte[6:] for wort in woerter)]
    simulation = Schnittsimulation(tmp_path, monkeypatch)
    quelle, _ = simulation.quelle("teil_03.ogg", 33, gesamttext, abschnitte)

    schneider.schneide(quelle, tmp_path / "daten", sprecher, vorlage)

    echt, bericht = _bericht(tmp_path, sprecher)
    rufnamen = {p.name for p in echt.glob("*/*_ruf_*.wav")}
    assert rufnamen == {f"{sprecher}_ruf_{nr:02d}.wav" for nr in range(1, 13)}
    assert not list((echt / "negativ_hart").glob("*.wav"))
    assert not list((echt / "negativ").glob("*.wav"))
    assert "Fehlende Zeilen (Teil 3): keine" in bericht
    assert _clipzeile(bericht, f"{sprecher}_ruf_01.wav")[4] == "0.35–1.45 s"
    assert _clipzeile(bericht, f"{sprecher}_ruf_09.wav")[4].startswith("18.40–")
    zeile9, = [z for z in _zuordnungszeilen(bericht) if "18.40–19.20 s" in z]
    assert "19.60–22.70 s" in zeile9 and "stell die Heizung" in zeile9
    assert "Homi-Wortzeit" in zeile9
    assert "Äh, das war's wohl." in bericht.split("## Verworfene VAD-Abschnitte", 1)[1]
    assert not any("Äh, das war's wohl." in z for z in _zuordnungszeilen(bericht))
    assert all("Romy" not in _clipzeile(bericht, name)[-1] for name in rufnamen)
    assert all(pfad == quelle for pfad, _, _ in simulation.whisper_laeufe)
    np.testing.assert_allclose([lauf[1:] for lauf in simulation.whisper_laeufe],
                               [(0, 33), *((s - 0.3, e + 0.3) for s, e in grenzen)], atol=1e-8)

    simulation.whisper_laeufe.clear()
    schneider.schneide(quelle, tmp_path / "daten", sprecher, vorlage)
    assert simulation.whisper_laeufe == []
    assert _bericht(tmp_path, sprecher)[1] == bericht

    # Geänderte Abschnittsgrenzen und geänderter Datei-Hash machen alte Einträge unbrauchbar.
    abschnitte[-1] = _abschnitt(31.26, 31.85, texte[-1])
    schneider.schneide(quelle, tmp_path / "daten", sprecher, vorlage)
    assert simulation.whisper_laeufe == [(quelle, 30.96, 32.15)]
    simulation.whisper_laeufe.clear()
    quelle.write_bytes(b"Anderer Dateiinhalt")
    schneider.schneide(quelle, tmp_path / "daten", sprecher, vorlage)
    assert len(simulation.whisper_laeufe) == 1 + len(abschnitte)


@pytest.mark.parametrize("fehlstarttext", [
    "Gestern Abend habe ich noch lange am Schreibtisch gesessen.",
    "Gersten Abend habe ich noch lange am Schreibtisch gegessen.",
], ids=["wortgetreu", "zwei-hoerfehler"])
def test_vad_schnitt_sprecher_b_mit_energiepause_negativen_und_fehlstart(tmp_path, monkeypatch, fehlstarttext):
    sprecher = "sprecher_b"
    vorlage = schneider.lese_vorlesetext(VORLESETEXTE / "VORLESETEXT-2.md")
    rufe = [text.replace("Homi", "Homie") for text in vorlage.teil3]
    negative = list(vorlage.teil4)
    negative[5], negative[-1] = "heulen.", "Heimweh."
    zeile10 = rufe[9].rsplit(maxsplit=1)
    zeile12 = rufe[11].split(maxsplit=2)
    grenzen_rufe = [(1.2, 2.0), (3.0, 3.9), (5.0, 5.85), (7.0, 7.85), (9.3, 10.1),
                     (11.4, 12.9), (14.9, 17.2), (18.2, 20.6), (21.2, 24.0), (25.9, 27.8),
                     (28.3, 29.7), (30.6, 32.4), (33.3, 34.0), (34.4, 35.7)]
    grenzen_negative = [(38.9, 39.65), (40.1, 40.86), (41.1, 41.9), (42.25, 43.25), (43.6, 44.55),
                        (44.8, 45.55), (46.0, 46.55), (46.9, 47.65), (48.05, 48.95), (50.8, 52.6)]
    texte = [*rufe[:9], *zeile10, rufe[10], " ".join(zeile12[:2]), zeile12[2],
             *negative[:6], "Hey, wo", "bist du?", negative[7], " ".join(negative[8:])]
    abschnitte = [_abschnitt(s, e, text) for (s, e), text in
                  zip(grenzen_rufe + grenzen_negative, texte, strict=True)]
    vollstaendig = [list(map(copy, woerter)) for _, _, woerter in abschnitte]
    gesamttext = [wort for woerter in vollstaendig for wort in woerter]
    for woerter, zeit in [(vollstaendig[5], 12.8), (vollstaendig[6], 15.0)]:
        for wort in woerter[:2]:
            wort.start = wort.end = zeit
    # Die Kurztranskription liefert einmal keine und einmal eine zu späte Homi-Zeit.
    # Der erste Fehler soll auch dann abgefangen werden, wenn beide Wörter dieselbe Zeit haben.
    for wort in abschnitte[6][2][:2]:
        wort.start = wort.end = 15.0
    abschnitte[7][2][1].start, abschnitte[7][2][1].end = 20.02, 20.15

    simulation = Schnittsimulation(tmp_path, monkeypatch)
    fehlstart, _ = simulation.quelle("teil_01.mp4", 5, _woerter(fehlstarttext, 0.5, 4.5))
    quelle, audio = simulation.quelle("teil_02.mp4", 54, gesamttext, abschnitte)
    text_12 = []
    zeit = 0.5
    for satz in (*vorlage.teil1, *vorlage.teil2):
        ende = zeit + 0.35 * len(satz.split())
        text_12.extend(_woerter(satz, zeit, ende))
        zeit = ende + 0.45
    lange_datei, _ = simulation.quelle("teil_03.mp4", zeit, text_12)
    for start in (14.9, 18.2):
        for a, b in [(0.50, 0.58), (0.72, 0.90), (1.12, 1.31)]:
            audio[round((start + a) * RATE):round((start + b) * RATE)] = 0

    schneider.schneide([fehlstart, quelle, lange_datei], tmp_path / "daten", sprecher, vorlage)

    echt, bericht = _bericht(tmp_path, sprecher)
    rufnamen = {p.name for p in echt.glob("*/*_ruf_*.wav")}
    assert rufnamen == {f"{sprecher}_ruf_{nr:02d}.wav" for nr in range(1, 13)}
    assert {p.name for p in (echt / "negativ_hart").glob("*.wav")} == {
        f"{sprecher}_neg_{nr:02d}.wav" for nr in range(1, 11)
    }
    assert "Fehlende Zeilen (Teil 3): keine" in bericht
    assert "Fehlende Zeilen (Teil 4): keine" in bericht
    assert all("Romy" not in _clipzeile(bericht, name)[-1] for name in rufnamen)
    assert "Romy" in _clipzeile(bericht, f"{sprecher}_neg_01.wav")[-1]

    zuordnung = _zuordnungszeilen(bericht)
    heulen, = [z for z in zuordnung if "heulen." in z]
    assert heulen.strip("|").split("|")[-2].strip() == "100,0 %"
    assert sum("50.80–52.60 s" in z and "Wortzeiten (getrennter Abschnitt)" in z
               and "Sei so lieb. Heimweh." in z for z in zuordnung) == 2
    intervalle = [_clipzeile(bericht, f"{sprecher}_neg_{nr:02d}.wav")[4] for nr in (9, 10)]
    (start9, ende9), (start10, ende10) = (list(map(float, s.removesuffix(" s").split("–")))
                                         for s in intervalle)
    assert 50.6 < start9 < ende9 <= start10 < ende10 <= 52.75
    assert start10 == pytest.approx(abschnitte[-1][2][-1].start, abs=0.16)
    assert sum("Energiepause" in z for z in zuordnung) == 2
    for nr in (7, 8):
        clip = echt / "positiv" / f"{sprecher}_ruf_{nr:02d}.wav"
        assert sf.info(clip).duration == pytest.approx(0.72, abs=0.025)
    assert any("33.30–34.00 s" in z and "34.40–35.70 s" in z for z in zuordnung)
    assert not any("25.90–27.80 s" in z and "28.30–29.70 s" in z for z in zuordnung)

    quellzeile, = [z for z in bericht.splitlines() if z.startswith(f"| {fehlstart.name} |")]
    assert f"Fehlstart (Doppel von {lange_datei.name}), nicht verwendet" in quellzeile
    assert set(simulation.vad_laeufe) == {quelle}
    sprachclips = list((echt / "negativ").glob("*.wav"))
    referenzen = list((echt.parent / "referenzen").glob("*.wav"))
    assert sprachclips and len(referenzen) == 3
    for clip in sprachclips + referenzen:
        assert _clipzeile(bericht, clip.name)[3] == lange_datei.name


def test_vad_romy_ersetzt_keinen_fehlenden_ruf_und_letzter_versuch_zaehlt(tmp_path, monkeypatch):
    sprecher = "sprecher_a"
    vorlage = schneider.lese_vorlesetext(VORLESETEXTE / "VORLESETEXT.md")
    texte = list(vorlage.teil3[:7])
    texte[3] = "Hey Romy."
    texte.append(texte[-1].replace("im Büro", "im Buro"))
    texte.extend(vorlage.teil3[7:])
    abschnitte = [_abschnitt(nr * 3, nr * 3 + 0.9, text) for nr, text in enumerate(texte, 1)]
    gesamttext = [wort for _, _, woerter in abschnitte for wort in woerter]
    simulation = Schnittsimulation(tmp_path, monkeypatch)
    quelle, _ = simulation.quelle("rufe.ogg", 42, gesamttext, abschnitte)

    schneider.schneide(quelle, tmp_path / "daten", sprecher, vorlage)

    echt, bericht = _bericht(tmp_path, sprecher)
    rufnamen = {p.name for p in echt.glob("*/*_ruf_*.wav")}
    assert len(rufnamen) == 11
    assert all("Romy" not in _clipzeile(bericht, name)[-1] for name in rufnamen)
    assert _clipzeile(bericht, f"{sprecher}_ruf_07.wav")[4].startswith("24.00–")
    verworfen = bericht.split("## Verworfene VAD-Abschnitte", 1)[1]
    assert "21.00–21.90 s" in verworfen and "Hey Romy." in verworfen
