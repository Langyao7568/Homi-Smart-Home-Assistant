"""GpuErkenner mit echtem Modell (nur auf Wunsch). Eigener pytest-Lauf: lädt torch,
darf nicht im selben Prozess wie test_modell_cpu.py laufen (OpenMP-Konflikt).

HOMI_MODELL_TEST=klein -> whisper-tiny auf der CPU (prüft nur den Code-Weg)
HOMI_MODELL_TEST=gpu   -> turbo fp16 auf der GPU (HOMI_GPU_MODELL: Ordner oder HF-Name)
"""
import os
import sys
from pathlib import Path

HIER = Path(__file__).parent
sys.path.insert(0, str(HIER))

import pytest

import schutz
from server import AUFWAERM_DATEI, PROMPT, lese_wav

ART = os.environ.get("HOMI_MODELL_TEST", "")
pytestmark = pytest.mark.skipif(ART not in ("klein", "gpu"), reason="HOMI_MODELL_TEST=klein|gpu setzen")
PROBEN = HIER / "proben"


@pytest.fixture(scope="module")
def gpu():
    from erkenner import GpuErkenner

    if ART == "klein":
        return GpuErkenner("openai/whisper-tiny", PROMPT, device="cpu", dtype="fp32")
    return GpuErkenner(os.environ.get("HOMI_GPU_MODELL", "openai/whisper-large-v3-turbo"), PROMPT)


def test_alle_versuche_laufen(gpu, monkeypatch):
    """Jeder Versuch (Prompt, Sperre, ohne Prompt, Temperatur) läuft mit geteiltem Encoder durch."""
    gesehen = []

    def immer_verwerfen(text, dauer, prompt):
        gesehen.append(text)
        return "Test"

    monkeypatch.setattr(schutz, "pruefe", immer_verwerfen)
    erg = gpu.erkenne(lese_wav(AUFWAERM_DATEI), 1.5)
    assert erg.text == "" and erg.versuche == len(schutz.VERSUCHE)
    assert len(gesehen) == len(schutz.VERSUCHE)
    assert all(t for t in gesehen), gesehen
    assert not any(t.startswith(PROMPT) for t in gesehen), "Vokabel-Hinweis nicht abgeschnitten"


def test_aufwaermsatz(gpu):
    erg = gpu.erkenne(lese_wav(AUFWAERM_DATEI), 1.5)
    assert erg.text
    if ART == "gpu":
        assert "spät" in erg.text.lower()


@pytest.mark.skipif(ART != "gpu", reason="nur mit turbo aussagekräftig")
def test_ja_im_rauschen_keine_schleife(gpu):
    """Ausreißer der Messung: 'Ja.' in 5 dB Rauschen wurde zu 'Homi, Saugi, Saugi, …'."""
    erg = gpu.erkenne(lese_wav(PROBEN / "s23_hedda_rauschen5dB.wav"), 0.6)
    print(erg)
    assert "saugi" not in erg.text.lower()
    assert schutz.pruefe(erg.text, 1.0, PROMPT) is None


@pytest.mark.skipif(ART != "gpu", reason="nur mit turbo aussagekräftig")
def test_zahlen_und_raum(gpu):
    t = gpu.erkenne(lese_wav(PROBEN / "s03_hedda_sauber.wav"), 2.5).text.lower()
    assert "21" in t and "bad" in t and "heizung" in t, t


@pytest.mark.skipif(ART != "gpu", reason="nur mit turbo aussagekräftig")
def test_kurzes_ja(gpu):
    # s23_homi_sauber wird schon in der Messung zu "Hiya!" (Add-on: "Ya!"), daher Thorsten.
    assert "ja" in schutz.woerter(gpu.erkenne(lese_wav(PROBEN / "s23_thorsten_sauber.wav"), 0.5).text)
