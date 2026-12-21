"""Messreihen prüfen und je Konfiguration für kurze, lange und alle Texte auswerten."""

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
MODI = {"frei": "frei", "last": "Last", "4k": "4 Kerne", "2k-smt": "2 + SMT",
        "8k": "8 Kerne", "8k-last": "8 Kerne + Last"}
AFFINITAET = {"4k": [0, 2, 4, 6], "2k-smt": [0, 1, 2, 3], "8k": list(range(0, 16, 2)), "8k-last": list(range(16))}
LAST_THREADS = {"last": 16, "8k-last": 8}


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


def lesen(wav, varianten=()):
    from dataclasses import asdict
    from prototyp import VARIANTEN
    configs = {}
    for file in sorted((ROOT / "messdaten").glob("*.json")):
        d = json.loads(file.read_bytes())
        engine, threads, mode, w = (d[k] for k in ("engine", "threads", "modus", "wiederholung"))
        if varianten and (engine not in varianten or file.stem.startswith("sichtung-")):
            continue
        assert d["variante"] == asdict(VARIANTEN[engine])
        assert file.stem.endswith(f"{engine}-{threads}-{mode}-{w}")
        assert d["logisch"] == 32 and d["kerne"] == [[i, i+1] for i in range(0, 32, 2)]
        assert d["affinitaet"] == AFFINITAET.get(mode, list(range(32)))
        assert d["last_threads"] == LAST_THREADS.get(mode, 0)
        assert (d["last_prozent"] > 0) == (mode in LAST_THREADS)
        assert 0 < d["laden_s"] <= d["dienststart_s"]
        assert min(d["bereit_ws_bytes"], d["bereit_privat_bytes"]) > 0
        grenze = d.get("grenze", 5)
        assert 5 <= grenze <= 8
        assert d["grundlast"]["fremd"] < grenze and d["grundlast"]["dauer_s"] >= 10
        assert len(d["grundlast"]["proben"]) == 10
        assert all(x["zaehler"] > 0 or x["max_prozent"] is None for x in d["grundlast"]["proben"])
        assert [x["satz"] for x in d["messungen"]] == list(range(18))
        for x in d["messungen"]:
            pruefe_antwort(x, ROOT / ".laufzeit" / file.stem / f"satz{x['satz']:02}.wav" if wav else None)
        assert any(p.get("cpu_bestaetigt") for p in d["profil"])
        if file.stem.startswith("belastet-"):
            assert d["waehrend"]["fremd"] >= grenze
            print(file.stem, "ausgeschlossen")
            continue
        assert d["waehrend"]["fremd"] < grenze
        sichtung = file.stem.startswith("sichtung-")
        configs.setdefault((engine, threads, mode, sichtung), []).append(d)
        print(file.stem, "OK")
    return configs


def kennzahlen(runs, gruppe):
    rows = [d["messungen"][i] for d in runs for i in GRUPPEN[gruppe]]
    d = runs[0]
    ton = sorted(x["ton_s"] for x in rows)
    p90 = ton[math.ceil(.9*len(rows))-1]
    zeit = sum(x["gesamt_s"] for x in rows)
    audio = sum(x["audio_s"] for x in rows)
    return dict(
        engine=d["engine"], threads=d["threads"], modus=d["modus"], gruppe=gruppe,
        n=len(rows), ton_mittel_ms=1000*mean(ton), ton_median_ms=1000*median(ton),
        ton_p90_ms=1000*p90, ton_max_ms=1000*max(ton),
        bis_2_5s=sum(t <= 2.5 for t in ton),
        bis_2_5s_lueckenlos=sum(x["ton_s"] <= 2.5 and not x["luecken"] for x in rows),
        ton_und_puffer_ok=int(p90 <= 2.5 and all(not x["luecken"] for x in rows)),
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


def tabelle(rows, zusatz=""):
    with (ROOT / f"ergebnisse{zusatz}.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})


def belastung(varianten=(), zusatz=""):
    daten = [json.loads(line) for line in (ROOT/"grundlast.jsonl").read_text("utf8").splitlines()]
    result = []
    for i, d in enumerate(daten):
        if varianten and not any(d["reihe"].startswith(v+"-") for v in varianten):
            continue
        assert d["dauer_s"] >= 10 and len(d["proben"]) == 10
        assert all(x["zaehler"] > 0 or x["max_prozent"] is None for x in d["proben"])
        result.append(dict(nr=i+1, reihe=d["reihe"], sekunden=d["dauer_s"], cpu=d["cpu"], fremd=d["fremd"],
                           gpu=d["gpu"], freigabe=int(d["fremd"] < 5),
                           prozesse=" | ".join(f"{k} {v:.2f}" for k,v in d["top"].items())))
    from profil import tabelle
    tabelle("grundlast"+zusatz, result)


def ergebnis(configs, beste, alle=False, rampe_nativ=False, box=False):
    from messen import plan, kerne, RAMPENVERGLEICH
    from prototyp import VARIANTEN, BOX
    from profil import tabelle as schreibe
    pflicht = VARIANTEN if alle else [beste] if beste else []
    if rampe_nativ:
        pflicht = RAMPENVERGLEICH
    if box:
        pflicht = BOX
    for name in pflicht:
        for t, m, _ in plan(kerne(), box):
            assert len(configs[name,t,m,False]) == 3
    rows, profile = [], []
    for (name,t,m,sichtung), runs in configs.items():
        assert [r["wiederholung"] for r in runs] == ([1] if sichtung else [1,2,3])
        for r in runs:
            dll = [x for x in r["profil"] if x["art"] == "dll"][1:]
            schnitt = [x for x in r["profil"] if x["art"] == "schnitt"][1:]
            hits = sum(x["art"] == "treffer" for x in r["profil"])
            if name == "cache":
                assert hits == 6
                dll, schnitt = dll[9:], schnitt[9:]
            assert len(dll) == len(schnitt) == 26 + int(r["variante"]["komma"]) - hits - bool(hits)
            assert all(sum(x["samples"]) == x["frames"]*1920 for x in dll)
            profile.append(dict(variante=name, threads=t, modus=m, w=r["wiederholung"], sichtung=int(sichtung),
                                saetze=len(dll), treffer=hits, prefix=mean(x["prefix"] for x in dll),
                                seed_ms=mean(x["seed_ms"] or 0 for x in dll) if name != "basis" and name != "cache" else "",
                                schnitt_ms=mean(x["schnitt_ms"] for x in schnitt),
                                entfernt_ms=mean(x["vorlauf_ms"] for x in schnitt),
                                **{k: mean(x[k] for x in dll) for k in ("PromptBuild","Prefill","TTFA","Total")},
                                **{k+"_ms_frame": sum(x[k] for x in dll)/sum(x["frames"] for x in dll)
                                   for k in ("TalkerDecode","CodePredictor","CodecDecode")}))
        gpu = [r["grundlast"]["gpu"] for r in runs if r["grundlast"]["gpu"] is not None]
        for group in GRUPPEN:
            row = kennzahlen(runs, group)
            row.update(sichtung=int(sichtung), grundlast_cpu=mean(r["grundlast"]["cpu"] for r in runs),
                       grundlast_fremd=mean(r["grundlast"]["fremd"] for r in runs),
                       grundlast_gpu=mean(gpu) if gpu else None,
                       fremd_waehrend=mean(r["waehrend"]["fremd"] for r in runs))
            for w in (1,2,3):
                row.setdefault(f"ton_mittel_w{w}_ms","")
            rows.append(row)
            if group == "gesamt":
                print(name,t,m,*(round(row[k],3) for k in ("ton_p90_ms","rtf","unterlaeufe","grundlast_fremd")))
    if rows:
        zusatz = "-rampe-nativ" if rampe_nativ else "-box" if box else ""
        tabelle(rows, zusatz)
        schreibe("profil"+zusatz if zusatz else "profil-neu", profile)


if __name__ == "__main__":
    from messen import RAMPENVERGLEICH

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wav", action="store_true", help="Zusätzlich lokale Aufnahmen prüfen")
    gruppe = parser.add_mutually_exclusive_group()
    gruppe.add_argument("--beste")
    gruppe.add_argument("--alle", action="store_true", help="Vollständige Reihen für alle Varianten verlangen")
    gruppe.add_argument("--rampe-nativ", action="store_true", help="Basis und beide nativen Rampen separat auswerten")
    gruppe.add_argument("--box", action="store_true", help="Box-Reihe mit 8-Kern-Fällen separat auswerten")
    args = parser.parse_args()
    from prototyp import BOX
    varianten = RAMPENVERGLEICH if args.rampe_nativ else (*BOX, "kontrolle") if args.box else ()
    zusatz = "-rampe-nativ" if args.rampe_nativ else "-box" if args.box else ""
    belastung(varianten, zusatz)
    ergebnis(lesen(args.wav, varianten), args.beste, args.alle, args.rampe_nativ, args.box)
