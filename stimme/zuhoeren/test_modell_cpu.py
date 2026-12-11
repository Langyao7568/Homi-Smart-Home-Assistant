"""VAD, CPU-Rückfall und der ganze Dienst mit echten Modellen (nur auf Wunsch).
Dieser Prozess lädt nie torch; die GPU läuft wie im Betrieb im GpuProzess.

HOMI_MODELL_TEST=klein -> tiny (GPU-Prozess auf der CPU)  |  =gpu -> turbo wie im Betrieb
HOMI_GPU_MODELL / HOMI_CPU_MODELL: Ordner oder HF-Namen
"""
import asyncio
import os
import sys
from pathlib import Path

HIER = Path(__file__).parent
sys.path.insert(0, str(HIER))

import numpy as np
import pytest

import schutz
from server import AUFWAERM_DATEI, PROMPT, Dienst, lese_wav

ART = os.environ.get("HOMI_MODELL_TEST", "")
pytestmark = pytest.mark.skipif(ART not in ("klein", "gpu"), reason="HOMI_MODELL_TEST=klein|gpu setzen")
PROBEN = HIER / "proben"
rng = np.random.default_rng(1)


def rosa(sekunden, pegel):
    n = int(16000 * sekunden)
    f = np.fft.rfft(rng.standard_normal(n))
    f /= np.sqrt(np.maximum(np.arange(len(f)), 1))
    x = np.fft.irfft(f, n)
    return (pegel * x / np.abs(x).max()).astype(np.float32)


@pytest.fixture(scope="module")
def teile():
    from erkenner import CpuErkenner, Sprachpruefer
    from gpu_prozess import GpuProzess

    if ART == "klein":
        cpu = CpuErkenner("tiny", PROMPT, threads=4)
        gpu = GpuProzess("openai/whisper-tiny", PROMPT, device="cpu", dtype="fp32", zeitlimit_s=30)
    else:
        cpu = CpuErkenner(os.environ.get("HOMI_CPU_MODELL", "mobiuslabsgmbh/faster-whisper-large-v3-turbo"), PROMPT)
        gpu = GpuProzess(os.environ.get("HOMI_GPU_MODELL", "openai/whisper-large-v3-turbo"), PROMPT,
                         zeitlimit_s=5, aufwaerm=lese_wav(AUFWAERM_DATEI))
    gpu.starten()
    yield gpu, cpu, Sprachpruefer()
    gpu.stoppen()


def test_vad(teile):
    vad = teile[2]
    assert vad.sprechdauer(np.zeros(32000, np.float32)) == 0
    for pegel in (0.05, 0.3):
        assert vad.sprechdauer(rosa(3, pegel)) < 0.2
    for p in sorted(PROBEN.glob("*.wav")) + [AUFWAERM_DATEI]:
        assert vad.sprechdauer(lese_wav(p)) > 0.3, p.name


def test_cpu_rueckfall(teile):
    erg = teile[1].erkenne(lese_wav(AUFWAERM_DATEI), 1.5)
    assert erg.text and not erg.verworfen
    if ART == "gpu":
        assert "spät" in erg.text.lower()
        erg = teile[1].erkenne(lese_wav(PROBEN / "s23_hedda_rauschen5dB.wav"), 0.6)
        assert "saugi" not in erg.text.lower()


def _dienst(teile):
    gpu, cpu, vad = teile
    return Dienst(gpu=gpu, lade_cpu=lambda: cpu, sprachpruefer=vad.sprechdauer, zeitlimit_s=30)


@pytest.mark.parametrize("audio", [np.zeros(48000, np.float32), rosa(3, 0.05), rosa(3, 0.3)],
                         ids=["stille", "leises-rauschen", "lautes-rauschen"])
def test_stille_und_rauschen_geben_leer(teile, audio):
    erg, geraet = asyncio.run(_dienst(teile).erkenne(audio))
    assert (erg.text, geraet) == ("", "vad")


def test_dienst_ueber_gpu_prozess(teile):
    erg, geraet = asyncio.run(_dienst(teile).erkenne(lese_wav(AUFWAERM_DATEI)))
    assert geraet == "gpu" and erg.text
    assert schutz.pruefe(erg.text, 1.5, PROMPT) is None
