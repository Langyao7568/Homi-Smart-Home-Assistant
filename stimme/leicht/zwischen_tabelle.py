"""Schreibt zwischenstaende/zwischenstaende.md aus allen gemessenen Zwischenständen (plus G3 als Referenz)."""
import re
import statistics
from pathlib import Path

Z = Path(__file__).resolve().parent / "zwischenstaende"


def tsv(pfad: Path, spalte: int) -> list[float]:
    if not pfad.exists():
        return []
    return [float(z.split("\t")[spalte]) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


g3_ton = tsv(Z / "g3-ton.tsv", 1)
g3_whisper = tsv(Z / "g3-whisper.tsv", 1)
zeilen = [
    "# Piper homi-g3: Zwischenstände",
    "",
    "Gemessen auf PC 1, CPU mit 8 Threads (Mini-PC-Näherung), parallel zum laufenden Training.",
    "Whisper: Wortübereinstimmung 0–1 (faster-whisper small). Tonhöhe: Median je Satz; Abstand in Halbtönen zu G3.",
    "",
    "| Stand | Whisper Mittel | Whisper min | Tonhöhe Median (Hz) | Abstand zu G3 (HT) | RTF Mittel | erster Ton max (s) |",
    "|---|---|---|---|---|---|---|",
]
if g3_ton:
    zeilen.append(f"| **G3 heute** | {statistics.mean(g3_whisper):.2f} | {min(g3_whisper):.2f} | "
                  f"{statistics.median(g3_ton):.0f} | 0 | 0,7 (GPU) | 1,4–4,5 (GPU) |")
for zeit in sorted(Z.glob("e*-zeit.txt")):
    k = zeit.name.split("-")[0]
    w, t = tsv(Z / f"{k}-whisper.tsv", 1), tsv(Z / f"{k}-ton.tsv", 1)
    text = zeit.read_text(encoding="utf-8")
    rtf = [float(x) for x in re.findall(r"RTF ([\d.]+)", text)]
    erster = [float(x) for x in re.findall(r"erster Ton ([\d.]+)s", text)]
    if not (w and t and rtf):
        continue
    abstand = [12 * __import__("math").log2(a / b) for a, b in zip(t, g3_ton) if a > 0 and b > 0] if g3_ton else []
    zeilen.append(
        f"| Runde {int(k[1:])} | {statistics.mean(w):.2f} | {min(w):.2f} | {statistics.median(t):.0f} | "
        f"{statistics.mean(abstand):+.1f} | {statistics.mean(rtf):.3f} | {max(erster):.3f} |"
    )
(Z / "zwischenstaende.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
print("\n".join(zeilen[5:]))
