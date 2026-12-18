"""Pocket TTS offline und seriell messen. Der Aufrufer startet je Variante einen Prozess."""
import os
from pathlib import Path
import subprocess
import sys
import threading
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from start import (ROOT, ROH, TEMP, PROBEN, REF2, SAETZE, alt, lesen, lokal, schreiben, speichern)

PAKET = ROOT / ".venv-p/Scripts/python.exe"
BASIS = TEMP / "pocket"
MODELLE = {
    "pocket-de": ("german", alt.REF, 8),
    "pocket-de24": ("german_24l", alt.REF, 8),
    "pocket-de-ref2": ("german", REF2, 8),
    "pocket-de-4t": ("german", alt.REF, 4),
}


def proben():
    for name in MODELLE:
        for i in ([3] if name.endswith("-4t") else range(15)):
            yield name, i, f"{name}-satz{i}", PROBEN / name / f"satz{i:02}.wav"


def modell_laden(sprache, ref, threads):
    # FlowLM und Mimi rechnen gleichzeitig in separaten Threads mit OpenMP.
    pool = threads // 2
    for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[key] = str(pool)
    import torch
    import yaml
    from pocket_tts import TTSModel
    from pocket_tts.utils.config import CONFIGS_DIR

    # Der Import von Pocket setzt den Wert zunächst auf 1.
    torch.set_num_threads(pool)
    torch.set_num_interop_threads(1)
    cfg = yaml.safe_load((CONFIGS_DIR / f"{sprache}.yaml").read_text(encoding="utf8"))
    pfad = BASIS / "languages"
    cfg["weights_path"] = str(pfad / sprache / "model.safetensors")
    cfg.pop("weights_path_without_voice_cloning")
    cfg["flow_lm"]["lookup_table"]["tokenizer_path"] = str(pfad / "german/tokenizer.json")
    lokal_cfg = BASIS / f"{sprache}.yaml"
    lokal_cfg.write_text(yaml.safe_dump(cfg), encoding="utf8")
    modell = TTSModel.load_model(config=lokal_cfg)
    x, sr = lesen(alt.KORPUS / "wav" / f"{ref}.wav")
    assert sr == modell.sample_rate == 24000 and modell.has_voice_cloning
    assert modell.device.type == "cpu" and torch.get_num_threads() == pool
    stimme = modell.get_state_for_audio_prompt(torch.from_numpy(x[None, :]))
    print(sprache, ref, sr, torch.__version__, "2 ×", pool, flush=True)
    return modell, stimme


def messen(modell, stimme, text):
    import numpy as np
    import psutil
    import torch

    prozess = psutil.Process()
    ende = threading.Event()
    ram = [prozess.memory_info().rss]

    def sammeln():
        while not ende.wait(.005):
            ram.append(prozess.memory_info().rss)

    zeiten, teile = [], []
    torch.manual_seed(7)
    sampler = threading.Thread(target=sammeln)
    sampler.start()
    try:
        start = perf_counter()
        for block in modell.generate_audio_stream(stimme, text):
            x = block.detach().numpy().reshape(-1)
            if x.size:
                zeiten.append(perf_counter() - start)
                teile.append(x)
        audio = np.concatenate(teile)
        gesamt = perf_counter() - start
    finally:
        ende.set()
        sampler.join()
    ram.append(prozess.memory_info().rss)
    return audio, gesamt, max(ram) / 2**20, zeiten, list(map(len, teile))


def lauf(name):
    sprache, ref, threads = MODELLE[name]
    ausgabe = [(i, k, p) for v, i, k, p in proben() if v == name]
    if any(p.exists() or (ROH / f"{k}.json").exists() for _, k, p in ausgabe):
        raise FileExistsError(name)
    (PROBEN / name).mkdir(exist_ok=True)
    modell, stimme = modell_laden(sprache, ref, threads)
    sr = modell.sample_rate
    print(name, "warm", messen(modell, stimme, alt.WARM)[1], flush=True)
    for i, key, datei in ausgabe:
        x, gesamt, ram, t, n = messen(modell, stimme, SAETZE[i])
        dauer = len(x) / sr
        puffer = max(zeit - t[0] - sum(n[:k])/sr for k, zeit in enumerate(t))
        schreiben(datei, x, sr)
        speichern(key, dict(variante=name, satz=f"satz{i}", geraet="CPU", threads=threads,
                            erstes_audio_s=t[0], gesamt_s=gesamt, audio_s=dauer, rtf=gesamt/dauer,
                            ram_mib=ram, vram_mib="", rate_hz=sr, chunks=len(t), quelle="Runde 2",
                            block1_s=n[0]/sr, abstand12_s=t[1]-t[0] if len(t)>1 else "",
                            lueckenlos="nein" if puffer else "ja", zusatzpuffer_s=puffer,
                            blockzeiten_s=t, samples=n))
        print(key, f"{t[0]:.3f} s, RTF {gesamt/dauer:.3f}, {len(t)} Blöcke", flush=True)


if __name__ == "__main__":
    lokal("pocket")
    if sys.argv[1:2] == ["--lauf"]:
        lauf(sys.argv[2])
    else:
        for name in sys.argv[1:] or MODELLE:
            subprocess.run([PAKET, "-I", "-B", "-X", "utf8", "-u", __file__, "--lauf", name], check=True)

