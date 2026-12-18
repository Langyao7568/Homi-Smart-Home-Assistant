"""Tonhöhe, Pufferbedarf und PSOLA an den aufgezeichneten Callback-Grenzen."""

import csv
from statistics import mean
from time import perf_counter

import numpy as np
import parselmouth

from referenzen import REFS, ROOT, SEEDS, TEMP, TEXTE, take_sentences
from qwen06 import RATE, TrimStart
from tonhoehe import lower_pitch


def f0(x, rate):
    pitch = parselmouth.Sound(x.astype(float), sampling_frequency=rate).to_pitch_ac(
        time_step=.01, pitch_floor=120, pitch_ceiling=1200)
    f = pitch.selected_array["frequency"]
    return f[f > 0]


def probe(num, i, pitch):
    parts, jumps = [], []
    offset = duration = cost = deficit = 0
    for j in range(len(take_sentences(TEXTE[i], final=True)[0])):
        before = len(parts)
        trim = TrimStart()
        with np.load(TEMP / f"{num}-{i:02}-{j}.npz") as d:
            for k, t in enumerate(d["times"]):
                block = trim.feed(d[f"arr_{k}"])
                if not block.size:
                    continue
                start = perf_counter()
                block = lower_pitch(block, RATE, pitch)
                cost += perf_counter() - start
                if not parts:
                    first = t
                elif parts and len(parts) > before:
                    jumps.append(abs(float(block[0] - parts[-1][-1])))
                deficit = max(deficit, offset + t - first - duration)
                duration += len(block) / RATE
                parts.append(block)
            offset += t
    x = np.concatenate(parts)
    return dict(ref=num, satz=i, pitch=pitch, hz=np.median(f0(x, RATE)), block1_ms=first*1000,
                bedarf_ms=deficit*1000, psola_ms=cost*1000, sprung_max=max(jumps, default=0))


if __name__ == "__main__":
    rows = []
    for num in (*REFS, *SEEDS):
        if not (TEMP / f"{num}-14-0.npz").exists():
            continue
        for pitch in ((0,) if num in SEEDS else (0, -.5, -1)):
            values = [probe(num, i, pitch) for i in range(len(TEXTE))]
            rows.extend(values)
            print(num, pitch, {k: round(float(mean(x[k] for x in values)), 4) for k in
                              ("hz", "block1_ms", "bedarf_ms", "psola_ms", "sprung_max")},
                  "max", max(round(x["bedarf_ms"]) for x in values),
                  max(round(x["block1_ms"]) for x in values))
    with (ROOT / "tonlage.tsv").open("w", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
