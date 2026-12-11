"""Prüft die Homi-Splits und erzeugt Trainingsfenster mit openWakeWord 0.6."""

import argparse
import csv
import hashlib
import json
import os
import random
import re
import shutil
import wave
from pathlib import Path

RATE = 16000
CLIP_SAMPLES = 2 * RATE
FEATURE_SHAPE = (16, 96)
SEED = 6501
BLOCK = 48
SHORT_PER_SOURCE = 4
SCHEMA = 1
VARIANTEN = ("original", "audioset_16k", "fma_16k")
QUELLEN = {
    "positiv": ("v5_positiv", "v5_positiv_fern", "alt_positiv"),
    "negativ": ("v5_negativ", "v5_negativ_homi", "alt_negativ"),
}
PIPER_HOMI = "homi_piper"
PIPER_ALT = re.compile(r"p[pn]_(.+)_(low|medium|high)_(\d+)_(\d+)")


def wavs(ordner, tief=False):
    return sorted(ordner.rglob("*.wav") if tief else ordner.glob("*.wav"))


def augmentierungspools(arbeit, *, test=False):
    """Der MIT-Split entspricht fernfeld_v5.py. Musik und AudioSet werden nach Dateien getrennt."""
    rirs = wavs(arbeit / "mit_rirs")
    random.Random(55).shuffle(rirs)
    audioset = wavs(arbeit / "audioset_16k")
    fma = wavs(arbeit / "fma_16k")
    if test:
        return {"mit_rirs": rirs[230:], "audioset_16k": audioset[9::10], "fma_16k": fma[49::10]}
    return {
        "mit_rirs": rirs[:230],
        "audioset_16k": [pfad for i, pfad in enumerate(audioset) if i % 10 != 9],
        "fma_16k": [pfad for i, pfad in enumerate(fma) if not (35 <= i < 40 or i % 10 == 9 and i >= 49)],
    }


def originalname(pfad):
    return pfad.stem.casefold().removeprefix("fern_")


def stimme(pfad):
    name = originalname(pfad)
    if match := re.fullmatch(r"(v5[sn]_\d+|stimme_\d+)_\d+(?:_b)?", name):
        return match[1]
    if match := PIPER_ALT.fullmatch(name):
        # Die Mehrsprecher-IDs dieses Modells stehen für Emotionen derselben Stimme.
        modell, qualitaet, sprecher, _ = match.groups()
        return modell if modell == "thorsten_emotional" else f"{modell}_{qualitaet}_{sprecher}"
    if name == PIPER_HOMI or re.fullmatch(r"homi_piper_\d+", name):
        return PIPER_HOMI
    if re.fullmatch(r"homi_\d+", name):
        return "homi_qwen_alt"
    return None


def v5_nachrichtenstimmen(daten):
    # Die Testspur ist eine Folge vieler Stimmen, deren IDs nur im Manifest stehen.
    with (daten.parent / "manifest.csv").open(encoding="utf-8", newline="") as datei:
        stimmen = {z["stimme"] for z in csv.DictReader(datei) if z["art"] == "nachrichten" and z["test"] == "1"}
    if not stimmen:
        raise ValueError("Keine gehaltenen Nachrichtenstimmen im v5-Manifest.")
    return stimmen


def wav_frames(pfad):
    with wave.open(str(pfad), "rb") as wav:
        if wav.getframerate() != RATE or wav.getnframes() == 0:
            raise ValueError(f"WAV muss nichtleer und mit {RATE} Hz abgetastet sein: {pfad}")
        return wav.getnframes()


def v5_fern_mit_testmusik(arbeit, daten, rirs):
    """Spielt die RNG-Aufrufe aus fernfeld_v5.py ohne Audioinferenz nach."""
    positives = wavs(daten / "positiv")
    fma = wavs(arbeit / "fma_16k")[:40]
    musik = [(wav_frames(pfad), pfad) for pfad in fma]
    nachrichten = []
    for pfad in wavs(daten / "negativ"):
        laenge = wav_frames(pfad)
        if laenge > 3 * RATE:
            nachrichten.append((laenge, pfad))
            if len(nachrichten) == 300:
                break

    rng = random.Random(55)
    alle_rirs = wavs(arbeit / "mit_rirs")
    rng.shuffle(alle_rirs)
    if alle_rirs[:230] != rirs or len(musik) != 40:
        raise ValueError("Der Raum-/Musikbestand passt nicht zu fernfeld_v5.py.")
    rir_laengen = [wav_frames(pfad) for pfad in rirs]
    testmusik = set(fma[35:40])
    ausgeschlossen = set()
    for pfad in positives:
        rng.choice(("0.5m", "2m", "4m"))
        hg = rng.choice([None, rng.choice(musik), rng.choice(nachrichten) if nachrichten else None])
        rir_laenge = rng.choice(rir_laengen)
        rng.uniform(0, 20)
        rng.uniform(3, 20)
        if hg is not None:
            laenge = wav_frames(pfad) + min(rir_laenge - 1, int(0.3 * RATE))
            hg_laenge, hg_pfad = hg
            if hg_laenge < laenge:
                hg_laenge *= laenge // hg_laenge + 1
            rng.randrange(0, hg_laenge - laenge + 1)
            if hg_pfad in testmusik:
                ausgeschlossen.add(originalname(pfad))
        rng.getrandbits(32)
    fern_namen = {originalname(pfad) for pfad in wavs(daten / "positiv_fern")}
    if fern_namen != {originalname(pfad) for pfad in positives}:
        raise ValueError("v5-Fernfeldkopien entsprechen nicht den v5-Originalrufen.")
    return ausgeschlossen


def pflichtdateien(gruppen):
    leer = [name for name, dateien in gruppen.items() if not dateien]
    if leer:
        raise ValueError(f"Leere oder fehlende WAV-Gruppen: {', '.join(leer)}")
    for dateien in gruppen.values():
        if any(not pfad.is_file() for pfad in dateien):
            raise ValueError("Im WAV-Bestand gibt es ungültige Dateiverweise.")


def inventar(arbeit, daten):
    clips_alt = arbeit / "clips"
    kandidaten = {
        "v5_positiv": wavs(daten / "positiv"),
        "v5_positiv_fern": wavs(daten / "positiv_fern"),
        "v5_negativ": wavs(daten / "negativ"),
        "v5_negativ_homi": wavs(daten / "negativ_homi"),
        "alt_positiv": wavs(clips_alt / "positive" / "train"),
        "alt_negativ": wavs(clips_alt / "negative" / "train"),
    }
    tests = {
        "v5_positiv": wavs(daten / "test_positiv"),
        "v5_fern": wavs(daten / "test_fern", tief=True),
        "v5_hart": wavs(daten / "test_hart"),
        "alt_positiv": wavs(clips_alt / "positive" / "test"),
        "alt_negativ": wavs(clips_alt / "negative" / "test"),
    }
    spuren = wavs(daten / "test_negativ", tief=True)
    if not {"nachrichten_qwen", PIPER_HOMI} <= {originalname(pfad) for pfad in spuren}:
        raise ValueError("Die Homi-Piper- oder die Qwen-Nachrichtenspur fehlt.")
    pflichtdateien(kandidaten)
    pflichtdateien(tests)
    pflichtdateien({"v5_test_negativ": spuren})
    for pfad in daten.glob("test_*"):
        if pfad.name not in {"test_positiv", "test_fern", "test_hart", "test_negativ"}:
            raise ValueError("Weiteres v5-Testmaterial gefunden. Die Split-Prüfung muss es zuerst erfassen.")

    testclips = [pfad for dateien in tests.values() for pfad in dateien]
    alle_tests = testclips + spuren
    testnamen = {originalname(pfad) for pfad in alle_tests}
    testpfade = {pfad.resolve(strict=True) for pfad in alle_tests}
    teststimmen = {stimme(pfad) for pfad in testclips + spuren if originalname(pfad) != "nachrichten_qwen"}
    teststimmen.update(v5_nachrichtenstimmen(daten))
    if None in teststimmen or any(stimme(pfad) is None for dateien in kandidaten.values() for pfad in dateien):
        raise ValueError("Unbekanntes WAV-Namensschema. Sprechertrennung kann nicht geprüft werden.")

    pools = augmentierungspools(arbeit)
    testpools = augmentierungspools(arbeit, test=True)
    testpools["fma_16k"] += wavs(arbeit / "fma_16k")[35:40]
    pflichtdateien(pools)
    pflichtdateien(testpools)
    pool_schnittmengen = {
        quelle: len({pfad.resolve(strict=True) for pfad in pools[quelle]}
                    & {pfad.resolve(strict=True) for pfad in testpools[quelle]})
        for quelle in pools
    }
    if any(pool_schnittmengen.values()):
        raise ValueError("Trainings- und Testbestand für Räume oder Hintergrundaufnahmen überschneiden sich.")
    fern_testmusik = v5_fern_mit_testmusik(arbeit, daten, pools["mit_rirs"])

    train = {}
    ausgeschlossen = {"name_oder_datei": 0, "gehaltene_stimme": 0, "v5_fern_testmusik": 0}
    for quelle, dateien in kandidaten.items():
        train[quelle] = []
        for pfad in dateien:
            stimme_id = stimme(pfad)
            if originalname(pfad) in testnamen or pfad.resolve(strict=True) in testpfade:
                ausgeschlossen["name_oder_datei"] += 1
            elif stimme_id in teststimmen and not (quelle == "v5_negativ_homi" and stimme_id == PIPER_HOMI):
                ausgeschlossen["gehaltene_stimme"] += 1
            elif quelle == "v5_positiv_fern" and originalname(pfad) in fern_testmusik:
                ausgeschlossen["v5_fern_testmusik"] += 1
            else:
                train[quelle].append(pfad)
    pflichtdateien(train)
    trainclips = [pfad for dateien in train.values() for pfad in dateien]
    stimmen_schnitt = {stimme(pfad) for pfad in trainclips} & teststimmen
    pruefung = {
        "trainingsclips_geprueft": sum(map(len, kandidaten.values())),
        "test_wavs_geprueft": len(alle_tests),
        "dateinamen_schnittmenge": len({originalname(pfad) for pfad in trainclips} & testnamen),
        "dateipfade_schnittmenge": len({pfad.resolve(strict=True) for pfad in trainclips} & testpfade),
        "gehaltene_stimmen_schnittmenge": len(stimmen_schnitt - {PIPER_HOMI}),
        "piper_homi_stimme_geteilt": PIPER_HOMI in stimmen_schnitt,
        "augmentierung_dateipfade_schnittmenge": pool_schnittmengen,
        "ausgeschlossen": ausgeschlossen,
    }
    if any(pruefung[key] for key in ("dateinamen_schnittmenge", "dateipfade_schnittmenge",
                                    "gehaltene_stimmen_schnittmenge")):
        raise ValueError("Nach der Filterung sind Train und Test nicht getrennt.")
    return train, pools, {
        "wav_verfuegbar": {quelle: len(dateien) for quelle, dateien in kandidaten.items()},
        "wav_nach_pruefung": {quelle: len(dateien) for quelle, dateien in train.items()},
        "pruefung": pruefung,
    }


def lies_audio(pfad):
    import numpy as np
    import soundfile as sf

    audio, rate = sf.read(pfad, dtype="float32", always_2d=True)
    if rate != RATE or not len(audio) or not np.isfinite(audio).all():
        raise ValueError(f"Ungültige WAV für Training: {pfad}")
    return audio.mean(axis=1)


def sprachende(audio):
    import numpy as np

    pegel = np.abs(audio)
    aktiv = np.flatnonzero(pegel > max(0.0003, 0.035 * float(pegel.max())))
    return int(aktiv[-1]) + 1 if len(aktiv) else None


def ausschnitt(audio, ende, variante, rng):
    import numpy as np

    if ende is not None:
        nachlauf = int(rng.uniform(0.035, 0.165) * RATE)
        ende_fenster = ende + nachlauf
        start = ende_fenster - CLIP_SAMPLES
        clip = np.zeros(CLIP_SAMPLES, dtype=np.float32)
        stueck = audio[max(0, start):ende_fenster]
        clip[max(0, -start):max(0, -start) + len(stueck)] = stueck
        return clip
    start = rng.randint(0, max(0, len(audio) - CLIP_SAMPLES)) if variante != "original" else 0
    return np.pad(audio[start:start + CLIP_SAMPLES], (0, max(0, CLIP_SAMPLES - len(audio))))


def augmentiere(audio, rir, hintergrund, rng):
    import numpy as np
    from scipy.signal import fftconvolve

    spitze = int(np.argmax(np.abs(rir)))
    # Direktschall zeitlich ausrichten und bis zu 0,6 s Raumantwort behalten.
    rir = rir[spitze:spitze + int(0.6 * RATE)]
    verhallt = fftconvolve(audio, rir)[:CLIP_SAMPLES]
    gewinn = 10 ** (rng.uniform(-20, -1) / 20) * np.max(np.abs(audio))
    verhallt *= gewinn / max(float(np.max(np.abs(verhallt))), 1e-8)
    if len(hintergrund) < CLIP_SAMPLES:
        hintergrund = np.tile(hintergrund, CLIP_SAMPLES // len(hintergrund) + 1)
    start = rng.randint(0, len(hintergrund) - CLIP_SAMPLES)
    stueck = hintergrund[start:start + CLIP_SAMPLES]
    leistung = np.mean(verhallt ** 2)
    if leistung < 1e-8:
        # Auch Stille soll mit realistischem Hintergrund als Negativfenster vorkommen.
        leistung = 1e-5
    snr = 10 ** (rng.uniform(-4, 18) / 10)
    return verhallt + stueck * np.sqrt(leistung / (max(float(np.mean(stueck ** 2)), 1e-10) * snr))


def fern_referenz(pfad):
    return pfad.parent.parent / "positiv" / pfad.name.removeprefix("fern_")


def varianten(pfad, quelle, positiv, pools):
    import numpy as np

    audio = lies_audio(pfad)
    referenz = audio
    if quelle == "v5_positiv_fern":
        # Musik und Hall würden das Ende des Rufes in der Fernfeld-WAV verschleiern.
        referenz = lies_audio(fern_referenz(pfad))
    ende = sprachende(referenz) if positiv or len(audio) <= CLIP_SAMPLES else None
    if positiv and ende is None:
        raise ValueError(f"Positive WAV ohne erkennbaren Ruf: {pfad}")
    for variante in VARIANTEN:
        rng = random.Random(f"{SEED}/{quelle}/{pfad.name}/{variante}")
        clip = ausschnitt(audio, ende, variante, rng)
        if variante != "original":
            rir = lies_audio(rng.choice(pools["mit_rirs"]))
            hintergrund = lies_audio(rng.choice(pools[variante]))
            clip = augmentiere(clip, rir, hintergrund, rng)
        yield np.rint(np.clip(clip, -1, 1) * 32767).astype(np.int16)


def bestand_fingerprint(gruppen, pools, modelle):
    digest = hashlib.sha256(f"{SCHEMA}/{BLOCK}/{SEED}/{VARIANTEN}".encode())
    extra = {"modelle": modelle, "referenzen_fern": [fern_referenz(pfad) for pfad in gruppen["v5_positiv_fern"]]}
    for gruppe in (gruppen, pools, extra):
        for quelle, pfade in gruppe.items():
            digest.update(quelle.encode())
            for pfad in pfade:
                info = pfad.stat()
                digest.update(f"{pfad.name}\t{info.st_size}\t{info.st_mtime_ns}\n".encode())
    return digest.hexdigest()


def gueltige_datei(pfad, shape):
    import numpy as np

    try:
        daten = np.load(pfad, mmap_mode="r", allow_pickle=False)
    except (OSError, ValueError):
        return False
    return daten.shape == shape and daten.dtype == np.float32


def save_npy(pfad, merkmale):
    import numpy as np

    temp = pfad.with_suffix(".tmp.npy")
    np.save(temp, merkmale, allow_pickle=False)
    temp.replace(pfad)


def extrahiere(out, gruppen, pools, modelle, ncpu):
    import numpy as np
    from openwakeword.utils import AudioFeatures

    fingerprint = bestand_fingerprint(gruppen, pools, modelle)
    cache = out / "teile" / fingerprint
    cache.mkdir(parents=True, exist_ok=True)
    extractor = AudioFeatures(melspec_model_path=str(modelle[0]), embedding_model_path=str(modelle[1]),
                              inference_framework="onnx", ncpu=1)
    if extractor.get_embedding_shape(2.0) != FEATURE_SHAPE:
        raise ValueError("openWakeWord-Standardmodelle liefern keine Form (16, 96).")

    for klasse, quellen in QUELLEN.items():
        waveingang = [(quelle, pfad) for quelle in quellen for pfad in gruppen[quelle]]
        teilpfade = []
        for start in range(0, len(waveingang), BLOCK):
            block = waveingang[start:start + BLOCK]
            pfad = cache / f"{klasse}-{start:05d}.npy"
            shape = (len(block) * len(VARIANTEN), *FEATURE_SHAPE)
            if not gueltige_datei(pfad, shape):
                pcm = np.stack([clip for quelle, audio in block
                                for clip in varianten(audio, quelle, klasse == "positiv", pools)])
                merkmale = extractor.embed_clips(pcm, ncpu=ncpu)
                if merkmale.shape != shape or merkmale.dtype != np.float32 or not np.isfinite(merkmale).all():
                    raise ValueError(f"openWakeWord-Merkmale haben ungültige Form/Werte, Block {klasse}/{start}.")
                save_npy(pfad, merkmale)
            teilpfade.append(pfad)
            if len(teilpfade) == 1 or len(teilpfade) % 10 == 0 or start + BLOCK >= len(waveingang):
                print(f"{klasse}: {min(start + BLOCK, len(waveingang))}/{len(waveingang)} WAVs", flush=True)

        temp = out / f"{klasse}.tmp.npy"
        matrix = np.lib.format.open_memmap(temp, mode="w+", dtype=np.float32,
                                          shape=(len(waveingang) * len(VARIANTEN), *FEATURE_SHAPE))
        start = 0
        for pfad in teilpfade:
            teil = np.load(pfad, mmap_mode="r", allow_pickle=False)
            matrix[start:start + len(teil)] = teil
            start += len(teil)
        matrix.flush()
        del matrix
        temp.replace(out / f"{klasse}.npy")
    return fingerprint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arbeit", type=Path, default=Path("/root/hey_homi"))
    parser.add_argument("--daten", type=Path, required=True, help="Pfad zu v5/daten_v5/daten")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--nur-pruefen", action="store_true", help="WAV-Splits ohne Merkmalextraktion prüfen")
    parser.add_argument("--ncpu", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--modelle", type=Path, help="Ordner mit den beiden openWakeWord-Standard-ONNX-Modellen")
    args = parser.parse_args()
    if args.ncpu < 1 or not (args.out or args.nur_pruefen):
        parser.error("--ncpu muss positiv sein, --out ist für die Extraktion erforderlich.")

    train, pools, info = inventar(args.arbeit, args.daten)
    if args.short:
        train = {quelle: sorted(random.Random(f"{SEED}/{quelle}").sample(dateien, min(SHORT_PER_SOURCE, len(dateien))))
                 for quelle, dateien in train.items()}
    info.update(
        kurzlauf=args.short,
        wav_verwendet={quelle: len(pfade) for quelle, pfade in train.items()},
        merkmalsfenster={quelle: len(pfade) * len(VARIANTEN) for quelle, pfade in train.items()},
        varianten_pro_clip=list(VARIANTEN),
        augmentierung={quelle: len(pfade) for quelle, pfade in pools.items()},
    )
    print(json.dumps(info, ensure_ascii=False, indent=2), flush=True)
    if args.nur_pruefen:
        return

    import openwakeword

    modellordner = args.modelle or (Path(openwakeword.__file__).parent / "resources" / "models")
    modelle = [modellordner / name for name in ("melspectrogram.onnx", "embedding_model.onnx")]
    args.out.mkdir(parents=True, exist_ok=True)
    info["fingerprint"] = extrahiere(args.out, train, pools, modelle, args.ncpu)
    probe_tmp = args.out / "probe.tmp.wav"
    shutil.copyfile(train["v5_positiv"][0], probe_tmp)
    probe_tmp.replace(args.out / "probe.wav")
    bericht = args.out / "daten.tmp.json"
    bericht.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bericht.replace(args.out / "daten.json")


if __name__ == "__main__":
    main()
