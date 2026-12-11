"""Audioaufbereitung für die Trainingsproben."""

from math import gcd

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly


ABTASTRATE = 16_000
_RAND = round(0.20 * ABTASTRATE)
_FENSTER = round(0.01 * ABTASTRATE)
_ZIELSPITZE = 10 ** (-3 / 20)
_CLIPPING = 32_767 / 32_768


class UngueltigeProbe(ValueError):
    """Die Audioprobe erfüllt die Qualitätsanforderungen nicht."""


def _pruefe_dauer(anzahl, *, positiv):
    dauer = anzahl / ABTASTRATE
    if positiv and not 0.5 <= dauer <= 3.0:
        raise UngueltigeProbe(f"Positive Probe hat {dauer:.3f} s (erwartet 0,5–3,0 s)")
    return dauer


def _pruefe_signal(signal):
    if not signal.size or not np.isfinite(signal).all():
        raise UngueltigeProbe("Leere oder nicht endliche Audiodaten")
    spitze = float(np.max(np.abs(signal)))
    if spitze >= _CLIPPING:
        raise UngueltigeProbe("Clipping in der Audiospur")
    if spitze < 0.005:
        raise UngueltigeProbe("Audiospur ist fast still")


def bereite_audio(wav, quellrate, *, positiv):
    """Trimmt, resampelt und normalisiert eine Probe vor dem PCM16-Export."""
    signal = np.asarray(wav, dtype=np.float32)
    if signal.ndim not in (1, 2) or quellrate <= 0:
        raise UngueltigeProbe("Ungültiger Audiopuffer oder ungültige Abtastrate")
    _pruefe_signal(signal)
    if signal.ndim == 2:
        # Qwen liefert mono. Bei Stereo liegt die Kanalachse vor oder hinter der Zeitachse.
        signal = signal.mean(axis=int(signal.shape[0] > signal.shape[1]))
    if quellrate != ABTASTRATE:
        teiler = gcd(quellrate, ABTASTRATE)
        signal = resample_poly(signal, ABTASTRATE // teiler, quellrate // teiler)

    fenster = np.pad(signal, (0, -len(signal) % _FENSTER)).reshape(-1, _FENSTER)
    rms = np.sqrt(np.mean(np.square(fenster), axis=1))
    if float(rms.max()) < 0.002:
        raise UngueltigeProbe("Audiospur enthält fast keine hörbare Aktivität")
    schwelle = max(0.001, float(rms.max()) * 10 ** (-36 / 20))
    aktiv = np.flatnonzero(rms >= schwelle)
    beginn = int(aktiv[0]) * _FENSTER
    ende = (int(aktiv[-1]) + 1) * _FENSTER
    signal = signal[beginn:ende]
    signal = np.pad(signal, (_RAND, _RAND))
    _pruefe_dauer(len(signal), positiv=positiv)
    return signal * (_ZIELSPITZE / np.max(np.abs(signal)))


def lies_dauer(pfad, *, positiv):
    """Validiert eine vorhandene PCM16-WAV und liefert ihre Dauer in Sekunden."""
    try:
        with sf.SoundFile(pfad) as wav:
            if (wav.format, wav.subtype, wav.samplerate, wav.channels) != (
                "WAV", "PCM_16", ABTASTRATE, 1
            ):
                raise UngueltigeProbe("Erwartet WAV mit 16 kHz, Mono und PCM16")
            dauer = _pruefe_dauer(wav.frames, positiv=positiv)
            signal = wav.read(dtype="float32")
            if len(signal) != wav.frames:
                raise UngueltigeProbe("WAV enthält weniger Frames als im Header angegeben")
    except (OSError, sf.LibsndfileError) as fehler:
        raise UngueltigeProbe(f"WAV kann nicht gelesen werden: {fehler}") from fehler
    _pruefe_signal(signal)
    return dauer
