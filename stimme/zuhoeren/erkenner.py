"""Whisper-Erkenner: GPU (PyTorch-ROCm + transformers) und CPU-Rückfall (faster-whisper int8).

Beide bieten dieselbe Schnittstelle: erkenne(audio_16k_float32, sprechdauer_s) -> Ergebnis.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from schutz import Ergebnis, Versuch, mit_schutz

if TYPE_CHECKING:
    import numpy as np

_LOGGER = logging.getLogger(__name__)

RATE = 16000
SPRACHE = "de"
MAX_SEKUNDEN = 30  # Whisper-Fenster; Befehle sind viel kürzer
MAX_NEUE_TOKENS = 128


class Sprachpruefer:
    """Silero-VAD (aus faster-whisper, ONNX auf der CPU): wie lange wird gesprochen?"""

    def __init__(self, schwelle: float = 0.35, min_sprache_ms: int = 120) -> None:
        from faster_whisper.vad import VadOptions, get_speech_timestamps

        self._optionen = VadOptions(threshold=schwelle, min_speech_duration_ms=min_sprache_ms)
        self._zeitstempel = get_speech_timestamps

    def sprechdauer(self, audio: np.ndarray) -> float:
        abschnitte = self._zeitstempel(audio, vad_options=self._optionen, sampling_rate=RATE)
        return sum(a["end"] - a["start"] for a in abschnitte) / RATE


def _kuerzen(audio: np.ndarray) -> np.ndarray:
    return audio[: MAX_SEKUNDEN * RATE]


class GpuErkenner:
    name = "gpu"

    def __init__(self, modell: Path | str, prompt: str, *, device: str = "cuda:0", dtype: str = "fp16") -> None:
        import torch
        from transformers import WhisperForConditionalGeneration, WhisperProcessor

        self._torch = torch
        self._device = device
        self._dtype = {"fp16": torch.float16, "fp32": torch.float32}[dtype]
        self._proc = WhisperProcessor.from_pretrained(str(modell), local_files_only=Path(str(modell)).exists())
        self._model = (
            WhisperForConditionalGeneration.from_pretrained(
                str(modell), torch_dtype=self._dtype, local_files_only=Path(str(modell)).exists()
            )
            .to(device)
            .eval()
        )
        self._setze_prompt(prompt)
        self.geraet = torch.cuda.get_device_name(0) if device.startswith("cuda") else device

    def _setze_prompt(self, prompt: str) -> None:
        self._prompt = prompt
        self._prompt_text = prompt.strip()
        self._prompt_ids = (self._torch.tensor(self._proc.get_prompt_ids(prompt)).to(self._device)
                            if prompt else None)

    def erkenne(self, audio: np.ndarray, sprechdauer_s: float, prompt: str | None = None) -> Ergebnis:
        torch = self._torch
        if prompt is not None and prompt != self._prompt:
            self._setze_prompt(prompt)
        with torch.inference_mode():
            feats = self._proc(_kuerzen(audio), sampling_rate=RATE, return_tensors="pt").input_features
            feats = feats.to(self._device, self._dtype)
            # Encoder nur einmal rechnen; alle Versuche nutzen sein Ergebnis.
            encoder = self._model.model.encoder(feats)

            def dekodiere(v: Versuch) -> str:
                kwargs = dict(
                    encoder_outputs=encoder, language=SPRACHE, task="transcribe", num_beams=v.beam,
                    max_new_tokens=MAX_NEUE_TOKENS,
                )
                if v.mit_prompt and self._prompt_ids is not None:
                    kwargs["prompt_ids"] = self._prompt_ids
                if v.no_repeat:
                    kwargs["no_repeat_ngram_size"] = v.no_repeat
                if v.temperatur > 0:
                    kwargs.update(do_sample=True, temperature=v.temperatur)
                out = self._model.generate(**kwargs)
                text = self._proc.batch_decode(out, skip_special_tokens=True)[0].strip()
                if v.mit_prompt and self._prompt_text and text.startswith(self._prompt_text):
                    text = text[len(self._prompt_text):].strip()
                return text

            return mit_schutz(dekodiere, sprechdauer_s, self._prompt)

    def gpu_speicher_gb(self) -> float:
        return self._torch.cuda.max_memory_reserved() / 2**30 if self._device.startswith("cuda") else 0.0


class CpuErkenner:
    name = "cpu"

    def __init__(self, modell: Path | str, prompt: str, *, threads: int = 8, compute_type: str = "int8") -> None:
        from faster_whisper import WhisperModel

        self._model = WhisperModel(str(modell), device="cpu", compute_type=compute_type, cpu_threads=threads,
                                   local_files_only=Path(str(modell)).exists())
        self._prompt = prompt
        self.geraet = f"CPU {threads} Threads {compute_type}"

    def erkenne(self, audio: np.ndarray, sprechdauer_s: float, prompt: str | None = None) -> Ergebnis:
        audio = _kuerzen(audio)
        if prompt is not None:
            self._prompt = prompt

        def dekodiere(v: Versuch) -> str:
            segs, _ = self._model.transcribe(
                audio, language=SPRACHE, beam_size=v.beam,
                initial_prompt=self._prompt if v.mit_prompt else None,
                no_repeat_ngram_size=v.no_repeat, temperature=v.temperatur,
                vad_filter=False, condition_on_previous_text=False,
            )
            return " ".join(s.text.strip() for s in segs)

        return mit_schutz(dekodiere, sprechdauer_s, self._prompt)
