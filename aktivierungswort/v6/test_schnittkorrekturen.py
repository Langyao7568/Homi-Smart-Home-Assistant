"""Prüft die Korrekturen anhand gemockter VAD-Grenzen und Whisper-Texte."""

import pytest
import soundfile as sf

from test_schneide_vad import (
    RATE,
    VORLESETEXTE,
    Schnittsimulation,
    _abschnitt,
    _bericht,
    _clipzeile,
    _zuordnungszeilen,
    schneider,
)


def _simuliere_schnitt(tmp_path, monkeypatch, sprecher, dateiname, dauer, abschnitte):
    vorlage = "VORLESETEXT.md" if sprecher == "sprecher_a" else "VORLESETEXT-2.md"
    vorlesetext = schneider.lese_vorlesetext(VORLESETEXTE / vorlage)
    gesamttext = [wort for _, _, woerter in abschnitte for wort in woerter]
    simulation = Schnittsimulation(tmp_path, monkeypatch)
    quelle, _ = simulation.quelle(dateiname, dauer, gesamttext, abschnitte)
    schneider.schneide(quelle, tmp_path / "daten", sprecher, vorlesetext)
    return _bericht(tmp_path, sprecher)


def _positionelle_zeile(bericht, teil, nr):
    zeile, = [z for z in _zuordnungszeilen(bericht) if z.startswith(f"| {teil} / {nr} |")]
    assert zeile.endswith("| positionell (Text unsicher) |")
    warnungen = bericht.split("## Warnungen", 1)[1]
    assert any(f"Teil {teil}, Zeile {nr} (" in z and "positionell" in z
               for z in warnungen.splitlines())
    return zeile


def test_positionell_geteilte_letzte_zeilen_mit_gemurmel(tmp_path, monkeypatch):
    letzter_abschnitt = _abschnitt(12.42, 14.39, "Sei so lieb, heim will!")
    woerter = letzter_abschnitt[2]
    woerter[2].end, woerter[3].start = 13.50, 13.55
    abschnitte = [
        _abschnitt(9.73, 10.97, "Hey, wo bist du?"),
        _abschnitt(11.33, 11.93, "Honig!"),
        letzter_abschnitt,
        _abschnitt(15.31, 16.02, "Äh, das war's wohl."),
    ]

    echt, bericht = _simuliere_schnitt(tmp_path, monkeypatch, "sprecher_a", "teil_04.ogg", 17, abschnitte)

    for nr, text, quellzeit in [(9, "Sei so lieb,", "12.48–13.50 s"),
                                (10, "heim will!", "13.55–14.27 s")]:
        zeile = _positionelle_zeile(bericht, 4, nr)
        assert "12.42–14.39 s | Sei so lieb, heim will!" in zeile
        name = f"sprecher_a_neg_{nr:02d}.wav"
        clip = _clipzeile(bericht, name)
        assert (clip[4], clip[-1]) == (quellzeit, text)
        assert (echt / "negativ_hart" / name).is_file()
    verworfen = bericht.split("## Verworfene VAD-Abschnitte", 1)[1].split("## Warnungen", 1)[0]
    assert "15.31–16.02 s | teil_04.ogg | Äh, das war's wohl." in verworfen
    assert "Sei so lieb, heim will!" not in verworfen


@pytest.mark.parametrize("anruf", ["Herr", "Morgen"])
def test_positionell_geteilter_befehl_und_zwei_gegenbeispiele(tmp_path, monkeypatch, anruf):
    rufluecke = f"{anruf} Homies setzt Batterien aus."
    abschnitte = [
        _abschnitt(21.19, 23.96, "Hey Homie stellt den Wecker auf dem Viertel vor sieben."),
        _abschnitt(25.89, 27.84, rufluecke),
        _abschnitt(28.29, 29.72, "Auf die Einkaufsliste."),
        _abschnitt(30.60, 32.38, "Hey Homie, ich möchte zocken!"),
        _abschnitt(41.51, 42.33, "Hey, Mami!"),
        _abschnitt(42.85, 43.93, "Ok, Commit!"),
        _abschnitt(44.29, 45.28, "Hallo, Naomi!"),
        _abschnitt(46.18, 47.13, "Heu heulen?"),
        _abschnitt(47.68, 48.89, "Hey, wo bist du?"),
    ]

    echt, bericht = _simuliere_schnitt(tmp_path, monkeypatch, "sprecher_b", "teil_02.mp4", 50, abschnitte)

    for nr, quellzeit, text in [(4, "42.85–43.93 s", "Ok, Commit!"),
                                (6, "46.18–47.13 s", "Heu heulen?")]:
        assert f"{quellzeit} | {text}" in _positionelle_zeile(bericht, 4, nr)
        assert (echt / "negativ_hart" / f"sprecher_b_neg_{nr:02d}.wav").is_file()
    if anruf == "Herr":
        zeile = _positionelle_zeile(bericht, 3, 10)
        assert "25.89–27.84 s<br>28.29–29.72 s" in zeile
        assert "Herr Homies setzt Batterien aus.<br>Auf die Einkaufsliste." in zeile
        assert (echt / "positiv" / "sprecher_b_ruf_10.wav").is_file()
        assert _clipzeile(bericht, "sprecher_b_ruf_10.wav")[-1] == "Herr Homies"
    else:
        assert not any(z.startswith("| 3 / 10 |") for z in _zuordnungszeilen(bericht))
        verworfen = bericht.split("## Verworfene VAD-Abschnitte", 1)[1].split("## Warnungen", 1)[0]
        assert rufluecke in verworfen
        assert "Auf die Einkaufsliste." in verworfen


@pytest.mark.parametrize("luecke", [
    [(42.85, 43.93, "Psst!")],
    [(42.85, 43.93, "Ok, Commit!"), (44.73, 45.16, "Äh.")],
])
def test_positionell_verwirft_schwachen_text_und_zu_viele_gruppen(tmp_path, monkeypatch, luecke):
    abschnitte = [_abschnitt(s, e, text) for s, e, text in [
        (41.51, 42.33, "Hey, Mami!"),
        *luecke,
        (46.00, 47.00, "Hallo, Naomi!"),
    ]]

    _, bericht = _simuliere_schnitt(tmp_path, monkeypatch, "sprecher_b", "teil_02.mp4", 48, abschnitte)

    assert not any(z.startswith("| 4 / 4 |") for z in _zuordnungszeilen(bericht))
    verworfen = bericht.split("## Verworfene VAD-Abschnitte", 1)[1].split("## Warnungen", 1)[0]
    assert all(text in verworfen for _, _, text in luecke)


def test_positionelles_teilen_zerlegt_keinen_ruf_in_negative(tmp_path, monkeypatch):
    abschnitte = [
        _abschnitt(9.73, 10.97, "Hey, wo bist du?"),
        _abschnitt(11.33, 11.93, "Honig!"),
        _abschnitt(12.42, 14.39, "Sei so lieb, Hey Homi."),
    ]

    _, bericht = _simuliere_schnitt(tmp_path, monkeypatch, "sprecher_a", "teil_04.ogg", 15, abschnitte)

    zuordnung = _zuordnungszeilen(bericht)
    assert any(z.startswith("| 4 / 8 |") for z in zuordnung)
    assert not any(z.startswith(("| 4 / 9 |", "| 4 / 10 |")) for z in zuordnung)
    verworfen = bericht.split("## Verworfene VAD-Abschnitte", 1)[1].split("## Warnungen", 1)[0]
    assert "Sei so lieb, Hey Homi." in verworfen


@pytest.mark.parametrize(("start_folgewort", "schnittende"), [
    (21.77, 21.77),
    (21.85, 21.80),
    (22.07, 21.90),
])
def test_rufende_vor_dem_folgewort_stellt(tmp_path, monkeypatch, start_folgewort, schnittende):
    abschnitt = _abschnitt(21.19, 23.96, "Hey Homi stellt den Wecker auf dem Viertel vor sieben.")
    woerter = abschnitt[2]
    # Der Bericht nennt die VAD-Grenzen und die alte Clipgrenze 21.90 s.
    # Homi endet im Mock 150 ms früher. Der Start von »stellt« ist variabel.
    woerter[1].end = 21.75
    woerter[2].start, woerter[2].end = start_folgewort, 22.09
    woerter[3].start = 22.12
    echt, bericht = _simuliere_schnitt(tmp_path, monkeypatch, "sprecher_b", "teil_02.mp4", 25, [abschnitt])

    assert any(z.startswith("| 3 / 9 |") and z.endswith("| Homi-Wortzeit |")
               for z in _zuordnungszeilen(bericht))
    name = "sprecher_b_ruf_09.wav"
    assert _clipzeile(bericht, name)[4] == f"21.19–{schnittende:.2f} s"
    assert sf.info(echt / "test_positiv" / name).frames == round((schnittende - 21.19) * RATE)
