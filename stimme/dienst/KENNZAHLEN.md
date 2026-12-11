# Homi-Stimme: Kennzahlen (Stand 7./8.12.2026)

Dienst: Qwen3-TTS-12Hz-1.7B-Base, bfloat16, Stimmklon DE 1 plus G3 (PSOLA −2,5 Halbtöne), Wyoming-Port 10210.

## Grafikspeicher (PC 2, RX 7900 XT 20 GB, Leistungszähler pro Prozess)

| | GB |
|---|---|
| Gewichte auf der Platte: Talker 3,68 GB (bf16) und Sprach-Tokenizer 0,65 GB | 4,3 |
| Dienst laut Home-Assistant-Sitzung vor dem G3-Neustart | 6,25 |
| Dienst nach dem G3-Neustart und meinen Probesätzen (längster: 10 s Audio) | 8,36 |
| Ollama gemma4:12b | 9,45 |
| Karte gesamt | 19,50 von 20 |

**Ursache, nach meiner Einschätzung:** Der Speicherpool von PyTorch behält den Spitzenbedarf des längsten bisher erzeugten Satzes und gibt ihn nicht an den Treiber zurück. G3 läuft auf der CPU (Praat) und belegt keinen Grafikspeicher. Der alte Prozess wurde beim Neustart nachweislich beendet. Nach dem Ersetzen lief nur der neue Dienst, ein Modell ist also nicht doppelt geladen. Mit noch längeren Antworten kann der Bedarf weiter steigen, bis zur Grenze von 1024 neuen Tokens pro Satz.

**Gegenmaßnahme, eingespielt am 8.12. um 08:32:** `server.py` gibt nach jeder Antwort den Zwischenspeicher frei (`torch.cuda.empty_cache()`, abschaltbar mit `--no-gpu-cache-freigeben`). Außerdem schreibt er `GPU: Spitze …, reserviert … -> …, belegt …` ins Log. Die Freigabe läuft erst nach dem Audio-Ende, die laufende Antwort wartet also nicht. Auf PC 2 sind alle 28 Tests grün. Sicherung: `server.py.vor-gpu-cache`.

Gemessen nach dem Neustart mit zwei Testanfragen (5,5 und 5,8 s Audio):

| | GB |
|---|---|
| PyTorch belegt (Gewichte und Prompt) | 4,05 |
| PyTorch reserviert, Spitze während einer Antwort | 4,9–5,2 |
| PyTorch reserviert nach der Freigabe | 4,15 |
| Dienst laut Leistungszähler, Ruhe (vorher 8,36) | 6,47 |
| Karte gesamt (vorher 19,65) | 17,76 |

Die Differenz von etwa 2,3 GB zwischen PyTorch (4,15) und Prozess (6,47) ist Grundbedarf von ROCm/HIP, also Kontext und Kernel. Die Freigabe kann sie nicht zurückholen.

## Geschwindigkeit

Zeit bis zum ersten Ton, gemessen per Wyoming direkt am Dienst:

| Satz | PC 2 alt (ohne G3) | PC 2 mit G3 (Abfrage von PC 1) | PC 1 mit G3 (RX 7900 XTX) |
|---|---|---|---|
| „Okay.“ (0,7 s Audio) | 0,75 s | 0,61 s | 0,56 s |
| „Das Licht ist aus.“ (1,8 s) | 1,76 s | 1,37–1,45 s | 1,26 s |
| „Hallo, ich bin Homi!“ (2,0 s) | 1,97 s | 1,62–1,66 s | 1,42 s |
| langer Testsatz (10 s Audio, 3 Sätze) | 2,0 s | 1,47–1,57 s | 1,42 s |
| langer erster Satz allein (≈ 140 Zeichen) | – | – | 6,7 s |

- Echtzeitfaktor (Rechenzeit ÷ Audiodauer) für den langen Testsatz: PC 2 etwa 0,73–0,78, PC 1 etwa 0,70.
- Die G3-Absenkung kostet auf der CPU etwa 3 ms pro Sekunde Audio.
- Die Zeit bis zum ersten Ton hängt fast linear von der Länge des ersten Satzes ab. Siehe Vorschlag in `proben/neu-klon/MORGEN.md`.

## Für eine Mini-PC-Empfehlung

- Gewichte: etwa 4,3 GB.
- Arbeitsspeicher für die Berechnung: etwa 1 GB Spitze pro Antwort bei normalen Sätzen. Mit Freigabe wird er nach jeder Antwort zurückgegeben.
- Grundbedarf ROCm/HIP: etwa 2,3 GB (auf PC 2 gemessen; unter CUDA oder auf anderer Hardware kann er anders ausfallen).
- Planwert: **etwa 6,5 GB Grafikspeicher in Ruhe, 7,5 GB mit Reserve für lange Sätze**, bei einem Echtzeitfaktor von etwa 0,7 bis 0,8 auf einer Karte der Klasse RX 7900 XT/XTX. Für sehr lange Einzelsätze (300 Zeichen) ist die Spitze noch nicht mit Freigabe gemessen.
