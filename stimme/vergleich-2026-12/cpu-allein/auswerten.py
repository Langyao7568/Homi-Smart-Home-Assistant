"""36 Läufe prüfen und je Konfiguration für kurze, lange und alle Texte auswerten."""

import argparse
import csv
import hashlib
import json
import math
import wave
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
GRUPPEN = {"gesamt": range(18), "kurz": range(15), "lang": range(15, 18)}
MODI = {"frei": "frei", "last": "Last", "4k": "4 Kerne", "2k-smt": "2 + SMT"}


def pruefe_antwort(row, wav=None):
    """Playout unabhängig als kumulatives Defizit ab dem ersten Paket berechnen."""
    times, lengths, rate = row["zeiten_s"], row["samples"], row["rate"]
    assert times == sorted(times) and 0 < times[0] <= times[-1] <= row["gesamt_s"]
    assert min(lengths) > 0 and sum(lengths) / rate == row["audio_s"]
    assert min(row["ws_bytes"], row["privat_bytes"], row["ram_proben"]) > 0
    assert row["cpu_s"] >= 0
    onset = round(row["stille_ms"] * rate / 1000)
    assert 0 <= onset < sum(lengths)
    pos = 0
    fehlt = 0
    gaps = []
    for t, n in zip(times, lengths, strict=True):
        deficit = t - times[0] - pos / rate
        if deficit > fehlt:
            gaps.append(deficit - fehlt)
            fehlt = deficit
        if pos <= onset < pos + n:
            assert t == row["chunk_s"]
            assert math.isclose(times[0] + fehlt + onset / rate, row["ton_s"], abs_tol=1e-8)
        pos += n
    assert len(gaps) == row["luecken"]
    assert math.isclose(fehlt, row["unterlauf_s"], abs_tol=1e-8)
    assert math.isclose(max(gaps, default=0), row["max_luecke_s"], abs_tol=1e-8)
    if wav:
        from messen import signal
        with wave.open(str(wav), "rb") as f:
            assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, rate)
            pcm = f.readframes(f.getnframes())
        assert hashlib.sha256(pcm).hexdigest() == row["pcm_sha256"]
        assert signal(pcm, rate, times, lengths).items() <= row.items()


def lesen(wav):
    configs = {}
    hashes = [set() for _ in range(18)]
    for file in sorted((ROOT / "messdaten").glob("*.json")):
        d = json.loads(file.read_bytes())
        engine, threads, mode, w = (d[k] for k in ("engine", "threads", "modus", "wiederholung"))
        assert file.stem == f"{engine}-{threads}-{mode}-{w}"
        assert d["puffer_ms"] == (None if engine == "qwen06" else 0)
        assert d["logisch"] == 32 and d["kerne"] == [[i, i+1] for i in range(0, 32, 2)]
        assert d["affinitaet"] == {"4k": [0, 2, 4, 6], "2k-smt": [0, 1, 2, 3]}.get(mode, list(range(32)))
        assert d["last_threads"] == (16 if mode == "last" else 0)
        assert (d["last_prozent"] > 0) == (mode == "last")
        assert 0 < d["laden_s"] <= d["dienststart_s"]
        assert min(d["bereit_ws_bytes"], d["bereit_privat_bytes"]) > 0
        if file.stem == "qwen06-8-frei-1":
            assert d["gpu"] and all(s["zaehler"] > 0 for s in d["gpu"])
            assert all(not s["dienst_max_prozent"] for s in d["gpu"])
        assert [x["satz"] for x in d["messungen"]] == list(range(18))
        for x in d["messungen"]:
            i = x["satz"]
            pruefe_antwort(x, ROOT / ".laufzeit" / file.stem / f"satz{i:02}.wav" if wav else None)
            if engine == "qwen06":
                hashes[i].add(x["pcm_sha256"])
        configs.setdefault((engine, threads, mode), []).append(d)
        print(file.stem, "OK")
    expected = [(e, t, mode) for e in ("qwen06", "piper")
                for t in (8, 4) for mode in MODI if t == 4 or mode in ("frei", "last")]
    assert set(configs) == set(expected)
    assert all([d["wiederholung"] for d in runs] == [1, 2, 3] for runs in configs.values())
    print("Verschiedene PCM-Hashes je Qwen06-Text", [len(h) for h in hashes])
    return [configs[key] for key in expected]


def kennzahlen(runs, gruppe):
    rows = [d["messungen"][i] for d in runs for i in GRUPPEN[gruppe]]
    d = runs[0]
    ton = sorted(x["ton_s"] for x in rows)
    zeit = sum(x["gesamt_s"] for x in rows)
    audio = sum(x["audio_s"] for x in rows)
    return dict(
        engine=d["engine"], threads=d["threads"], modus=d["modus"], gruppe=gruppe,
        n=len(rows), ton_mittel_ms=1000*mean(ton), ton_median_ms=1000*median(ton),
        ton_p90_ms=1000*ton[math.ceil(.9*len(rows))-1], ton_max_ms=1000*max(ton),
        bis_1s=sum(t <= 1 for t in ton),
        bis_1s_lueckenlos=sum(x["ton_s"] <= 1 and not x["luecken"] for x in rows),
        mit_luecke=sum(x["luecken"] > 0 for x in rows),
        unterlaeufe=sum(x["luecken"] for x in rows),
        fehlzeit_ms=1000*sum(x["unterlauf_s"] for x in rows),
        gesamt_s=zeit, audio_s=audio, rtf=zeit/audio,
        dienst_prozent=100*sum(x["cpu_s"] for x in rows)/zeit/d["logisch"],
        ws_max_mib=max(x["ws_bytes"] for x in rows)/2**20,
        privat_max_mib=max(x["privat_bytes"] for x in rows)/2**20,
        bereit_ws_mib=mean(r["bereit_ws_bytes"] for r in runs)/2**20,
        bereit_privat_mib=mean(r["bereit_privat_bytes"] for r in runs)/2**20,
        laden_s=mean(r["laden_s"] for r in runs),
        dienststart_s=mean(r["dienststart_s"] for r in runs),
        nebenlast_prozent=mean(r["last_prozent"] for r in runs),
        system_prozent=mean(r["system_prozent"] for r in runs),
        **{f"ton_mittel_w{r['wiederholung']}_ms": 1000*mean(r["messungen"][i]["ton_s"]
           for i in GRUPPEN[gruppe]) for r in runs})


def tabelle(rows):
    with (ROOT / "ergebnisse.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})


def zeile(*values):
    return "| " + " | ".join(str(v).replace(".", ",") for v in values) + " |"


def tabellen(rows):
    for gruppe in GRUPPEN:
        yield "### " + {"gesamt": "Alle Antworten", "kurz": "Kurze Antworten", "lang": "Lange Antworten"}[gruppe]
        yield ""
        yield zeile("Stimme", "Threads", "Modus", "Ø", "Median", "P90", "Maximum", "≤ 1 s", "Beides",
                    "Lücken", "Fehlzeit", "RTF", "CPU %", "WS / Privat")
        yield "|---|---:|---|" + "---:|"*11
        for r in rows:
            if r["gruppe"] != gruppe:
                continue
            yield zeile("Qwen06" if r["engine"] == "qwen06" else "Piper B", r["threads"], MODI[r["modus"]],
                        *(round(r[f"ton_{k}_ms"]) for k in ("mittel", "median", "p90", "max")),
                        f"{r['bis_1s']}/{r['n']}", f"{r['bis_1s_lueckenlos']}/{r['n']}",
                        r["unterlaeufe"], f"{r['fehlzeit_ms']:.1f}", f"{r['rtf']:.3f}",
                        f"{r['dienst_prozent']:.1f}", f"{r['ws_max_mib']:.1f} / {r['privat_max_mib']:.1f}")
        yield ""
    yield "### Dienststart und Streuung"
    yield ""
    yield zeile("Stimme", "Threads", "Modus", "Laden (s)", "Ab Start (s)", "Bereit WS / Privat (MiB)",
                "Lastprozess (%)", "System (%)", "Ø Ton W1 (ms)", "W2", "W3")
    yield "|---|---:|---|" + "---:|"*8
    for r in rows:
        if r["gruppe"] == "gesamt":
            yield zeile("Qwen06" if r["engine"] == "qwen06" else "Piper B", r["threads"], MODI[r["modus"]],
                        f"{r['laden_s']:.3f}", f"{r['dienststart_s']:.3f}",
                        f"{r['bereit_ws_mib']:.1f} / {r['bereit_privat_mib']:.1f}",
                        f"{r['nebenlast_prozent']:.1f}", f"{r['system_prozent']:.1f}",
                        *(round(r[f"ton_mittel_w{i}_ms"]) for i in (1, 2, 3)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wav", action="store_true", help="Zusätzlich lokale Aufnahmen prüfen")
    args = parser.parse_args()
    rows = [kennzahlen(runs, group) for runs in lesen(args.wav) for group in GRUPPEN]
    tabelle(rows)
    print("\n".join(tabellen(rows)))
