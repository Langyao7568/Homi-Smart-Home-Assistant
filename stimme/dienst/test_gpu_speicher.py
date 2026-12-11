"""Tests für die Freigabe des GPU-Zwischenspeichers (pytest oder python -m unittest)."""

import types
import unittest


class _FakeCuda:
    def __init__(self, fail=False):
        self.reserved, self.allocated, self.peak = 8 * 2**30, 4 * 2**30, 7 * 2**30
        self.calls, self.fail = [], fail

    def is_available(self):
        return True

    def max_memory_allocated(self):
        return self.peak

    def memory_reserved(self):
        return self.reserved

    def memory_allocated(self):
        return self.allocated

    def empty_cache(self):
        if self.fail:
            raise RuntimeError("Treiber")
        self.calls.append("empty_cache")
        self.reserved = self.allocated

    def reset_peak_memory_stats(self):
        self.calls.append("reset")


class GpuSpeicherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from server import VoiceEngine
        except ImportError as error:  # regex/wyoming fehlen außerhalb der Dienst-venv
            raise unittest.SkipTest(f"server.py nicht importierbar: {error}") from error
        cls.VoiceEngine = VoiceEngine

    def engine(self, cuda, free_cache):
        engine = object.__new__(self.VoiceEngine)  # ohne Modell laden
        engine._torch = types.SimpleNamespace(cuda=cuda)
        engine._free_cache = free_cache
        return engine

    def test_gibt_zwischenspeicher_frei_und_protokolliert(self):
        cuda = _FakeCuda()
        with self.assertLogs("homi-stimme", level="INFO") as log:
            self.engine(cuda, True).after_answer()
        self.assertEqual(cuda.calls, ["empty_cache", "reset"])
        self.assertIn("reserviert 8.00 GB -> 4.00 GB", log.output[0])

    def test_ausgeschaltet_nur_protokoll(self):
        cuda = _FakeCuda()
        with self.assertLogs("homi-stimme", level="INFO"):
            self.engine(cuda, False).after_answer()
        self.assertEqual(cuda.calls, ["reset"])
        self.assertEqual(cuda.reserved, 8 * 2**30)

    def test_fehler_wird_nur_geloggt(self):
        with self.assertLogs("homi-stimme", level="ERROR"):
            self.engine(_FakeCuda(fail=True), True).after_answer()


if __name__ == "__main__":
    unittest.main()
