"""Je Variante ein Prozess, ausschließlich Synthese im Messintervall."""
from pathlib import Path
import os
import sys
import threading
from time import perf_counter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from basis import ROOT, ROH, NEU, SAETZE, alt, nummern, original, schreiben, speichern


def messen(name, synthese, torch=None):
    import psutil
    import numpy as np
    prozess = psutil.Process()
    print(name, "PID", prozess.pid)
    sr = 24000
    for i in [None, *nummern(name)]:
        text = alt.WARM if i is None else SAETZE[i]
        if torch:
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
        teile, zeiten = [], []
        ram = [prozess.memory_info().rss]
        ende = threading.Event()

        def sammeln():
            while not ende.wait(.005):
                ram.append(prozess.memory_info().rss)

        def empfang(block):
            if block.size:
                zeiten.append(perf_counter()-start)
                teile.append(block)

        sampler = threading.Thread(target=sammeln)
        sampler.start()
        try:
            start = perf_counter()
            synthese(text, empfang)
            audio = np.concatenate(teile)
            if torch:
                torch.cuda.synchronize()
            gesamt = perf_counter()-start
        finally:
            ende.set()
            sampler.join()
        ram.append(prozess.memory_info().rss)
        if i is None:
            print(name, "warm", gesamt)
            continue
        if torch:
            assert len(teile) == 1
            zeiten = [gesamt]
        n = list(map(len, teile))
        dauer = len(audio)/sr
        puffer = max(t-zeiten[0]-sum(n[:k])/sr for k, t in enumerate(zeiten))
        schreiben(original(name, i), audio, sr)
        daten = dict(variante=name, satz=f"satz{i}", geraet="GPU" if torch else "CPU",
                     threads="" if torch else int(os.environ["HOMI_THREADS"]),
                     erstes_audio_s=zeiten[0], gesamt_s=gesamt, audio_s=dauer, rtf=gesamt/dauer,
                     ram_mib=max(ram)/2**20, vram_mib=torch.cuda.max_memory_reserved()/2**20 if torch else "",
                     rate_hz=sr, chunks=len(n), quelle="Runde 3", block1_s=n[0]/sr,
                     abstand12_s=zeiten[1]-zeiten[0] if len(n)>1 else "",
                     lueckenlos="" if torch else ("nein" if puffer else "ja"),
                     zusatzpuffer_s="" if torch else puffer, blockzeiten_s=zeiten, samples=n)
        speichern(ROH/f"{name}-satz{i}.json", daten)
        print(name, i, f"Start {zeiten[0]:.3f} + {puffer:.3f}, RTF {gesamt/dauer:.3f}, {len(n)} Blöcke")


def gpu(name):
    sys.path.insert(0, str(alt.STIMME/"dienst"))
    from server import VoiceEngine
    import torch
    assert torch.cuda.is_available() and torch.version.hip
    print(torch.cuda.get_device_name(0), torch.version.hip, torch.__version__)
    engine = VoiceEngine(ROOT/"modelle/base", alt.WAV, alt.referenz(), "bfloat16", "cuda:0", 7)

    def synthese(text, empfang):
        x, sr = engine.generate_samples(text)
        assert sr == 24000
        empfang(x)
    messen(name, synthese, torch)


if __name__ == "__main__":
    name = sys.argv[1]
    assert name in NEU
    ROH.mkdir(exist_ok=True)
    (ROOT/"proben"/name).mkdir(parents=True, exist_ok=True)
    if any(original(name, i).exists() for i in nummern(name)):
        raise FileExistsError(name)
    if name == NEU[0]:
        gpu(name)
    else:
        for key in ("HOMI_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
            os.environ[key] = "4" if name.endswith("-4t") else "8"
        from cpu import stimme
        with stimme() as synthese:
            messen(name, synthese)
