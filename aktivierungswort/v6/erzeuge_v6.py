"""Erzeugt lokale Trainingsclips für „Hey Homi“ aus den geschnittenen Referenzen.

Mit denselben Referenzen ist der Plan wiederholbar; fertige WAVs werden übersprungen.
"""
import argparse
import csv
import math
import os
import random
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

HIER = Path(__file__).resolve().parent
if not __package__:
    sys.path.insert(0, str(HIER.parents[1]))
from aktivierungswort.v6.texte_v6 import lese_vorlesetext, textlisten, validiere_sprecher

MODELLE = Path(r"F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\models")
RATE = 16000
SEKUNDEN_PRO_CLIP = 2.9
SPERRDATEIEN = (HIER.parents[1] / "OLLAMA_BELEGT.txt", Path(r"F:\whisper-mess\OLLAMA_BELEGT.txt"))
LAST_PROZESS = re.compile(r"erzeuge_v[56]|nacht_v5|messe_", re.IGNORECASE)
TRAININGSPROZESS = re.compile(r"(?<![a-z0-9])train(?:ieren|ing)?(?![a-z])", re.IGNORECASE)
SHELL_OPTIONEN = {"-c", "-lc", "-cl", "-command"}
TEMPO = (0.9, 1.0, 1.0, 1.1)
TEMPERATUR = (0.7, 0.8, 0.9)
SPALTEN = ("datei", "art", "stimme", "test", "text", "beschreibung")
ARTEN = ("rufe", "befehle", "hart")
BYTES_PRO_GB = 1024 ** 3
VRAM_GESAMT_GB = 24
VRAM_FREI_GB = 8


@dataclass(frozen=True)
class Referenz:
    sprecher: str
    nr: int
    wav: Path
    text: str

    @property
    def stimme(self):
        return f"{self.sprecher}_r{self.nr}"


@dataclass(frozen=True)
class Clip:
    referenz: Referenz
    art: str
    nr: int
    test: bool
    text: str
    seed: int
    tempo: float

    @property
    def datei(self):
        return f"roh/{self.art}/{self.referenz.stimme}_{self.nr:03d}.wav"

    def manifestzeile(self):
        return (self.datei, self.art, self.referenz.stimme, int(self.test), self.text,
                f"echt-klon r{self.referenz.nr} tempo {self.tempo:.1f}")


def lade_referenzen(out, sprecher):
    muster = re.compile(rf"{re.escape(sprecher)}_ref_([1-9][0-9]*)\.wav")
    referenzen = []
    for wav in (out / "referenzen").glob(f"{sprecher}_ref_*.wav"):
        treffer = muster.fullmatch(wav.name)
        if not treffer or not wav.is_file():
            continue
        transkript = wav.with_suffix(".txt")
        if not transkript.is_file():
            raise ValueError(f"Transkript fehlt: {transkript.name}")
        text = transkript.read_text(encoding="utf-8-sig").strip()
        if not text:
            raise ValueError(f"Transkript ist leer: {transkript.name}")
        referenzen.append(Referenz(sprecher, int(treffer[1]), wav, text))
    if not referenzen:
        raise ValueError("Keine WAV-Referenzen mit Transkript im Ordner referenzen/ gefunden.")
    return sorted(referenzen, key=lambda ref: ref.nr)


def erstelle_plan(referenzen, rufe, befehle, hart, vorlesetext):
    texte_je_art = textlisten(vorlesetext)
    anzahl_je_art = (rufe, befehle, hart)
    plan = []
    for ref in referenzen:
        position = 0
        ref_seed = random.Random(5 + ref.nr).getrandbits(31)
        for art_nr, (art, anzahl, texte) in enumerate(zip(ARTEN, anzahl_je_art, texte_je_art)):
            rng = random.Random(ref_seed + art_nr)
            reihenfolge = list(texte)
            for k in range(anzahl):
                text_nr = k % len(reihenfolge)
                if text_nr == 0:
                    rng.shuffle(reihenfolge)
                position += 1
                # Eigenes Seed-Intervall je Clip, einschließlich seiner Wiederholungsversuche.
                seed = ref_seed * 31 + (3 * k + art_nr) * 7
                plan.append(Clip(ref, art, k + 1, position % 5 == 0, reihenfolge[text_nr], seed, rng.choice(TEMPO)))
    return plan


def schreibe_manifest(out, plan):
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=out, delete=False) as datei:
        tmp = Path(datei.name)
        try:
            w = csv.writer(datei)
            w.writerow(SPALTEN)
            w.writerows(clip.manifestzeile() for clip in plan)
            datei.close()
            tmp.replace(out / "manifest.csv")
        finally:
            datei.close()
            tmp.unlink(missing_ok=True)


def gpu_belegt_bytes():
    """Fragt den belegten dedizierten GPU-Speicher über Windows ab."""
    kommando = (
        "$ErrorActionPreference = 'Stop'; "
        r"$summe = (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage').CounterSamples"
        " | Measure-Object CookedValue -Sum; "
        "$summe.Sum.ToString('0', [Globalization.CultureInfo]::InvariantCulture)"
    )
    try:
        gpu = subprocess.run(
            ["powershell", "-NoProfile", "-Command", kommando],
            capture_output=True, text=True, check=True, timeout=10,
        )
        return int(gpu.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError) as fehler:
        raise RuntimeError("GPU-Belegung konnte über den Windows-Leistungszähler nicht geprüft werden.") from fehler


def gpu_frei(vram_gesamt_gb=VRAM_GESAMT_GB, vram_frei_gb=VRAM_FREI_GB):
    frei = vram_gesamt_gb - gpu_belegt_bytes() / BYTES_PRO_GB
    if frei < vram_frei_gb:
        raise RuntimeError(f"GPU: {frei:.2f} GB VRAM frei, benötigt werden {vram_frei_gb:g} GB. Erzeugung abgebrochen.")


def pruefe_sperre(sperrdateien=None, vram_gesamt_gb=VRAM_GESAMT_GB, vram_frei_gb=VRAM_FREI_GB):
    for sperre in SPERRDATEIEN if sperrdateien is None else sperrdateien:
        if Path(sperre).exists():
            raise RuntimeError(f"Sperrdatei {Path(sperre).name} vorhanden. Erzeugung abgebrochen.")

    import psutil

    eigene_pids = {os.getpid()}
    eigene_pids.update(vorfahre.pid for vorfahre in psutil.Process().parents())

    for prozess in psutil.process_iter(("pid", "name", "cmdline")):
        info = prozess.info
        if info["pid"] in eigene_pids:
            continue
        kommando = info["cmdline"] or ()
        argumente = [info["name"] or "", *kommando]
        # Bei WSL und PowerShell kann ein ganzes Kommando in einem Argument stehen.
        for option, befehl in zip(kommando, kommando[1:]):
            if option.lower() in SHELL_OPTIONEN:
                argumente.extend(re.split(r"""[\s"'|;&()]+""", befehl))
        # Auch der Ordner training im Skriptpfad kennzeichnet einen Trainingslauf.
        if any(LAST_PROZESS.search(Path(arg).name) or TRAININGSPROZESS.search(arg) for arg in argumente):
            raise RuntimeError("Eine andere Erzeugung, ein Training oder eine Messung läuft. Erzeugung abgebrochen.")

    gpu_frei(vram_gesamt_gb, vram_frei_gb)


def zeitstrecken(signal, rate, faktor):
    """Ändert das Tempo mit Waveform Similarity Overlap-Add."""
    x = np.asarray(signal, dtype=np.float32)
    if x.ndim != 1 or rate <= 0 or not np.isfinite(faktor) or faktor <= 0:
        raise ValueError("Zeitstreckung erwartet Mono, eine gültige Abtastrate und einen positiven Tempofaktor.")
    laenge = round(len(x) / faktor)
    if faktor == 1.0 or not laenge:
        return x[:laenge]

    # 40-ms-Fenster, halb überlappt; die beste Wellenform-Übereinstimmung
    # darf den nominellen Startpunkt um bis zu 10 ms verschieben.
    schritt = min(max(1, round(0.020 * rate)), max(1, len(x) // 2))
    suche = max(1, round(0.010 * rate))
    eingabe = np.pad(x, (0, 2 * schritt))
    ausgabe = np.empty(laenge + 2 * schritt, dtype=np.float32)
    ausgabe[:2 * schritt] = eingabe[:2 * schritt]
    blende = np.linspace(0, 1, schritt, endpoint=False, dtype=np.float32)

    for ziel in range(schritt, laenge, schritt):
        start = min(round(ziel * faktor), len(x) - 1)
        links, rechts = max(0, start - suche), min(len(x) - 1, start + suche)
        ueberhang = ausgabe[ziel:ziel + schritt]
        norm = np.linalg.norm(ueberhang)
        if norm > 1e-8:
            bereich = eingabe[links:rechts + schritt].astype(np.float64)
            kumuliert = np.r_[0.0, np.cumsum(bereich ** 2)]
            energie = kumuliert[schritt:] - kumuliert[:-schritt]
            passend = np.correlate(bereich, ueberhang) / (norm * np.sqrt(np.maximum(energie, 1e-16)))
            abstand = np.abs(np.arange(links, rechts + 1) - start)
            start = links + int(np.argmax(passend - 1e-6 * abstand / suche))
        segment = eingabe[start:start + 2 * schritt]
        ueberhang[:] = ueberhang * (1 - blende) + segment[:schritt] * blende
        ausgabe[ziel + schritt:ziel + 2 * schritt] = segment[schritt:]
    return ausgabe[:laenge]


def erzeuge_clips(out, fehlend, vorlesetext):
    texte = dict(zip(ARTEN, textlisten(vorlesetext)))
    if any(clip.text not in texte.get(clip.art, ()) for clip in fehlend):
        raise ValueError("Erzeugung ist auf die festen Textlisten für das Aktivierungswort-Training beschränkt.")
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    from aktivierungswort.v5.erzeuge_v5 import nach16k

    torch.backends.cudnn.enabled = False
    modell = Qwen3TTSModel.from_pretrained(
        str(MODELLE / "Qwen3-TTS-12Hz-1.7B-Base"), device_map="cuda:0",
        dtype=torch.bfloat16, attn_implementation="sdpa", local_files_only=True,
    )
    aktuelle_ref, prompt = None, None
    nicht_erzeugt = 0
    start = time.monotonic()
    grenze = 110
    for i, clip in enumerate(fehlend, 1):
        ref = clip.referenz
        if ref != aktuelle_ref:
            with torch.inference_mode():
                prompt = modell.create_voice_clone_prompt(ref_audio=str(ref.wav), ref_text=ref.text)
            aktuelle_ref = ref
        for versuch in range(3):
            torch.manual_seed(clip.seed + versuch)
            temperatur = random.Random(clip.seed + versuch).choice(TEMPERATUR)
            with torch.inference_mode():
                wav, rate = modell.generate_voice_clone(
                    text=clip.text, voice_clone_prompt=prompt, language="German",
                    temperature=temperatur, max_new_tokens=grenze,
                )
            try:
                audio = nach16k(wav[0], rate)
            except ValueError:
                continue
            if len(audio) / RATE >= grenze / 12.5 - 0.2:
                continue
            ziel = out / clip.datei
            audio = zeitstrecken(audio, RATE, clip.tempo)
            ziel.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=ziel.parent, delete=False) as datei:
                tmp = Path(datei.name)
            try:
                sf.write(tmp, audio, RATE, format="WAV", subtype="PCM_16")
                tmp.replace(ziel)
            finally:
                tmp.unlink(missing_ok=True)
            break
        else:
            nicht_erzeugt += 1
            print(f"Keine gültige Ausgabe für {clip.datei}", flush=True)

        if i % 100 == 0:
            clips_pro_minute = i / (time.monotonic() - start) * 60
            print(f"{i}/{len(fehlend)} Clips versucht, {clips_pro_minute:.1f}/min", flush=True)
    return nicht_erzeugt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sprecher", required=True, metavar="sprecher_[a-z]")
    parser.add_argument("--vorlesetext", type=Path, required=True)
    parser.add_argument("--rufe", type=int, default=200)
    parser.add_argument("--befehle", type=int, default=100)
    parser.add_argument("--hart", type=int, default=130)
    parser.add_argument("--vram-gesamt-gb", type=float, default=VRAM_GESAMT_GB)
    parser.add_argument("--vram-frei-gb", type=float, default=VRAM_FREI_GB)
    parser.add_argument("--trocken", action="store_true")
    args = parser.parse_args(argv)
    if min(args.rufe, args.befehle, args.hart) < 0:
        parser.error("Clipanzahlen müssen mindestens 0 sein.")
    if (not math.isfinite(args.vram_gesamt_gb) or not math.isfinite(args.vram_frei_gb)
            or args.vram_gesamt_gb <= 0 or not 0 <= args.vram_frei_gb <= args.vram_gesamt_gb):
        parser.error("Der gesamte VRAM muss positiv sein, der benötigte freie VRAM zwischen 0 und dem Gesamtwert liegen.")
    try:
        sprecher = validiere_sprecher(args.sprecher)
        vorlesetext = lese_vorlesetext(args.vorlesetext)
        out = args.out / sprecher
        referenzen = lade_referenzen(out, sprecher)
        plan = erstelle_plan(referenzen, args.rufe, args.befehle, args.hart, vorlesetext)
        fehlend = [clip for clip in plan if not (out / clip.datei).is_file()]
        if fehlend and not args.trocken:
            pruefe_sperre(vram_gesamt_gb=args.vram_gesamt_gb, vram_frei_gb=args.vram_frei_gb)
        schreibe_manifest(out, plan)
    except (OSError, RuntimeError, ValueError) as fehler:
        parser.exit(1, f"{fehler}\n")

    print(f"Plan: {len(plan)} Clips aus {len(referenzen)} Referenzen "
          f"({sum(clip.test for clip in plan)} Abnahme), davon {len(fehlend)} fehlend.", flush=True)
    print(f"Geschätzte Rechenzeit für fehlende Clips: {len(fehlend) * SEKUNDEN_PRO_CLIP / 60:.1f} min", flush=True)
    if args.trocken or not fehlend:
        return 0
    nicht_erzeugt = erzeuge_clips(out, fehlend, vorlesetext)
    print(f"{len(fehlend) - nicht_erzeugt} neue Clips geschrieben, {nicht_erzeugt} fehlen weiterhin.", flush=True)
    return int(nicht_erzeugt > 0)


if __name__ == "__main__":
    raise SystemExit(main())
