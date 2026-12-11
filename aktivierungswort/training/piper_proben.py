"""Erzeugt zusaetzliche "Hey Homi"-Proben mit Piper-Stimmen (CPU) und baut den Datenordner v2.

Ergebnis <neu>/positive, <neu>/negative, <neu>/HELDOUT.txt: alte Proben als Symlinks plus neue Piper-Proben.
Fortsetzbar: vorhandene Dateien werden uebersprungen.

de_DE-mls (236 Sprecher) ist fuer kurze Phrasen unbrauchbar (spricht 2-9 s Unsinn) und fehlt deshalb.
Fuer Sprechervielfalt dient en_US-libritts_r (904 Sprecher) mit Lautschrift fuer die deutsche Aussprache.
"""
import argparse
import math
import random
import sys
import urllib.request
import wave
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

from piper import PiperVoice, SynthesisConfig

BASIS = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
EN_POSITIV = ("[[ hˈeɪ hˈoːmi ]]", "[[ hˈɛɪ hˈoːmiː ]]", "[[ hˈeɪ hˈoːmiː ]]", "Hey Homi!", "hey hoamy")
EN_NEGATIV = ("hey Romy", "hey Tommy", "hey Tony", "hey mommy", "hey honey", "hey Holly", "hey Naomi", "hello me",
              "hey Rosie", "okay Google", "hey", "show me", "hold me", "hey Jonny", "hey Bobby", "hey Toby",
              "oh my", "hey homework", "hey Romeo", "hey, how many")
# (Sprache, Name, Qualitaet, Proben je Sprecher positiv, negativ, komplett zurueckgehalten, Tempo von, bis)
# Deutsche Piper-Stimmen sprechen "Hey" als "Hi"; mit "Hej" klingt es richtig (per Whisper geprueft).
# thorsten, kerstin, eva_k und ramona sagen die Phrase falsch und fehlen deshalb.
DE_POSITIV = ("Hej Homi!", "Hej Homi.", "Hej, Homi?", "Hej Homi")
STIMMEN = [
    ("en_US", "libritts_r", "medium", 4, 2, False, 1.05, 1.6),
    ("de_DE", "thorsten_emotional", "medium", 40, 20, False, 0.9, 1.35),
    ("de_DE", "karlsson", "low", 150, 60, False, 0.9, 1.35),
    ("de_DE", "pavoque", "low", 150, 60, False, 0.9, 1.35),
]


def lade(sprache, name, qual, ordner: Path):
    stamm = f"{sprache}-{name}-{qual}"
    for endung in (".onnx", ".onnx.json"):
        ziel = ordner / (stamm + endung)
        if not ziel.exists() or ziel.stat().st_size == 0:
            tmp = ziel.with_suffix(ziel.suffix + ".teil")
            urllib.request.urlretrieve(f"{BASIS}/{sprache[:2]}/{sprache}/{name}/{qual}/{stamm}{endung}", tmp)
            tmp.rename(ziel)
    return ordner / (stamm + ".onnx")


def sprich(voice, text, sprecher, rng, tempo):
    cfg = SynthesisConfig(speaker_id=sprecher, length_scale=rng.uniform(*tempo),
                          noise_scale=rng.uniform(0.4, 0.9), noise_w_scale=rng.uniform(0.5, 1.0))
    teile = list(voice.synthesize(text, syn_config=cfg))
    audio = np.concatenate([t.audio_int16_array for t in teile]).astype(np.float32)
    rate = teile[0].sample_rate
    if rate != 16000:
        g = math.gcd(16000, rate)
        audio = resample_poly(audio, 16000 // g, rate // g)
    return np.clip(audio, -32768, 32767).astype(np.int16)


def aktiv(audio):
    """Dauer des hoerbaren Teils in Sekunden."""
    betrag = np.abs(audio.astype(np.float32))
    if betrag.max() < 500:
        return 0.0
    idx = np.where(betrag > 0.05 * betrag.max())[0]
    return (idx[-1] - idx[0]) / 16000


def schreibe(pfad: Path, audio):
    tmp = pfad.with_suffix(".teil")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(audio.tobytes())
    tmp.rename(pfad)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--alt", type=Path, required=True)
    p.add_argument("--neu", type=Path, required=True)
    p.add_argument("--texte", type=Path, default=Path("/mnt/c/Homi/aktivierungswort"))
    p.add_argument("--faktor", type=float, default=1.0, help="Anteil der Proben (Kurztest: 0.02)")
    args = p.parse_args()
    sys.path.insert(0, str(args.texte))
    from probentexte import ALLTAGSTEXTE, HARTE_NEGATIVE

    modelle = args.neu / "piper_modelle"
    for teil in ("positive", "negative", "piper_modelle"):
        (args.neu / teil).mkdir(parents=True, exist_ok=True)
    heldout = []
    zahl = {"positive": 0, "negative": 0}
    verworfen = 0
    for sprache, name, qual, n_pos, n_neg, ganz, t_von, t_bis in STIMMEN:
        try:
            voice = PiperVoice.load(str(lade(sprache, name, qual, modelle)))
        except Exception as fehler:  # einzelne Stimme darf fehlen
            print(f"WARNUNG: Stimme {name}-{qual} uebersprungen: {fehler}", flush=True)
            continue
        englisch = sprache != "de_DE"
        sprecherzahl = max(1, voice.config.num_speakers or 1)
        for spk in range(sprecherzahl):
            rng = random.Random(f"{name}-{qual}-{spk}")
            test = ganz or (sprecherzahl > 1 and spk % 5 == 0)
            for klasse, anzahl in (("positive", n_pos), ("negative", n_neg)):
                for i in range(max(1, round(anzahl * args.faktor))):
                    datei = f"{'pp' if klasse == 'positive' else 'pn'}_{name}_{qual}_{spk:03d}_{i:04d}.wav"
                    pfad = args.neu / klasse / datei
                    if not pfad.exists():
                        audio = None
                        for _ in range(6):  # Positive muessen wie ein kurzer Ruf klingen (0,4-1,6 s)
                            if klasse == "positive":
                                text = rng.choice(EN_POSITIV if englisch else DE_POSITIV)
                            elif englisch:
                                text = rng.choice(EN_NEGATIV)
                            else:
                                text = rng.choice(HARTE_NEGATIVE if rng.random() < 0.6 else ALLTAGSTEXTE)
                            kandidat = sprich(voice, text, spk if sprecherzahl > 1 else None, rng, (t_von, t_bis))
                            dauer = aktiv(kandidat)
                            if (0.4 <= dauer <= 1.6) if klasse == "positive" else (0.2 <= dauer <= 12):
                                audio = kandidat
                                break
                        if audio is None:
                            verworfen += 1
                            continue
                        schreibe(pfad, audio)
                    if test:
                        heldout.append(f"{klasse}/{datei}")
                    zahl[klasse] += 1
        print(f"{name}-{qual}: {sprecherzahl} Sprecher fertig, bisher {zahl}, verworfen {verworfen}", flush=True)

    alt = 0
    for klasse in ("positive", "negative"):
        for wav in (args.alt / klasse).glob("*.wav"):
            ziel = args.neu / klasse / wav.name
            if not ziel.exists() and not ziel.is_symlink():
                ziel.symlink_to(wav)
            alt += 1
    alte_liste = (args.alt / "HELDOUT.txt").read_text(encoding="utf-8").split()
    (args.neu / "HELDOUT.txt").write_text("\n".join(alte_liste + heldout) + "\n", encoding="utf-8")
    print(f"Piper neu: {zahl}, verworfen: {verworfen}, alte Proben verlinkt: {alt}, "
          f"zurueckgehalten: {len(alte_liste) + len(heldout)}", flush=True)
    if zahl["positive"] < 1000 * args.faktor:
        sys.exit("FEHLER: zu wenige Piper-Proben erzeugt")


if __name__ == "__main__":
    main()
