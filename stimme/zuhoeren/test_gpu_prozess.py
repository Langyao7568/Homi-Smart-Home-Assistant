"""Echter Arbeitsprozess mit Test-Erkenner: Hänger wird beendet, Neustart klappt (ohne GPU)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import pytest

from gpu_prozess import GpuHaenger, GpuProzess

KURZ = np.zeros(8000, np.float32)   # 0,5 s: Test-Erkenner antwortet
LANG = np.zeros(32000, np.float32)  # 2 s: Test-Erkenner hängt bzw. stürzt ab


def test_echo_und_aufwaermen():
    g = GpuProzess("test:echo", "", zeitlimit_s=2, ladezeit_s=60, aufwaerm=KURZ)
    g.starten()
    try:
        assert g.aufwaerm_texte == ["8000 Samples"] * 3
        assert g.erkenne(LANG, 2.0).text == "32000 Samples"
    finally:
        g.stoppen()


def test_haenger_wird_beendet_und_neu_gestartet():
    g = GpuProzess("test:haengt", "", zeitlimit_s=1, ladezeit_s=60)
    g.starten()
    try:
        pid = g._proc.pid
        start = time.perf_counter()
        with pytest.raises(GpuHaenger):
            g.erkenne(LANG, 2.0)
        assert time.perf_counter() - start < 5
        assert g._proc is None  # hängender Prozess ist beendet
        with pytest.raises(GpuHaenger):
            g.erkenne(KURZ, 0.5)  # ohne Neustart: sofort Fehler, kein Warten
        g.neu_starten()
        assert g._proc.pid != pid
        assert g.erkenne(KURZ, 0.5).text == "8000 Samples"
    finally:
        g.stoppen()


def test_absturz_wird_erkannt():
    g = GpuProzess("test:absturz", "", zeitlimit_s=2, ladezeit_s=60)
    g.starten()
    try:
        with pytest.raises(GpuHaenger):
            g.erkenne(LANG, 2.0)
        g.neu_starten()
        assert g.erkenne(KURZ, 0.5).text == "8000 Samples"
    finally:
        g.stoppen()


def test_ladefehler():
    g = GpuProzess("gibt/es/nicht", "", device="cpu", dtype="fp32", zeitlimit_s=2, ladezeit_s=120)
    with pytest.raises(RuntimeError, match="konnte nicht laden"):
        g.starten()
    assert g._proc is None
