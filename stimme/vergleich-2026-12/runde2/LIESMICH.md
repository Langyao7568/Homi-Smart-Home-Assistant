# Homi · Deutsche Hörproben, Runde 2

PC 1, 17.12.2026 · Nachmessung am 18.12.2026 · Windows 11 · Ryzen 9 9950X3D · Radeon RX 7900 XTX

**[Nachtrag Pocket TTS](#pocket-tts) · 18.12.2026.** Im [Blindordner](blind/) liegen jetzt **vier Fassungen pro Satz**, insgesamt 60 WAVs. Die Angaben zu drei Fassungen, gesperrtem Zugang und den alten Wiederholungsbefehlen weiter unten stammen aus der ersten Auswertung. Für die aktuellen Dateien gilt [Nachtrag prüfen](#nachtrag-prüfen).

**Ergebnis der Nachmessung.** Beide Stimmen liefern bei „Wirklich?“ jetzt 0,8 s Audio mit dem richtigen Wort. Bei „Die Tür ist zu.“ und „Die Tür ist zu?“ bleiben bei beiden Referenzen Fehler oder zusätzliche Wörter im Transkript. Für verlässliche kurze Assistenzantworten reicht der Schutz in diesem Test nicht aus. [Transkripte im Vergleich](#kurze-antworten-mit-laci) · [Verzögerung beim Streaming](#streaming-und-threadzahl)

## Blind hören

Im [Blindordner](blind/) liegen je drei Dateien für dieselbe [Satznummer](saetze.txt). Am besten bei `satz00` anfangen und die drei Fassungen direkt hintereinander hören. In [bewertung.csv](blind/bewertung.csv) je Datei Natürlichkeit, Ähnlichkeit mit Homi und Betonung von 1 bis 5 eintragen (5 ist die höchste Bewertung). Die letzte Spalte ist für Fehler frei. Die [Auflösung](aufloesung.csv) erst danach öffnen. Es gibt keine vorgegebenen Bewertungen.

Der Vergleich umfasst die Betriebsvariante Piper B, ZONOS3 mit LACI auf CPU mit 0966 und Qwen mit 0966. Pocket fehlt wegen der Zugriffssperre. Die 45 Kopien haben zufällige, einmalige Vierbuchstabencodes, dieselbe Abtastrate (44.100 Hz, bei Bedarf soxr HQ) und denselben RMS-Pegel über die ganze Datei (−23,0 dBFS, einschließlich Pausen). Keine Dynamikkompression, kein Clipping. Die Dateinamen sind unabhängig pro Satz. Die [Originale](proben/) bleiben für die Auswertung unverändert.

Für den Blindtest ersetzt `zonos3-laci` die 15 Z1-Proben. Maßstab war der mittlere Whisper-Treffer mit derselben Referenz 0966 über alle 15 Sätze (0,720 → 0,780). Die fünf beanstandeten Sätze steigen von 0,317 auf 0,505. Der Gewinn hängt stark an Satz 14. Für Satz 5–13 allein sinkt der Mittelwert von 0,697 auf 0,672. Alle Codes bleiben gleich, die 30 Piper- und Qwen-Kopien sind bytegleich. Die neu geschriebene Bewertungsvorlage ist daher inhaltlich unverändert und leer.

## Kurze Antworten mit LACI

Whisper-Transkripte aus [ergebnisse.tsv](ergebnisse.tsv), jeweils mit derselben Referenz vor und nach der Umstellung. Z1 ist `zonos3-cpu`, Z3 ist `zonos3-ref2`. Der Wortvergleich ignoriert Satzzeichen. Ob eine Frage wie eine Frage klingt, muss der Hörtest zeigen.

| Satz und Solltext | Z1 · 0966 | zonos3-laci · 0966 |
|---|---|---|
| 5 · Die Tür ist zu. | Ich tue es zu. Ich tue es zu. | Ich höre es so. Anni-Ti. |
| 6 · Die Tür ist zu? | Die Tür ist zu, als bei den Sittern. | Die Tür ist zu? Ach, sie macht ja... |
| 9 · Der Ofen ist noch nicht aus. | Der Ofen ist noch nicht aus. Hier ist dein Tanz. | Der Ofen ist noch nicht aus. Gift-Time. |
| 10 · Rot oder blau? | Für zwei Jahre, was denn zeige? | Für zwei Jahre war es dann Zeit. |
| 14 · Wirklich? | Bis dahin, die im Zinschen, ISK. | Wirklich. |

| Satz und Solltext | Z3 · 1376 | zonos3-laci-ref2 · 1376 |
|---|---|---|
| 5 · Die Tür ist zu. | Die Tür ist zu. Anich, Lenti, ich ziehe. | Die Tür ist so. Anni-Sie. |
| 6 · Die Tür ist zu? | Die Tür ist zu. Ein T, ein T, ein T, ein T, ein T. Ein T, ein T. | Die Tür ist zu, ein Tee. |
| 9 · Der Ofen ist noch nicht aus. | Der Ofen ist noch nicht aus. Ich. Ein. Ein. Teen. | Der Ofen ist noch nicht aus. |
| 10 · Rot oder blau? | Rot oder blau? Anni fandst, I'd stake in keine Tsi-Bips. | Rot oder Blau? |
| 14 · Wirklich? | täglich | Wirklich. |

Mit 1376 steigt der Treffer über alle 15 Sätze von 0,768 auf 0,916, bei den fünf gezeigten von 0,436 auf 0,880. Nur Satz 14 hat höchstens zwei Wörter. Beide Serverprotokolle melden dort `end=short_text`, jeweils 12 Frames statt der alten 3,533 s (0966) bzw. 1,133 s (1376). Bei Satz 10 mit 1376 endet LACI mit `text_done`, bei allen übrigen Messungen mit `eos`. Alle 30 Messungen melden `attempts=0`. LACI hat also keinen erneuten Versuch ausgelöst, auch bei den verbliebenen Abweichungen. Die Protokolle stehen lokal in `.laufzeit/zonos3-laci*.log`, jeweils mit dem Aufwärmsatz zuerst.

## Messwerte

[ergebnisse.tsv](ergebnisse.tsv) enthält 120 reguläre Messungen und einen separaten Vier-Thread-Versuch, einschließlich Transkripten und SHA-256 der WAVs. Die ersten 91 Datenzeilen sind unverändert. Sämtliche Zeitangaben in der Tabelle sind Sekunden. Δ12 bezeichnet den Zeitabstand der ersten beiden nicht leeren Audioblöcke. Bei nur einem Block bleibt Δ12 in der TSV leer und entfällt im Mittel. Die letzte Spalte zählt Sätze, die ab Block 1 ohne Unterbrechung spielbar gewesen wären. Striche kennzeichnen fehlende oder nicht anwendbare Werte.

| Variante | Satz | n | Erstes Audio | Δ12 | Gesamt | Audio | RTF | RAM MiB | VRAM MiB | F0 Hz | Whisper | Lückenlos ab Block 1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| piper-paket | 0–4 | 5 | 0,079 | – | 0,079 | 4,723 | 0,017 | 257,2 | – | 322,7 | 0,909 | – |
| piper-paket | 5–14 | 10 | 0,036 | – | 0,036 | 2,047 | 0,018 | 317,1 | – | 328,8 | 0,983 | – |
| piper-B | 0–4 | 5 | 0,077 | – | 0,077 | 4,635 | 0,017 | 244,8 | – | 323,4 | 0,909 | – |
| piper-B | 5–14 | 10 | 0,036 | – | 0,036 | 1,954 | 0,019 | 281,4 | – | 338,6 | 0,983 | – |
| piper-04-08 | 0–4 | 5 | 0,082 | – | 0,082 | 4,767 | 0,017 | 253,0 | – | 323,5 | 0,909 | – |
| piper-04-08 | 5–14 | 10 | 0,037 | – | 0,037 | 2,021 | 0,019 | 316,1 | – | 339,5 | 0,958 | – |
| qwen17-korpusref | 0–4 | 5 | 4,977 | – | 4,977 | 4,448 | 1,129 | – | 5620,4 | 310,6 | 0,931 | – |
| qwen17-korpusref | 5–14 | 10 | 2,388 | – | 2,388 | 1,928 | 1,242 | 1650,5 | 5165,2 | 309,1 | 0,983 | – |
| zonos3-cpu | 0–4 | 5 | 0,103 | 0,078 | 0,968 | 4,240 | 0,231 | 1477,6 | – | 264,7 | 0,906 | 0 |
| zonos3-cpu | 5–14 | 10 | 0,086 | 0,079 | 0,663 | 2,627 | 0,254 | 1484,5 | – | 271,1 | 0,627 | 0 |
| zonos3-ref2 | 0–4 | 5 | 0,101 | 0,081 | 1,017 | 4,467 | 0,233 | 1477,5 | – | 265,6 | 0,931 | 0 |
| zonos3-ref2 | 5–14 | 10 | 0,085 | 0,085 | 0,767 | 3,107 | 0,256 | 1483,5 | – | 277,5 | 0,687 | 0 |
| zonos3-cpu-4t | 3 | 1 | 0,170 | 0,109 | 1,739 | 5,267 | 0,330 | 1481,9 | – | 250,9 | 1,000 | 0 |
| zonos3-laci | 0–4 | 5 | 0,427 | 0,155 | 0,921 | 4,053 | 0,231 | 1495,3 | – | 266,6 | 0,931 | 5 |
| zonos3-laci | 5–14 | 10 | 0,341 | 0,149 | 0,593 | 2,187 | 0,282 | 1501,8 | – | 276,1 | 0,705 | 7 |
| zonos3-laci-ref2 | 0–4 | 5 | 0,396 | 0,179 | 0,966 | 4,467 | 0,221 | 1492,9 | – | 265,5 | 0,931 | 5 |
| zonos3-laci-ref2 | 5–14 | 10 | 0,299 | 0,153 | 0,582 | 2,253 | 0,269 | 1498,9 | – | 286,3 | 0,909 | 8 |

Alle Messspalten sind arithmetische Mittel pro Gruppe. Die F0-Spalte mittelt die Tonhöhenmediane, die Speicherspalten die Spitzen je Satz. RTF = Gesamtzeit / Audiodauer pro Satz. Bei RTF unter 1 ist die Synthese schneller als die Wiedergabedauer. Die beiden Satzgruppen haben unterschiedliche Längen. Die fünf Qwen-Dateien für Satz 0–4 sind bytegleiche Kopien mit den ursprünglichen Zeit- und VRAM-Werten aus Runde 1. Damals wurde kein RAM gemessen. Auswertung und Prüfsummen beziehen sich auf die Kopien.

### Streaming und Threadzahl

**Ja, LACI verzögert das erste Audio mit `stream_decode=prefix`.** In allen 30 Paaren kam der erste nicht leere PCM-Block später. Gemessen ist der Empfang beim Client. Führende Stille und Audiohardware sind für den tatsächlichen ersten hörbaren Laut gesondert zu berücksichtigen. Nach [Zyphras OpenAPI](https://github.com/Zyphra/ZONOS3-Mini/blob/77a3bafdeb2eb2b99d1c15d2bf3339b6062bfc74/servers/api/openapi.json) gibt LACI Daten erst frei, wenn es diese bei einer Korrektur behalten kann. Der Kurztextmodus wartet auf den Schnitt.

| Referenz | Erster Block alt | Mit LACI | Differenz | Zusatzpuffer mit LACI | Lückenloser Start alt → neu | Ohne Zusatzpuffer neu |
|---|---:|---:|---:|---:|---:|---:|
| 0966 | 91,9 ms | 370,0 ms | +278,0 ms | 15,1 ms | 137,3 → 385,1 ms | 12/15 |
| 1376 | 90,2 ms | 331,1 ms | +240,9 ms | 11,7 ms | 140,8 → 342,7 ms | 13/15 |

Mittel über je 15 Sätze, vor dem Runden berechnet. Der lückenlose Start ergibt sich aus dem Zeitpunkt des ersten Blocks und dem individuell nötigen Zusatzpuffer. Die größeren ersten Blöcke reichen öfter direkt zum Abspielen, gleichen die Verzögerung aber im Mittel nicht aus.

**Wann setzt der Ton ein?** Als Näherung addiert `pruefen` zum lückenlosen Start die Zeit bis zum Beginn des ersten 10-ms-Fensters mit mindestens −40 dBFS RMS im Original-WAV. Die Fenster überlappen sich nicht. Bei 0966 verschiebt sich der mittlere Einsatz von 387,9 auf 629,8 ms, bei 1376 von 394,8 auf 597,4 ms. Auch nach diesem Kriterium setzt der Ton in allen 30 Paaren später ein. Die Schwelle ist eine Auswertungshilfe, keine Hörmessung.

- **0966 mit LACI.** Erster Block nach 196,6–735,6 ms. Δ12 bei 13 Sätzen 71,8–238,1 ms. Satz 10 und 14 kamen jeweils als ein Block. Nur Satz 5, 6 und 13 brauchten 38,5 / 39,8 / 148,3 ms Zusatzpuffer.
- **1376 mit LACI.** Erster Block nach 198,9–521,9 ms. Δ12 bei 14 Sätzen 75,0–249,5 ms. Nur Satz 14 kam als ein Block. Satz 5 und 13 brauchten 41,7 / 133,6 ms Zusatzpuffer.
- **Kontrolle des Backbone-Wechsels.** Separater Zeitvergleich auf demselben `backbone-ptq-edit.gguf` mit geladenen deutschen Heads, `laci=false` und `short_text=off`. Die 30 Kontroll-WAVs waren bytegleich mit den ursprünglichen Z1/Z3-WAVs. Das erste Audio kam im Mittel nach 79,7 bzw. 89,5 ms. Auch ohne den Spezialfall Satz 14 stieg die Zeit mit LACI von 80,6 auf 372,9 ms bzw. von 90,6 auf 331,4 ms. Die Kontrollzeiten stehen separat für [0966](messdaten/kontrolle-zonos3-cpu.json) und [1376](messdaten/kontrolle-zonos3-ref2.json) in den lokalen Rohdaten. Je ein Lauf, keine Streuungsschätzung.

**Ursprüngliche Läufe und Berechnung**

- **Z1, acht Threads.** Der erste Block kam nach 74,7–121,6 ms und enthielt 1.470 Samples (33,3 ms). Block 2 kam 73,3–84,7 ms später. Bei sofortigem Start fehlten 39,9–51,4 ms. Alle 15 Sätze hätten eine Lücke gehabt. In diesen Läufen hätte Warten bis Block 2 genügt.
- **Z3, acht Threads.** Der erste Block enthielt ebenfalls 33,3 ms. Der zweite folgte 77,2–102,3 ms später. Auch hier hätten alle 15 Sätze bei sofortigem Start eine Lücke gehabt. Die notwendige zusätzliche Anlaufzeit lag bei 43,9–69,0 ms.
- **Z1, Satz 3.** Mit acht Threads kamen erstes Audio und vollständige Ausgabe nach 0,110 und 1,170 s (RTF 0,222). Mit vier Threads waren es 0,170 und 1,739 s (RTF 0,330). Die beiden WAVs sind bytegleich und dauern jeweils 5,267 s. Die zusätzliche Anlaufzeit für lückenlose Wiedergabe betrug 47,8 bzw. 75,6 ms.
- **Berechnung.** Ab jedem Empfangszeitpunkt wird die Dauer aller zuvor erhaltenen Samples von der seit dem ersten Block verstrichenen Zeit abgezogen. Das größte positive Defizit ist `zusatzpuffer_s`. Bei null wäre die Wiedergabe rechnerisch lückenlos. Die Prüfung umfasst jeden Block. Sie simuliert keine Hardwarelatenz. Die WAVs enthalten keine künstlichen Wartepausen. Zeitpunkte und Samplezahlen jedes Blocks stehen in den lokalen [Rohdaten](messdaten/).

### Referenzen und Varianten

- **LACI mit 0966 und 1376.** Gleiche Texte, Referenzen, CPU- und Streaming-Einstellungen wie Z1/Z3. Für die Pausen-Tokens dient die PTQ-Fassung mit erweitertem Vokabular `gguf/backbone-ptq-edit.gguf`. Kein Edit-Aufruf, kein Adapter. Server zusätzlich mit `--laci-heads de=z/assets/laci_heads/zonos3_mini_heads_de.json`, Anfrage zusätzlich mit `"laci": true` und `"short_text": "auto"`. Vor beiden Serien bestätigte `/v2/capabilities` die Sprache `de` für LACI und die vier Marker U+E003 bis U+E006.

- **0966.wav** · 6,80 s · F0-Median 262,2 Hz · Korpus-Whisper 1,000. „Hersteller sollten verpflichtet werden, für Geräte, die am Internet hängen, jahrelang Sicherheitsupdates bereitzustellen.“ Beide Referenzen stammen aus `..\..\leicht\korpus\wav`.
- **1376.wav** · 5,60 s · F0-Median 311,2 Hz · Korpus-Whisper 1,000. „Halten Sie sich bitte mit Ihrer Systemkritik zurück, zumindest Ihr Gegenüber!“ ist die Fassung in `whisper.tsv`. Die Aufforderung steht in `erzeugt.tsv` mit Schlusspunkt und „ihr gegenüber.“ Die Auswahl als Ausruf folgt der Whisper-Interpunktion. Kein gemeinsames Wort mit den 15 Testsätzen nach Normalisierung wie in Runde 1. Bei Auswahl allein nach Frage- oder Ausrufezeichen in `erzeugt.tsv` erfüllt kein Clip alle Kriterien. Ein Vorlauf mit 1279 wurde durch 1376 ersetzt.
- **Z1 und Z3.** Offizieller ggml-Server auf CPU mit PTQ-Backbone, Decoder `keep2_plain` und dem nativen MECT-B2-Sprecherencoder. Referenz aus 24 kHz mit soxr HQ auf 44,1 kHz umgerechnet und über `spk-encoder-cli` als 192-dimensionales Embedding vorbereitet. Z1 nutzt 0966, Z3 nutzt 1376. Der Encoder braucht keinen Referenztext. Über den lokalen Endpunkt `/v2/generate` mit Sprache `de`, Seed 7, `speaker_mode=embedding`, `stream=true`, `stream_decode=prefix`, `text_normalization=false` und sonstigen Sampling-Vorgaben des Modells. Ausgabe 44,1 kHz. Ein Slot, eine Decoder-Spur. Da die Rechenpools parallel aktiv sein können, bekommen Backbone und Decoder je vier ggml-Threads, im Zusatztest je zwei. Verwaltungs- und Mess-Threads zählen nicht dazu. Die Threadzahl auf PC 1 ist nur eine Näherung für einen Mini-PC.
- **A1 bis A3.** `..\..\leicht\paket-e441\de_DE-homi-medium.onnx`, CPU-Provider mit acht Intra-Op-Threads und einem Inter-Op-Thread, 22.050 Hz, `length_scale=1.0`. Die Wertepaare für `noise_scale` und `noise_w_scale` sind (0,667 / 0,8) für `piper-paket`, (0,4 / 0,5) für `piper-B` und (0,4 / 0,8) für `piper-04-08`. Kein Referenzclip zur Laufzeit. Piper hat hier keinen gesetzten Zufallsseed.
- **Qwen.** `VoiceEngine` aus `..\..\dienst\server.py` ohne Start des Dienstes, Qwen3-TTS-12Hz-1.7B-Base, Referenz 0966 mit Text, Deutsch, Seed 7, ROCm, bfloat16, SDPA, MIOpen deaktiviert, keine nachträgliche Tonhöhenänderung, 24 kHz. Nur Satz 5–14 neu synthetisiert.

## Messweise

Die [Skripte](skripte/) verwenden Konstanten, Referenztext und Wortnormalisierung aus Runde 1. Die Varianten laufen nacheinander in getrennten Prozessen. Vor jeder Serie einmal „Hallo, hier ist Homi.“ Modellstart, Referenzaufbereitung, Aufwärmen, Dateischreiben und Analyse sind aus der Zeitmessung ausgeschlossen. Ein Durchlauf je Satz, keine Streuungsschätzung.

`perf_counter` misst ab Syntheseaufruf bis einschließlich Zusammenfügen im CPU-Speicher. Bei ZONOS3 sind lokale HTTP-Übertragung und Entgegennahme der vollständigen Float32-Blöcke enthalten. Piper und Qwen zählen wie in Runde 1 als eine Gesamtausgabe pro Zeile. Dort gilt erstes Audio = Gesamtzeit. Bei Qwen wird die GPU vorher und nachher synchronisiert. Die VRAM-Spitze ist `torch.cuda.max_memory_reserved()` nach Rücksetzen der Spitzenzähler pro Satz einschließlich der Modellreservierung. RAM ist das Maximum der mit psutil abgetasteten Working Sets in MiB (vorher, nachher und etwa alle 5 ms, bei ZONOS3 Summe aus Client und Server). Sehr kurze Spitzen können entgehen und gemeinsam genutzte Seiten können doppelt zählen.

Für alle Mono-PCM16-Originale und die Referenzen ermittelt Parselmouth die positiven Frequenzen aus `to_pitch_ac` mit 10 ms Schrittweite und 120–1.200 Hz. Der Median davon ist der F0-Wert. Whisper läuft wie in Runde 1 lokal mit 16 CPU-Threads für die nachgelagerte Analyse, int8, linearer Umrechnung auf 16 kHz, `language="de"` und `beam_size=1`. Der Treffer ist `SequenceMatcher.ratio()` der kleingeschriebenen Wortlisten ohne Satzzeichen. Fragezeichen und Punkte gehen nicht in die Wertung ein. Ausgeschriebene Zahlen und Ziffern bleiben verschieden. Ein Transkript ist kein Nachweis dafür, was genau gesprochen wurde.

Die ursprünglichen Z1/Z3-Läufe hatten keine LACI-Heads geladen. Bei `satz4` senkt schon die Schreibung der Zahlen als Ziffern den Treffer. Die vollständigen Transkripte stehen neben dem Solltext in der TSV.

## Installation, Quellen und Größen

### Nachmessung mit deutschen LACI-Heads

- Die [deutschen Heads](https://github.com/Zyphra/ZONOS3-Mini/blob/77a3bafdeb2eb2b99d1c15d2bf3339b6062bfc74/assets/laci_heads/zonos3_mini_heads_de.json) (7.539 Byte) und [short_text.json](https://github.com/Zyphra/ZONOS3-Mini/blob/77a3bafdeb2eb2b99d1c15d2bf3339b6062bfc74/model/src/zonos3/registries/short_text.json) (59.800 Byte) lagen im vorhandenen GitHub-Archiv und wurden byteweise gegen Zyphras Originale geprüft. [CMake](https://github.com/Zyphra/ZONOS3-Mini/blob/77a3bafdeb2eb2b99d1c15d2bf3339b6062bfc74/servers/ggml/CMakeLists.txt#L132-L136) bettet die Registry mit Stille-Erkennung und deutschem Füllsatz „Kleine Vögel flogen über den stillen Fluss.“ beim Build ein. [Die Kurztextregel](https://github.com/Zyphra/ZONOS3-Mini/blob/77a3bafdeb2eb2b99d1c15d2bf3339b6062bfc74/servers/ggml/src/server/generate.cpp#L304-L354) erlaubt maximal zwei Wörter und höchstens zwei Fünftel der Tokenzahl des Füllsatzes. Der Server fügt U+E004 (0,495 s) und den Füllsatz an und schneidet die Ausgabe vor dem Füllsatz ab.
- Die Tokenizer-Spezifikation von `backbone-ptq.gguf` enthält keine Pausen-IDs. Laut [Zyphras README](https://github.com/Zyphra/ZONOS3-Mini/blob/77a3bafdeb2eb2b99d1c15d2bf3339b6062bfc74/README.md#L196-L200) enthält [backbone-ptq-edit.gguf](https://huggingface.co/Zyphra/ZONOS3-Mini/blob/2921b8821772b0bd10a04456863d21abf9d2f283/gguf/backbone-ptq-edit.gguf) bereits die nötigen Zeilen aus `pause_tokens_s5000.pt`. Kein separater PyTorch-Download, keine weiteren Gewichte und keine Textnormalisierung nötig. `text_normalization=false` bleibt gesetzt.
- Der vorgefundene Edit-Backbone hatte trotz passender Größe eine abweichende Prüfsumme. Die alte Datei ist unter `.laufzeit/vor-laci/` gesichert. Neu geladen wurden 663.491.840 Byte Modellgewicht (Apache-2.0) von Zyphra auf Hugging Face, dazu die oben genannten JSON-Vergleiche, eine kurze Downloadprobe und Metadaten. HF-LFS-SHA-256 geprüft, `7e23d261e2cef3cbbbaa33f43fbe683acb393a157ac672f2de04858aef21011f`. Der zusätzliche Download blieb unter 1,5 GB.

### Ursprünglicher Lauf

Nur die neue ZONOS3-Umgebung wurde mit uv 0.13.1 (62faed335) angelegt. Bestehende Python-Umgebungen und lokale Modelle werden lesend genutzt. Die Downloads umfassen 1.221.397.958 Byte (1,221 GB) an Archiven, Wheels und Gewichten, ohne API-Metadaten und Übertragungsprotokoll.

| Quelle | Stand und Lizenz | Download in Byte |
|---|---|---:|
| [Zyphra ZONOS3-Mini, ggml-Server](https://github.com/Zyphra/ZONOS3-Mini/tree/77a3bafdeb2eb2b99d1c15d2bf3339b6062bfc74/servers/ggml) | `77a3bafdeb2eb2b99d1c15d2bf3339b6062bfc74`, MIT | 41.764.623 |
| [ggml, offizielles Submodul](https://github.com/ggml-org/ggml/tree/a05c9922613c6a2230dbb1d0de679519ecafb4f0) | `a05c9922613c6a2230dbb1d0de679519ecafb4f0`, MIT, mit den Patches aus Zyphras CMake-Projekt | 5.541.452 |
| [Zyphra/ZONOS3-Mini](https://huggingface.co/Zyphra/ZONOS3-Mini/tree/2921b8821772b0bd10a04456863d21abf9d2f283/gguf) | `2921b8821772b0bd10a04456863d21abf9d2f283`, Apache-2.0 laut [Modellkarte](https://huggingface.co/Zyphra/ZONOS3-Mini). HF-LFS-Prüfsummen für alle drei Dateien geprüft | 1.160.861.792 |
| PyPI, Python 3.12.15 x64 | NumPy 2.3.5, psutil 7.2.2, soxr 1.0.0, urllib3 2.8.1 | 13.230.091 |

Die GGUF-Dateien sind `backbone-ptq.gguf` (663.150.624 Byte), `spk-encoder.gguf` (45.385.728 Byte) und `zac-keep2.gguf` (452.325.440 Byte). Build mit Visual Studio 18 Build Tools, MSVC 19.51.36260.0, CMake 4.0.0-rc5, Ninja 1.12.0, Git 2.55.0.windows.5, Release, statisch, AVX-512, OpenMP aus. Zwei lokale Anpassungen an der entpackten Kopie sind in [bau.py](skripte/bau.py) nachlesbar. Die Rust-Normalisierung entfällt, da Cargo fehlt und die Texte bereits ausgeschrieben sind. Der Ersatz meldet bei angeforderter Normalisierung einen Fehler. Die zweite Änderung setzt die ggml-Threadzahl des Backbones explizit. Dieser Build ist für die Messung mit abgeschalteter Normalisierung bestimmt.

### Vorhandener lokaler Bestand

- Piper 1.8.0, ONNX Runtime 1.32.0, Python 3.12.11, NumPy 2.5.5, psutil 7.2.2 in `F:\piper-train\.venv`. Code GPL-3.0-or-later laut installiertem Paket. E441 ist ein lokales Homi-Gewicht ohne eigene Lizenzangabe im Paket, SHA-256 `571c84c1b81383dc3a93027f553c29c2c13cd90b02cbe7e7c251070f103a2575`.
- Qwen in `F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv`, Python 3.12.15, qwen-tts 0.1.1, torch 2.9.1+rocm7.2.1, transformers 4.57.3, NumPy 2.5.4, psutil 7.2.2, praat-parselmouth 0.4.7, soxr 1.1.0, requests 2.34.2. Modell und Sprach-Tokenizer laut lokalen Download-Metadaten `fd4b254389122332181a7c3db7f27e918eec64e3`. Code und Gewichte Apache-2.0 laut lokalem Dienst und Modellkarte.
- Whisper in `F:\EZ Tech & Solutions\virtueller-prototyp\voice\.venv`, Python 3.14.7, faster-whisper 1.2.1 (MIT), CTranslate2 4.9.1, NumPy 2.5.5. Vorhandener Snapshot `mobiuslabsgmbh/faster-whisper-large-v3-turbo` aus Runde 1, Revision `0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf`. Im lokalen Snapshot liegt keine Lizenzangabe zu den Whisper-Gewichten. Keine neuen Whisper-Downloads.

## Grenzen und Fehler

- **P1, P2, P3 und der P1-Zusatztest entfallen.** Beide deutschen Klongewichte (`german`, `german_24l`) sind gelistet. Der Zugriff mit dem vorhandenen Token ergab jeweils HTTP 403 `GatedRepo`. Auf [kyutai/pocket-tts](https://huggingface.co/kyutai/pocket-tts) mit dem zum Token gehörenden Konto die Zugangsbedingungen prüfen und bei Zustimmung den Zugriff freischalten. Der Token muss zum Lesen freigeschalteter Modelle berechtigt sein. Keine Bedingungen akzeptiert, keine Ersatzgewichte verwendet. [Code](https://github.com/kyutai-labs/pocket-tts) MIT, [Gewichte](https://huggingface.co/kyutai/pocket-tts) CC BY 4.0 mit Zugangsvoraussetzungen. Geprüfter Modellstand `64d365c78d353ddeadadf12dd2a2baaeeb7ae602`. Keine Pocket-Installation oder Modell-Downloads.
- **Z2 entfällt.** Kein Vulkan-SDK oder `glslc` in den geprüften Installationspfaden bzw. im Suchpfad. ggml fordert Vulkan mit glslc und SPIRV-Headers. Der PyTorch-Weg erfordert neben dem Backbone (1,77 GB) bereits für `autoencoder/generator.pt` 7,96 GB. Das überschreitet den Downloadrahmen auch mit lokal vorhandenem ROCm. Keine Aussage zu ZONOS3-GPU-Laufzeiten.
- Bei der ersten Kompilierung fehlte `ggml_conv_1d_implicit` (C3861). Der erneute Build mit den offiziellen ggml-Patches war erfolgreich. Compilerwarnungen C4068 und C4244 blieben. Die ersten Startversuche meldeten `WinError 2` für einen relativen EXE-Pfad und HTTP 400 wegen des voreingestellten Rohreferenzmodus. Absolute Programmpfade und expliziter Embedding-Modus beheben beides. Qwen warnte über fehlendes FlashAttention und SoX sowie den veralteten Cache-Parameter `TRANSFORMERS_CACHE`. Die Synthese lief mit SDPA durch.

## Wiederholen auf PC 1

In einem eigenen PowerShell-Fenster aus diesem Ordner starten. Die Cache- und Profilpfade gelten für den Prozess bis zum Schließen des Fensters. Für einen erneuten Messlauf genügen die vorhandenen Dateien. Die Befehle mit `#` sind nur für eine Neueinrichtung erforderlich. Die Skripte laden Pocket nach einer Freischaltung nicht automatisch.

```powershell
& {
    . ([scriptblock]::Create((Get-Content .\skripte\lokal.ps1 -Raw)))
    # uv venv --python "$py" .venv-z
    # uv pip install --python .venv-z\Scripts\python.exe --index-url https://pypi.org/simple numpy==2.3.5 psutil==7.2.2 soxr==1.0.0 urllib3==2.8.1
    # & $py -I -B -X utf8 .\skripte\quellen.py
    # & $py -I -B -X utf8 .\skripte\bau.py
    & $py -I -B -X utf8 .\skripte\start.py
}
```

Für die beiden LACI-Serien allein im obigen Block die letzte Befehlszeile ersetzen. Die ursprünglichen WAVs und Messdaten bleiben dann erhalten.

```powershell
& $py -I -B -X utf8 .\skripte\start.py zonos3-laci zonos3-laci-ref2 median whisper blind pruefen
```

Der vollständige Lauf erneuert Proben, Rohdaten, TSV und Blindkopien. Bereits ausgefüllte Bewertungsbögen vor einem Neulauf zusammen mit Blindkopien und Schlüssel sichern. Die Blind-Erzeugung verweigert das Überschreiben ausgefüllter Bögen. Solange `aufloesung.csv` vorhanden ist, werden dieselben Codes genutzt. `start.py pruefen` prüft nur und gibt die Tabellenzeilen aus. `start.py median whisper blind pruefen` wertet vorhandene WAVs erneut aus. Identische WAVs werden über SHA-256 im lokalen Transkriptcache `messdaten/whisper.json` erkannt. Für eine vollständige Neutranskription diesen Cache zuvor umbenennen. Modellnamen können als einzelne Schritte vor der Auswertung stehen, z. B. `start.py zonos3-ref2 median whisper pruefen`. Die obige Tabelle dokumentiert den hier beschriebenen Lauf.

Neue Umgebungen, Downloads, Build und Caches liegen unter diesem Ordner. In einer Vorprüfung wurden die Rechenpools noch einzeln auf acht bzw. vier Threads gesetzt. Alle ZONOS3-Ergebnisse in der Tabelle stammen aus den danach wiederholten Läufen mit geteiltem Threadbudget. Der Server lauscht während jeder Z-Serie ausschließlich lokal auf einem dynamischen Port und wird im Abschlussblock beendet. Keine Verbindung zu PC 2 oder Home Assistant. Keine Änderungen an laufenden Diensten.

## Pocket TTS

**Nachtrag auf PC 1 am 18.12.2026.** Nach der Freischaltung konnten alle vier Läufe stattfinden. Die frühere 403-Meldung beschreibt den Stand vor diesem Nachtrag. [ergebnisse.tsv](ergebnisse.tsv) enthält nun 167 Datenzeilen, davon 46 neue. Für den [Blindtest](blind/) kam **P3 mit Referenz 1376** hinzu. P3 hat über alle 15 Sätze den höchsten mittleren Whisper-Treffer (0,960). Der Stichentscheid nach Nähe zu 320–340 Hz war damit unnötig. P3 liegt mit 360,3 Hz über dem Zielbereich. P2 liegt mit 325,6 Hz darin, hat aber insbesondere bei „Wirklich?“ das schwächere Transkript.

### Messwerte und Streaming

Zeiten in Sekunden. Je Zeile arithmetische Mittel der Einzelmessungen einschließlich RAM-Spitzen und F0-Mediane. Δ12 misst den Abstand zwischen den ersten beiden Blöcken. Die letzte Spalte zählt lückenlose Starts ab Block 1. Der Vier-Thread-Versuch enthält nur Satz 3 und geht in keine andere Zeile ein.

| Variante | Sätze | Erstes Audio | Δ12 | Gesamt | Audio | RTF | RAM MiB | F0 Hz | Whisper | Lückenlos |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pocket-de | 0–14 | 0,045 | 0,014 | 0,596 | 2,987 | 0,201 | 911,8 | 345,4 | 0,947 | 15/15 |
| pocket-de | 5–14 | 0,043 | 0,013 | 0,440 | 2,184 | 0,201 | 917,0 | 346,0 | 0,967 | 10/10 |
| pocket-de24 | 0–14 | 0,126 | 0,045 | 1,640 | 2,667 | 0,620 | 1830,3 | 325,6 | 0,871 | 15/15 |
| pocket-de24 | 5–14 | 0,118 | 0,045 | 1,205 | 1,928 | 0,627 | 1838,8 | 325,0 | 0,867 | 10/10 |
| pocket-de-ref2 | 0–14 | 0,045 | 0,014 | 0,622 | 3,227 | 0,195 | 909,2 | 360,3 | 0,960 | 15/15 |
| pocket-de-ref2 | 5–14 | 0,042 | 0,014 | 0,469 | 2,392 | 0,197 | 913,9 | 361,8 | 0,967 | 10/10 |
| pocket-de-4t | 3 | 0,069 | 0,015 | 1,328 | 6,160 | 0,216 | 910,8 | 320,9 | 1,000 | 1/1 |

Alle ersten Blöcke enthielten 1.920 Samples (80 ms). Bei allen 46 Messungen genügten die bis zu jedem weiteren Block empfangenen Samples für eine unterbrechungsfreie Wiedergabe. Der rechnerische Zusatzpuffer war immer 0 ms. Der erste Block kann Stille enthalten. Nach demselben −40-dBFS-Kriterium wie bei LACI ergibt sich für den ersten Ton ab Syntheseaufruf im Mittel **385,4 ms für P1, 407,7 ms für P2 und 484,0 ms für P3**. Bei P3 vergehen also im Mittel rund 439 ms zwischen dem ersten Block und dem ersten 10-ms-Fenster über der Schwelle. Hardware und Wiedergabesoftware sind ausgeklammert.

Bei Satz 3 steigt die Zeit bis zum ersten P1-Block mit vier statt acht Threads von 54,3 auf 69,5 ms, die Gesamtzeit von 1,193 auf 1,328 s und der RTF von 0,194 auf 0,216. Beide WAVs dauern 6,16 s und haben dasselbe Transkript, aber unterschiedliche SHA-256-Werte. Pro Variante und Satz gab es einen Lauf.

### Auffälligkeiten im Whisper-Abgleich

| Satz | P1 · german · 0966 | P2 · german_24l · 0966 | P3 · german · 1376 |
|---|---|---|---|
| 0 · Homi | „Rumi“ | „Homie“ | „Homi“ |
| 1 · jetzt aus | „jetzt aus“ | „jetzt auf“ | „jetzt aus“ |
| 2 · minus zwei Grad | „minus 2 Grad“ | „minus 2 Grad“ | „minus zwei Grad“ |
| 4 · Temperatur und Uhrzeit | „21,5 Grad … 20.32 Uhr“ | „21,5 Grad … 20.32 Uhr“ | „21,5 Grad … 20.32 Uhr“ |
| 5 / 6 · Aussage und Frage | beide „Die Tür ist zu.“ | „Die Tür ist zu.“ / „Die Tür ist zu?“ | beide „Die Tür ist zu.“ |
| 12 · Timer | „Der Thema läuft noch 15 Minuten.“ | „Der Thema läuft noch 15 Minuten.“ | „Der Thema läuft noch 15 Minuten.“ |
| 14 · Wirklich? | „Wirklich!“ | „Zuck me?“ | „Wirklich!“ |

Bei Satz 2 und 4 senkt bereits die Zahlenschreibung den Treffer. Bei Satz 12 steht zusätzlich „Thema“ anstelle von „Timer“. Bei P2 ersetzt Whisper in Satz 14 die gesamte Antwort durch andere Wörter. In den Transkripten gibt es keine eindeutigen abgebrochenen Sätze oder angehängten erfundenen Nachsätze. Die übrigen Sätze 3, 7–11 und 13 stimmen nach Wortnormalisierung vollständig überein. Alle drei Varianten erreichen für 5 und 6 jeweils 1,000. Ob die Frage hörbar ist und welche Abweichungen die Synthese verursacht, bleibt dem Hörtest vorbehalten.

### Durchführung und Quellen

- **Code.** [Pocket TTS 4.0.1 auf PyPI](https://pypi.org/project/pocket-tts/4.0.1/), [Kyutai-Tag v4.0.1](https://github.com/kyutai-labs/pocket-tts/tree/a922b912dfa366975294afb568d815b305acde5d), Commit `a922b912dfa366975294afb568d815b305acde5d`, [MIT laut Repository](https://github.com/kyutai-labs/pocket-tts/blob/a922b912dfa366975294afb568d815b305acde5d/LICENSE). Beide deutschen YAML-Dateien im Wheel stimmen bytegenau mit diesem Commit überein.
- **Gewichte.** [Kyutai Pocket TTS, Modellkarte](https://huggingface.co/kyutai/pocket-tts/blob/64d365c78d353ddeadadf12dd2a2baaeeb7ae602/README.md), CC BY 4.0, freigeschalteter Zugang. Kyutai verlangt insbesondere Zustimmung für Stimmklone und untersagt Täuschung. [Modellrevision](https://huggingface.co/kyutai/pocket-tts/tree/64d365c78d353ddeadadf12dd2a2baaeeb7ae602/languages) `64d365c78d353ddeadadf12dd2a2baaeeb7ae602`. Die LFS-Prüfsummen stimmen mit den von den Paketkonfigurationen angegebenen Revisionen `3e82814a68665eec246ff649b14c71331f955c06` (P1/P3) und `2dd944b099d06bb9edbd221fef138685711d9bf0` (P2) überein.
- **Download.** 891.453.838 Byte für zwei Gewichte einschließlich Mimi und einen Tokenizer, dazu 211.604.910 Byte für 55 PyPI-Wheels laut frischem uv-Cache einschließlich der ersetzten Versionen. Zusammen **1.103.058.748 Byte** Nutzdaten. Zusätzlich kleine GitHub-Quelltexte, Modell- und Paketmetadaten sowie Protokollaufwand, kein Netzwerk-Mitschnitt. Keine weiteren Gewichte. Beide deutschen `tokenizer.json` haben dieselbe Git-Blob-ID. Die lokalen Konfigurationen verwenden daher dieselbe Datei aus dem freigeschalteten Repo und haben keinen Fallback auf ein anderes Repo.

| Datei unter `languages/` | Byte | SHA-256 |
|---|---:|---|
| `german/model.safetensors` | 219.029.196 | `3b6702b36f4387735031226cc012f7b90a7a13e6bee4d3b0ce3929736e5e150a` |
| `german_24l/model.safetensors` | 672.178.676 | `580b9077400c48a801e130d972e5e603f29d4263a65df1a5fa115b185d89aeff` |
| `german/tokenizer.json` | 245.966 | `2d77849811e3d1b6ae80e5b11b203f57e1847901104d8a0573b34f46f8dddb53` |

**Laufzeit.** Eigene `.venv-p`, uv 0.13.1, CPython 3.12.15, PyTorch 2.16.0+cpu, NumPy 2.3.5, psutil 7.2.2, tokenizers 0.22.2 und huggingface-hub 1.33.0. Der erste Start mit tokenizers 1.0.0 scheiterte vor der Synthese mit `AttributeError: 'tokenizers.Tokenizer' object has no attribute 'get_vocab_size'`. Nach der Versionskorrektur waren `uv pip check` und alle Läufe erfolgreich.

[Die Messung](skripte/pocket.py) läuft offline in einem eigenen Prozess je Variante. P1 und P2 verwenden die vollständige 0966.wav, P3 die 1376.wav aus dem oben genannten Korpus. Mono mit 24 kHz direkt als Tensor an [get_state_for_audio_prompt](https://github.com/kyutai-labs/pocket-tts/blob/a922b912dfa366975294afb568d815b305acde5d/pocket_tts/models/tts_model.py#L929), ohne Referenztext oder manuelle Kürzung. Die API selbst passt die Endpause auf 80 ms an. Aufwärmsatz wie oben, Seed 7 vor jedem Aufruf, Standard-Sampling ohne Quantisierung. FlowLM und Mimi laufen parallel. Wie bei ZONOS3 teilen sie sich das Rechenbudget von acht bzw. vier Threads (je vier bzw. zwei Intra-Op-Threads, Inter-Op auf eins). Die Zeit läuft ab `generate_audio_stream` bis einschließlich Zusammenfügen im RAM. Die Blockzeiten beziehen sich auf die direkt empfangenen Float32-Daten. Kein HTTP-Server.

[Die Analyse](skripte/pocket_analyse.py) nutzt die bisherigen Funktionen für F0, Whisper und Normalisierung mit getrennten Arbeitsdateien. Parselmouth 0.4.7, faster-whisper 1.2.1, CTranslate2 4.9.1, derselbe lokale Large-v3-Turbo-Snapshot und Wortvergleich wie oben. Alle 45 bisherigen Blinddateien bleiben bytegleich. Die 15 hinzugefügten Kopien haben ebenfalls 44.100 Hz, soxr HQ und −23,0 dBFS RMS. Die alte Bewertungsvorlage war leer. Der Schlüssel ist um 15 Zeilen am Ende ergänzt, der Bogen nach Dateinamen sortiert.

### Nachtrag prüfen

Die älteren Befehle unter „Wiederholen auf PC 1“ beziehen sich auf den Stand mit 121 Messungen und 45 Blindproben. Ein kompletter alter Neulauf würde die TSV neu schreiben. Für diesen Stand im Ordner `runde2` den folgenden Prüfaufruf verwenden. Er vergleicht den lokalen Ausgangsstand in `.laufzeit/pocket/vorher.json` mit dem Ergebnis und prüft den noch leeren Bogen.

```powershell
& {
    . ([scriptblock]::Create((Get-Content .\skripte\lokal.ps1 -Raw)))
    & $py -I -B -X utf8 .\skripte\pocket_pruefen.py
}
```

[Download](skripte/pocket_download.py), [Synthese](skripte/pocket.py) und [Auswertung](skripte/pocket_analyse.py) sind getrennt. Nur der Download braucht Zugang. `pocket_analyse.py analyse` wertet die 46 vorhandenen Originale separat aus. Der einmalige Schritt `ergaenzen` prüft die Ausgangsdateien vor dem Anhängen und verweigert eine doppelte Ergänzung.

## Automatische Bewertung des Blindtests

**Erst nach dem Hören öffnen.** Die [Einzelwerte](ki-bewertung.csv) lösen die Blindcodes auf. Am 18.12.2026 wurden alle 60 WAVs auf PC 1 mit drei Modellen bewertet. Der persönliche Bewertungsbogen ging in keine Berechnung ein.

**ZONOS3 liegt bei UTMOSv2 und DNSMOS im Mittel vorn, Qwen bei NISQA-TTS.** Nur bei Satz 1 und 12 wählen alle drei dieselbe Fassung, jeweils Qwen. Besonders aufschlussreich ist Satz 10 „Rot oder blau?“. UTMOSv2 und DNSMOS bevorzugen ZONOS3, obwohl Whisper „Für zwei Jahre war es dann Zeit.“ erkennt und der Worttreffer 0,000 beträgt. Für die Auswahl einer Assistenzstimme sollten diese Stellen gezielt nachgehört werden.

### Mittelwerte und Rangfolge

Arithmetisches Mittel über 15 Sätze mit gleichem Gewicht. In Klammern steht der Rang innerhalb der Spalte, 1 bedeutet den höchsten Wert. Die Rangfolge beruht auf den Einzelwerten aus der CSV vor dem Runden der Mittelwerte.

| Variante | UTMOSv2 | NISQA-TTS | DNSMOS P.835 OVRL |
|---|---:|---:|---:|
| piper-B | 1,665 (3) | 3,794 (2) | 2,918 (2) |
| pocket-de-ref2 | 1,407 (4) | 3,773 (3) | 2,810 (4) |
| qwen17-korpusref | 2,567 (2) | 3,895 (1) | 2,874 (3) |
| zonos3-laci | 2,767 (1) | 3,771 (4) | 3,000 (1) |

Bei NISQA-TTS trennen Pocket und ZONOS3 nur etwa 0,002 Punkte. Kleine Abstände sind bei 15 Texten und einer Aufnahme je Fassung kein belastbarer Vorsprung.

### Höchster Wert je Satz

Die Kurzbezeichnungen beziehen sich auf die vier Varianten der oberen Tabelle. Die [Satznummern](saetze.txt) beginnen bei 0.

| Satz | UTMOSv2 | NISQA-TTS | DNSMOS P.835 OVRL |
|---:|---|---|---|
| 0 | ZONOS3 2,858 | Pocket 4,368 | Piper 3,027 |
| 1 | Qwen 3,230 | Qwen 4,293 | Qwen 2,962 |
| 2 | ZONOS3 2,866 | Qwen 4,390 | Qwen 3,360 |
| 3 | ZONOS3 2,901 | Piper 4,274 | ZONOS3 3,404 |
| 4 | ZONOS3 2,482 | Qwen 4,378 | Qwen 3,294 |
| 5 | ZONOS3 2,432 | Pocket 4,043 | Piper 3,001 |
| 6 | Qwen 3,186 | ZONOS3 4,354 | ZONOS3 2,807 |
| 7 | ZONOS3 3,171 | Qwen 4,626 | ZONOS3 3,207 |
| 8 | ZONOS3 3,251 | Qwen 4,487 | ZONOS3 3,174 |
| 9 | ZONOS3 3,128 | Piper 4,271 | ZONOS3 3,023 |
| 10 | ZONOS3 2,827 | Pocket 4,490 | ZONOS3 3,148 |
| 11 | Qwen 3,378 | Piper 4,492 | Piper 3,052 |
| 12 | Qwen 2,169 | Qwen 4,544 | Qwen 3,025 |
| 13 | ZONOS3 2,908 | Piper 4,319 | ZONOS3 3,242 |
| 14 | ZONOS3 2,707 | Qwen 3,180 | Pocket 2,811 |

### Wie ähnlich ordnen die Modelle die Stimmen ein?

Spearmans ρ reicht von −1 für umgekehrte bis +1 für identische Ränge. Die erste Zahlenspalte vergleicht alle Clips. Die zweite mittelt 15 getrennte Korrelationen der jeweils vier Fassungen desselben Satzes. Die letzte vergleicht die vier Variantenmittel und ist wegen der kleinen Zahl besonders empfindlich für Rangwechsel.

| Paar | 60 Dateien | Innerhalb der Sätze | 4 Variantenmittel |
|---|---:|---:|---:|
| UTMOSv2 / NISQA-TTS | -0,007 | -0,027 | -0,200 |
| UTMOSv2 / DNSMOS | 0,268 | 0,413 | 0,800 |
| NISQA-TTS / DNSMOS | 0,257 | 0,173 | -0,400 |

UTMOSv2 und DNSMOS sind sich bei den Variantenmitteln deutlich ähnlicher als bei den einzelnen Aufnahmen. UTMOSv2 und NISQA-TTS zeigen auf Dateiebene praktisch keinen Rangzusammenhang. Eine gemeinsame Punktzahl würde diese Unterschiede verdecken.

### Tonhöhe, Melodie und Tempo

Mittel der 15 Einzelmessungen je Variante. Die F0-Spalte mittelt die Tonhöhenmediane, die Tempospalte die einzelnen Silbenraten.

| Variante | Sprechdauer s | Anfangsstille ms | F0 Hz | Spanne in Halbtönen | Silben/s | Whisper |
|---|---:|---:|---:|---:|---:|---:|
| Piper | 2,56 | 167 | 333,5 | 9,39 | 4,41 | 0,959 |
| Pocket | 2,41 | 427 | 360,2 | 8,31 | 4,75 | 0,960 |
| Qwen | 2,35 | 371 | 309,6 | 12,75 | 4,80 | 0,966 |
| ZONOS3 | 2,44 | 246 | 272,9 | 9,96 | 4,47 | 0,780 |

- **Sprechdauer und Stille.** Auf den pegelangeglichenen 44,1-kHz-Kopien zählt die Zeit vom Beginn des ersten bis zum Ende des letzten 10-ms-Fensters mit mindestens −40 dBFS RMS. Innenpausen bleiben enthalten. Die Fenster überlappen sich nicht. Am Ende zählt ein Restfenster mit seiner tatsächlichen Länge. Die Anfangsstille reicht vom Dateianfang bis zum ersten aktiven Fenster. Sie enthält keine Syntheselatenz.
- **Melodie.** Praat-Autokorrelation wie oben, 120–1.200 Hz, Schrittweite 10 ms. Aus positiven F0-Werten je Datei stammen Median und Spanne `12 × log₂(P90 / P10)`. Eine größere Spanne bedeutet mehr Tonhöhenvariation. Sie sagt wenig über die Richtung der Melodie oder die passende Betonung aus.
- **Tempo.** Grob gezählte Silben je Wort aus dem Solltext, geteilt durch die Sprechdauer. Für Satz 0 bis 14 sind das 12, 9, 22, 29, 29, 4, 4, 11, 10, 7, 4, 8, 10, 14 und 2 Silben. Zusätze oder fehlende Wörter verfälschen das Tempo. Die Whisper-Treffer stammen direkt aus [ergebnisse.tsv](ergebnisse.tsv), zugeordnet über Variante und Satz.

### Auffällige Hörstellen und Grenzen

- **Satz 5 und 6, Aussage und Frage.** Bei Qwen steigt die Spanne von 10,16 auf 16,53 Halbtöne. Ob die Tonhöhe am Satzende steigt, bleibt eine Hörfrage. ZONOS3 erzielt bei Satz 5 den höchsten UTMOSv2-Wert trotz Worttreffer 0,000. Bei Satz 6 hat es mit 2,21 Sollsilben/s das niedrigste Tempo im Test. Das Transkript enthält einen Nachsatz.
- **Satz 10, Pocket.** Dieselbe Aufnahme erhält mit 0,866 den niedrigsten UTMOSv2-Wert aller 60 Clips und mit 4,490 den höchsten NISQA-TTS-Wert dieses Satzes. Qwen zeigt hier die größte Melodiespanne im Test (17,17 Halbtöne). Am anderen Ende liegt Pocket bei Satz 12 mit 3,56 Halbtönen.
- **Satz 14, „Wirklich?“** Alle vier Worttreffer liegen bei 1,000. Qwen erreicht den höchsten NISQA-TTS-Wert des Satzes und zugleich das DNSMOS-Minimum des gesamten Tests (1,852). Bei Pocket liegen 580 ms Stille vor nur 460 ms Sprechdauer. Für so kurze Clips prägen Wiederholungen und die Wahl der Ausschnitte das Ergebnis besonders stark.

**Grenzen.** Die Werte sind Vorhersagen menschlicher Mittelurteile (Mean Opinion Score, MOS). Viele MOS-Schätzer wurden überwiegend mit englischsprachigem Material trainiert. Für diese hohe deutsche Stimme und kurze Antworten ist die Kalibrierung ungeprüft. Die Rohvorhersagen blieben unverändert, auch die beiden UTMOSv2-Werte unter 1. Kein Modell prüft die Ähnlichkeit mit Homi oder die Übereinstimmung mit dem Solltext. Auch Whisper kann sich irren. Der Hörtest bleibt entscheidend.

### Messweise, Quellen und Lizenzen

Alle Modelle liefen nacheinander auf der CPU von PC 1. Sie bekamen die Blindkopien einschließlich Randpausen. Für 16 kHz wurde nur im Arbeitsspeicher mit soxr HQ umgerechnet. Die drei Ergebnisse stehen getrennt, weil die Bewerter unterschiedliche Eigenschaften und Skalen abbilden.

- **UTMOSv2**, [SaruLab, 1.3.1.dev0, Stand `cc2700d`](https://github.com/sarulab-speech/UTMOSv2/tree/cc2700db57bb83ee13dc31ebe1b868c254e15d09), [Modellkarte und Gewichte](https://huggingface.co/sarulab-speech/UTMOSv2/tree/506474f2b33dc77c234d668cc419be1861899cad), beides MIT. `fusion_stage3`, ein Modell (Fold 0, Seed 42, 818.531.314 Byte), Zielkorpus `sarulab`, 16 kHz. Mittel aus fünf Durchgängen mit zufälligen Ausschnitten, Startseed 42 je Datei. Kurze Signale werden wiederholt. Die Zusatzoption zum Entfernen von Stille blieb aus. Die Netze wurden offline initialisiert und alle Gewichte strikt aus dem vollständigen Checkpoint geladen. Für [wav2vec2-base](https://huggingface.co/facebook/wav2vec2-base/tree/0b5b8e868dd84f03fd87d01f9c4ff0f080fecfe8) genügten die zwei JSON-Konfigurationen. Alle fünf Folds zusammen überschreiten das Downloadbudget.
- **NISQA-TTS v1.0**, [Originalcode, Stand `fe84f0f`](https://github.com/gabrielmittag/NISQA/tree/fe84f0f252abec382b24367d5b22498a7ce34dbb) unter MIT, [Gewichte](https://github.com/gabrielmittag/NISQA/blob/fe84f0f252abec382b24367d5b22498a7ce34dbb/weights/LICENSE_model_weights) unter **CC BY-NC-SA 4.0** (nicht kommerziell). `nisqa_tts.tar` (1.237.159 Byte) ist auf die Natürlichkeit synthetischer Sprache ausgelegt. Originalroutine `predict_dir` mit 44,1 kHz, oberer Mel-Grenze 8 kHz und einer Datei pro Batch.
- **DNSMOS P.835**, [Microsoft DNS-Challenge, Stand `785ab12`](https://github.com/microsoft/DNS-Challenge/tree/785ab12275d5cf9341c5e946b0eee9f8825ece3b/DNSMOS), [Code MIT, übrige Inhalte CC BY 4.0](https://github.com/microsoft/DNS-Challenge/blob/785ab12275d5cf9341c5e946b0eee9f8825ece3b/README.md), keine gesonderte ONNX-Lizenz gefunden. Reguläres `DNSMOS/sig_bak_ovr.onnx` (1.157.965 Byte), 16 kHz. Wie in [dnsmos_local.py](https://github.com/microsoft/DNS-Challenge/blob/785ab12275d5cf9341c5e946b0eee9f8825ece3b/DNSMOS/dnsmos_local.py) kurze Signale durch Verdoppeln auf mindestens 9,01 s verlängert, Fenster in 1-s-Schritten ausgewertet und die kalibrierten OVRL-Werte gemittelt. Auch die Rundung des absoluten Fensterendes und das Überspringen zu kurzer Fenster folgen der Referenz. Das Modell bewertet die allgemeine Klangqualität im Kontext der Geräuschunterdrückung.

**Lokaler Lauf.** Python 3.12.15 in `.venv-m`, PyTorch 2.9.1+cpu, Transformers 4.49.0, timm 1.0.15, ONNX Runtime 1.22.1, librosa 0.11.0, soxr 1.0.0, NumPy 2.2.6 und praat-parselmouth 0.4.7. Die drei Gewichte (820.926.438 Byte) und 64 PyPI-Wheels (297.272.355 Byte laut uv-Cache) ergeben mit Quelltexten und Konfigurationen rund **1,12 GB** Nutzdaten. Paket- und API-Metadaten sowie Protokollaufwand sind nicht mitgezählt. SHA-256 des UTMOSv2-Gewichts gegen Hugging Face und die beiden Git-Blob-IDs gegen GitHub geprüft. Nur interne Messung, keine Weitergabe der Modelle oder Audiodaten.

Die lokalen Skripte und Caches liegen unter `.laufzeit/mos/`. Zum Wiederholen mit dem vorhandenen Bestand aus `runde2` nacheinander ausführen. Die Prüfung erwartet den Stand vom Messtag, einschließlich des damaligen Bewertungsbogens. Spätere Einträge ändern dessen Prüfsumme.

```powershell
foreach ($schritt in 'utmos', 'bewerten', 'pruefen', 'tabellen') {
    & .\.venv-m\Scripts\python.exe -I -B -X utf8 -u ".\.laufzeit\mos\$schritt.py"
    if ($LASTEXITCODE -ne 0) { throw "Fehler in $schritt" }
}
```

**Dateischutz.** SHA-256 vor und nach dem Lauf war je Datei identisch. Auch alle 60 Blind-WAVs, 167 Original-WAVs und `saetze.txt` blieben bytegleich. Die Einzelvergleiche stehen lokal in `.laufzeit/mos/vorher.json` und `.laufzeit/mos/nachher.json`.

| Datei | SHA-256 vorher = nachher |
|---|---|
| `blind/bewertung.csv` | `07eb8922b1a76125d513582bba9ab254beced54cbb0d7fbd3d37cf25fc2c91b6` |
| `ergebnisse.tsv` | `f95ca15bcd38b572dddd0015040a3c3200fa8082fa6783401f318f47d1a9e90e` |
| `aufloesung.csv` | `f58a1bf80460339f79ca5690765a103dcf00c8ffd7b90f12e0cfe5e4293aba80` |
