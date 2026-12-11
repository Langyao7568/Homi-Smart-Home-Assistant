"""Zeit bis zum ersten Ton per Wyoming-Synthesize; speichert die WAVs zum Anhören der Naht.

Aufruf: python satzteilung_mess.py <uri> <ausgabeordner> <kennung>
"""
import asyncio
import sys
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "dienst" / "vendor"))
from wyoming.audio import AudioChunk, AudioStop  # noqa: E402
from wyoming.client import AsyncClient  # noqa: E402
from wyoming.tts import Synthesize, SynthesizeVoice  # noqa: E402

SAETZE = [
    "Morgen wird es in Berlin überwiegend bewölkt bei Höchstwerten um vier Grad, am Nachmittag kann es leicht regnen.",
    "Im Wohnzimmer sind es gerade einundzwanzig Grad, die Heizung läuft aber trotzdem noch auf mittlerer Stufe weiter.",
    "Okay, ich habe den Staubsauger gestartet, er fängt in der Küche an und braucht etwa eine halbe Stunde.",
    "Das Licht im Wohnzimmer ist jetzt aus.",
]


async def one(uri: str, text: str, out: Path) -> tuple[float, float, float]:
    client = AsyncClient.from_uri(uri)
    await client.connect()
    start = time.perf_counter()
    await client.write_event(Synthesize(text=text, voice=SynthesizeVoice(name="homi-de1", language="de")).event())
    first, frames, rate = None, bytearray(), 24000
    while True:
        event = await client.read_event()
        if AudioChunk.is_type(event.type):
            chunk = AudioChunk.from_event(event)
            rate = chunk.rate
            if first is None:
                first = time.perf_counter() - start
            frames.extend(chunk.audio)
        elif AudioStop.is_type(event.type):
            break
    total = time.perf_counter() - start
    await client.disconnect()
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate), w.writeframes(bytes(frames))
    return first, total, len(frames) / 2 / rate


async def main():
    uri, ordner, kennung = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    ordner.mkdir(parents=True, exist_ok=True)
    for i, text in enumerate(SAETZE):
        first, total, dauer = await one(uri, text, ordner / f"{kennung}-satz{i}.wav")
        print(f"{kennung}\tsatz{i}\t{len(text)}\t{first:.2f}\t{total:.2f}\t{dauer:.2f}", flush=True)


asyncio.run(main())
