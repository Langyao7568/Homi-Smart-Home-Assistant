"""Erzeugt Homis eigene Stimme (Piper e441) als Negativmaterial fuer "Hey Homi" v5.

Saetze aus homi/stimme/leicht/korpus/saetze.txt (ohne "Homi"/"hey"), synthetisiert mit
homi/stimme/leicht/paket-e441/de_DE-homi-medium.onnx (Tonhoehe 0, wie im Dienst), 16 kHz mono,
in 3-s-Stuecke geschnitten -> homi/aktivierungswort/echt/negativ_homi/. Zusaetzlich 10 % der Saetze
als durchgehende Abnahme-Spur -> echt/test_negativ/homi_piper.wav.

Rechenlast: CPU, ca. 10-20 min. NICHT starten, solange auf PC 1 eine Messung/ein Training laeuft.
Aufruf (Windows): uv run --with piper-tts --with soundfile --with numpy python piper_homi_negativ.py [anzahl=500] [zielordner]
"""
import random
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from piper import PiperVoice

HOMI = Path(__file__).resolve().parents[2]
MODELL = HOMI / "stimme/leicht/paket-e441/de_DE-homi-medium.onnx"
SAETZE = HOMI / "stimme/leicht/korpus/saetze.txt"
ZIEL = Path(sys.argv[2]) if len(sys.argv) > 2 else HOMI / "aktivierungswort/echt"   # v5: <v5>/daten
RATE = 16000


def resample(x: np.ndarray, von: int) -> np.ndarray:
    if von == RATE:
        return x
    n = int(len(x) * RATE / von)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def main():
    anzahl = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    sys.path.insert(0, str(HOMI / "aktivierungswort"))
    from probentexte import HOMI_ANTWORTEN
    saetze = list(HOMI_ANTWORTEN) * 3 + [s.strip() for s in SAETZE.read_text(encoding="utf-8").splitlines()
              if s.strip() and not re.search(r"homi|\bhey\b", s, re.I)]
    random.seed(441)
    saetze = random.sample(saetze, min(anzahl, len(saetze)))
    stimme = PiperVoice.load(str(MODELL))
    (ZIEL / "negativ_homi").mkdir(parents=True, exist_ok=True)
    (ZIEL / "test_negativ").mkdir(parents=True, exist_ok=True)
    for alt in (ZIEL / "negativ_homi").glob("*.wav"):
        alt.unlink()
    train, test = [], []
    for i, satz in enumerate(saetze):
        teile = [np.frombuffer(c.audio_int16_bytes, dtype=np.int16) for c in stimme.synthesize(satz)]
        rate = stimme.config.sample_rate
        audio = resample(np.concatenate(teile).astype(np.float32) / 32768.0, rate)
        pause = np.zeros(int(0.4 * RATE), dtype=np.float32)
        (test if i % 10 == 9 else train).append(np.concatenate([audio, pause]))
        if i % 50 == 0:
            print(i, "/", len(saetze), flush=True)
    spur = np.concatenate(train)
    stueck = 3 * RATE
    for k in range(len(spur) // stueck):
        sf.write(ZIEL / "negativ_homi" / f"homi_piper_{k:04d}.wav", spur[k * stueck:(k + 1) * stueck], RATE,
                 subtype="PCM_16")
    sf.write(ZIEL / "test_negativ" / "homi_piper.wav", np.concatenate(test), RATE, subtype="PCM_16")
    print(f"fertig: {len(spur) / RATE / 60:.1f} min Training ({len(spur) // stueck} Stücke), "
          f"{sum(len(t) for t in test) / RATE / 60:.1f} min Abnahme")


if __name__ == "__main__":
    main()
