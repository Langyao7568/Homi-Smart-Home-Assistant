"""Erzeugt fortsetzbare deutsche Trainingsproben für „Hey Homi“."""

import argparse
import csv
import gc
import hashlib
import json
import logging
import os
import random
import sys
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

sys.dont_write_bytecode = True

from probentexte import ALLTAGSTEXTE, HARTE_NEGATIVE, HOMI_ANTWORTEN, POSITIVE_TEXTE


LOG = logging.getLogger("proben")
FELDER = ("datei", "klasse", "text", "stimme", "seed", "dauer")
TEMPERATUREN = (0.68, 0.78, 0.88, 0.98)
VERSUCHE = 8
DESIGN_TEXT = "Heute Morgen öffne ich das Fenster und stelle die Blumen auf den Tisch."
HOMI_TEXT = (
    "Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. "
    "Soll ich gute Nacht sagen?"
)


@dataclass(frozen=True)
class Stimme:
    name: str
    beschreibung: str
    seed: int


@dataclass(frozen=True)
class Probe:
    klasse: str
    stimme: str
    nummer: int
    text: str
    seed: int
    temperatur: float

    @property
    def datei(self):
        return f"{self.klasse}/{self.stimme}_{self.nummer:04d}.wav"

    @property
    def positiv(self):
        return self.klasse == "positive"


def argumente():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=r"C:\Homi\aktivierungswort\daten")
    parser.add_argument("--anzahl-stimmen", type=int, default=80)
    parser.add_argument("--pro-stimme", type=int, default=25)
    parser.add_argument("--negative", type=int, default=3000)
    parser.add_argument("--kurztest", action="store_true", help="3 × 3 Positive und 10 Negative")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--model-design", type=Path, default=(
        r"C:\Homi\stimme\model-design\Qwen3-TTS-12Hz-1.7B-VoiceDesign"
    ))
    parser.add_argument("--model-base", type=Path, default=r"C:\Homi\stimme\model\Qwen3-TTS-12Hz-1.7B-Base")
    parser.add_argument("--ref", type=Path, default=r"C:\Homi\stimme\ref\de-1.wav")
    args = parser.parse_args()
    if args.kurztest:
        args.anzahl_stimmen, args.pro_stimme, args.negative = 3, 3, 10
    if args.anzahl_stimmen < 1 or args.pro_stimme < 1 or args.negative < 0:
        parser.error("Mindestens eine Stimme und eine Probe pro Stimme sowie 0 oder mehr Negative angeben.")
    return args


def plane_stimmen(anzahl, rng):
    alter = ["Kind", "Jugendliche Person", "Erwachsene Person", "Seniorenstimme"]
    regionen = [
        "Hochdeutsch", "mit leicht bayerischer Färbung", "mit leicht schwäbischer Färbung",
        "mit leicht sächsischer Färbung", "mit leicht norddeutscher Färbung",
        "mit leicht österreichischer Färbung", "mit leicht schweizerischer Färbung",
    ]
    akzente = ["türkischem", "polnischem", "russischem", "englischem"]
    rng.shuffle(alter)
    rng.shuffle(regionen)
    rng.shuffle(akzente)
    stimmen = []
    for i in range(anzahl):
        geschlecht = ("weiblich", "männlich")[(i + i // len(alter)) % 2]
        stimmlage = rng.choice(("tief", "mittel", "hoch"))
        tempo = rng.choice(("ruhiges Tempo", "normales Tempo", "zügiges Tempo"))
        stimmung = rng.choice(("freundlich", "neutral", "munter", "gelassen", "bestimmt"))
        raum = rng.choice(("nah am Mikrofon, trockener Raum", "etwas weiter weg, dezenter Raumklang"))
        sprache = regionen[(i - i // 10) % len(regionen)]
        if i % 10 == 9:
            akzent = akzente[(i // 10) % len(akzente)]
            sprache = f"spricht muttersprachlich Deutsch mit leichtem {akzent} Akzent"
        beschreibung = (
            f"{alter[i % len(alter)]}, {geschlecht}, Stimmlage {stimmlage}, {tempo}, "
            f"{stimmung}, {raum}, {sprache}. speaks German"
        )
        stimmen.append(Stimme(f"stimme_{i + 1:03d}", beschreibung, rng.getrandbits(31)))
    return stimmen


def textfolge(texte, anzahl, rng):
    """Spielt jedes Korpus einmal durch, bevor sich Texte wiederholen."""
    for start in range(0, anzahl, len(texte)):
        yield from rng.sample(texte, min(len(texte), anzahl - start))


def plane_proben(args, stimmen, rng):
    gruppen = {stimme.name: [] for stimme in stimmen}
    gruppen["homi"] = []
    nummern = defaultdict(int)

    def hinzufuegen(klasse, stimme, text):
        schluessel = (klasse, stimme)
        nummern[schluessel] += 1
        gruppen[stimme].append(Probe(
            klasse, stimme, nummern[schluessel], text,
            rng.getrandbits(31), rng.choice(TEMPERATUREN),
        ))

    for stimme in stimmen:
        for text in textfolge(POSITIVE_TEXTE, args.pro_stimme, rng):
            hinzufuegen("positive", stimme.name, text)
    for text in textfolge(POSITIVE_TEXTE, 0 if args.kurztest else 300, rng):
        hinzufuegen("positive", "homi", text)

    harte = (3 * args.negative + 5) // 10
    homi = (args.negative + 5) // 10
    alltag = args.negative - harte - homi
    negative = list(textfolge(HARTE_NEGATIVE, harte, rng))
    negative.extend(textfolge(ALLTAGSTEXTE, alltag, rng))
    rng.shuffle(negative)
    reihenfolge = rng.sample(stimmen, len(stimmen))
    for i, text in enumerate(negative):
        hinzufuegen("negative", reihenfolge[i % len(stimmen)].name, text)
    for text in textfolge(HOMI_ANTWORTEN, homi, rng):
        hinzufuegen("negative", "homi", text)
    return [probe for gruppe in gruppen.values() for probe in gruppe]


def atomarer_text(pfad, inhalt):
    temp = pfad.with_suffix(pfad.suffix + ".tmp")
    temp.write_text(inhalt, encoding="utf-8", newline="\n")
    temp.replace(pfad)


def schreibe_wav(pfad, audio, sf, rate, *, vor_commit=None):
    temp = pfad.with_suffix(".wav.tmp")
    try:
        sf.write(temp, audio, rate, format="WAV", subtype="PCM_16")
        if vor_commit is not None:
            vor_commit()
        temp.replace(pfad)
    finally:
        temp.unlink(missing_ok=True)


def pruefe_konfiguration(args, stimmen, heldout, proben):
    for pfad in (args.model_design, args.model_base):
        if not (pfad / "config.json").is_file():
            raise FileNotFoundError(f"Lokales Qwen-Modell fehlt: {pfad}")
    konfiguration = {
        "version": 1,
        "seed": args.seed,
        "kurztest": args.kurztest,
        "pro_stimme": args.pro_stimme,
        "negative": args.negative,
        "model_design": str(args.model_design.resolve()),
        "model_base": str(args.model_base.resolve()),
        "homi_referenz": str(args.ref.resolve()),
        "homi_referenz_sha256": hashlib.sha256(args.ref.read_bytes()).hexdigest(),
        "homi_transkript": HOMI_TEXT,
        "design_transkript": DESIGN_TEXT,
        "plan_sha256": hashlib.sha256(json.dumps([asdict(probe) for probe in proben]).encode()).hexdigest(),
        "heldout": sorted(heldout),
        "stimmen": [asdict(stimme) for stimme in stimmen],
    }
    pfad = args.out / "stimmen.json"
    if pfad.exists():
        if json.loads(pfad.read_text(encoding="utf-8")) != konfiguration:
            raise ValueError(f"Die Einstellungen stimmen nicht mit {pfad} überein. Anderen Ausgabeordner wählen.")
    else:
        atomarer_text(pfad, json.dumps(konfiguration, ensure_ascii=False, indent=2) + "\n")


def metadaten(probe, seed, dauer):
    return dict(datei=probe.datei, klasse=probe.klasse, text=probe.text, stimme=probe.stimme,
                seed=seed, dauer=f"{dauer:.5f}")


def vorhandene_proben(out, proben, lies_dauer, ungueltig):
    manifest = out / "manifest.csv"
    alte_zeilen = {}
    if manifest.exists():
        with manifest.open(encoding="utf-8", newline="") as datei:
            alte_zeilen = {zeile["datei"]: zeile for zeile in csv.DictReader(datei) if zeile.get("datei")}

    erledigt, fehlend = {}, []
    for probe in proben:
        pfad = out / probe.datei
        if pfad.exists():
            try:
                dauer = lies_dauer(pfad, positiv=probe.positiv)
            except ungueltig as fehler:
                LOG.warning("Vorhandene Datei wird neu erzeugt: %s (%s)", probe.datei, fehler)
            else:
                zeile = alte_zeilen.get(probe.datei, {})
                seed = zeile.get("seed") if zeile.get("text") == probe.text else None
                if seed is None:
                    LOG.warning("Vorhandene WAV ohne passende Manifestzeile, Seed unbekannt: %s", probe.datei)
                erledigt[probe.datei] = metadaten(probe, seed, dauer)
                continue
        fehlend.append(probe)

    temp = manifest.with_suffix(".csv.tmp")
    with temp.open("w", encoding="utf-8", newline="") as datei:
        writer = csv.DictWriter(datei, FELDER)
        writer.writeheader()
        writer.writerows(erledigt.values())
    temp.replace(manifest)
    return erledigt, fehlend


def fortschritt(out, erledigt, heldout, gesamt, start, vorher):
    anzahl = len(erledigt)
    neu = anzahl - vorher
    sekunden = time.perf_counter() - start
    rate = 60 * neu / sekunden if neu and sekunden > 0 else 0
    verbleibend = gesamt - anzahl
    restzeit = time.strftime("%H:%M:%S", time.gmtime(verbleibend * 60 / rate)) if rate else "unbekannt"
    if not verbleibend:
        restzeit = "00:00:00"
    meldung = (f"{anzahl}/{gesamt} Clips, {neu} neu in {sekunden:.1f} s, "
               f"{rate:.2f} Clips/min, geschätzte Restzeit {restzeit}")
    atomarer_text(out / "fortschritt.txt", meldung + "\n")
    LOG.info(meldung)

    testdateien = sorted(datei for datei, zeile in erledigt.items() if zeile["stimme"] in heldout)
    atomarer_text(out / "HELDOUT.txt", "".join(f"{datei}\n" for datei in testdateien))
    for klasse in ("positive", "negative"):
        atomarer_text(out / klasse / "HELDOUT.txt", "".join(
            f"{Path(datei).name}\n" for datei in testdateien if datei.startswith(f"{klasse}/")
        ))


def synthese(args, fehlend, stimmen, commit):
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    from audio_proben import ABTASTRATE, UngueltigeProbe, bereite_audio, lies_dauer

    torch.backends.cudnn.enabled = False
    torch.set_num_threads(min(8, os.cpu_count() or 1))
    if not torch.cuda.is_available():
        raise RuntimeError("PyTorch findet keine GPU für Qwen3-TTS.")
    LOG.info("GPU: %s, PyTorch %s, bfloat16, Batch 1", torch.cuda.get_device_name(0), torch.__version__)

    def lade_modell(pfad):
        start = time.perf_counter()
        modell = Qwen3TTSModel.from_pretrained(
            str(pfad.resolve()), device_map="cuda:0", dtype=torch.bfloat16,
            attn_implementation="sdpa", local_files_only=True,
        )
        LOG.info("%s geladen in %.1f s", pfad.name, time.perf_counter() - start)
        return modell

    def erzeuge(name, aufruf, seed, temperatur, positiv, limit, *, feste_stimme=False):
        for versuch in range(VERSUCHE):
            versuchsseed = seed if feste_stimme else (seed + versuch * 1_000_003) % (2**31)
            versuchstemp = TEMPERATUREN[(TEMPERATUREN.index(temperatur) + versuch) % len(TEMPERATUREN)]
            torch.manual_seed(versuchsseed)
            with torch.inference_mode():
                wavs, rate = aufruf(language="German", temperature=versuchstemp, max_new_tokens=limit)
            try:
                if not wavs or len(wavs[0]) >= (limit - 1) * rate / 12.5:
                    raise UngueltigeProbe("Leere Ausgabe oder Syntheselimit erreicht")
                return bereite_audio(wavs[0], rate, positiv=positiv), versuchsseed
            except UngueltigeProbe as fehler:
                LOG.warning("%s verworfen, Versuch %d/%d: %s", name, versuch + 1, VERSUCHE, fehler)
        raise RuntimeError(f"{name}: nach {VERSUCHE} Versuchen keine gültige Probe")

    referenzen = args.out / ".stimmreferenzen"
    referenzen.mkdir(exist_ok=True)
    benoetigt = {probe.stimme for probe in fehlend}
    neue_referenzen = []
    for stimme in stimmen:
        if stimme.name not in benoetigt:
            continue
        try:
            lies_dauer(referenzen / f"{stimme.name}.wav", positiv=False)
        except UngueltigeProbe:
            neue_referenzen.append(stimme)
    if neue_referenzen:
        start = time.perf_counter()
        design = lade_modell(args.model_design)
        for stimme in neue_referenzen:
            def aufruf(**kwargs):
                return design.generate_voice_design(text=DESIGN_TEXT, instruct=stimme.beschreibung, **kwargs)

            audio, _ = erzeuge(stimme.name, aufruf, stimme.seed, 0.78, False, 120, feste_stimme=True)
            schreibe_wav(referenzen / f"{stimme.name}.wav", audio, sf, ABTASTRATE)
            if len(neue_referenzen) <= 10 or int(stimme.name.split("_")[-1]) % 10 == 0:
                LOG.info("VoiceDesign-Referenz fertig: %s", stimme.name)
        del design
        gc.collect()
        torch.cuda.empty_cache()
        LOG.info("VoiceDesign-Phase: %d Referenzen in %.1f s", len(neue_referenzen), time.perf_counter() - start)

    base = lade_modell(args.model_base)
    start = time.perf_counter()
    aktuelle_stimme = None
    prompt = None
    for probe in fehlend:
        if aktuelle_stimme != probe.stimme:
            ref, text = (args.ref, HOMI_TEXT) if probe.stimme == "homi" else (
                referenzen / f"{probe.stimme}.wav", DESIGN_TEXT,
            )
            with torch.inference_mode():
                prompt = base.create_voice_clone_prompt(ref_audio=str(ref.resolve()), ref_text=text)
            aktuelle_stimme = probe.stimme

        def aufruf(**kwargs):
            return base.generate_voice_clone(text=probe.text, voice_clone_prompt=prompt, **kwargs)

        audio, seed = erzeuge(probe.datei, aufruf, probe.seed, probe.temperatur, probe.positiv,
                              52 if probe.positiv else 130)
        zeile = metadaten(probe, seed, len(audio) / ABTASTRATE)
        commit(probe, audio, sf, ABTASTRATE, zeile)
    sekunden = time.perf_counter() - start
    LOG.info("Base-Synthese: %d Clips in %.1f s, %.2f Clips/min", len(fehlend), sekunden,
             60 * len(fehlend) / sekunden)


def starten(args, start):
    from audio_proben import UngueltigeProbe, lies_dauer

    rng = random.Random(args.seed)
    stimmen = plane_stimmen(args.anzahl_stimmen, rng)
    heldout = set(rng.sample([stimme.name for stimme in stimmen], max(1, (len(stimmen) + 5) // 10)))
    proben = plane_proben(args, stimmen, rng)
    pruefe_konfiguration(args, stimmen, heldout, proben)
    for klasse in ("positive", "negative"):
        (args.out / klasse).mkdir(exist_ok=True)
    erledigt, fehlend = vorhandene_proben(args.out, proben, lies_dauer, UngueltigeProbe)
    vorher = len(erledigt)

    def status():
        fortschritt(args.out, erledigt, heldout, len(proben), start, vorher)

    status()
    if not fehlend:
        return
    with (args.out / "manifest.csv").open("a", encoding="utf-8", newline="") as datei:
        writer = csv.DictWriter(datei, FELDER)

        def commit(probe, audio, sf, rate, zeile):
            def manifestzeile():
                # Der Zielname wird erst sichtbar, wenn der Seed fortsetzbar protokolliert ist.
                writer.writerow(zeile)
                datei.flush()
                os.fsync(datei.fileno())

            schreibe_wav(args.out / probe.datei, audio, sf, rate, vor_commit=manifestzeile)
            erledigt[probe.datei] = zeile
            if len(erledigt) % 50 == 0 and len(erledigt) < len(proben):
                status()

        try:
            synthese(args, fehlend, stimmen, commit)
        finally:
            status()


def main():
    start = time.perf_counter()
    args = argumente()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    cache = args.out / ".tts-cache"
    os.environ.update(
        HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
        TOKENIZERS_PARALLELISM="false", HF_HOME=str(cache / "huggingface"),
        NUMBA_CACHE_DIR=str(cache / "numba"), TORCH_HOME=str(cache / "torch"),
    )

    from filelock import FileLock, Timeout

    try:
        with FileLock(str(args.out / ".erzeuge_proben.lock"), timeout=0):
            logging.basicConfig(
                level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                handlers=[logging.FileHandler(args.out / "log.txt", encoding="utf-8"), logging.StreamHandler()],
            )
            try:
                starten(args, start)
            except KeyboardInterrupt:
                LOG.warning("Lauf abgebrochen. Mit denselben Argumenten fortsetzen.")
                return 130
            except Exception:
                LOG.exception("Probenerzeugung abgebrochen")
                return 1
    except Timeout:
        print(f"Für {args.out} läuft bereits eine Probenerzeugung.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
