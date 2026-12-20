"""Vorhandene DLL-Profile anhand Satzfolge und Wyoming-Zeit gegen cpu-allein abgleichen."""
import csv
import json
import re
from statistics import mean

from messen import ROOT, ANTWORTEN, server

ALT = ROOT.parent / "cpu-allein"
FELDER = "PromptBuild Prefill TTFA TalkerDecode CodePredictor HostCompose CodecDecode Total".split()


def aus_log(text):
    rows = []
    current = {}
    for line in text.splitlines():
        if m := re.search(r"\[Batch\] Admit slot=0 T_ctx=(\d+)", line):
            current["kontext"] = int(m[1])
        if m := re.search(r"\[Perf\] (\w+) ([\d.]+) ms", line):
            current[m[1]] = float(m[2])
            if m[1] == "Total":
                current["frames"] = int(re.search(r"\((\d+) frames", line)[1])
                assert set(FELDER) <= current.keys()
                rows.append(current)
                current = {}
    return rows


def tabelle(name, rows):
    with (ROOT / (name+".tsv")).open("w", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def alt():
    logs = aus_log((ALT/".laufzeit/konsole.log").read_text("utf-8-sig"))
    assert len(logs) == 486
    details, gruppen = [], []
    for modus in ("8-frei", "8-last", "4-frei", "4-last", "4-4k", "4-2k-smt"):
        gruppe, antworten = [], []
        for i in (1, 2, 3):
            run = f"qwen06-{modus}-{i}"
            daten = json.loads((ALT/f"messdaten/{run}.json").read_bytes())
            details.append(dict(lauf=run, antwort=-1, teil=0, **logs.pop(0)))
            for row, text in zip(daten["messungen"], ANTWORTEN, strict=True):
                teile = server.take_sentences(text, final=True)[0]
                satz = []
                for j in range(len(teile)):
                    part = logs.pop(0)
                    assert part["kontext"] == 80
                    details.append(dict(lauf=run, antwort=row["satz"], teil=j, **part))
                    satz.append(part)
                gruppe.extend(satz)
                diff = 1000*row["gesamt_s"]-sum(x["Total"] for x in satz)
                assert -.5 <= diff < 50, (run, row["satz"], diff)
                wait = server.start_delay(row["samples"][0], None)*1000
                antworten.append((wait, row["ton_s"]*1000-row["stille_ms"]-wait, diff))
        frames = sum(x["frames"] for x in gruppe)
        sums = {k: sum(x[k] for x in gruppe) for k in FELDER}
        assert len(gruppe) == 78
        gruppen.append(dict(modus=modus, frames=frames,
                             **{k+"_satz_ms": round(v/len(gruppe), 3) for k,v in sums.items()},
                             **{k+"_frame_ms": round(sums[k]/frames, 3)
                                for k in ("TalkerDecode","CodePredictor","CodecDecode")},
                             **{k: round(mean(z), 3) for k,z in zip(("warten_ms","rohstart_ms","rest_ms"),
                                                                    zip(*antworten), strict=True)}))
    assert not logs
    tabelle("profil-alt", details)
    tabelle("profil", gruppen)


def prefix():
    """Obergrenze aus den Eingabetokens, noch kein Nachweis identischer Embeddings."""
    from tokenizers import Tokenizer, Regex, models, pre_tokenizers
    base = ROOT.parent/"runde3/modelle/base"
    tok = Tokenizer(models.BPE.from_file(str(base/"vocab.json"), str(base/"merges.txt")))
    muster = Regex(r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?\p{L}+|\p{N}|\s?[^\s\p{L}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+")
    tok.pre_tokenizer = pre_tokenizers.Sequence([
        pre_tokenizers.Split(muster, behavior="isolated"),
        pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=False)])
    text = (ALT/".laufzeit/konsole.log").read_text("utf-8-sig")
    n = list(map(int, re.findall(r"N_text=(\d+)", text)))
    assert len(n) == 486 and len(re.findall(r"Latent ICL ref_codes: 70 frames", text)) == 486
    ref = len(tok.encode(server.DEFAULT_QWEN_TEXT).ids)
    last = tok.encode(server.WARMUP_TEXT).ids
    rows = []
    for i, t in enumerate(ANTWORTEN):
        for j, s in enumerate(server.take_sentences(t, final=True)[0]):
            ids = tok.encode(s).ids
            shared = 0
            for a,b in zip(ids,last):
                if a != b:
                    break
                shared += 1
            assert ids != last and len(ids) == n[len(rows)+1]
            rows.append(dict(antwort=i, teil=j, text=len(ids), referenz=ref, gemeinsam=shared,
                             prefix_max=80-(70+1)+ref+shared))
            last = ids
    tabelle("prefix", rows)


if __name__ == "__main__":
    alt()
    prefix()
