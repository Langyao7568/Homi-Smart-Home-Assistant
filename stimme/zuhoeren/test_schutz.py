import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import pytest

from schutz import (VERSUCHE, Versuch, hat_wiederholung, kompressionsrate, mit_schutz, nur_prompt, pruefe)

PROMPT = "Homi, Saugi, Saros, Dyson, Sonos."

ECHTE_BEFEHLE = [
    "Homi, schalte das Licht im Wohnzimmer aus.", "Mach das Bürolicht blau.",
    "Stell die Heizung im Bad auf 21 Grad.", "Dimme die Küche auf 30%.", "Homi, wie spät ist es?",
    "Saugi soll die Küche saugen.", "Stell einen Timer auf 15 Minuten.", "Schalte den Dyson auf Stufe 3.",
    "Spiel Musik auf Sonos im Büro.", "Weck mich um 6.30 Uhr.", "Ja.", "Homi.", "Nein, nein.",
    "Homi, Saugi soll saugen.", "Stell das Schlafzimmer auf 18 Grad.",
    "Homi, mach im Wohnzimmer, in der Küche und im Bad das Licht an und stell die Heizung auf 20 Grad.",
]


@pytest.mark.parametrize("text", ECHTE_BEFEHLE)
def test_echte_befehle_bestehen(text):
    dauer = max(1.0, len(text.split()) / 3.0)  # normales Sprechtempo ca. 3 Wörter/s
    assert pruefe(text, dauer, PROMPT) is None


@pytest.mark.parametrize("text,grund", [
    ("Homi, Saugi, Saugi, Saugi, Saugi, Saugi, Saugi, Saugi", "nur Vokabel-Hinweis"),
    ("Homi, Saugi, Saros, Dyson, Sonos.", "nur Vokabel-Hinweis"),
    ("Homi, Saugi, Saros, Dyson, Sonos, Dyson, Sonos, Dyson, Sonos.", "nur Vokabel-Hinweis"),
    ("Untertitelung des ZDF, 2020", "bekannte Halluzination"),
    ("Untertitel im Auftrag des ZDF für funk, 2017", "bekannte Halluzination"),
    ("Vielen Dank fürs Zuschauen!", "bekannte Halluzination"),
    ("Sous-titrage ST' 501", "bekannte Halluzination"),
    ("die Zwangsfahrzei, die Zwangsfahrzei, die Zwangsfahrzei, die Zw", "Wiederholungsschleife"),
    ("Nájunká, Nájunká, Nájunká, Nájunká", "Wiederholungsschleife"),
    ("es war ein schöner Tag und dann war ich im Park und habe viel gesehen und gehört", "zu viele Wörter für die Sprechdauer"),
])
def test_halluzinationen_werden_verworfen(text, grund):
    assert pruefe(text, 1.0 if grund.startswith("zu viele") else 3.0, PROMPT) == grund


def test_leerer_text_ist_erlaubt():
    assert pruefe("", 0.0, PROMPT) is None


def test_wiederholung_grenzen():
    assert not hat_wiederholung("an an")
    assert hat_wiederholung("an an an")
    assert hat_wiederholung("mach das mach das mach das")
    assert not hat_wiederholung("mach das Licht an und mach das Radio an")


def test_kompressionsrate():
    assert kompressionsrate("Homi, wie spät ist es?") < 1.5
    assert kompressionsrate("Saugi, " * 40) > 2.4


def test_nur_prompt_braucht_zwei_woerter():
    assert not nur_prompt("Homi.", PROMPT)
    assert nur_prompt("Homi, Saugi", PROMPT)  # Anfang des Hinweises
    assert nur_prompt("Homi, Sonos, Dyson", PROMPT)
    assert nur_prompt("Homi, Saugi, Saugi", PROMPT)
    assert not nur_prompt("Homi, Sonos an", PROMPT)


GROSSER_PROMPT = "Homi, Saugi, Saros, Dyson, Sonos, Schlafzimmer, Wohnzimmer, Küche, Bürolicht, Musik."


def test_nur_prompt_laesst_kurze_befehle_aus_hinweiswoertern_durch():
    assert not nur_prompt("Wohnzimmer, Musik.", GROSSER_PROMPT)
    assert not nur_prompt("Saugi Küche", GROSSER_PROMPT)
    assert nur_prompt("Schlafzimmer, Wohnzimmer, Küche.", GROSSER_PROMPT)
    assert nur_prompt("Homi, Saugi.", GROSSER_PROMPT)


def test_mit_schutz_nimmt_ersten_guten_versuch():
    antworten = iter(["Homi, Saugi, Saugi, Saugi, Saugi", "Ja."])
    gesehen = []

    def dekodiere(v: Versuch) -> str:
        gesehen.append(v)
        return next(antworten)

    erg = mit_schutz(dekodiere, 0.5, PROMPT)
    assert erg.text == "Ja."
    assert erg.versuche == 2
    assert gesehen == list(VERSUCHE[:2])
    assert erg.verworfen and erg.verworfen[0].startswith("nur Vokabel-Hinweis")


def test_mit_schutz_alles_verworfen_gibt_leer():
    erg = mit_schutz(lambda v: "Untertitelung des ZDF, 2020", 1.0, PROMPT)
    assert erg.text == ""
    assert erg.versuche == len(VERSUCHE)
    assert erg.grund_leer == "alle Versuche verworfen"


def test_versuchsfolge():
    assert VERSUCHE[0] == Versuch(beam=5, mit_prompt=True, no_repeat=0, temperatur=0.0)  # wie das Add-on
    assert any(not v.mit_prompt for v in VERSUCHE)
    assert VERSUCHE[-1].temperatur > 0
    assert all(v.no_repeat for v in VERSUCHE[1:])
