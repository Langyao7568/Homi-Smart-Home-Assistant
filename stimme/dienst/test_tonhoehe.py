"""Tests für die Tonhöhen-Absenkung (pytest oder python -m unittest)."""

import unittest
from unittest import mock

import numpy as np

import tonhoehe
from tonhoehe import lower_pitch

RATE = 24000


def vowel(f0: float, seconds: float = 1.0) -> np.ndarray:
    """Stimmhafter Ton mit Obertönen und leichtem Vibrato, ähnlich einem Vokal."""
    t = np.arange(int(seconds * RATE)) / RATE
    phase = 2 * np.pi * np.cumsum(f0 * (1 + 0.02 * np.sin(2 * np.pi * 5 * t))) / RATE
    wave = sum(np.sin(k * phase) / k for k in range(1, 8))
    return (0.3 * wave / np.abs(wave).max()).astype(np.float32)


def median_pitch(samples: np.ndarray) -> float:
    import parselmouth

    pitch = parselmouth.Sound(samples.astype(np.float64), sampling_frequency=RATE).to_pitch_ac(
        time_step=0.01, pitch_floor=100, pitch_ceiling=1200
    )
    f0 = pitch.selected_array["frequency"]
    return float(np.median(f0[f0 > 0]))


def semitones(a: float, b: float) -> float:
    return 12 * np.log2(a / b)


class TonhoeheTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import parselmouth  # noqa: F401
        except ImportError as error:
            raise unittest.SkipTest(f"praat-parselmouth fehlt: {error}") from error

    def test_senkt_um_zweieinhalb_halbtoene(self):
        source = vowel(370)
        out = lower_pitch(source, RATE, -2.5)
        self.assertAlmostEqual(semitones(median_pitch(out), median_pitch(source)), -2.5, delta=0.3)

    def test_hoher_betonungsbogen_faellt_nicht_um_eine_oktave(self):
        # "Hallo!" erreicht bei Homi um 680 Hz; dort darf es nur 2,5 HT tiefer werden.
        source = vowel(680)
        out = lower_pitch(source, RATE, -2.5)
        self.assertAlmostEqual(semitones(median_pitch(out), median_pitch(source)), -2.5, delta=0.3)

    def test_laenge_und_typ_bleiben(self):
        source = vowel(370, 0.73)
        out = lower_pitch(source, RATE, -2.5)
        self.assertEqual(out.shape, source.shape)
        self.assertEqual(out.dtype, np.float32)
        self.assertTrue(np.isfinite(out).all())

    def test_null_heisst_aus(self):
        source = vowel(370)
        self.assertIs(lower_pitch(source, RATE, 0), source)

    def test_zu_kurzer_clip_bleibt(self):
        source = vowel(370, 0.05)
        self.assertIs(lower_pitch(source, RATE, -2.5), source)

    def test_stille_bleibt(self):
        source = np.zeros(RATE, dtype=np.float32)
        self.assertIs(lower_pitch(source, RATE, -2.5), source)

    def test_fehler_laesst_satz_unveraendert(self):
        source = vowel(370)
        with mock.patch.object(tonhoehe, "_psola", side_effect=RuntimeError("kaputt")), \
                self.assertLogs("homi-stimme", level="ERROR"):
            self.assertIs(lower_pitch(source, RATE, -2.5), source)


if __name__ == "__main__":
    unittest.main()
