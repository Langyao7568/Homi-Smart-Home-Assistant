"""Serielle Messung, isolierte Prozesse. Aus dem Ordner runde2 starten."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "skripte"))
import vergleich as alt

PROBEN = ROOT / "proben"
ROH = ROOT / "messdaten"
TEMP = ROOT / ".laufzeit"
SAETZE = (ROOT / "saetze.txt").read_text(encoding="utf8").splitlines()
REF2 = "1376"
QWEN = "qwen17-korpusref"
PIPER = {"piper-paket": (0.667, 0.8), "piper-B": (0.4, 0.5), "piper-04-08": (0.4, 0.8)}
LACI = ("zonos3-laci", "zonos3-laci-ref2")
ZONOS = ("zonos3-cpu", "zonos3-ref2", "zonos3-cpu-4t", *LACI)
VARIANTEN = [*PIPER, QWEN, *ZONOS]
BLIND = ("piper-B", QWEN, "zonos3-laci")
QPY = Path("F:/Wuxia/neues-spiel-konzepte/audio/stimmen-lokal/.venv/Scripts/python.exe")
PPY = Path("F:/piper-train/.venv/Scripts/python.exe")
WPY = Path("F:/EZ Tech & Solutions/virtueller-prototyp/voice/.venv/Scripts/python.exe")
ZPY = ROOT / ".venv-z/Scripts/python.exe"
WHISPER = Path("C:/Users/Administrator/.cache/huggingface/hub") / alt.WHISPER.parent.parent.name / "snapshots" / alt.WHISPER.name


def lokal(name):
    os.chdir(ROOT)
    for p in (PROBEN, ROH, TEMP):
        p.mkdir(exist_ok=True)
    for key in ("TMP TEMP HOME USERPROFILE APPDATA LOCALAPPDATA XDG_CACHE_HOME HF_HOME UV_CACHE_DIR "
                "HF_HUB_CACHE HUGGINGFACE_HUB_CACHE TRANSFORMERS_CACHE MODELSCOPE_CACHE "
                "NUMBA_CACHE_DIR TORCH_HOME MPLCONFIGDIR MIOPEN_USER_DB_PATH MIOPEN_CUSTOM_CACHE_DIR "
                "TORCHINDUCTOR_CACHE_DIR TRITON_CACHE_DIR HIP_CACHE_DIR PIP_CACHE_DIR").split():
        pfad = TEMP / key.lower()
        pfad.mkdir(exist_ok=True)
        os.environ[key] = str(pfad)
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      HF_HUB_DISABLE_IMPLICIT_TOKEN="1", TOKENIZERS_PARALLELISM="false",
                      MIOPEN_FIND_MODE="FAST", DO_NOT_TRACK="1")
    for key in ("onnx_path", "HF_TOKEN", "ZONOS3_ACCESS_TOKEN"):
        os.environ.pop(key, None)
    if name in PIPER or name in ZONOS:
        for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "ZAC_THREADS", "SPK_THREADS"):
            os.environ[key] = "4" if name.endswith("-4t") else "8"
    if name not in ZONOS:
        def offline(event, args):
            if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
                raise PermissionError("Offline-Messung")
        sys.addaudithook(offline)


def lesen(pfad):
    import numpy as np
    with wave.open(str(pfad)) as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        assert len(x) == w.getnframes() and x.std() > 0.0001
        return x, w.getframerate()


def schreiben(pfad, x, rate):
    import numpy as np
    assert np.isfinite(x).all() and x.std() > 0.0001
    with wave.open(str(pfad), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "NONE"))
        w.writeframes(np.clip(np.rint(x * 32768), -32768, 32767).astype("<i2").tobytes())


def speichern(key, daten):
    (ROH / (key + ".json")).write_text(json.dumps(daten, indent=2), encoding="utf8")


def messen(name, synthese, torch=None, server=None):
    import numpy as np
    import psutil
    prozesse = [psutil.Process()]
    if server:
        prozesse.append(psutil.Process(server.pid))

    def ram():
        return sum(p.memory_info().rss for p in prozesse)

    def sammeln():
        while not ende.wait(.005):
            werte.append(ram())

    nummern = [3] if name.endswith("-4t") else range(5 if torch else 0, 15)
    for i in [None, *nummern]:
        text = alt.WARM if i is None else SAETZE[i]
        if torch:
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
        teile, zeiten, laengen = [], [], []
        werte = [ram()]
        ende = threading.Event()
        sampler = threading.Thread(target=sammeln)
        sampler.start()
        try:
            start = time.perf_counter()
            for x, rate in synthese(text):
                if x.size:
                    zeiten.append(time.perf_counter() - start)
                    laengen.append(len(x))
                    teile.append(x)
            audio = np.concatenate(teile)
            if torch:
                torch.cuda.synchronize()
            gesamt = time.perf_counter() - start
        finally:
            ende.set()
            sampler.join()
        werte.append(ram())
        if i is None:
            print(name, "warm", round(gesamt, 3), flush=True)
            continue
        if not server:
            zeiten, laengen = [gesamt], [len(audio)]
        dauer = len(audio) / rate
        key = f"{name}-satz{i}"
        schreiben(PROBEN / (key + ".wav"), audio, rate)
        puffer = max(t - zeiten[0] - sum(laengen[:k]) / rate for k, t in enumerate(zeiten))
        daten = dict(variante=name, satz=f"satz{i}", geraet="GPU" if torch else "CPU",
                     threads="" if torch else int(os.environ["OMP_NUM_THREADS"]),
                     erstes_audio_s=zeiten[0], gesamt_s=gesamt, audio_s=dauer, rtf=gesamt / dauer,
                     ram_mib=max(werte) / 2**20, vram_mib=torch.cuda.max_memory_reserved() / 2**20 if torch else "",
                     rate_hz=rate, chunks=len(teile) if server else 1, quelle="Runde 2",
                     block1_s=laengen[0] / rate, abstand12_s=zeiten[1]-zeiten[0] if len(zeiten)>1 else "",
                     lueckenlos=("ja" if puffer == 0 else "nein") if server else "",
                     zusatzpuffer_s=puffer if server else "", blockzeiten_s=zeiten, samples=laengen)
        speichern(key, daten)
        print(key, f"{gesamt:.3f} s, RTF {gesamt/dauer:.3f}, {len(zeiten)} Block/Blöcke", flush=True)


def piper(name):
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    modell = alt.STIMME / "leicht/paket-e441/de_DE-homi-medium.onnx"
    voice = PiperVoice.load(modell)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 8
    opts.inter_op_num_threads = 1
    voice.session = ort.InferenceSession(str(modell), sess_options=opts, providers=["CPUExecutionProvider"])
    scale, w = PIPER[name]
    cfg = SynthesisConfig(noise_scale=scale, noise_w_scale=w, length_scale=1.)

    def synthese(text):
        for teil in voice.synthesize(text, syn_config=cfg):
            yield teil.audio_float_array, teil.sample_rate
    messen(name, synthese)


def qwen():
    for i in range(5):
        key = f"{QWEN}-satz{i}"
        shutil.copyfile(alt.PROBEN / (key+".wav"), PROBEN / (key+".wav"))
        daten = json.loads((alt.ROH / (key+".json")).read_text(encoding="utf8"))
        daten.update(quelle="Runde 1", ram_mib="", threads="", block1_s=daten["audio_s"],
                     abstand12_s="", lueckenlos="", zusatzpuffer_s="", blockzeiten_s=[daten["gesamt_s"]],
                     samples=[round(daten["audio_s"]*daten["rate_hz"])])
        speichern(key, daten)
    sys.path.insert(0, str(alt.STIMME / "dienst"))
    from server import VoiceEngine, DEFAULT_MODEL
    import torch
    assert torch.cuda.is_available() and torch.version.hip
    print(torch.cuda.get_device_name(0), torch.__version__, flush=True)
    engine = VoiceEngine(DEFAULT_MODEL, alt.WAV, alt.referenz(), "bfloat16", "cuda:0", 7)

    def synthese(text):
        yield engine.generate_samples(text)
    messen(QWEN, synthese, torch)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--lauf"]:
        name = sys.argv[2]
        lokal(name)
        if name in PIPER:
            piper(name)
        elif name == QWEN:
            qwen()
        elif name in ZONOS:
            sys.path.insert(0, str(ROOT / "skripte"))
            from zonos import zonos
            zonos(name, REF2 if name.endswith("ref2") else alt.REF, messen)
        else:
            raise ValueError(name)
    else:
        for name in sys.argv[1:] or [*VARIANTEN, "median", "whisper", "blind", "pruefen"]:
            py = PPY if name in PIPER else ZPY if name in ZONOS else WPY if name == "whisper" else QPY
            args = [__file__, "--lauf", name] if name in VARIANTEN else [ROOT / "skripte/analyse.py", name]
            subprocess.run([py, "-I", "-B", "-X", "utf8", "-u", *args], cwd=ROOT, check=True)
