"""Lokale Einzelmessungen. Aufruf aus dem Vergleichsordner mit -I -B -X utf8."""
import json
import os
from pathlib import Path
import sys
import time
import wave

ROOT = Path(__file__).resolve().parents[1]
STIMME = ROOT.parent
COSY = Path("F:/Wuxia/neues-spiel-konzepte/audio/stimmen-cosyvoice")
KORPUS = STIMME / "leicht/korpus"
REF = "0966"
WAV = KORPUS / "wav" / f"{REF}.wav"
PROBEN = ROOT / "proben"
ROH = ROOT / "messdaten"
TEMP = ROOT / ".laufzeit"
WHISPER = (Path.home() / ".cache/huggingface/hub" /
           "models--mobiuslabsgmbh--faster-whisper-large-v3-turbo/snapshots" /
           "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf")
SAETZE = (ROOT / "saetze.txt").read_text(encoding="utf-8").splitlines()
WARM = "Hallo, hier ist Homi."
VARIANTEN = ("piper-e441-B", "qwen17-g3", "cosyvoice3-klon", "qwen17-korpusref",
             "cosyvoice3-stream", "cosyvoice3-cpu")


def lokal():
    os.chdir(ROOT)
    for path in (PROBEN, ROH, TEMP):
        path.mkdir(exist_ok=True)
    for key in ("TMP", "TEMP", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
                "XDG_CACHE_HOME", "HF_HOME", "HF_HUB_CACHE", "HUGGINGFACE_HUB_CACHE",
                "TRANSFORMERS_CACHE", "MODELSCOPE_CACHE", "NUMBA_CACHE_DIR", "TORCH_HOME",
                "MPLCONFIGDIR", "MIOPEN_USER_DB_PATH", "MIOPEN_CUSTOM_CACHE_DIR",
                "TORCHINDUCTOR_CACHE_DIR", "TRITON_CACHE_DIR"):
        folder = TEMP / key.lower()
        folder.mkdir(exist_ok=True)
        os.environ[key] = str(folder)
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1", HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
                      MODELSCOPE_OFFLINE="1", TOKENIZERS_PARALLELISM="false",
                      MIOPEN_FIND_MODE="FAST", DO_NOT_TRACK="1")
    os.environ.pop("onnx_path", None)

    def offline(event, args):
        if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
            raise PermissionError("Offline-Messung")
    sys.addaudithook(offline)


def referenz():
    zeile = next(z for z in (KORPUS / "erzeugt.tsv").read_text(encoding="utf-8").splitlines()
                 if z.startswith(REF + "\t"))
    return zeile.split("\t", 2)[2]


def messen(name, synthese, torch=None):
    import numpy as np
    gpu = torch is not None
    stream = name == "cosyvoice3-stream"
    print(name, torch.cuda.get_device_name(0) if gpu else "CPU", flush=True)
    nummern = [1, 3] if name == "cosyvoice3-cpu" else range(5)
    for i in [None, *nummern]:
        text = WARM if i is None else SAETZE[i]
        if gpu:
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
        teile = []
        start = time.perf_counter()
        for audio, rate in synthese(text):
            if audio.size:
                if not teile:
                    erster = time.perf_counter() - start
                teile.append(audio)
        x = np.concatenate(teile)
        if gpu:
            torch.cuda.synchronize()
        zeit = time.perf_counter() - start
        if not np.isfinite(x).all() or np.max(np.abs(x)) < 0.0001:
            raise ValueError("Ungültiges Audio")
        if i is None:
            print(f"Aufgewärmt in {zeit:.3f} s", flush=True)
            continue
        dauer = len(x) / rate
        datei = f"{name}-satz{i}"
        with wave.open(str(PROBEN / (datei + ".wav")), "wb") as w:
            w.setparams((1, 2, rate, 0, "NONE", "NONE"))
            w.writeframes(np.clip(np.rint(x * 32768), -32768, 32767).astype("<i2").tobytes())
        daten = dict(variante=name, satz=f"satz{i}", geraet="GPU" if gpu else "CPU",
                     erstes_audio_s=erster if stream else zeit, gesamt_s=zeit,
                     audio_s=dauer, rtf=zeit / dauer,
                     vram_mib=torch.cuda.max_memory_reserved() / 2**20 if gpu else "",
                     rate_hz=rate, chunks=len(teile) if stream else 1)
        (ROH / (datei + ".json")).write_text(json.dumps(daten, indent=2), encoding="utf-8")
        print(daten, flush=True)


def qwen(name):
    sys.path.insert(0, str(STIMME / "dienst"))
    from server import VoiceEngine, DEFAULT_MODEL, DEFAULT_REF_AUDIO, DEFAULT_REF_TEXT
    from tonhoehe import lower_pitch
    import torch
    assert torch.cuda.is_available() and torch.version.hip
    g3 = name == "qwen17-g3"
    engine = VoiceEngine(DEFAULT_MODEL, DEFAULT_REF_AUDIO if g3 else WAV,
                         DEFAULT_REF_TEXT if g3 else referenz(), "bfloat16", "cuda:0", 7)

    def synthese(text):
        x, rate = engine.generate_samples(text)
        if g3:
            y = lower_pitch(x, rate, -2.5)
            if y is x:
                raise RuntimeError("PSOLA nicht angewendet")
            x = y
        yield x, rate
    messen(name, synthese, torch)


def piper():
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    modell = STIMME / "leicht/paket-e441/de_DE-homi-medium.onnx"
    voice = PiperVoice.load(modell)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 8
    opts.inter_op_num_threads = 1
    voice.session = ort.InferenceSession(str(modell), sess_options=opts,
                                         providers=["CPUExecutionProvider"])
    cfg = SynthesisConfig(noise_scale=0.4, noise_w_scale=0.5, length_scale=1.0)

    def synthese(text):
        for teil in voice.synthesize(text, syn_config=cfg):
            yield teil.audio_float_array, teil.sample_rate
    messen("piper-e441-B", synthese)


def cosy(name):
    import random
    cpu = name == "cosyvoice3-cpu"
    stream = name == "cosyvoice3-stream"
    if cpu:
        import threading
        timer = threading.Timer(590, lambda: os._exit(124))
        timer.daemon = True
        timer.start()
        os.environ.update(HIP_VISIBLE_DEVICES="-1", CUDA_VISIBLE_DEVICES="-1",
                          ROCR_VISIBLE_DEVICES="-1", OMP_NUM_THREADS="8", MKL_NUM_THREADS="8")
    src = COSY / "sources/CosyVoice"
    sys.path[:0] = [str(src), str(src / "third_party/Matcha-TTS")]
    import torch
    import numpy as np
    if cpu:
        torch.set_num_threads(8)
    assert torch.cuda.is_available() == (not cpu)
    from cosyvoice.cli.cosyvoice import AutoModel
    modell = COSY / "models/Fun-CosyVoice3-0.5B-2512"
    assert modell.is_dir()
    model = AutoModel(model_dir=str(modell), load_trt=False, load_vllm=False, fp16=False)
    for teil in (model.model.llm, model.model.flow, model.model.hift):
        assert all(p.device.type == ("cpu" if cpu else "cuda") for p in teil.parameters())
    assert model.frontend.speech_tokenizer_session.get_providers() == ["CPUExecutionProvider"]
    prefix = "You are a helpful assistant.<|endofprompt|>"
    model.add_zero_shot_spk(prefix + referenz(), str(WAV), "homi")
    hop = model.model.token_hop_len

    def synthese(text):
        random.seed(7)
        np.random.seed(7)
        torch.manual_seed(7)
        # CosyVoice vergrößert den Abstand im Stream und behält ihn sonst bis zum nächsten Satz.
        model.model.token_hop_len = hop
        with torch.inference_mode():
            for block in model.inference_zero_shot(text, "", "", zero_shot_spk_id="homi",
                                                   stream=stream, text_frontend=False):
                yield block["tts_speech"].detach().cpu().numpy().reshape(-1), model.sample_rate
    messen(name, synthese, None if cpu else torch)


if __name__ == "__main__":
    lokal()
    name = sys.argv[1]
    if name in ("qwen17-g3", "qwen17-korpusref"):
        qwen(name)
    elif name == "piper-e441-B":
        piper()
    elif name in VARIANTEN:
        cosy(name)
    else:
        raise SystemExit("Unbekannte Variante")
