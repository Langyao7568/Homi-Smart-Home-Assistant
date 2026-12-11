#!/usr/bin/env python3
"""Gemeinsame Abnahme auf PCM-WAVs für microWakeWord und openWakeWord."""

import argparse
import hashlib
import json
import random
import re
from pathlib import Path
from uuid import uuid4


RATE = 16000
RAND = RATE // 2
BLOCK = 1280
FENSTER, STRIDE = 5, 3
MWW_COOLDOWN, OWW_COOLDOWN = 25, 25
MWW_SCHWELLEN = {"v2": 0.98, "v5": 0.99}
OWW_SCHWELLEN = tuple(i / 100 for i in (*range(10, 96, 5), *range(96, 100)))
SPUREN = ("dinner_party", "homi_piper", "nachrichten_qwen")
RASTER = tuple(
    f"{abstand}_{pegel}_{hintergrund}"
    for abstand in ("0.5m", "2m", "4m")
    for pegel in ("normal", "leise")
    for hintergrund in ("still", "tv", "spiel")
)


def atomar_schreiben(pfad, inhalt):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    temp = pfad.with_name(f".{pfad.name}.{uuid4().hex}.tmp")
    try:
        temp.write_text(inhalt, encoding="utf-8")
        temp.replace(pfad)
    finally:
        temp.unlink(missing_ok=True)


def schreibe_json(pfad, daten):
    atomar_schreiben(pfad, json.dumps(daten, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def lese_json(pfad):
    return json.loads(pfad.read_text(encoding="utf-8"))


def wavs(ordner):
    return sorted(p for p in ordner.glob("*.wav") if p.is_file())


def erforderlich(dateien, bezeichnung):
    if not dateien:
        raise ValueError(f"WAVs fehlen für {bezeichnung}")
    return dateien


def dinner_dateien(pfad, kurz):
    if pfad.is_file() and pfad.suffix.lower() == ".wav":
        return [pfad]
    muster = re.compile(r"(s(?:0[1-9]|10))_u0?1\.ch1\.wav", re.IGNORECASE)
    sitzungen = {}
    for wav in sorted(pfad.rglob("*")):
        treffer = muster.fullmatch(wav.name)
        if treffer and wav.is_file():
            sitzung = treffer[1].lower()
            if sitzung in sitzungen:
                raise ValueError(f"DiPCo-Sitzung mehrfach vorhanden: {sitzung}")
            sitzungen[sitzung] = wav
    if kurz and sitzungen:
        return [sitzungen[min(sitzungen)]]
    if len(sitzungen) != 10:
        raise ValueError(
            "dinner_party braucht die 10 lokalen DiPCo-Roh-WAVs U1/CH1 oder eine "
            "bereits zusammengefasste WAV. dipco_u01_ch1_mmap enthält nur mWW-Features. "
            "Bitte DINNER_PARTY beziehungsweise --dinner auf die Rohdaten setzen."
        )
    return list(sitzungen.values())


def audio_lesen(pfad, frames=-1, dtype="int16"):
    import soundfile as sf

    with sf.SoundFile(str(pfad)) as wav:
        if wav.samplerate != RATE or wav.channels != 1 or wav.frames == 0:
            raise ValueError(f"Erwartet eine nichtleere 16-kHz-Mono-WAV in {pfad.parent.name}")
        return wav.read(frames, dtype=dtype)


def pruefe_dinner(args):
    dateien = dinner_dateien(args.dinner, args.kurz)
    for pfad in dateien:
        audio_lesen(pfad, frames=1)
    print(f"DiPCo-Vorprüfung: {len(dateien)} Mono-WAVs bei 16 kHz", flush=True)


def pcm16(audio, skala=32768):
    import numpy as np

    return np.clip(audio * skala, -32768, 32767).astype(np.int16)


def vorbereitung(args):
    import numpy as np
    import soundfile as sf
    from microwakeword.audio.augmentation import Augmentation
    from daten_oww import augmentierungspools

    manifest = args.cache / "manifest.json"
    if manifest.is_file():
        daten, _ = lies_manifest(args.cache)
        if daten["kurz"] != args.kurz:
            raise ValueError("Für Kurz- und Hauptlauf sind eigene WAV-Caches erforderlich")
        print("Gemeinsamer WAV-Cache vorhanden", flush=True)
        return

    alt = {
        "alt_positiv": erforderlich(wavs(args.arbeit / "clips/positive/test"), "alte Positive"),
        "alt_negativ": erforderlich(wavs(args.arbeit / "clips/negative/test"), "alte harte Negative"),
    }
    neu = {
        "neu_trocken": erforderlich(wavs(args.daten / "test_positiv"), "neue trockene Rufe"),
        "neu_hart": erforderlich(wavs(args.daten / "test_hart"), "neue ähnliche Sätze"),
    }
    raster = {
        bedingung: erforderlich(wavs(args.daten / "test_fern" / bedingung), bedingung)
        for bedingung in RASTER
    }
    trockene_namen = {wav.name for wav in neu["neu_trocken"]}
    for bedingung, dateien in raster.items():
        if {wav.name for wav in dateien} != trockene_namen:
            raise ValueError(f"Trockene Rufe und Rasterbedingung {bedingung} sind unvollständig gepaart")
    spuren = {
        "dinner_party": dinner_dateien(args.dinner, args.kurz),
        **{spur: [args.daten / "test_negativ" / f"{spur}.wav"] for spur in SPUREN[1:]},
    }
    pools = augmentierungspools(args.arbeit, test=True)
    test_rirs = erforderlich(pools["mit_rirs"], "zurückgehaltene MIT-RIRs")
    test_hintergruende = [
        pfad
        for quelle in ("fma_16k", "audioset_16k")
        for pfad in erforderlich(pools[quelle], f"zurückgehaltene {quelle}-Hintergründe")
    ]
    augmentation = Augmentation(
        augmentation_duration_s=3.2,
        augmentation_probabilities={
            "SevenBandParametricEQ": 0.1,
            "TanhDistortion": 0.1,
            "PitchShift": 0.1,
            "BandStopFilter": 0.1,
            "AddColorNoise": 0.1,
            "AddBackgroundNoise": 0.75,
            "Gain": 1.0,
            "RIR": 0.5,
        },
        impulse_paths=[str(p) for p in test_rirs],
        background_paths=[str(p) for p in test_hintergruende],
        background_min_snr_db=-5,
        background_max_snr_db=10,
        min_jitter_s=0.195,
        max_jitter_s=0.205,
    )

    def kopiere(bucket, dateien, art, bedingung=None, spur=False):
        gruppe = bedingung or art
        ziel = args.cache / gruppe
        ziel.mkdir(parents=True, exist_ok=True)
        for i, quelle in enumerate(dateien):
            begrenzung = 12 * RATE if args.kurz and spur else -1
            audio = audio_lesen(quelle, frames=begrenzung, dtype="float32")
            if not np.all(np.isfinite(audio)):
                raise ValueError(f"Ungültige Audio-Werte in {gruppe}")
            if art in alt:
                random.seed(i)
                np.random.seed(i)
                audio = augmentation.augment_clip(audio)
                if not np.all(np.isfinite(audio)):
                    raise ValueError(f"Ungültige augmentierte Audio-Werte in {gruppe}")
                pcm = pcm16(np.clip(audio, -1, 1), skala=32767)
            else:
                pcm = pcm16(audio)
            relativ = f"{gruppe}/{i:05d}.wav"
            sf.write(str(args.cache / relativ), pcm, RATE, subtype="PCM_16")
            eintrag = {
                "wav": relativ,
                "gruppe": art,
                "samples": len(pcm),
                "pcm_sha256": hashlib.sha256(pcm.astype("<i2", copy=False)).hexdigest(),
            }
            if bedingung:
                eintrag["bedingung"] = bedingung
            bucket.append(eintrag)
        print(f"WAV-Cache {gruppe}: {len(dateien)} Dateien", flush=True)

    clips, lang = [], []
    for gruppe, dateien in {**alt, **neu}.items():
        kopiere(clips, dateien[:2] if args.kurz else dateien, gruppe)
    for bedingung, dateien in raster.items():
        kopiere(clips, dateien[:2] if args.kurz else dateien, "neu_raster", bedingung)
    for spur, dateien in spuren.items():
        kopiere(lang, dateien, spur, spur=True)
    schreibe_json(manifest, {"schema": 1, "kurz": args.kurz, "clips": clips, "spuren": lang})


def lies_manifest(cache):
    pfad = cache / "manifest.json"
    roh = pfad.read_bytes()
    daten = json.loads(roh)
    if daten["schema"] != 1:
        raise ValueError("Unbekannte Version des WAV-Caches")
    return daten, hashlib.sha256(roh).hexdigest()


def lies_pcm(cache, eintrag, clip):
    import numpy as np

    audio = audio_lesen(cache / eintrag["wav"])
    sha256 = hashlib.sha256(audio.astype("<i2", copy=False)).hexdigest()
    if len(audio) != eintrag["samples"] or sha256 != eintrag["pcm_sha256"]:
        raise ValueError(f"WAV stimmt nicht mit dem Cache überein: {eintrag['wav']}")
    return np.pad(audio, RAND) if clip else audio


def eventzahl(kurve, schwelle, cooldown, start=0):
    """Zählt Auslösungen auf der jeweiligen Modell-Zeitachse."""
    import numpy as np

    erlaubt_ab = start
    anzahl = 0
    for index in np.flatnonzero(kurve.astype(np.float64, copy=False) > schwelle):
        if index >= erlaubt_ab:
            anzahl += 1
            erlaubt_ab = index + cooldown
    return anzahl


def ergebnis(cache_id, modell, schwellen):
    return {
        "cache_id": cache_id,
        "modell": modell,
        "schwellen": list(schwellen),
        "clip_maxima": [],
        "spur_ereignisse": {spur: [0] * len(schwellen) for spur in SPUREN},
    }


def merke_messung(erg, eintrag, kurve, clip, cooldown, start=0):
    import numpy as np

    if not len(kurve) or not np.all(np.isfinite(kurve)):
        raise ValueError(f"{erg['modell']} hat keine gültige Kurve für {eintrag['wav']} geliefert")
    if clip:
        erg["clip_maxima"].append(float(kurve.max()))
        return
    zahlen = erg["spur_ereignisse"][eintrag["gruppe"]]
    for i, schwelle in enumerate(erg["schwellen"]):
        zahlen[i] += eventzahl(kurve, schwelle, cooldown, start=start)


def messe_mww(args):
    import numpy as np
    from microwakeword.audio.audio_utils import generate_features_for_clip
    from microwakeword.inference import Model
    from numpy.lib.stride_tricks import sliding_window_view

    manifest, cache_id = lies_manifest(args.cache)
    modelle = {
        name: Model(str(getattr(args, name)), stride=STRIDE)
        for name in MWW_SCHWELLEN
    }
    ergebnisse = {
        name: ergebnis(cache_id, name, (schwelle,))
        for name, schwelle in MWW_SCHWELLEN.items()
    }
    for sammlung in ("clips", "spuren"):
        clip = sammlung == "clips"
        for i, eintrag in enumerate(manifest[sammlung], 1):
            pcm = lies_pcm(args.cache, eintrag, clip)
            merkmale = generate_features_for_clip(pcm, step_ms=10)
            for name, modell in modelle.items():
                modell.model.reset_all_variables()
                kurve = np.asarray(modell.predict_spectrogram(merkmale), dtype=np.float32)
                if len(kurve) >= FENSTER:
                    kurve = sliding_window_view(kurve, FENSTER).mean(axis=-1)
                # compute_false_accepts_per_hour aus microWakeWord startet jede Spur
                # mit vollem Cooldown und reduziert ihn vor dem ersten Vergleich.
                merke_messung(ergebnisse[name], eintrag, kurve, clip, MWW_COOLDOWN, MWW_COOLDOWN - 1)
            if not clip or i % 500 == 0:
                print(f"microWakeWord {sammlung} {i}/{len(manifest[sammlung])}", flush=True)
    schreibe_json(args.aus, list(ergebnisse.values()))


def oww_kurve(modell, pcm):
    import numpy as np

    modell.reset()
    pcm = np.pad(pcm, (0, -len(pcm) % BLOCK))
    return np.asarray(
        [
            float(next(iter(modell.predict(pcm[i : i + BLOCK]).values())))
            for i in range(0, len(pcm), BLOCK)
        ],
        dtype=np.float32,
    )


def messe_oww(args):
    import numpy as np
    from openwakeword import Model

    manifest, cache_id = lies_manifest(args.cache)
    # openWakeWord füllt seinen Embedding-Puffer beim Start und Reset mit Zufallsrauschen.
    np.random.seed(0)
    modell_parameter = {
        "wakeword_models": [str(args.modell)],
        "inference_framework": "onnx",
    }
    if args.assets:
        modell_parameter["melspec_model_path"] = str(args.assets / "melspectrogram.onnx")
        modell_parameter["embedding_model_path"] = str(args.assets / "embedding_model.onnx")
    modell = Model(**modell_parameter)
    erg = ergebnis(cache_id, "openWakeWord", OWW_SCHWELLEN)
    for sammlung in ("clips", "spuren"):
        clip = sammlung == "clips"
        for i, eintrag in enumerate(manifest[sammlung], 1):
            pcm = lies_pcm(args.cache, eintrag, clip)
            merke_messung(erg, eintrag, oww_kurve(modell, pcm), clip, OWW_COOLDOWN)
            if not clip or i % 500 == 0:
                print(f"openWakeWord {sammlung} {i}/{len(manifest[sammlung])}", flush=True)
    schreibe_json(args.aus, [erg])


CLIPSPALTEN = {
    "alt_positiv": "Treffer alt",
    "neu_raster": "Treffer Raster",
    "neu_trocken": "Treffer trocken",
    "tv": "Treffer TV",
    "neu_hart": "Ähnliche Sätze",
    "alt_negativ": "Harte Negative alt",
}


def spurwert(erg, i, spur, stunden):
    anzahl = erg["spur_ereignisse"][spur][i]
    return f"{anzahl / stunden[spur]:.2f} ({anzahl})"


def zeile(erg, i, gruppen, stunden, name):
    schwelle = erg["schwellen"][i]
    werte = [f"{name}{schwelle:.2f}"]
    for gruppe in CLIPSPALTEN:
        scores = [erg["clip_maxima"][index] for index in gruppen[gruppe]]
        treffer = sum(score > schwelle for score in scores)
        werte.append(f"{treffer / len(scores):.1%} ({treffer}/{len(scores)})")
    werte.extend(spurwert(erg, i, spur, stunden) for spur in SPUREN)
    return "| " + " | ".join(werte) + " |"


def bericht(args):
    manifest, cache_id = lies_manifest(args.cache)
    v2, v5 = lese_json(args.mww)
    (oww,) = lese_json(args.oww)
    if [v2["modell"], v5["modell"], oww["modell"]] != ["v2", "v5", "openWakeWord"]:
        raise ValueError("Erwartet die Messergebnisse für v2, v5 und openWakeWord")
    for erg in (v2, v5, oww):
        if erg["cache_id"] != cache_id or len(erg["clip_maxima"]) != len(manifest["clips"]):
            raise ValueError("Messergebnis gehört zu einem anderen WAV-Cache")

    gruppen = {gruppe: [] for gruppe in CLIPSPALTEN}
    for index, clip in enumerate(manifest["clips"]):
        gruppen[clip["gruppe"]].append(index)
        if clip.get("bedingung", "").endswith("_tv"):
            gruppen["tv"].append(index)
    stunden = {
        spur: sum(e["samples"] for e in manifest["spuren"] if e["gruppe"] == spur) / RATE / 3600
        for spur in SPUREN
    }
    v2_dinner = v2["spur_ereignisse"]["dinner_party"][0]
    wahl = next((i for i, n in enumerate(oww["spur_ereignisse"]["dinner_party"]) if n <= v2_dinner), None)
    spalten = [*CLIPSPALTEN.values(), *(f"{spur} Fehl/h (n)" for spur in SPUREN)]
    kopf = "| Modell @ Schwelle | " + " | ".join(spalten) + " |"
    trennzeile = "|" + "---|" * (len(spalten) + 1)
    titel = "# Abnahme „Hey Homi“"
    if manifest["kurz"]:
        titel += " · Kurzlauf"
    zeilen = [titel, ""]
    if manifest["kurz"]:
        zeilen.extend(["Je zwei Clips pro Gruppe und Rasterbedingung sowie bis zu zwölf Sekunden pro Spur. "
                       "Die Werte belegen den Ablauf mit einer Stichprobe.", ""])
    if args.training:
        zeilen.extend([args.training.read_text(encoding="utf-8").strip(), ""])
    zeilen.extend([
        "## Gemeinsame Messergebnisse",
        "",
        "Spurdauern " + ", ".join(f"{spur} {stunden[spur] * 60:.2f} min" for spur in SPUREN) + ".",
        "Fehlauslösungen pro Stunde beziehen sich auf die tatsächliche WAV-Dauer. "
        "Die Ereigniszahlen stehen in Klammern.",
        "",
        kopf,
        trennzeile,
        zeile(v2, 0, gruppen, stunden, "v2 @ "),
        zeile(v5, 0, gruppen, stunden, "v5 @ "),
    ])
    if wahl is None:
        zeilen.extend(["", "Keine getestete openWakeWord-Schwelle erreicht auf dinner_party die "
                       "Rate von v2 @ 0.98. Die Kurve zeigt alle gemessenen Kandidaten."])
    else:
        zeilen.extend([
            zeile(oww, wahl, gruppen, stunden, "openWakeWord @ "),
            "",
            f"Gewählte openWakeWord-Schwelle {oww['schwellen'][wahl]:.2f}. Das ist die niedrigste "
            "getestete Schwelle mit höchstens so vielen Fehlauslösungen pro Stunde auf dinner_party "
            "wie v2 @ 0.98.",
            f"Bei dieser Schwelle ergeben sich für homi_piper {spurwert(oww, wahl, 'homi_piper', stunden)} "
            "und für nachrichten_qwen "
            f"{spurwert(oww, wahl, 'nachrichten_qwen', stunden)} Fehlauslösungen pro Stunde (Ereignisse).",
        ])
    zeilen.extend([
        "",
        "## openWakeWord-Schwellenkurve",
        "",
        kopf.replace("Modell @ Schwelle", "Schwelle"),
        trennzeile,
        *(zeile(oww, i, gruppen, stunden, "") for i in range(len(oww["schwellen"]))),
        "",
        "## Messverfahren und Grenzen",
        "",
        "- Die alte Menge enthält einmalig mit festen Seeds augmentierte WAVs. Dafür kommen "
        "zurückgehaltene Raumimpulse und Hintergrunddateien zum Einsatz. Die neue Menge "
        "enthält trockene Rufe, 18 Rasterbedingungen und ähnliche Sätze. TV bezeichnet die "
        "Rasterbedingungen mit Fernseh-/Nachrichtensprache.",
        "- Alle drei Modelle bekommen dieselben Mono-PCM-Daten bei 16 kHz. Die Einzelclips haben "
        "je 0,5 s Stille am Anfang und Ende. Die Geräuschspuren laufen fortlaufend je Datei.",
        "- microWakeWord verwendet fünf Prognosen pro gleitendem Mittel und 25 Schritte Cooldown "
        "bei 30 ms pro Schritt. openWakeWord verwendet 80-ms-Blöcke und zwei Sekunden Cooldown. "
        "Den letzten angebrochenen Block füllt openWakeWord mit Nullen auf.",
        "- dinner_party wird aus dem DiPCo-Rohmaterial (U1/CH1) für alle Modelle neu berechnet. "
        "Die ältere Abnahme bezog ihre Werte aus vorbereiteten microWakeWord-Features. "
        "[Datenquelle der mWW-Features](https://huggingface.co/datasets/kahrendt/microwakeword)",
        "- Die Testclips sind synthetisch oder augmentiert. Echte Tablet-Aufnahmen fehlen. "
        "Die Testmengen teilen Teile der Erzeugung mit dem Training. Die Laborabnahme von v5 "
        "hat die Fehlauslösungen im Echtbetrieb nicht vorhergesagt.",
        "- Die openWakeWord-Validierungsfeatures enthalten DiPCo. Sie dienen nur zur Diagnose "
        "nach dem Training. Die hier ausgewiesene Abnahme verwendet die gemeinsamen Roh-WAVs. "
        "[openWakeWord-Validierungsdaten](https://huggingface.co/datasets/davidscripka/openwakeword_features)",
        "- Die Zuordnung der Empfindlichkeitsstufen der App zu numerischen Schwellen bleibt unbestätigt.",
        "",
        "## Empfehlung (Claude)",
        "",
        "<!-- Empfehlung nach Prüfung der Messung ergänzen. -->",
        "",
    ])
    atomar_schreiben(args.aus, "\n".join(zeilen))
    print(f"Abnahmetabelle geschrieben: {args.aus.name}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    teilbefehle = parser.add_subparsers(dest="schritt", required=True)
    dinner = teilbefehle.add_parser("dinner", help="DiPCo-Rohdaten für die gemeinsame Messung prüfen")
    dinner.add_argument("--dinner", required=True, type=Path)
    dinner.add_argument("--kurz", action="store_true")
    dinner.set_defaults(aktion=pruefe_dinner)
    vorbereiten = teilbefehle.add_parser("vorbereiten", help="WAV-Cache in der alten venv anlegen")
    vorbereiten.add_argument("--arbeit", required=True, type=Path)
    vorbereiten.add_argument("--daten", required=True, type=Path)
    vorbereiten.add_argument("--dinner", required=True, type=Path)
    vorbereiten.add_argument("--kurz", action="store_true")
    vorbereiten.set_defaults(aktion=vorbereitung)
    mww = teilbefehle.add_parser("mww", help="v2 und v5 in der alten venv messen")
    mww.add_argument("--v2", required=True, type=Path)
    mww.add_argument("--v5", required=True, type=Path)
    mww.set_defaults(aktion=messe_mww)
    oww = teilbefehle.add_parser("oww", help="ONNX-Modell in der openWakeWord-venv messen")
    oww.add_argument("--modell", required=True, type=Path)
    oww.add_argument("--assets", type=Path, help="Ordner der Standard-ONNX-Audiomodelle")
    oww.set_defaults(aktion=messe_oww)
    bericht_parser = teilbefehle.add_parser("bericht", help="Abnahmetabelle und Schwellenkurve schreiben")
    bericht_parser.add_argument("--mww", required=True, type=Path)
    bericht_parser.add_argument("--oww", required=True, type=Path)
    bericht_parser.add_argument("--training", type=Path)
    bericht_parser.set_defaults(aktion=bericht)
    for befehl in (vorbereiten, mww, oww, bericht_parser):
        befehl.add_argument("--cache", required=True, type=Path)
    for befehl in (mww, oww, bericht_parser):
        befehl.add_argument("--aus", required=True, type=Path)
    args = parser.parse_args()
    try:
        args.aktion(args)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Fehler in {args.schritt}: {exc}\n")


if __name__ == "__main__":
    main()
