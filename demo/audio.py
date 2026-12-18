import asyncio
import io
import wave

import av
from wyoming.asr import Transcribe, Transcript
from wyoming.audio import AudioStart, AudioChunk, AudioStop
from wyoming.client import AsyncTcpClient


def pcm16(daten):
    """Browseraufnahme oder Piper-WAV nach 16 kHz, Mono, signed little endian."""
    pcm = bytearray()
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    with av.open(io.BytesIO(daten)) as quelle:
        for frame in quelle.decode(audio=0):
            for block in resampler.resample(frame):
                pcm.extend(block.to_ndarray().tobytes())
            if len(pcm) > 32000 * 65:
                raise ValueError("Aufnahme zu lang")
        for block in resampler.resample(None):
            pcm.extend(block.to_ndarray().tobytes())
    if not pcm:
        raise ValueError("Keine Audiodaten")
    return bytes(pcm)


def wav(pcm, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "NONE"))
        w.writeframes(pcm)
    return buf.getvalue()


class Stimme:
    def __init__(self, pfad):
        from piper_tts import PiperVoice
        self.piper = PiperVoice.load(pfad, use_cuda=False)

    def sprechen(self, text):
        for chunk in self.piper.synthesize(text):
            yield wav(chunk.audio_int16_bytes, chunk.sample_rate)

    def beispiel(self, text):
        # Kurzer Nachlauf für das Ende der Äußerung in der Assist-Pipeline.
        return b"".join(pcm16(block) for block in self.sprechen(text)) + bytes(32000)


async def wyoming(host, port, pcm):
    async with AsyncTcpClient(host, port) as client:
        await client.write_event(Transcribe(language="de").event())
        await client.write_event(AudioStart(16000, 2, 1).event())
        for i in range(0, len(pcm), 3200):
            await client.write_event(AudioChunk(16000, 2, 1, pcm[i:i+3200]).event())
        await client.write_event(AudioStop().event())
        e = await client.read_event()
        if not e or not Transcript.is_type(e.type):
            raise RuntimeError("Kein Transkript")
        return Transcript.from_event(e).text.strip()


class Erkennung:
    def __init__(self, optionen):
        self.host = optionen.host
        self.port = optionen.port
        self.modell = None
        if optionen.faster_whisper:
            from faster_whisper import WhisperModel
            self.modell = WhisperModel(str(optionen.faster_whisper), device="cpu",
                                       compute_type="int8", local_files_only=True)

    def erkennen(self, pcm):
        if not self.modell:
            return asyncio.run(asyncio.wait_for(wyoming(self.host, self.port, pcm), 60))
        segmente, _ = self.modell.transcribe(io.BytesIO(wav(pcm)), language="de", vad_filter=True)
        return " ".join(s.text.strip() for s in segmente)
