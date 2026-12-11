# Messung der Homi-Stimme

Gemessen am 6. Dezember 2026 unter Windows mit der AMD Radeon RX 7900 XTX (`cuda:0`) und PyTorch `2.9.1+rocm7.2.1`. Qwen3-TTS-12Hz-1.7B-Base mit Referenz DE 1, Seed 7 je Satz.
Jeder Datentyp lief in einem eigenen Prozess mit einem kurzen Aufwärmsatz. Danach wurden pro Datentyp vier neue Sätze ähnlicher Längenprofile je einmal erzeugt.
MIOpen war für beide Datentypen bereits beim Modellladen über `torch.backends.cudnn.enabled = False` deaktiviert.
Im Benchmark endet die Messung der Synthesezeit, sobald die Samples des ganzen Satzes vorliegen.
Der Echtzeitfaktor (RTF) ist die Synthesezeit geteilt durch die Audiodauer.

## Start und Aufwärmen

| dtype | MIOpen an/aus | Modell und Prompt (s) | Aufwärmsatz (s) | Befund |
|---|---|---:|---:|---|
| bfloat16 | aus | 13,51 | 3,52 | OK |
| float32 | aus | 11,58 | 4,34 | OK |

## Messsätze

| dtype | MIOpen an/aus | Satz | Erstes Audio (s) | Audiodauer (s) | RTF | RMS (dBFS) | Befund |
|---|---|---|---:|---:|---:|---:|---|
| bfloat16 | aus | kurz | 1,98 | 1,84 | 1,08 | -29,09 | OK |
| bfloat16 | aus | mittel-1 | 3,37 | 3,20 | 1,05 | -23,70 | OK |
| bfloat16 | aus | mittel-2 | 4,37 | 4,16 | 1,05 | -23,18 | OK |
| bfloat16 | aus | lang | 7,76 | 7,36 | 1,05 | -22,39 | OK |
| float32 | aus | kurz | 1,85 | 1,36 | 1,36 | -27,07 | OK |
| float32 | aus | mittel-1 | 4,40 | 3,20 | 1,38 | -23,98 | OK |
| float32 | aus | mittel-2 | 4,99 | 4,00 | 1,25 | -23,16 | OK |
| float32 | aus | lang | 8,72 | 8,08 | 1,08 | -24,34 | OK |

Die Signalprüfung verwendet RMS ohne Gleichanteil für Stille sowie Clipping, Nulldurchgänge und spektrale Flachheit als Hinweise auf Signalfehler. „OK“ bezeichnet das Ergebnis dieser Prüfung.

## Empfehlung

**bfloat16 mit MIOpen aus** bleibt die Empfehlung für den Server. In diesem Durchlauf hatte es den niedrigeren Median-RTF. Die Datentypen wurden an verschiedenen Sätzen gemessen.

- `bfloat16`: Median-RTF 1,05
- `float32`: Median-RTF 1,30

MIOpen sucht und kompiliert Kernel für neue Faltungsgrößen. Im früheren Lauf mit MIOpen an brauchte `bfloat16` für die damaligen Sätze 36,57 bis 73,03 s. Im aktuellen Lauf mit neuen Texten sind es 1,98 bis 7,76 s.

## Verwendete Texte

- **Aufwärmen** „Hallo, hier ist Homi.“
- **bfloat16, kurz** „Die Küche ist dunkel.“
- **bfloat16, mittel-1** „Ich habe den Wecker für morgen auf sieben Uhr gestellt.“
- **bfloat16, mittel-2** „Im Arbeitszimmer sind es jetzt angenehme zweiundzwanzig Grad.“
- **bfloat16, lang** „Wenn du heute Abend nach Hause kommst, leuchtet die Lampe im Eingangsbereich, und der Saugroboter wartet wieder an seiner Ladestation.“
- **float32, kurz** „Die Tür ist verriegelt.“
- **float32, mittel-1** „Der Timer für den Tee klingelt in genau fünf Minuten.“
- **float32, mittel-2** „Die Balkontür ist noch offen und draußen wird es langsam kühl.“
- **float32, lang** „Ich habe die Stehlampe neben dem Sofa gedimmt, die Steckdose am Fenster ausgeschaltet und für morgen früh den ersten Wecker eingeschaltet.“

## Lokaler Wyoming-Test

`test_client.py` prüfte `Describe`, `Synthesize` und Streaming am frisch gestarteten Server auf `tcp://127.0.0.1:10210` mit `bfloat16` und MIOpen aus. Der Server meldete nach 16,81 s Bereitschaft, davon entfielen 3,39 s auf den Aufwärmsatz. Beide WAVs enthalten Mono-PCM mit 24 kHz und 16 Bit.

| Anfrage | Bis zum ersten AudioChunk (s) | Gesamtzeit (s) | Audio (s) | WAV |
|---|---:|---:|---:|---|
| Synthesize | 3,51 | 5,53 | 5,52 | `proben/wyoming-synthesize.wav` |
| Streaming | 2,56 | 5,64 | 5,84 | `proben/wyoming-streaming.wav` |

Jede Anfrage enthielt zwei eigene, zuvor vom Server noch nicht erzeugte Sätze. Beim Streaming kam der erste AudioChunk vor `SynthesizeStop`. Laut Serverlog wurden insgesamt vier Sätze erzeugt, einschließlich des erst beim Stop abgeschlossenen Satzes. Die zusätzlich gesendete `Synthesize`-Kompatibilitätsanfrage löste keine Synthese aus. Nach dem Test wurde der Server beendet und der geschlossene Loopback-Port überprüft.
