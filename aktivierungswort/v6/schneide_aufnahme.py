"""Schneidet die Vorleseaufnahme in Rufe, Gegenbeispiele und Klonreferenzen."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from functools import cache
from pathlib import Path
from statistics import median
from tempfile import NamedTemporaryFile

import numpy as np
import soundfile as sf

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aktivierungswort.v5.filter_v5 import ANRUF, HOMI, MODELL, RATE, norm
from aktivierungswort.v6.abschnitt_zuordnung import Abschnitt, ordne_abschnitte_zu
from aktivierungswort.v6.texte_v6 import Vorlesetext, lese_vorlesetext, validiere_sprecher

CACHE_DATEI = "aufnahme_whisper_cache.json"
CACHE_ORDNER = "aufnahme_whisper_cache"
CACHE_ABSCHNITTE = "abschnitte"
DEFAULT_OUT = Path(__file__).resolve().with_name("daten_v6")
AUDIO_ENDUNGEN = {".ogg", ".opus", ".m4a", ".mp3", ".mp4", ".wav", ".aac"}
DATEIPAUSE = round(1.5 * RATE)
TEST_RUFE = {3, 6, 9, 12}
RAND = 0.15
SATZENDE = re.compile(r"""[.!?]["'»”’)]*$""")
ANKER_WOERTER = 6
VAD_MIN_PAUSE_MS = 350
VAD_RAND_MS = 60
VAD_SCHWELLE = 0.5
WHISPER_RAND = round(0.3 * RATE)
HOMI_MAX_DAUER = 1.8
ENERGIE_AB = 0.5
ENERGIE_MIN_PAUSE = 0.12


@dataclass(frozen=True)
class Wort:
    start: float
    ende: float
    text: str
    laut: str


@dataclass(frozen=True)
class Treffer:
    anfang: int
    ende: int
    wert: float


@dataclass(frozen=True)
class Audioquelle:
    pfad: Path
    audio: np.ndarray
    dauer: float
    codec: str
    abtastrate: int
    kanaele: int
    bitrate: float
    pegelanteil: float


@dataclass(frozen=True)
class Aufnahmeteil:
    quelle: Audioquelle
    woerter: list[Wort]
    nummern: tuple[int, ...]
    quote: float


@dataclass(frozen=True)
class Abschnittslage:
    quelle: Audioquelle
    versatz: float
    davor: float
    danach: float


def _woerter(woerter):
    ergebnis = []
    for zeile in woerter:
        text = zeile["wort"].strip()
        laut = norm(text)
        if laut:
            ergebnis.append(Wort(zeile["start"], zeile["ende"], text, laut))
        elif text and ergebnis:
            voriges = ergebnis[-1]
            ergebnis[-1] = Wort(voriges.start, voriges.ende, voriges.text + text, voriges.laut)
    return ergebnis


def _text(woerter, a, b):
    return " ".join(w.text for w in woerter[a:b])


def _laut(text):
    return " ".join(filter(None, map(norm, text.split())))


def _wortvergleich(woerter, soll, anfang=0, ende=None, wortzahl_toleranz=0):
    """Findet zusammenhängende Wortfolgen, auch mit kleinen Hörfehlern."""
    ende = len(woerter) if ende is None else ende
    laenge = len(soll.split())
    for a in range(anfang, ende - laenge + wortzahl_toleranz + 1):
        bester = None
        for n in range(max(1, laenge - wortzahl_toleranz), laenge + wortzahl_toleranz + 1):
            b = a + n
            if b > ende:
                break
            if any(woerter[i].start - woerter[i - 1].ende > 1.0 for i in range(a + 1, b)):
                break
            ist = " ".join(w.laut for w in woerter[a:b])
            wert = SequenceMatcher(None, soll, ist).ratio()
            if wert >= 0.8 and (bester is None or wert > bester.wert):
                bester = Treffer(a, b, wert)
        if bester is not None:
            yield bester


def _zuordnen(zeilen):
    """Ordnet möglichst viele Zeilen ohne Überlappung in Vorlesereihenfolge zu."""
    def schluessel(zuordnung):
        return (len(zuordnung), sum(round(t.wert * 20) for _, t in zuordnung),
                tuple(-nr for nr, _ in zuordnung), tuple(t.anfang for _, t in zuordnung))

    @cache
    def ab(nr, anfang):
        if nr == len(zeilen):
            return ()
        wege = [ab(nr + 1, anfang)]
        for treffer in zeilen[nr]:
            if treffer.anfang >= anfang:
                wege.append(((nr, treffer),) + ab(nr + 1, treffer.ende))
        return max(wege, key=schluessel)

    return dict(ab(0, 0))


def _rufkandidaten(woerter, *, positionell=False):
    return [i for i in range(len(woerter) - 1)
            if (not positionell or i == 0)
            and ANRUF.fullmatch(re.sub(r"^he{3,}y$", "hey", woerter[i].laut))
            and HOMI.fullmatch(woerter[i + 1].laut.removesuffix("s") if positionell else woerter[i + 1].laut)
            and woerter[i + 1].start - woerter[i].ende <= 1.0]


def _befehle(woerter, kandidaten, befehlstexte):
    zeilen = []
    wiederholungen = []
    for ruf in befehlstexte:
        soll = _laut(ruf.split(maxsplit=2)[2])
        zeile = []
        verworfen = set()
        for voriger, a, naechster in zip([-1, *kandidaten], kandidaten, [*kandidaten[1:], len(woerter)]):
            if a + 2 >= naechster or woerter[a + 2].start - woerter[a + 1].ende > 1.0:
                continue
            endbereich = min(naechster, a + 2 + len(soll.split()) + 1)
            treffer = next(_wortvergleich(woerter, soll, a + 2, endbereich, 1), None)
            if treffer is not None and treffer.anfang == a + 2:
                # Der Befehl identifiziert den Neuansatz auch nach einer regulären Pause.
                if zeile:
                    letzter = zeile[-1]
                    pause = woerter[a].start - woerter[letzter.ende - 1].ende
                    if letzter.anfang == voriger or pause < 1.0:
                        verworfen.add(zeile.pop().anfang)
                zeile.append(Treffer(a, treffer.ende, treffer.wert))
        zeilen.append(zeile)
        wiederholungen.append(verworfen)
    zuordnung = _zuordnen(zeilen)
    bestaetigt = {t.anfang for t in zuordnung.values()}
    # Ein älterer vollständiger Versuch soll auch bei längerer Pause keine andere Zeile füllen.
    verworfen = {a for nr in zuordnung
                 for a in wiederholungen[nr] | {t.anfang for t in zeilen[nr]}} - bestaetigt
    return {nr + 7: t for nr, t in zuordnung.items()}, verworfen


def _negative(woerter, anfang, kandidaten, teil4):
    rufe = set(kandidaten)
    zeilen = [[t for t in _wortvergleich(woerter, _laut(text), anfang)
               if t.anfang not in rufe] for text in teil4]
    return {nr + 1: t for nr, t in _zuordnen(zeilen).items()}


def _rufmerkmale(ruf, a, woerter):
    # Bei identischem Wortlaut sind Fragezeichen, Ausrufezeichen und Dehnung nur Indizien.
    zeichen = ruf.rstrip()[-1]
    markierung = woerter[a + 1].text[-1:] == zeichen
    dehnung = norm(ruf.split()[0]) == woerter[a].laut
    return 0.5 + 0.15 * markierung + 0.1 * dehnung


def _rufe(woerter, kandidaten, befehle, ende, teil3):
    # Eine deutlich kürzere Pause als zwischen regulären Zeilen deutet auf einen Neuansatz.
    pausen = [woerter[b].start - woerter[a + 1].ende for a, b in zip(kandidaten, kandidaten[1:])]
    kurz = min(1.0, 0.55 * median(pausen)) if pausen else 0
    bestaetigt = {t.anfang for t in befehle.values()}
    neuansatz = {a for a, pause in zip(kandidaten, pausen) if pause < kurz and a not in bestaetigt}
    rufe = {}
    erste_nr, start = 1, 0
    for nr, grenze in [*befehle.items(), (len(teil3) + 1, Treffer(ende, ende, 0))]:
        zwischen = [a for a in kandidaten if start <= a < grenze.anfang and a not in neuansatz]
        zeilen = [[Treffer(a, a + 2, _rufmerkmale(ruf, a, woerter)) for a in zwischen]
                  for ruf in teil3[erste_nr - 1:nr - 1]]
        rufe.update({erste_nr + n: t for n, t in _zuordnen(zeilen).items()})
        if nr <= len(teil3):
            rufe[nr] = grenze
        erste_nr, start = nr + 1, grenze.ende
    return rufe


def _grenzen(woerter, vor_rufteil, vorlesetext: Vorlesetext):
    teil1 = _laut(" ".join(vorlesetext.teil1)).split()
    teil2 = [_laut(zeile).split() for zeile in vorlesetext.teil2]
    anfang_1 = max(_wortvergleich(woerter, " ".join(teil1[:ANKER_WOERTER]), ende=vor_rufteil),
                   key=lambda t: t.wert, default=None)
    a = anfang_1.anfang if anfang_1 else 0
    ende_1 = max(_wortvergleich(woerter, " ".join(teil1[-ANKER_WOERTER:]), a, vor_rufteil),
                 key=lambda t: t.wert, default=None)
    ende_2 = max(_wortvergleich(woerter, " ".join(teil2[-1][-ANKER_WOERTER:]), a, vor_rufteil),
                 key=lambda t: t.wert, default=None)
    b = ende_2.ende if ende_2 else vor_rufteil
    anfang_2 = min((t.anfang for zeile in teil2
                    for t in _wortvergleich(woerter, " ".join(zeile[:ANKER_WOERTER]), a, b)),
                   default=b)
    return a, min(ende_1.ende, b) if ende_1 else anfang_2, b


def _analyse(woerter, vorlesetext: Vorlesetext):
    kandidaten = _rufkandidaten(woerter)
    befehle, wiederholungen = _befehle(woerter, kandidaten, vorlesetext.teil3[6:])
    letzter_befehl = befehle.get(len(vorlesetext.teil3))
    ab_teil4 = letzter_befehl.ende if letzter_befehl else kandidaten[-1] + 2 if kandidaten else 0
    negative = _negative(woerter, ab_teil4, kandidaten, vorlesetext.teil4)
    ende = min((t.anfang for t in negative.values()), default=len(woerter))
    anfang = kandidaten[0] if kandidaten else ende
    kandidaten = [a for a in kandidaten if a < ende and a not in wiederholungen]
    rufe = _rufe(woerter, kandidaten, befehle, ende, vorlesetext.teil3)
    return rufe, negative, _grenzen(woerter, min(anfang, ende), vorlesetext)


def _mit_rand(woerter, a, b):
    davor = woerter[a - 1].ende if a else 0.0
    danach = woerter[b].start if b < len(woerter) else float("inf")
    start = max(0.0, woerter[a].start - RAND, min(davor, woerter[a].start))
    ende = min(woerter[b - 1].ende + RAND, max(danach, woerter[b - 1].ende))
    return start, ende, _text(woerter, a, b)


def _referenzen(woerter, anfang, ende, dateigrenzen=()):
    kandidaten = []
    satzenden = [i + 1 for i in range(anfang, ende) if SATZENDE.search(woerter[i].text)]
    for a in [anfang, *satzenden]:
        dateiende = next((grenze for grenze in dateigrenzen if grenze > a), ende)
        for b in satzenden:
            if b > dateiende:
                break
            if b <= a:
                continue
            dauer = woerter[b - 1].ende - woerter[a].start
            if dauer > 14:
                break
            if dauer >= 8:
                kandidaten.append(Treffer(a, b, 1 - abs(dauer - 11) / 3))
    return [(woerter[t.anfang].start, woerter[t.ende - 1].ende, _text(woerter, t.anfang, t.ende))
            for t in _zuordnen([kandidaten] * 3).values()]


def finde_rufe(woerter, vorlesetext: Vorlesetext):
    """Gibt Vorlesezeile, Start, Ende und Hörtext je erkanntem Ruf zurück."""
    woerter = _woerter(woerter)
    rufe, _, _ = _analyse(woerter, vorlesetext)
    return [(nr, *_mit_rand(woerter, t.anfang, t.anfang + 2)) for nr, t in rufe.items()]


def finde_negative(woerter, vorlesetext: Vorlesetext):
    """Gibt Vorlesephrase, Start, Ende und Hörtext je erkanntem Gegenbeispiel zurück."""
    woerter = _woerter(woerter)
    _, negative, _ = _analyse(woerter, vorlesetext)
    return [(vorlesetext.teil4[nr - 1], *_mit_rand(woerter, t.anfang, t.ende))
            for nr, t in negative.items()]


def finde_referenzen(woerter, vorlesetext: Vorlesetext):
    """Findet bis zu drei vollständige Satzgruppen aus Teil 1."""
    woerter = _woerter(woerter)
    _, _, (a, b, _) = _analyse(woerter, vorlesetext)
    return _referenzen(woerter, a, b)


def _hohe_samples(samples):
    # Bei PCM-Ganzzahlen entspricht die halbe Spannweite dem Vollpegel.
    if samples.dtype.kind in "iu":
        info = np.iinfo(samples.dtype)
        skala = (info.max - info.min + 1) // 2
        nullpunkt = skala if info.min == 0 else 0
    else:
        skala, nullpunkt = 1, 0
    return np.count_nonzero((samples <= nullpunkt - 0.99 * skala)
                            | (samples >= nullpunkt + 0.99 * skala))


def _lade_ffmpeg(pfad, mit_daten):
    def dekodiere(*optionen):
        befehl = ["ffmpeg", "-v", "error", "-i", str(pfad), "-map", "0:a:0",
                  *optionen, "-f", "f32le", "-"]
        roh = subprocess.run(befehl, check=True, capture_output=True).stdout
        return np.frombuffer(roh, dtype="<f4")

    befehl = ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
              "stream=codec_name,sample_rate,channels,bit_rate", "-of", "json", str(pfad)]
    spuren = json.loads(subprocess.run(befehl, check=True, capture_output=True).stdout)["streams"]
    if not spuren:
        raise ValueError(f"{pfad.name} enthält keine Audiospur.")
    spur = spuren[0]
    abtastrate, kanaele = int(spur["sample_rate"]), int(spur["channels"])
    kanaloptionen = ("-af", "pan=mono|c0=0.5*c0+0.5*c1") if kanaele == 2 else ("-ac", "1")
    audio = dekodiere(*kanaloptionen, "-ar", str(RATE))
    if not mit_daten:
        return audio
    nativ = dekodiere()
    dauer = nativ.size / (abtastrate * kanaele)
    vorhandene_bitrate = spur.get("bit_rate", "N/A")
    bitrate = int(vorhandene_bitrate) if vorhandene_bitrate.isdecimal() else 0
    if not bitrate and dauer:
        bitrate = 8 * pfad.stat().st_size / dauer
    return Audioquelle(pfad, audio, dauer, spur["codec_name"], abtastrate, kanaele, bitrate,
                       _hohe_samples(nativ) / nativ.size if nativ.size else 0)


def lade(pfad, *, mit_daten=False):
    """Dekodiert das Audiosignal und misst bei Bedarf den unveränderten Quellenpegel."""
    pfad = Path(pfad)
    try:
        import av
    except ModuleNotFoundError as fehler:
        if fehler.name != "av":
            raise
        return _lade_ffmpeg(pfad, mit_daten)

    bloecke = []
    samples = hohe_samples = paketbytes = 0
    dauer = 0.0
    with av.open(str(pfad)) as container:
        if not container.streams.audio:
            raise ValueError(f"{pfad.name} enthält keine Audiospur.")
        spur = container.streams.audio[0]
        codec = spur.codec_context
        stereo = codec.channels == 2
        # Bei zwei Kanälen beide mit gleichem Gewicht zum arithmetischen Mittel mischen.
        resampler = av.AudioResampler(format="fltp" if stereo else "flt",
                                      layout="stereo" if stereo else "mono", rate=RATE)

        def resample(frame):
            for block in resampler.resample(frame):
                daten = block.to_ndarray()
                yield daten.mean(axis=0) if stereo else daten.reshape(-1)

        for paket in container.demux(spur):
            paketbytes += paket.size
            for frame in paket.decode():
                nativ = frame.to_ndarray()
                samples += nativ.size
                hohe_samples += _hohe_samples(nativ)
                dauer += frame.samples / frame.sample_rate
                bloecke.extend(resample(frame))
        bloecke.extend(resample(None))
        audio = np.concatenate(bloecke) if bloecke else np.empty(0, dtype=np.float32)
        if not mit_daten:
            return audio
        bitrate = codec.bit_rate or (8 * paketbytes / dauer if dauer else 0)
        return Audioquelle(pfad, audio, dauer, codec.name, codec.sample_rate, codec.channels,
                           bitrate, hohe_samples / samples if samples else 0)


def _whisper_modell():
    from faster_whisper import WhisperModel

    return WhisperModel(MODELL, device="cpu", compute_type="int8", cpu_threads=24,
                        local_files_only=True)


def _datei_sha256(pfad):
    with pfad.open("rb") as datei:
        return hashlib.file_digest(datei, "sha256").hexdigest()


def _whisper_segmente(audio, modell):
    segmente, _ = modell().transcribe(audio, language="de", beam_size=5, word_timestamps=True,
                                     vad_filter=False, condition_on_previous_text=False)
    return segmente


def _wortzeiten(segmente):
    return [{"start": w.start, "ende": w.end, "wort": w.word}
            for segment in segmente for w in segment.words or ()]


def _schreibe_cache(pfad, daten):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    datei = NamedTemporaryFile(mode="w", encoding="utf-8", dir=pfad.parent, delete=False)
    tmp = Path(datei.name)
    try:
        with datei:
            json.dump(daten, datei, ensure_ascii=False)
        tmp.replace(pfad)
    finally:
        tmp.unlink(missing_ok=True)


def _transkribiere(audio, aufnahme, out, einzeln, modell):
    fingerabdruck = _datei_sha256(aufnahme)
    einzelpfad = out / CACHE_DATEI
    teilpfad = out / CACHE_ORDNER / f"{fingerabdruck}.json"
    pfad, alternativ = (einzelpfad, teilpfad) if einzeln else (teilpfad, einzelpfad)
    for cachepfad in (pfad, alternativ):
        if not cachepfad.exists():
            continue
        vorhanden = json.loads(cachepfad.read_text(encoding="utf-8"))
        if einzeln and cachepfad == einzelpfad and isinstance(vorhanden, list):
            return vorhanden
        if isinstance(vorhanden, dict) and vorhanden.get("sha256") == fingerabdruck:
            woerter = vorhanden["woerter"]
            if cachepfad == pfad:
                return woerter
            break
    else:
        woerter = _wortzeiten(_whisper_segmente(audio, modell))
    _schreibe_cache(pfad, {"sha256": fingerabdruck, "woerter": woerter})
    return woerter


def _transkribiere_abschnitt(audio, fingerabdruck, out, anfang, ende, modell):
    pfad = out / CACHE_ORDNER / CACHE_ABSCHNITTE / fingerabdruck / f"{anfang}-{ende}.json"
    if pfad.is_file():
        daten = json.loads(pfad.read_text(encoding="utf-8"))
        return daten["text"], daten["woerter"]
    segmente = list(_whisper_segmente(audio, modell))
    text = " ".join(segment.text.strip() for segment in segmente).strip()
    woerter = _wortzeiten(segmente)
    _schreibe_cache(pfad, {"text": text, "woerter": woerter})
    return text, woerter


def _vad_abschnitte(audio):
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    optionen = VadOptions(min_silence_duration_ms=VAD_MIN_PAUSE_MS,
                         speech_pad_ms=VAD_RAND_MS, threshold=VAD_SCHWELLE)
    return [(abschnitt["start"], abschnitt["end"])
            for abschnitt in get_speech_timestamps(audio, optionen, sampling_rate=RATE)]


def _aufnahmepfade(aufnahme):
    eingaben = [Path(aufnahme)] if isinstance(aufnahme, (str, Path)) else list(map(Path, aufnahme))
    pfade = []
    for pfad in eingaben:
        if pfad.is_dir():
            pfade.extend(datei for datei in pfad.iterdir()
                         if datei.suffix.lower() in AUDIO_ENDUNGEN and datei.is_file())
        else:
            pfade.append(pfad)
    if not pfade:
        raise ValueError("Keine Audiodateien gefunden.")
    return sorted(pfade, key=lambda pfad: (pfad.name.casefold(), pfad))


def _wortfolgen(laute, laenge):
    return {tuple(laute[a:a + laenge]) for a in range(len(laute) - laenge + 1)}


def _teilmerkmale(teile):
    # Drei Wörter oder eine kürzere vollständige Zeile können einen Teil belegen.
    vorkommen = Counter()
    merkmale = []
    for zeilen in teile:
        merkmale.append({folge for zeile in zeilen if zeile
                         for folge in _wortfolgen(zeile, min(3, len(zeile)))})
        vorkommen.update({folge for zeile in zeilen for n in (1, 2, 3)
                          for folge in _wortfolgen(zeile, n)})
    return [{folge for folge in teil if vorkommen[folge] == 1} for teil in merkmale]


def _gesprochene_wortfolgen(woerter):
    laute = [w.laut for w in woerter]
    grenzen = [0, *(i for i in range(1, len(woerter))
                    if woerter[i].start - woerter[i - 1].ende > 1.0), len(woerter)]
    folgen = set()
    for a, b in zip(grenzen, grenzen[1:]):
        gruppe = laute[a:b]
        laengen = (1,) if len(gruppe) == 1 else (2, 3)
        for n in laengen:
            folgen.update(_wortfolgen(gruppe, n))
    return folgen


def _erkenne_teile(woerter, teile, merkmale):
    if not woerter:
        return (), 0.0
    folgen = _gesprochene_wortfolgen(woerter)
    rufe = _rufkandidaten(woerter)
    if rufe:
        # Ein Versprecher zwischen zwei Rufen belegt keinen vierten Teil.
        gegenbeispiele = (_gesprochene_wortfolgen(woerter[:rufe[0]])
                          | _gesprochene_wortfolgen(woerter[rufe[-1] + 2:]))
    else:
        gegenbeispiele = folgen
    nummern = tuple(nr for nr, teilmerkmale in enumerate(merkmale, 1)
                    if teilmerkmale & (gegenbeispiele if nr == 4 else folgen) or (nr == 3 and rufe))
    vergleich = SequenceMatcher(None, b=[w.laut for w in woerter], autojunk=False)
    treffer = set()
    for nr in nummern:
        soll = [laut for zeile in teile[nr - 1] for laut in zeile]
        vergleich.set_seq1(soll)
        for block in vergleich.get_matching_blocks():
            treffer.update(range(block.b, block.b + block.size))
    return nummern, len(treffer) / len(woerter)


def _aufnahme_teile(aufnahme, out, vorlesetext, modell):
    pfade = _aufnahmepfade(aufnahme)
    einzeln = isinstance(aufnahme, (str, Path)) and not Path(aufnahme).is_dir()
    soll = [[_laut(zeile).split() for zeile in teil] for teil in
            (vorlesetext.teil1, vorlesetext.teil2, vorlesetext.teil3, vorlesetext.teil4)]
    merkmale = _teilmerkmale(soll)
    teile = []
    for pfad in pfade:
        quelle = lade(pfad, mit_daten=True)
        if not quelle.audio.size:
            raise ValueError(f"{pfad.name} enthält keine Audiosamples.")
        woerter = _woerter(_transkribiere(quelle.audio, pfad, out, einzeln, modell))
        nummern, quote = _erkenne_teile(woerter, soll, merkmale)
        teile.append(Aufnahmeteil(quelle, woerter, nummern, quote))
    # Unklare Dateien behalten ihren Platz in der Namensreihenfolge.
    erkannt = iter(sorted((teil for teil in teile if teil.nummern),
                          key=lambda teil: teil.nummern[0]))
    return [next(erkannt) if teil.nummern else teil for teil in teile]


def _fehlstarts(teile):
    """Findet kurze Doppel anhand gleich langer Fenster normalisierter Wörter."""
    laute = [[w.laut for w in teil.woerter] for teil in teile]
    verworfen = {}
    for teil, kurz in zip(teile, laute):
        if not kurz or teil.quelle.dauer >= 15:
            continue
        vergleich = SequenceMatcher(None, b=kurz, autojunk=False)
        for laenger, lang in zip(teile, laute):
            if laenger.quelle.dauer <= teil.quelle.dauer:
                continue
            for fenster in _wortfolgen(lang, len(kurz)):
                vergleich.set_seq1(fenster)
                if vergleich.ratio() >= 0.75:
                    verworfen[teil.quelle.pfad] = laenger.quelle.pfad
                    break
            if teil.quelle.pfad in verworfen:
                break
    return verworfen


def _vad_anfang(teil, vorlesetext):
    # Bei Mischdateien ist der letzte belegte Anker aus Teil 1/2 verlässlicher
    # als der Zeitstempel des ersten in der ganzen Datei erkannten Rufs.
    for nr, zeilen in ((2, vorlesetext.teil2), (1, vorlesetext.teil1)):
        if nr not in teil.nummern:
            continue
        for zeile in reversed(zeilen):
            anker = " ".join(_laut(zeile).split()[-ANKER_WOERTER:])
            treffer = max(_wortvergleich(teil.woerter, anker),
                          key=lambda t: (t.wert, t.ende), default=None)
            if treffer:
                ende = round(teil.woerter[treffer.ende - 1].ende * RATE)
                return min(teil.quelle.audio.size, max(0, ende))
    return 0


def _quellabschnitte(teil, offset, out, vorlesetext, modell):
    nummern = tuple(nr for nr in teil.nummern if nr in (3, 4))
    if not nummern:
        return
    quelle = teil.quelle
    anfang = _vad_anfang(teil, vorlesetext)
    if anfang == quelle.audio.size:
        return
    grenzen = [(anfang + a, anfang + b) for a, b in _vad_abschnitte(quelle.audio[anfang:])]
    if not grenzen:
        return
    fingerabdruck = _datei_sha256(quelle.pfad)
    davor = anfang
    for i, (a, b) in enumerate(grenzen):
        danach = grenzen[i + 1][0] if i + 1 < len(grenzen) else quelle.audio.size
        s, e = max(davor, a - WHISPER_RAND), min(danach, b + WHISPER_RAND)
        text, woerter = _transkribiere_abschnitt(quelle.audio[s:e], fingerabdruck, out, s, e, modell)
        ab = (offset + s) / RATE
        woerter = tuple(replace(w, start=w.start + ab, ende=w.ende + ab) for w in _woerter(woerter))
        abschnitt = Abschnitt((offset + a) / RATE, (offset + b) / RATE, text, woerter, nummern)
        lage = Abschnittslage(quelle, offset / RATE, (offset + davor) / RATE, (offset + danach) / RATE)
        yield abschnitt, lage
        davor = b


def _energiepause(audio, anfang, danach):
    fenster = round(0.01 * RATE)
    a = round((anfang + ENERGIE_AB) * RATE)
    b = min(len(audio), round(min(danach, anfang + HOMI_MAX_DAUER) * RATE))
    anzahl = (b - a) // fenster
    if anzahl * fenster <= ENERGIE_MIN_PAUSE * RATE:
        return None
    signal = audio[a:a + anzahl * fenster].reshape(-1, fenster)
    rms = np.sqrt(np.mean(signal ** 2, axis=1))
    still = rms <= max(0.001, np.quantile(rms, 0.9) * 0.10)
    grenzen = np.flatnonzero(np.diff(np.r_[False, still, False]))
    for s, e in zip(grenzen[::2], grenzen[1::2]):
        if (e - s) * fenster > ENERGIE_MIN_PAUSE * RATE:
            return (a + s * fenster) / RATE
    return None


def _vad_schnitt(teil, nr, treffer, lagen, audio):
    erster, letzter = treffer.abschnitte[0], treffer.abschnitte[-1]
    davor, danach = lagen[erster].davor, lagen[letzter].danach
    rufstart = erster.start if treffer.rufstart is None else max(erster.start, treffer.rufstart)
    if teil == 3 and nr > 6:
        kandidat = next(iter(_rufkandidaten(treffer.woerter, positionell=treffer.positionell)), None)
        if kandidat is not None:
            homi = treffer.woerter[kandidat + 1]
            if (homi.start < homi.ende and rufstart < homi.ende <= rufstart + HOMI_MAX_DAUER
                    and homi.ende <= danach):
                rand = RAND
                if kandidat + 2 < len(treffer.woerter):
                    luecke = round(treffer.woerter[kandidat + 2].start - homi.ende, 9)
                    rand = 0.02 if luecke < 0.04 else min(RAND, luecke / 2)
                return rufstart, min(danach, homi.ende + rand), "Homi-Wortzeit"
        ende = _energiepause(audio, rufstart, danach)
        return rufstart, ende, "Energiepause" if ende is not None else "Kein sicherer Schnitt"
    if treffer.geteilt:
        return (max(erster.start, treffer.woerter[0].start),
                min(letzter.ende, treffer.woerter[-1].ende), "Wortzeiten (getrennter Abschnitt)")
    start = max(davor, erster.start - RAND) if treffer.rufstart is None else rufstart
    return start, min(danach, letzter.ende + RAND), "VAD-Abschnitt"


def _sprache(woerter, a, b):
    if a >= b:
        return
    anfang, ende = woerter[a].start, woerter[b - 1].ende
    sprachwoerter = woerter[a:b]
    for start in range(round(anfang * RATE), round(ende * RATE), 3 * RATE):
        s, e = start / RATE, min((start + 3 * RATE) / RATE, ende)
        text = " ".join(w.text for w in sprachwoerter if w.ende > s and w.start < e)
        yield s, e, text


def _fehlende(treffer, erwartet):
    return ", ".join(f"{nr} ({text})" for nr, text in enumerate(erwartet, 1)
                     if nr not in treffer) or "keine"


def _tabellentext(text):
    return text.replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def _zeitbereich(start, ende):
    return f"{start / RATE:.2f}–{ende / RATE:.2f} s"


def _abschnittsfelder(abschnitte, lagen):
    lage = lagen[abschnitte[0]]
    quelle = _tabellentext(lage.quelle.pfad.name)
    quellzeiten = "<br>".join(f"{a.start - lage.versatz:.2f}–{a.ende - lage.versatz:.2f} s"
                              for a in abschnitte)
    text = "<br>".join(_tabellentext(a.text) or "–" for a in abschnitte)
    return quelle, quellzeiten, text


def schneide(aufnahme, out, sprecher, vorlesetext: Vorlesetext):
    out = out / validiere_sprecher(sprecher)
    modell = cache(_whisper_modell)
    teile = _aufnahme_teile(aufnahme, out, vorlesetext, modell)
    fehlstarts = _fehlstarts(teile)
    woerter, bloecke, abschnitte = [], [], []
    lagen = {}
    stille = np.zeros(DATEIPAUSE, dtype=np.float32)
    offset = 0
    spaetteil = None
    for teil in teile:
        if teil.quelle.pfad in fehlstarts:
            continue
        if bloecke:
            bloecke.append(stille)
            offset += DATEIPAUSE
        anfang = len(woerter)
        if spaetteil is None and teil.nummern and min(teil.nummern) >= 3:
            spaetteil = anfang
        sekunden = offset / RATE
        woerter.extend(replace(w, start=w.start + sekunden, ende=w.ende + sekunden)
                       for w in teil.woerter)
        bloecke.append(teil.quelle.audio)
        abschnitte.append((teil.quelle, offset, anfang, len(woerter)))
        lagen.update(_quellabschnitte(teil, offset, out, vorlesetext, modell))
        offset += teil.quelle.audio.size
    audio = np.concatenate(bloecke) if len(bloecke) > 1 else bloecke[0]
    _, _, (a, b, c) = _analyse(woerter, vorlesetext)
    if spaetteil is not None:
        # Grobe Wortzeiten aus reinen Teil-3/4-Dateien gehören nie zu Teil 1/2.
        c = min(c, spaetteil)
        b = min(b, c)
        a = min(a, b)
    referenzen = _referenzen(woerter, a, b, [i for _, _, _, i in abschnitte[:-1]])
    zugeordnete_rufe, zugeordnete_negative, verworfen = ordne_abschnitte_zu(list(lagen), vorlesetext)
    echt = out / "echt"
    ref = out / "referenzen"
    muster = {
        echt / "positiv": f"{sprecher}_ruf_[0-9][0-9].wav",
        echt / "test_positiv": f"{sprecher}_ruf_[0-9][0-9].wav",
        echt / "negativ_hart": f"{sprecher}_neg_[0-9][0-9].wav",
        echt / "negativ": f"{sprecher}_sprache_[0-9][0-9][0-9][0-9].wav",
        ref: f"{sprecher}_ref_[1-3].*",
    }
    for ordner in muster:
        ordner.mkdir(parents=True, exist_ok=True)

    zeilen, warnungen, geschrieben = [], [], set()
    quellzeilen, unklare_texte = [], []
    for teil in teile:
        quelle = teil.quelle
        name = _tabellentext(quelle.pfad.name)
        erkannt = "Teil " + "+".join(map(str, teil.nummern)) if teil.nummern else "unklar"
        if quelle.pfad in fehlstarts:
            doppel_von = _tabellentext(fehlstarts[quelle.pfad].name)
            erkannt += f" · Fehlstart (Doppel von {doppel_von}), nicht verwendet"
        elif not teil.nummern:
            text = _tabellentext(_text(teil.woerter, 0, len(teil.woerter))) or "–"
            unklare_texte.append(f"- {name} – {text}")
        anteil = f"{quelle.pegelanteil:.2%}".replace("%", " %")
        quellzeilen.append(f"| {name} | {quelle.dauer:.2f} s | {quelle.codec} | "
                           f"{quelle.abtastrate} Hz | {quelle.kanaele} | {quelle.bitrate / 1000:.1f} kbit/s | "
                           f"{anteil} | {erkannt} | {teil.quote * 100:.1f} % |")
        if quelle.pegelanteil >= 0.001:
            warnungen.append(f"{name} – hoher Quellenpegel, Anteil |x| ≥ 0,99: {anteil} (Warnschwelle 0,1 %)")

    def schreibe(pfad, start, ende, text, laenge, auf_3s=False):
        start, ende = round(start * RATE), round(ende * RATE)
        quellen, quellzeiten = [], []
        for quelle, offset, _, _ in abschnitte:
            von, bis = max(start, offset), min(ende, offset + quelle.audio.size)
            if von < bis:
                if not quellen:
                    erster_sample = von
                letzter_sample = bis
                quellen.append(_tabellentext(quelle.pfad.name))
                quellzeiten.append(_zeitbereich(von - offset, bis - offset))
        if quellen:
            start, ende = erster_sample, letzter_sample
        stueck = audio[start:ende] if quellen else audio[:0]
        dauer = len(stueck) / RATE
        spitze = float(np.max(np.abs(stueck), initial=0))
        rms = float(np.sqrt(np.mean(stueck ** 2))) if len(stueck) else 0
        hinweise = []
        if not len(stueck):
            hinweise.append("keine Audiosamples")
        if rms < 0.001:
            hinweise.append("still oder sehr leise")
        if spitze > 0.99:
            hinweise.append("Pegel am Anschlag, auf Spitze 0,95 skaliert")
            stueck = stueck * (0.95 / spitze)
        if not laenge[0] <= dauer <= laenge[1]:
            hinweise.append("auffällige Länge")
        if len(stueck):
            if auf_3s:
                stueck = np.pad(stueck, (0, 3 * RATE - len(stueck)))
            sf.write(pfad, stueck, RATE, subtype="PCM_16")
            geschrieben.add(pfad)
        pfadtext = pfad.relative_to(out).as_posix()
        warnungen.extend(f"{pfadtext} – {hinweis}" for hinweis in hinweise)
        pegel = " / ".join(f"{20 * np.log10(max(1e-9, p)):.1f}" for p in (rms, spitze))
        dauertext = f"{dauer:.2f} s"
        if auf_3s and dauer < 3:
            dauertext += " (auf 3 s aufgefüllt)"
        quellen = "<br>".join(quellen) or "–"
        quellzeiten = "<br>".join(quellzeiten) or "–"
        zeilen.append(f"| {pfadtext} | {dauertext} | {pegel} | {quellen} | {quellzeiten} | "
                      f"{_zeitbereich(start, ende)} | {_tabellentext(text)} |")
        return pfad in geschrieben

    rufe, negative, zuordnungszeilen = [], [], []
    for teil, zuordnung, laenge, gefunden in (
        (3, zugeordnete_rufe, (0.4, 2.0), rufe),
        (4, zugeordnete_negative, (0.3, 2.5), negative),
    ):
        for nr, treffer in zuordnung.items():
            quelle, quellzeiten, text = _abschnittsfelder(treffer.abschnitte, lagen)
            start, ende, methode = _vad_schnitt(teil, nr, treffer, lagen, audio)
            if treffer.positionell:
                methode = "positionell (Text unsicher)"
                warnungen.append(f"Teil {teil}, Zeile {nr} ({quelle}) – positionell zugeordnet (Text unsicher)")
            aehnlichkeit = f"{treffer.wert:.1%}".replace(".", ",").replace("%", " %")
            zuordnungszeilen.append(f"| {teil} / {nr} | {quelle} | {quellzeiten} | {text} | "
                                    f"{aehnlichkeit} | {methode} |")
            if treffer.resttext:
                warnungen.append(f"Teil {teil}, Zeile {nr} ({quelle}) – Nachlauf als Gemurmel verworfen")
            if ende is None or ende <= start:
                warnungen.append(f"Teil {teil}, Zeile {nr} ({quelle}) – kein sicherer Schnitt "
                                 "mit Wortzeit oder Energiepause gefunden")
                continue
            if teil == 3:
                ziel = "test_positiv" if nr in TEST_RUFE else "positiv"
                pfad = echt / ziel / f"{sprecher}_ruf_{nr:02d}.wav"
            else:
                pfad = echt / "negativ_hart" / f"{sprecher}_neg_{nr:02d}.wav"
            schnittwoerter = treffer.woerter[:2] if teil == 3 else treffer.woerter
            schnitttext = " ".join(w.text for w in schnittwoerter)
            if not schnitttext:
                schnitttext = " ".join(abschnitt.text for abschnitt in treffer.abschnitte)
            if schreibe(pfad, start, ende, schnitttext, laenge):
                gefunden.append(nr)
    sprachclips = (clip for _, _, anfang, ende in abschnitte
                   for clip in _sprache(woerter, max(a, anfang), min(c, ende)))
    for nr, clip in enumerate(sprachclips, 1):
        schreibe(echt / "negativ" / f"{sprecher}_sprache_{nr:04d}.wav", *clip, (0.1, 3.0),
                 auf_3s=True)
    for nr, clip in enumerate(referenzen, 1):
        stamm = ref / f"{sprecher}_ref_{nr}"
        if schreibe(stamm.with_suffix(".wav"), *clip, (8.0, 14.0)):
            transkript = stamm.with_suffix(".txt")
            transkript.write_text(clip[2] + "\n", encoding="utf-8")
            geschrieben.add(transkript)
    if len(referenzen) < 3:
        warnungen.append(f"{len(referenzen)} von 3 passenden Referenzen aus Teil 1 gefunden")
    if not any((echt / "negativ") == pfad.parent for pfad in geschrieben):
        warnungen.append("Keine Sprachstücke aus Teil 1 und 2 gefunden")

    for ordner, glob in muster.items():
        for alt in ordner.glob(glob):
            if alt not in geschrieben and alt.suffix in {".wav", ".txt"}:
                alt.unlink()

    unklar = ["## Whisper-Text unklarer Quelldateien", "", *unklare_texte, ""] if unklare_texte else []
    verworfene_zeilen = []
    for abschnitt in verworfen:
        quelle, quellzeiten, text = _abschnittsfelder((abschnitt,), lagen)
        verworfene_zeilen.append(f"| {quellzeiten} | {quelle} | {text} |")
    bericht = ["# Schnittbericht v6", "",
               f"Gesamtdauer: {audio.size / RATE:.2f} s", "",
               "| Quelldatei | Dauer | Codec | Abtastrate | Kanäle | Bitrate | Anteil \\|x\\| ≥ 0,99 | "
               "Vorlesetext-Teil | Trefferquote |",
               "|---|---|---|---|---|---|---|---|---|", *quellzeilen, "",
               "Die Trefferquote gibt den Anteil der transkribierten Wörter an, die in passender Reihenfolge "
               "in mindestens einem der erkannten Vorlesetext-Teile vorkommen.", "", *unklar,
               f"Gefundene Zeilen (Teil 3): {', '.join(map(str, rufe)) or 'keine'}",
               f"Fehlende Zeilen (Teil 3): {_fehlende(rufe, vorlesetext.teil3)}", "",
               f"Gefundene Zeilen (Teil 4): {', '.join(map(str, negative)) or 'keine'}",
               f"Fehlende Zeilen (Teil 4): {_fehlende(negative, vorlesetext.teil4)}", "",
               "Die Clip-Pegel beziehen sich auf das Signal vor einer möglichen Skalierung.", "",
               "| Datei | Länge | RMS / Spitze (dBFS) | Quelldatei | Quellzeit | Gesamtzeit | Whisper-Text |",
               "|---|---|---|---|---|---|---|", *zeilen, "",
               "## Zuordnung der VAD-Abschnitte", "",
               "| Teil / Zeile | Quelldatei | Abschnittsgrenzen (Quellzeit) | Whisper-Text | "
               "Ähnlichkeit | Schnittmethode |", "|---|---|---|---|---|---|", *zuordnungszeilen, "",
               "## Verworfene VAD-Abschnitte", "",
               "Abschnitte ohne Zuordnung, etwa Neuansätze oder Gemurmel.", "",
               "| Abschnittsgrenzen (Quellzeit) | Quelldatei | Whisper-Text |",
               "|---|---|---|", *(verworfene_zeilen or ["| – | – | keine |"]), "",
               "## Warnungen", *(f"- {w}" for w in warnungen or ["keine"])]
    (echt / "BERICHT_schnitt.md").write_text("\n".join(bericht) + "\n", encoding="utf-8")
    print(f"{len(rufe)} Rufe, {len(negative)} harte Negative, {len(referenzen)} Referenzen. "
          f"Bericht: {echt / 'BERICHT_schnitt.md'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aufnahme", type=Path, nargs="+", help="Audiodatei(en) oder Aufnahmeordner")
    parser.add_argument("--sprecher", required=True, help="Sprecherkennung im Format sprecher_a")
    parser.add_argument("--vorlesetext", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    try:
        aufnahme = args.aufnahme[0] if len(args.aufnahme) == 1 else args.aufnahme
        schneide(aufnahme, args.out, args.sprecher, lese_vorlesetext(args.vorlesetext))
    except (OSError, ValueError, subprocess.CalledProcessError) as fehler:
        parser.exit(1, f"Schneiden fehlgeschlagen: {fehler}\n")


if __name__ == "__main__":
    main()
