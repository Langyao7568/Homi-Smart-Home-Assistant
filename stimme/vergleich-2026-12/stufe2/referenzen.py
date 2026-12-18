"""Vorversuch mit echten Codec-Blöcken und Dienst-Satzgrenzen, ohne Netzwerk."""

import sys
from contextlib import closing
from pathlib import Path
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parent
R3 = ROOT.parent / "runde3"
KORPUS = ROOT.parents[1] / "leicht/korpus"
GGUF = R3 / "modelle/gguf"
TEMP = ROOT / ".laufzeit"
sys.path.insert(0, str(ROOT.parents[1] / "dienst"))
from server import WARMUP_TEXT, take_sentences
from qwen06 import Qwen06Engine

TEXTE = (ROOT.parent / "runde2/saetze.txt").read_text("utf8").splitlines()
REFS = ("0966", "1376", "0069", "0352")
SEEDS = {"1376-8": 8, "1376-9": 9}


def erzeugen():
    texte = {num: text for num, _, text in (row.split("\t", 2) for row in
             (KORPUS / "erzeugt.tsv").read_text("utf8").splitlines())}
    TEMP.mkdir(exist_ok=True)
    for label in (SEEDS if "--seeds" in sys.argv else REFS):
        num = label[:4]
        with closing(Qwen06Engine(
            R3 / "build/qwen.dll", GGUF / "qwen-talker-0.6b-base-Q8_0.gguf",
            GGUF / "qwen-tokenizer-12hz-F32.gguf", KORPUS / f"wav/{num}.wav", texte[num],
            seed=SEEDS.get(label, 7),
        )) as engine:
            engine.synthesize(WARMUP_TEXT, lambda x: None)
            for i, text in enumerate(TEXTE):
                for j, satz in enumerate(take_sentences(text, final=True)[0]):
                    blocks, times = [], []
                    def receive(x):
                        times.append(perf_counter() - start)
                        blocks.append(x)
                    start = perf_counter()
                    engine.synthesize(satz, receive)
                    np.savez(TEMP / f"{label}-{i:02}-{j}.npz", *blocks, times=times)
                print(label, i, flush=True)


if __name__ == "__main__":
    erzeugen()
