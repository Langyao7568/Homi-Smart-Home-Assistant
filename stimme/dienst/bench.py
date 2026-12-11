"""Misst die Homi-Stimme mit dem lokalen Qwen3-TTS-Modell ohne Wyoming-Server."""

import argparse
import json
import subprocess
import sys
import time
import wave
from pathlib import Path
from statistics import median

from server import (
    DEFAULT_MODEL,
    DEFAULT_REF_AUDIO,
    DEFAULT_REF_TEXT,
    WARMUP_TEXT,
    VoiceEngine,
    samples_to_pcm,
)

TEXTS = {
    "bfloat16": (
        ("kurz", "Die Küche ist dunkel."),
        ("mittel-1", "Ich habe den Wecker für morgen auf sieben Uhr gestellt."),
        ("mittel-2", "Im Arbeitszimmer sind es jetzt angenehme zweiundzwanzig Grad."),
        (
            "lang",
            "Wenn du heute Abend nach Hause kommst, leuchtet die Lampe im Eingangsbereich, "
            "und der Saugroboter wartet wieder an seiner Ladestation.",
        ),
    ),
    "float32": (
        ("kurz", "Die Tür ist verriegelt."),
        ("mittel-1", "Der Timer für den Tee klingelt in genau fünf Minuten."),
        ("mittel-2", "Die Balkontür ist noch offen und draußen wird es langsam kühl."),
        (
            "lang",
            "Ich habe die Stehlampe neben dem Sofa gedimmt, die Steckdose am Fenster ausgeschaltet "
            "und für morgen früh den ersten Wecker eingeschaltet.",
        ),
    ),
}
SCRIPT = Path(__file__).resolve()
PROBES = SCRIPT.with_name("proben")
REPORT = SCRIPT.with_name("MESSUNG.md")
RESULT_PREFIX = "BENCH_RESULT "


def audio_quality(samples, rate):
    import numpy as np

    if samples.size == 0:
        return None, "kein Audio"
    if not np.isfinite(samples).all():
        return None, "nicht endliche Samples"

    rms = float(np.std(samples, dtype=np.float64))
    rms_dbfs = 20 * np.log10(max(rms, 1e-12))
    if np.mean(np.abs(samples) >= 1.0) > 0.02:
        return rms_dbfs, "starkes Clipping"
    if rms_dbfs < -50:
        return rms_dbfs, "Stille oder sehr leise"

    frame_size = rate // 50
    frame_count = samples.size // frame_size
    if frame_count:
        frames = samples[: frame_count * frame_size].reshape(-1, frame_size)
        frame_rms = np.sqrt(np.mean(frames**2, axis=1))
        active = frames[frame_rms >= frame_rms.max() * 0.056]
        zcr = np.mean(np.signbit(active[:, 1:]) != np.signbit(active[:, :-1]), axis=1)
        power = np.abs(np.fft.rfft(active * np.hanning(frame_size), axis=1)) ** 2 + 1e-12
        flatness = np.exp(np.mean(np.log(power), axis=1)) / np.mean(power, axis=1)
        # Rauschähnliche aktive Fenster wechseln häufig das Vorzeichen
        # und verteilen ihre Energie gleichmäßiger über die Frequenzen.
        if np.median(zcr) > 0.25 and np.median(flatness) > 0.4:
            return rms_dbfs, "Breitbandrauschen wahrscheinlich"

    return rms_dbfs, "OK"


def measure(engine, text, sample_path=None):
    start = time.perf_counter()
    samples, rate = engine.generate_samples(text)
    elapsed = time.perf_counter() - start
    duration = samples.size / rate
    rms, quality = audio_quality(samples, rate)

    if sample_path is not None and rms is not None:
        with wave.open(str(sample_path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(samples_to_pcm(samples))

    print(f"{elapsed:.2f} s bis Audio, {duration:.2f} s Audio, {quality}", flush=True)
    return {
        "first_audio": elapsed,
        "duration": duration,
        "rtf": elapsed / duration if duration else None,
        "rms": rms,
        "quality": quality,
    }


def run_worker(args):
    dtype = args.worker
    result = {
        "dtype": dtype, "miopen": args.miopen, "load": None, "warmup": None,
        "measurements": {}, "error": None,
    }

    try:
        start = time.perf_counter()
        engine = VoiceEngine(
            args.model, args.ref_audio, args.ref_text, dtype, args.device, args.seed,
            miopen=args.miopen,
        )
        result["load"] = time.perf_counter() - start
        print(f"{dtype}: Modell und Klon-Prompt in {result['load']:.2f} s geladen", flush=True)
        print(f"{dtype}: Aufwärmsatz", flush=True)
        result["warmup"] = measure(engine, WARMUP_TEXT)
        for name, sentence in TEXTS[dtype]:
            print(f"{dtype}: Messsatz {name}", flush=True)
            result["measurements"][name] = measure(
                engine, sentence, PROBES / f"bench-{dtype}-{name}.wav"
            )
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        print(f"{dtype}: {result['error']}", file=sys.stderr, flush=True)

    print(RESULT_PREFIX + json.dumps(result), flush=True)


def run_dtype(args, dtype):
    command = [
        sys.executable,
        "-B",
        "-u",
        "-X",
        "utf8",
        str(SCRIPT),
        "--worker",
        dtype,
        "--model",
        str(args.model),
        "--ref-audio",
        str(args.ref_audio),
        "--ref-text",
        args.ref_text,
        "--device",
        args.device,
        "--seed",
        str(args.seed),
    ]
    if args.miopen:
        command.append("--miopen")
    result = None
    with subprocess.Popen(command, stdout=subprocess.PIPE, encoding="utf-8", errors="replace") as job:
        for line in job.stdout:
            if line.startswith(RESULT_PREFIX):
                result = json.loads(line[len(RESULT_PREFIX) :])
            else:
                print(line, end="", flush=True)
        exit_code = job.wait()

    if result is None:
        result = {
            "dtype": dtype,
            "miopen": args.miopen,
            "load": None,
            "warmup": None,
            "measurements": {},
            "error": f"Messprozess ohne Ergebnis beendet (Exitcode {exit_code})",
        }
    elif exit_code:
        result["error"] = f"Messprozess mit Exitcode {exit_code} beendet"
    return result


def fmt(value):
    return f"{value:.2f}".replace(".", ",") if value is not None else "–"


def table_row(*columns):
    return "| " + " | ".join(str(value).replace("|", r"\|").replace("\n", " ") for value in columns) + " |"


def good_run(result):
    return (
        result["error"] is None
        and len(result["measurements"]) == len(TEXTS[result["dtype"]])
        and result["warmup"] is not None
        and result["warmup"]["quality"] == "OK"
        and all(row["quality"] == "OK" for row in result["measurements"].values())
    )


def write_report(results, device, seed):
    lines = [
        "# Messung der Homi-Stimme",
        "",
        f"Qwen3-TTS-12Hz-1.7B-Base mit Referenz DE 1, Gerät `{device}`, Seed {seed} je Satz.",
        "Jeder Datentyp lief in einem eigenen Prozess mit einem kurzen Aufwärmsatz. Danach wurden pro "
        "Datentyp vier neue Sätze ähnlicher Längenprofile je einmal erzeugt.",
        "Erstes Audio wurde gemessen, sobald die Samples des jeweiligen Satzes vorlagen.",
        "Der Echtzeitfaktor (RTF) ist die Synthesezeit geteilt durch die Audiodauer.",
        "",
        "## Start und Aufwärmen",
        "",
        "| dtype | MIOpen an/aus | Modell und Prompt (s) | Aufwärmsatz (s) | Befund |",
        "|---|---|---:|---:|---|",
    ]
    for result in results:
        warmup = result["warmup"]
        lines.append(table_row(
            result["dtype"], "an" if result["miopen"] else "aus", fmt(result["load"]),
            fmt(warmup["first_audio"] if warmup else None),
            result["error"] or (warmup["quality"] if warmup else "fehlgeschlagen"),
        ))

    lines += [
        "",
        "## Messsätze",
        "",
        "| dtype | MIOpen an/aus | Satz | Erstes Audio (s) | Audiodauer (s) | RTF | RMS (dBFS) | Befund |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for result in results:
        dtype = result["dtype"]
        miopen = "an" if result["miopen"] else "aus"
        for name, _ in TEXTS[dtype]:
            row = result["measurements"].get(name)
            if row is None:
                lines.append(table_row(dtype, miopen, name, "–", "–", "–", "–", "fehlgeschlagen"))
                continue
            lines.append(table_row(
                dtype, miopen, name, fmt(row["first_audio"]), fmt(row["duration"]),
                fmt(row["rtf"]), fmt(row["rms"]), row["quality"],
            ))

    lines += [
        "",
        "Die Signalprüfung verwendet RMS ohne Gleichanteil für Stille sowie Clipping, Nulldurchgänge "
        "und spektrale Flachheit als Hinweise auf Signalfehler. „OK“ bezeichnet das Ergebnis dieser Prüfung.",
        "",
        "## Empfehlung",
        "",
    ]
    candidates = [result for result in results if good_run(result)]
    if candidates:
        best = min(candidates, key=lambda result: median(row["rtf"] for row in result["measurements"].values()))
        lines.append(
            f"**{best['dtype']} mit MIOpen {'an' if best['miopen'] else 'aus'}** erreichte "
            "in diesem Durchlauf den kleinsten Median-RTF. Die Datentypen wurden an verschiedenen Sätzen gemessen."
        )
        lines.append("")
        for result in candidates:
            median_rtf = median(row["rtf"] for row in result["measurements"].values())
            lines.append(f"- `{result['dtype']}`: Median-RTF {fmt(median_rtf)}")
    else:
        lines.append("Kein dtype hat den vollständigen Durchlauf mit unauffälligem Signal abgeschlossen.")

    lines += ["", "## Verwendete Texte", ""]
    lines.append(f"- **Aufwärmen** „{WARMUP_TEXT}“")
    for dtype, texts in TEXTS.items():
        lines.extend(f"- **{dtype}, {name}** „{sentence}“" for name, sentence in texts)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--ref-audio", type=Path, default=DEFAULT_REF_AUDIO)
    parser.add_argument("--ref-text", default=DEFAULT_REF_TEXT)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--miopen", action="store_true", help="MIOpen über das cuDNN-Backend aktivieren")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--worker", choices=TEXTS, help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.worker:
        run_worker(args)
        return 0

    PROBES.mkdir(exist_ok=True)
    for dtype, texts in TEXTS.items():
        for name, _ in texts:
            (PROBES / f"bench-{dtype}-{name}.wav").unlink(missing_ok=True)
    results = [run_dtype(args, dtype) for dtype in TEXTS]
    write_report(results, args.device, args.seed)
    print(f"Messbericht: {REPORT}")
    return 0 if all(good_run(result) for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
