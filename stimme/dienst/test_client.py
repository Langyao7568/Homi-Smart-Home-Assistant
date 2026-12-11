"""Wyoming-Integrationstest für Homi-Stimme."""

import argparse
import asyncio
import sys
import time
import wave
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SERVICE_DIR / "vendor"))

from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncClient
from wyoming.error import Error
from wyoming.event import Event
from wyoming.info import Describe, Info
from wyoming.tts import (
    Synthesize,
    SynthesizeChunk,
    SynthesizeStart,
    SynthesizeStop,
    SynthesizeStopped,
    SynthesizeVoice,
)

VOICE = SynthesizeVoice(name="homi-de1", language="de")
SYNTHESIZE_TEXT = "Das Fenster im Gästezimmer ist jetzt geschlossen. Die Heizung läuft dort weiter."
STREAM_PREFIX = "Im Flur ist die Leselampe jetzt an. Möchtest du "
STREAM_REMAINDER = "die Beleuchtung an der Treppe auch einschalten"


async def read_event(client: AsyncClient, phase: str) -> Event:
    try:
        event = await client.read_event()
    except TimeoutError as error:
        raise RuntimeError(f"{phase}: Zeitlimit beim Warten auf den Server.") from error

    if event is None:
        raise RuntimeError(f"{phase}: Der Server hat die Verbindung beendet.")
    if Error.is_type(event.type):
        raise RuntimeError(f"{phase}: {Error.from_event(event).text}")
    return event


async def check_description(client: AsyncClient) -> None:
    await client.write_event(Describe().event())
    event = await read_event(client, "Describe")
    if not Info.is_type(event.type):
        raise RuntimeError(f"Describe: Info erwartet, {event.type} empfangen.")

    program = next(
        (program for program in Info.from_event(event).tts if program.name == "homi-stimme"),
        None,
    )
    if program is None or not program.installed or not program.supports_synthesize_streaming:
        raise RuntimeError("Describe: Installiertes Programm homi-stimme mit Streaming erwartet.")
    if not any(
        voice.name == VOICE.name and voice.installed and VOICE.language in voice.languages
        for voice in program.voices
    ):
        raise RuntimeError("Describe: Installierte Stimme homi-de1 für de erwartet.")
    print("Describe: homi-stimme, homi-de1 (de), Streaming verfügbar.")


async def send_chunks(client: AsyncClient, text: str) -> None:
    chunk_size = 7
    for offset in range(0, len(text), chunk_size):
        chunk = text[offset : offset + chunk_size]
        await client.write_event(SynthesizeChunk(text=chunk).event())


async def synthesize(
    client: AsyncClient, output: Path, *, streaming: bool
) -> tuple[float, float, float]:
    mode = "Streaming" if streaming else "Synthesize"
    started_at = time.perf_counter()
    if streaming:
        await client.write_event(SynthesizeStart(voice=VOICE).event())
        await send_chunks(client, STREAM_PREFIX)
    else:
        await client.write_event(Synthesize(text=SYNTHESIZE_TEXT, voice=VOICE).event())

    audio_start = None
    first_audio = None
    audio_stopped = False
    frames = bytearray()
    while True:
        phase = mode
        if streaming and first_audio is None:
            phase = f"{mode}, erstes Audio vor SynthesizeStop"
        event = await read_event(client, phase)
        if AudioStart.is_type(event.type):
            if audio_start is not None:
                raise RuntimeError(f"{mode}: AudioStart wurde mehrfach empfangen.")
            audio_start = AudioStart.from_event(event)
            if audio_start.rate <= 0 or audio_start.width != 2 or audio_start.channels != 1:
                raise RuntimeError(f"{mode}: Mono-PCM mit 16 Bit erwartet.")
        elif AudioChunk.is_type(event.type):
            if audio_start is None or audio_stopped:
                raise RuntimeError(f"{mode}: AudioChunk außerhalb des Audiostreams.")
            chunk = AudioChunk.from_event(event)
            if (chunk.rate, chunk.width, chunk.channels) != (
                audio_start.rate,
                audio_start.width,
                audio_start.channels,
            ):
                raise RuntimeError(f"{mode}: Das Audioformat hat sich geändert.")
            if not chunk.audio or len(chunk.audio) % (chunk.width * chunk.channels):
                raise RuntimeError(f"{mode}: Leerer oder unvollständiger AudioChunk.")
            frames.extend(chunk.audio)
            if first_audio is None:
                first_audio = time.perf_counter() - started_at
                if streaming:
                    await send_chunks(client, STREAM_REMAINDER)
                    # Home Assistant sends the full text again for older servers.
                    await client.write_event(
                        Synthesize(text=STREAM_PREFIX + STREAM_REMAINDER, voice=VOICE).event()
                    )
                    await client.write_event(SynthesizeStop().event())
        elif AudioStop.is_type(event.type):
            if audio_stopped or first_audio is None:
                raise RuntimeError(f"{mode}: AudioStop in falscher Reihenfolge.")
            audio_stopped = True
            if not streaming:
                break
        elif SynthesizeStopped.is_type(event.type) and streaming and audio_stopped:
            break
        else:
            raise RuntimeError(f"{mode}: Unerwartetes Ereignis {event.type}.")

    elapsed = time.perf_counter() - started_at
    if audio_start is None or first_audio is None or not any(frames):
        raise RuntimeError(f"{mode}: Keine Audiodaten mit Signal empfangen.")
    output.parent.mkdir(exist_ok=True)
    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(audio_start.channels)
        wav.setsampwidth(audio_start.width)
        wav.setframerate(audio_start.rate)
        wav.writeframes(frames)
    seconds = len(frames) / (audio_start.rate * audio_start.width * audio_start.channels)
    return first_audio, elapsed, seconds


def check_wav_sample_rates(synthesize_wav: Path, streaming_wav: Path) -> None:
    with wave.open(str(synthesize_wav), "rb") as batch, wave.open(str(streaming_wav), "rb") as stream:
        if batch.getframerate() != stream.getframerate():
            raise RuntimeError("Die Samplerate weicht zwischen Einzelanfrage und Streaming ab.")
        print(f"WAV-Abgleich: Beide Ausgaben haben {batch.getframerate()} Hz.")


async def run(uri: str, timeout: float) -> None:
    timeouts = {"connect_timeout": 10.0, "read_timeout": timeout}
    async with AsyncClient.from_uri(uri, **timeouts) as client:
        await check_description(client)

    results = []
    for mode, name, streaming in (
        ("Synthesize", "wyoming-synthesize.wav", False),
        ("Streaming", "wyoming-streaming.wav", True),
    ):
        output = SERVICE_DIR / "proben" / name
        async with AsyncClient.from_uri(uri, **timeouts) as client:
            timings = await synthesize(client, output, streaming=streaming)
        results.append((mode, timings, output))
        print(f"{mode}: {output.relative_to(SERVICE_DIR)} geschrieben.")

    check_wav_sample_rates(*(output for _, _, output in results))
    print()
    print("| Anfrage | Bis zum ersten AudioChunk (s) | Gesamtzeit (s) | Audio (s) | WAV |")
    print("| --- | ---: | ---: | ---: | --- |")
    for mode, timings, output in results:
        values = " | ".join(f"{value:.2f}".replace(".", ",") for value in timings)
        print(f"| {mode} | {values} | {output.name} |")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uri", default="tcp://127.0.0.1:10210")
    parser.add_argument("--timeout", type=float, default=180, help="Sekunden je Ereignis")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout muss positiv sein")

    try:
        asyncio.run(run(args.uri, args.timeout))
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"Wyoming-Test fehlgeschlagen: {error}\n")


if __name__ == "__main__":
    main()
