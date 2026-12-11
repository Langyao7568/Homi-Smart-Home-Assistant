"""Formanterhaltende Tonhöhen-Absenkung (PSOLA über Praat) für jeden fertigen Satz.

Die Klangfarbe der geklonten Stimme bleibt, nur der Grundton sinkt um einen festen
Wert. Der Faktor wird pro Satz nachgeregelt, sodass der gemessene Median real um
`semitones` sinkt. Bei Fehlern oder zu kurzen Clips kommt der Satz unverändert zurück.
"""

from __future__ import annotations

import logging

import numpy as np

PITCH_FLOOR = 180.0
# Homis Betonungsbögen ("Hallo!", "Homi!") reichen bis etwa 850 Hz. Eine niedrigere
# Obergrenze lässt Praat dort die halbe Frequenz finden; die Stelle sinkt dann um
# eine ganze Oktave statt um die gewünschten Halbtöne.
PITCH_CEILING = 1000.0
MIN_SECONDS = 0.15
_TOLERANCE_SEMITONES = 0.2
_MAX_ROUNDS = 3
_LOGGER = logging.getLogger("homi-stimme")


def _median_pitch(sound, call) -> float:
    pitch = sound.to_pitch_ac(time_step=0.01, pitch_floor=PITCH_FLOOR, pitch_ceiling=PITCH_CEILING)
    value = call(pitch, "Get quantile", 0, 0, 0.5, "Hertz")
    return float(value) if np.isfinite(value) else 0.0


def _psola(sound, call, factor: float):
    manipulation = call(sound, "To Manipulation", 0.01, PITCH_FLOOR, PITCH_CEILING)
    tier = call(manipulation, "Extract pitch tier")
    call(tier, "Multiply frequencies", sound.xmin, sound.xmax, factor)
    call([tier, manipulation], "Replace pitch tier")
    return call(manipulation, "Get resynthesis (overlap-add)")


def lower_pitch(samples: np.ndarray, rate: int, semitones: float) -> np.ndarray:
    """Senkt den Grundton um `semitones` (negativ = tiefer); 0 lässt den Satz unverändert."""
    if not semitones or samples.size < MIN_SECONDS * rate:
        return samples
    try:
        import parselmouth
        from parselmouth.praat import call

        sound = parselmouth.Sound(samples.astype(np.float64), sampling_frequency=rate)
        source = _median_pitch(sound, call)
        if source <= 0:
            return samples
        target = source * 2 ** (semitones / 12)
        factor = 2 ** (semitones / 12)
        for _ in range(_MAX_ROUNDS):
            shifted = _psola(sound, call, factor)
            reached = _median_pitch(shifted, call)
            if reached <= 0 or abs(12 * np.log2(reached / target)) < _TOLERANCE_SEMITONES:
                break
            factor *= target / reached
        out = shifted.values[0].astype(np.float32)
    except Exception:  # Lieber unverändert sprechen als verstummen.
        _LOGGER.exception("Tonhöhen-Absenkung fehlgeschlagen, Satz bleibt unverändert")
        return samples
    if out.size >= samples.size:
        return out[: samples.size]
    return np.pad(out, (0, samples.size - out.size))
