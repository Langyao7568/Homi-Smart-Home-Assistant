"""Tablet-im-Raum-Akustik fuer "Hey Homi" v5 (WSL, CPU, leicht).

Kette je Clip: Raumimpuls (MIT-RIRs, Direktschall/Nachhall nach Abstand gewichtet) -> Pegel -> Hintergrund
(Fernseh-/Nachrichtensprache, Spiel/Musik oder nichts) -> Tablet-Mikrofon (Bandpass 100-7000 Hz, Grundrauschen,
weiche Begrenzung).
  training: aus daten/positiv je Clip eine Fernfeld-Kopie (Abstand 0,5/2/4 m, Pegel 0 bis -20 dB) -> daten/positiv_fern
  test:     aus daten/test_positiv das volle Raster Abstand x Pegel x Hintergrund -> daten/test_fern/<a>_<p>_<h>/
Aufruf: python fernfeld_v5.py <v5-daten-ordner> <arbeit=/root/hey_homi>
"""
import random
import shutil
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

RATE = 16000
ABSTAND = {"0.5m": 0.3, "2m": 1.0, "4m": 2.2}       # Nachhall relativ zum Direktschall
PEGEL = {"normal": 0.0, "leise": -15.0}
SOS = butter(4, [100, 7000], btype="band", fs=RATE, output="sos")


def lade_ordner(o: Path, n=None):
    dateien = sorted(o.glob("*.wav"))[:n]
    return [sf.read(str(f), dtype="float32")[0] for f in dateien]


def raum(x, rir, k):
    spitze = int(np.argmax(np.abs(rir)))
    grenze = spitze + int(0.0025 * RATE)
    direkt, nach = rir[:grenze].copy(), rir[grenze:].copy()
    nach *= k * np.sqrt(np.sum(direkt ** 2) / max(np.sum(nach ** 2), 1e-12)) / 2
    y = fftconvolve(x, np.concatenate([direkt, nach]))[: len(x) + int(0.3 * RATE)]
    return y / (np.max(np.abs(y)) + 1e-9) * np.max(np.abs(x))


def mischen(x, hg, snr_db, rng):
    if hg is None:
        return x
    if len(hg) < len(x):
        hg = np.tile(hg, len(x) // len(hg) + 1)
    s = rng.randrange(0, len(hg) - len(x) + 1)
    stueck = hg[s:s + len(x)]
    sp = np.mean(x[np.abs(x) > 0.02 * np.max(np.abs(x))] ** 2) if np.any(x) else 1e-9
    return x + stueck * np.sqrt(sp / max(np.mean(stueck ** 2), 1e-12) / 10 ** (snr_db / 10))


def mikrofon(x, rng):
    y = sosfilt(SOS, x)
    rosa = np.cumsum(rng_np(rng).standard_normal(len(y))); rosa -= np.convolve(rosa, np.ones(400) / 400, "same")
    y = y + rosa / (np.std(rosa) + 1e-9) * 10 ** (-62 / 20)
    return np.tanh(1.5 * y) / np.tanh(1.5)


def rng_np(rng):
    return np.random.default_rng(rng.getrandbits(32))


def kette(x, rir, k, pegel_db, hg, snr, rng):
    y = raum(x, rir, k) * 10 ** (pegel_db / 20)
    return mikrofon(mischen(y, hg, snr, rng), rng).astype(np.float32)


def main():
    d, arbeit = Path(sys.argv[1]), Path(sys.argv[2] if len(sys.argv) > 2 else "/root/hey_homi")
    rng = random.Random(55)
    rirs = [sf.read(str(f), dtype="float32")[0] for f in sorted((arbeit / "mit_rirs").glob("*.wav"))]
    rng.shuffle(rirs)
    rir_train, rir_test = rirs[:230], rirs[230:]          # Testraeume nie im Training
    musik = lade_ordner(arbeit / "fma_16k", 40)
    news_train = [x for x in lade_ordner(d / "negativ") if len(x) > 3 * RATE][:300]
    news_test_pfad = d / "test_negativ" / "nachrichten_qwen.wav"
    news_test = sf.read(str(news_test_pfad), dtype="float32")[0] if news_test_pfad.exists() else None

    ziel = d / "positiv_fern"; shutil.rmtree(ziel, ignore_errors=True); ziel.mkdir()
    for f in sorted((d / "positiv").glob("*.wav")):
        x = sf.read(str(f), dtype="float32")[0]
        a = rng.choice(list(ABSTAND))
        hg = rng.choice([None, rng.choice(musik), rng.choice(news_train) if news_train else None])
        y = kette(x, rng.choice(rir_train), ABSTAND[a], -rng.uniform(0, 20), hg, rng.uniform(3, 20), rng)
        sf.write(ziel / f"fern_{f.name}", y, RATE, subtype="PCM_16")
    print("Training-Fernfeld:", len(list(ziel.glob("*.wav"))), flush=True)

    test = d / "test_fern"; shutil.rmtree(test, ignore_errors=True)
    clips = sorted((d / "test_positiv").glob("*.wav"))
    hintergruende = {"still": None, "tv": news_test, "spiel": np.concatenate(musik[-5:])}
    for a, k in ABSTAND.items():
        for p, pdb in PEGEL.items():
            for h, hg in hintergruende.items():
                o = test / f"{a}_{p}_{h}"; o.mkdir(parents=True)
                r = random.Random(f"{a}{p}{h}")
                for f in clips:
                    x = sf.read(str(f), dtype="float32")[0]
                    y = kette(x, r.choice(rir_test), k, pdb, hg, 10.0, r)
                    sf.write(o / f.name, y, RATE, subtype="PCM_16")
    print("Test-Raster:", len(clips), "Clips x", len(ABSTAND) * len(PEGEL) * len(hintergruende), "Bedingungen")


if __name__ == "__main__":
    main()
