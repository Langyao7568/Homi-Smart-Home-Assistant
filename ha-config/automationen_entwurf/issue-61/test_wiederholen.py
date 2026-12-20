"""Tests für die Wecker-Wiederholung (Issue 61)."""
import copy
from datetime import datetime

import pytest
from jinja2.sandbox import ImmutableSandboxedEnvironment

import wiederholen as w

BEISPIEL = {
    "id": "homi_wecker", "alias": "Homi: Wecker", "description": "Wecker.",
    "triggers": [{"trigger": "time", "at": "input_datetime.homi_weckzeit"}],
    "conditions": [{"condition": "state", "entity_id": w.AKTIV, "state": "on"}],
    "actions": [
        {"action": "input_boolean.turn_off", "target": {"entity_id": w.AKTIV}},
        {"delay": {"seconds": 2}},
    ],
    "mode": "single",
}


def auswerten(vorlage, wiederholen, wochentag):
    """wochentag: 1 = Montag ... 7 = Sonntag (21.12.2026 ist ein Montag)."""
    env = ImmutableSandboxedEnvironment()
    jetzt = datetime(2026, 12, 20 + wochentag, 7, 0)
    zustaende = {} if wiederholen is None else {w.WIEDERHOLEN: wiederholen}
    text = env.from_string(vorlage).render(states=lambda e: zustaende.get(e, "unknown"), now=lambda: jetzt)
    return text.strip() == "True"


def test_ergaenzt_bedingung_und_umschliesst_ausschalten():
    neu = w.ergaenze_wecker(BEISPIEL)
    assert neu["conditions"][0] == BEISPIEL["conditions"][0]
    assert neu["conditions"][-1] == w.TAG_BEDINGUNG
    assert neu["actions"][0] == {"if": [w.EINMAL_BEDINGUNG], "then": [BEISPIEL["actions"][0]]}
    assert neu["actions"][1:] == BEISPIEL["actions"][1:]
    assert neu["triggers"] == BEISPIEL["triggers"]


def test_original_bleibt_unberuehrt_und_zweiter_lauf_aendert_nichts():
    vorher = copy.deepcopy(BEISPIEL)
    einmal = w.ergaenze_wecker(BEISPIEL)
    assert BEISPIEL == vorher
    assert w.ergaenze_wecker(einmal) == einmal


def test_fehlendes_ausschalten_bricht_ab():
    kaputt = copy.deepcopy(BEISPIEL)
    kaputt["actions"] = [{"delay": {"seconds": 1}}]
    with pytest.raises(SystemExit):
        w.ergaenze_wecker(kaputt)


@pytest.mark.parametrize("modus,tag,weckt", [
    ("Einmal", 1, True), ("Einmal", 6, True),
    ("Täglich", 6, True), ("Täglich", 7, True),
    ("Werktags", 1, True), ("Werktags", 5, True), ("Werktags", 6, False), ("Werktags", 7, False),
    (None, 7, True),
])
def test_wochentag_bedingung(modus, tag, weckt):
    assert auswerten(w.TAG_BEDINGUNG["value_template"], modus, tag) is weckt


@pytest.mark.parametrize("modus,schaltet_aus", [
    ("Einmal", True), ("Werktags", False), ("Täglich", False), (None, True), ("unavailable", True),
])
def test_ausschalten_nur_bei_einmal(modus, schaltet_aus):
    assert auswerten(w.EINMAL_BEDINGUNG["value_template"], modus, 1) is schaltet_aus


def test_helfer_optionen():
    assert w.HELFER["options"] == ["Einmal", "Werktags", "Täglich"]
    assert w.HELFER["initial"] == "Einmal"
