# Homi · Deutsche Stimme, Runde 3

**Qwen 0,6B auf acht CPU-Threads lohnt einen Hörtest mit Puffer.** Auf PC 1 wären mit 300 ms Wartezeit ab dem ersten Block alle 15 Antworten ohne Datenlücke spielbar gewesen. Der erste Ton läge im Mittel bei **673 ms**, bei 13 von 15 Antworten unter einer Sekunde. Die Sätze 3 und 7 verfehlen das Ziel wegen langer Anfangsstille. Für eine verlässliche Zusage „deutlich unter einer Sekunde“ reicht das Ergebnis nicht. Piper B bleibt mit 208 ms der schnellste Einstieg.

**Der offizielle GPU-Weg ist für spontane Antworten zu langsam.** Im Mittel vergehen 3,179 s bis zum ersten Ton. Nur „Wirklich?“ liegt mit 985 ms knapp unter einer Sekunde. Die kleinere Variante senkt die mittlere reservierte VRAM-Spitze gegenüber 1,7B um rund 1.152 MiB, liefert aber ebenfalls erst den gesamten Satz.

**Die Melodiespanne bleibt weitgehend erhalten.** Auf der CPU liegen 11,96 Halbtöne zwischen P10 und P90, auf der GPU 11,55. Das sind rund 94 % bzw. 91 % der 12,75 Halbtöne von 1,7B. Beide liegen klar über Piper B mit 9,39. Zugleich liegt die Stimme im Mittel rund 38 bzw. 33 Hz höher als bei 1,7B. Ob sie damit noch nach Homi klingt und die richtigen Wörter betont, bleibt eine Hörfrage.

## Hörvergleich

Im [Vergleichsordner](vergleich/) liegen fünf Dreiergruppen mit angeglichenem Pegel. Für Homi habe ich die CPU-Fassung ausgewählt. Sie streamt, liegt bei der Melodiespanne über alle Sätze näher an 1,7B und hat im Wortabgleich nur eine zusätzliche Zahl in Ziffernschreibweise. Die Auswahl gewichtet Reaktionszeit und Worttreue stärker als die MOS-Schätzungen. Ein persönliches Hörurteil steht aus.

| Satz | Piper B | Qwen 1,7B | Qwen 0,6B mit acht Threads |
|---|---|---|---|
| 0 · Begrüßung | [piper-B](vergleich/satz00-piper-B.wav) | [qwen17-korpusref](vergleich/satz00-qwen17-korpusref.wav) | [qwen06-cpu](vergleich/satz00-qwen06-cpu.wav) |
| 3 · Staubsauger | [piper-B](vergleich/satz03-piper-B.wav) | [qwen17-korpusref](vergleich/satz03-qwen17-korpusref.wav) | [qwen06-cpu](vergleich/satz03-qwen06-cpu.wav) |
| 6 · Die Tür ist zu? | [piper-B](vergleich/satz06-piper-B.wav) | [qwen17-korpusref](vergleich/satz06-qwen17-korpusref.wav) | [qwen06-cpu](vergleich/satz06-qwen06-cpu.wav) |
| 7 · Licht im Flur | [piper-B](vergleich/satz07-piper-B.wav) | [qwen17-korpusref](vergleich/satz07-qwen17-korpusref.wav) | [qwen06-cpu](vergleich/satz07-qwen06-cpu.wav) |
| 14 · Wirklich? | [piper-B](vergleich/satz14-piper-B.wav) | [qwen17-korpusref](vergleich/satz14-qwen17-korpusref.wav) | [qwen06-cpu](vergleich/satz14-qwen06-cpu.wav) |

Die WAVs enthalten die synthetisierten Pausen. Beim Öffnen hört man weder die Rechenzeit noch einen nachträglich eingefügten Puffer. Die [31 Originale](proben/) sind unverändert in 24 kHz abgelegt. Für den direkten Vergleich von Aussage und Frage bieten sich auch [Satz 5](proben/qwen06-cpu/satz05.wav) und [Satz 6](proben/qwen06-cpu/satz06.wav) an.

## Zeit und Speicher

[ergebnisse.tsv](ergebnisse.tsv) hat 61 Datenzeilen. Mittelwerte pro Satzgruppe, Zeiten in Sekunden, Speicher als Mittel der Einzelspitzen in MiB. „Ton“ verwendet bei Streaming den je Satz im Nachhinein bestimmten Mindestpuffer. „Direkt“ zählt lückenlose Starts ab dem ersten Block ohne Puffer. Striche markieren nicht anwendbare Werte. Die Vier-Thread-Kontrolle ist separat.

| Variante | Sätze | Erstes Audio | Δ12 | Zusatzpuffer | Ton | Gesamt | Audio | RTF | RAM | VRAM | Direkt |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| piper-B | 0–14 | 0,050 | – | – | 0,208 | 0,050 | 2,848 | 0,018 | 269,2 | – | – |
| piper-B | 5–14 | 0,036 | – | – | 0,189 | 0,036 | 1,954 | 0,019 | 281,4 | – | – |
| qwen17-korpusref | 0–14 | 3,251 | – | – | 3,636 | 3,251 | 2,768 | 1,204 | 1650,5 | 5316,9 | – |
| qwen17-korpusref | 5–14 | 2,388 | – | – | 2,738 | 2,388 | 1,928 | 1,242 | 1650,5 | 5165,2 | – |
| qwen06-gpu | 0–14 | 3,075 | – | – | 3,179 | 3,075 | 2,747 | 1,129 | 1638,9 | 4165,2 | – |
| qwen06-gpu | 5–14 | 2,188 | – | – | 2,266 | 2,188 | 1,952 | 1,132 | 1639,5 | 4398,0 | – |
| qwen06-cpu | 0–14 | 0,220 | 0,116 | 0,198 | 0,571 | 2,118 | 2,789 | 0,792 | 4339,9 | – | 0/15 |
| qwen06-cpu | 5–14 | 0,219 | 0,117 | 0,191 | 0,525 | 1,511 | 1,896 | 0,820 | 4340,2 | – | 0/10 |
| qwen06-cpu-4t | 3 | 0,361 | 0,146 | 0,467 | 1,438 | 6,821 | 7,040 | 0,969 | 4338,6 | – | 0/1 |

**Warum der erste Block allein nicht reicht.** Der Port liefert zuerst 80 ms Audio, dann 160, 320 und schließlich bis zu 640 ms je Block. Bei acht Threads kam Block 1 nach 208–253 ms. Bis Block 2 vergingen weitere 111–131 ms. Schon dort fehlte bei sofortiger Wiedergabe Material. Das größte Defizit über alle Blöcke betrug je Satz 91–253 ms. Trotz RTF unter 1 bei allen 15 Läufen wäre kein einziger Direkteinstieg lückenlos gewesen. Höchster RAM-Wert 4.341,4 MiB auf CPU, höchste VRAM-Reservierung 4.398 MiB auf GPU.

| Startregel für acht Threads | Lückenlos | Ton im Mittel | Spätester Ton | Ton unter 1 s |
|---|---:|---:|---:|---:|
| Kleinster Puffer je Satz, nur rückblickend | 15/15 | 571 ms | 1.026 ms | 14/15 |
| 260 ms ab Block 1 | 15/15 | 633 ms | 1.078 ms | 13/15 |
| 300 ms ab Block 1 | 15/15 | 673 ms | 1.118 ms | 13/15 |

300 ms lassen in diesem Lauf rund 47 ms Reserve gegenüber dem größten beobachteten Defizit. Zwölf Antworten lägen unter 800 ms. Bei Satz 4 wären es 844 ms, bei 7 rund 1.072 ms und bei 3 rund 1.118 ms. Das ist eine Simulation anhand der Empfangszeiten. Eine Messung pro Satz kann weder Lastspitzen noch die Streuung bei anderen Texten absichern.

**Vier Threads, nur Satz 3.** Die WAV ist bytegleich mit der Acht-Thread-Fassung. Die Gesamtzeit steigt von 5,015 auf 6,821 s, der RTF von 0,712 auf 0,969. Der Mindestpuffer wächst von 208 auf 467 ms, der erste Ton verschiebt sich von 1,026 auf 1,438 s. Ein fester Puffer von 300 ms hätte hier nicht gereicht. Kein Rückschluss auf andere Prozessoren aus dieser Einzelprobe.

## Signal und automatische Bewertungen

Die Stille in dieser Tabelle bezieht sich auf die Pegelkopie. Der F0-Wert mittelt die Mediane der Originale. Die drei MOS-Spalten bleiben getrennt.

| Variante | Sätze | F0 Hz | Spanne in Halbtönen | Stille ms | Sprechdauer s | Silben/s | Whisper | UTMOSv2 | NISQA-TTS | DNSMOS OVRL |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| piper-B | 0–14 | 333,5 | 9,39 | 166,7 | 2,559 | 4,41 | 0,959 | 1,665 | 3,794 | 2,918 |
| piper-B | 5–14 | 338,6 | 9,54 | 163,0 | 1,671 | 4,32 | 0,983 | 1,634 | 3,768 | 2,858 |
| qwen17-korpusref | 0–14 | 309,6 | 12,75 | 371,3 | 2,355 | 4,80 | 0,966 | 2,567 | 3,895 | 2,874 |
| qwen17-korpusref | 5–14 | 309,1 | 13,35 | 329,0 | 1,559 | 4,63 | 0,983 | 2,514 | 3,968 | 2,759 |
| qwen06-gpu | 0–14 | 342,7 | 11,55 | 100,7 | 2,309 | 4,82 | 0,971 | 2,707 | 4,031 | 2,821 |
| qwen06-gpu | 5–14 | 343,7 | 12,61 | 77,0 | 1,577 | 4,61 | 0,983 | 2,784 | 3,949 | 2,709 |
| qwen06-cpu | 0–14 | 348,0 | 11,96 | 148,7 | 2,371 | 4,85 | 0,966 | 2,492 | 4,030 | 2,702 |
| qwen06-cpu | 5–14 | 363,2 | 12,38 | 109,0 | 1,548 | 4,78 | 0,983 | 2,393 | 3,991 | 2,521 |
| qwen06-cpu-4t | 3 | 289,4 | 10,72 | 610,0 | 6,020 | 4,82 | 1,000 | 2,641 | 4,333 | 3,383 |

Für die kurzen Texte 5–14 liegt die GPU bei der Melodiespanne knapp vor der CPU. Bei „Die Tür ist zu.“ und „Die Tür ist zu?“ steigt die CPU-Spanne von 13,40 auf 16,43 Halbtöne. Teilt man die positiven F0-Messpunkte des Originals in fünf gleich große Gruppen, fällt der Median bei der Aussage zum Schluss von 355 auf 192 Hz. Bei der Frage steigt er von 438 auf 621 Hz. Die Whisper-Interpunktion allein würde diesen Unterschied übersehen. Oktavfehler der Tonhöhenerkennung sind möglich.

UTMOSv2 und DNSMOS bewerten die GPU im Mittel besser als die CPU. Bei NISQA-TTS liegen sie fast gleichauf. Auffällig ist [CPU-Satz 10](proben/qwen06-cpu/satz10.wav) mit UTMOSv2 1,656 und DNSMOS 1,802 trotz vollständigem Worttreffer. Bei „Wirklich?“ ist die Bewertung besonders von der Kürze abhängig. Die Schätzer sind für diese hohe deutsche Stimme nicht kalibriert. Sie belegen weder Stimmähnlichkeit noch passende Betonung.

## Einzelbefunde

In den 31 neuen Transkripten finden sich keine eindeutigen erfundenen Nachsätze, Abbrüche oder falschen Wörter. Unterschiede betreffen Satzzeichen und Zahlen. Das ist eine automatische Prüfung. Fehler im gesprochenen Audio können Whisper entgehen. Alle CPU-Läufe erreichten EOS. Die Zeiten sind Millisekunden ab Aufruf, der Puffer ist eine Zusatzdauer. Die CPU-Spalten gelten für acht Threads.

| Satz | GPU-Ton | CPU-Block 1 | Puffer | CPU-Ton | Beobachtung |
|---:|---:|---:|---:|---:|---|
| 0 | 3690 | 229 | 212 | 571 | Beide erkennen „Homi“. Bei Piper steht „Homie“. |
| 1 | 2740 | 222 | 199 | 471 | „Jetzt aus“ vollständig. |
| 2 | 4625 | 224 | 221 | 496 | CPU schreibt „minus 2 Grad“, GPU „minus zwei Grad“. |
| 3 | 6410 | 208 | 208 | 1026 | Beide Sätze vollständig. CPU mit 610 ms Anfangsstille, auch bei vier Threads. |
| 4 | 7560 | 224 | 219 | 763 | Beide schreiben „21,5 Grad“ und „20.32 Uhr“. CPU mit 320 ms Anfangsstille. |
| 5 | 1626 | 208 | 91 | 379 | Beide erkennen die Aussage „Die Tür ist zu.“ |
| 6 | 1762 | 211 | 99 | 400 | GPU mit Fragezeichen, CPU mit Punkt. Die CPU-Tonhöhe steigt am Ende stark. |
| 7 | 3017 | 222 | 210 | 982 | „Wirklich ausschalten“ vollständig. CPU mit 550 ms Anfangsstille. |
| 8 | 2488 | 221 | 226 | 467 | „Nur das kleine Licht“ korrekt. |
| 9 | 1849 | 221 | 253 | 544 | Beide erhalten die Verneinung „noch nicht aus“. |
| 10 | 1572 | 253 | 248 | 571 | Beide erkennen „Rot oder blau?“. Niedrige CPU-Klangwerte, gezielt nachhören. |
| 11 | 3144 | 208 | 234 | 512 | Drei Farben in der richtigen Reihenfolge. |
| 12 | 2570 | 216 | 216 | 492 | Beide erkennen „Timer“ und schreiben „15 Minuten“. |
| 13 | 3644 | 208 | 241 | 509 | „Bluetooth-Lautsprecher“ und Raum vollständig. |
| 14 | 985 | 223 | 96 | 389 | Beide erkennen „Wirklich?“. Kurze Clips mit 0,80 s auf GPU und 0,88 s auf CPU. |

## Versuchsaufbau

PC 1 am 18.12.2026 unter Windows 11, Ryzen 9 9950X3D, Radeon RX 7900 XTX, Windows-Treiber 32.0.32031.5009 laut Geräteklasse in der Registry. PyTorch 2.9.1+rocm7.2.1 meldet HIP 7.2.53211-158bd99533 und diese GPU. Kein NVIDIA-CUDA. Die Bezeichnung `cuda:0` kommt von der PyTorch-Schnittstelle für ROCm.

- Dieselben [15 Texte](../runde2/saetze.txt) in Reihenfolge 0 bis 14. Ein separater Prozess pro Serie, jeweils erst „Hallo, hier ist Homi.“ und pro Satz ein Lauf. Keine Parallelmessung. Das Modell und der Stimmprompt waren schon geladen. Referenz aus dem lokalen Korpus, `0966.wav`, mono, 24 kHz, 163.200 Samples (6,8 s). Transkript aus `erzeugt.tsv` wie in Runde 1 „Hersteller sollten verpflichtet werden, für Geräte, die am Internet hängen, jahrelang Sicherheitsupdates bereitzustellen.“ Keine Tonhöhenkorrektur.
- **Q1** verwendet [VoiceEngine](../../dienst/server.py) direkt mit dem 0,6B-Base-Pfad. Keine Dienstinstanz. Wie bei 1,7B bfloat16, SDPA, MIOpen aus, `create_voice_clone_prompt` vor dem Aufwärmen. Der installierte Python-Wrapper ist bytegleich mit [Qwens Quelltext](https://github.com/QwenLM/Qwen3-TTS/blob/022e286b98fbec7e1e916cb940cdf532cd9f488e/qwen_tts/inference/qwen3_tts_model.py#L513-L515). `non_streaming_mode=False` simuliert Texteingabe. `generate_voice_clone` gibt das Audio erst vollständig zurück. **Q3 entfällt** nach dem Auftragskriterium. Die historischen 1,7B-Zeiten bleiben die Kontrolle ohne Streaming.
- **Q2** nutzt [qwentts.cpp](https://github.com/ServeurpersoCom/qwentts.cpp/tree/f7e9ad57e01b2fb6a3f55785d683e09a19cc0153) als lokale CPU-DLL über die [C-API](https://github.com/ServeurpersoCom/qwentts.cpp/blob/f7e9ad57e01b2fb6a3f55785d683e09a19cc0153/src/qwen.h) ABI 6, Q8_0-Talker und F32-Codec. Ein Slot, kein Server. `qt_extract_voice_ref` berechnet vorab 1.024 Sprecherwerte und 16 × 85 Referenzcodes. ICL mit Text, nach dem Warmstart Wiederverwendung des Codec-Zustands. Das Callback kopiert jeden Float32-Block in den Arbeitsspeicher. [bau.py](bau.py) ersetzt in der lokalen Kopie von `backend.h` die automatische halbe logische Kernzahl durch `HOMI_THREADS` und bricht bei fehlender Setter-Funktion ab. Die Portausgabe bestätigte CPU mit acht bzw. vier Threads. Verwaltungs- und Mess-Threads nicht mitgezählt.
- Beide Wege nutzen Deutsch und Seed 7 je Aufruf, Temperatur 0,9, Top-k 50, Top-p 1,0 auf beiden Stufen, Wiederholungsstrafe 1,05, Tokenlimit `min(1024, max(64, 32 + 2 × Textlänge))`. Sampling, Quantisierung und Inferenzcode unterscheiden sich. Der Vergleich misst jeweils das ganze Verfahren auf PC 1. Geänderte Stimmen oder Zeiten lassen sich keiner einzelnen Ursache zuschreiben.
- Für `piper-B` und `qwen17-korpusref` kommen die ursprünglichen Spalten unverändert aus [Runde 2](../runde2/ergebnisse.tsv), MOS und Signalwerte aus [ki-bewertung.csv](../runde2/ki-bewertung.csv). Nur die fehlenden Zeiten bis zum Ton sind aus den vorhandenen Originalen ergänzt. Die 1,7B-Reihe enthält fünf alte Messungen aus Runde 1 ohne RAM-Werte. Die RAM-Mittel beider Gruppen beruhen dort auf zehn Sätzen.

### Zeit, Signal und Speicher

`perf_counter` läuft vom Syntheseaufruf bis einschließlich Zusammenfügen im RAM. GPU vorher und nachher synchronisiert. Die Ausgabedateien sind PCM16-Mono ohne hinzugefügte Wartezeiten. Kein Laden, Promptaufbau aus der Aufnahme, Aufwärmen, Dateischreiben, Whisper oder MOS in der Synthesezeit. Bei Ausgabe am Stück gilt erstes Audio = Gesamtzeit. Δ12 misst den Abstand zwischen dem Empfang von Block 1 und 2. RTF ist Gesamtzeit geteilt durch Audiodauer pro Satz. RAM ist das höchste Working Set laut psutil vor, nach und etwa alle 5 ms während der Synthese. Kurze Spitzen können fehlen. VRAM ist `torch.cuda.max_memory_reserved()` nach Zurücksetzen je Satz, inklusive Modell und bestehender Reservierung.

Für Block k mit Ankunft tₖ und zuvor gelieferten Nₖ Samples ist der kleinste Zusatzpuffer das Maximum von `tₖ − t₁ − Nₖ / Abtastrate` über alle Blöcke einschließlich Block 1. Nur bei null ist sofortiger Start lückenlos. Die [Rohdaten](messdaten/) enthalten sämtliche Zeiten und Samplezahlen. `erster_ton_s` entspricht wie in Runde 2 dem ersten Audio plus erforderlichem Puffer plus `stille_original_ms` in Sekunden. Bei Komplettausgabe entfällt der Puffer. Gemessen wird der Beginn des ersten nicht überlappenden 10-ms-Fensters mit mindestens −40 dBFS RMS. Bei 22.050 Hz wechseln 220 und 221 Samples. Die Schwelle nähert den Höreinsatz an. Audiohardware, Übertragungsweg und Geräuschumgebung bleiben außen vor.

`median_hz` stammt vom Original. Für die Vergleichskopien und alle neuen MOS-Eingaben rechnet soxr HQ auf 44,1 kHz um, dann ein konstanter Faktor auf −23,0 dBFS RMS über die ganze Datei, einschließlich Pausen. Keine Kompression oder Beschneidung. Die alten Hörkopien sind bytegleiche Übernahmen aus dem Blindtest. Gleicher RMS-Pegel garantiert keine identische empfundene Lautheit. Auf den Pegelkopien messen wir separat `median_pegel_hz`, Melodiespanne und `stille_anfang_ms`. Praat-Autokorrelation alle 10 ms bei 120–1.200 Hz, positive F0, Spanne = 12 × log₂(P90/P10). Sprechdauer vom ersten bis zum Ende des letzten aktiven Fensters inklusive Innenpausen. Silben nach der Sollzählung aus Runde 2 geteilt durch diese Dauer.

Whisper läuft offline auf den unveränderten Originalen mit linearer Interpolation auf 16 kHz, CPU int8, 16 Threads, Deutsch, Beam 1. Der Treffer ist die SequenceMatcher-Übereinstimmung der kleingeschriebenen Wortlisten ohne Satzzeichen. Für die MOS-Schätzungen verwenden [auswerten.py](auswerten.py) und das bestehende `.venv-m` die unveränderten Funktionen aus Runde 2. Das lokale Modul für Ein- und Ausgabe wird zur Laufzeit ersetzt, damit Caches und Ergebnisse in Runde 3 bleiben. UTMOSv2 Fold 0 mit Seed 42 und fünf Auszügen je Datei ohne Stille-Entfernung, NISQA-TTS im Verzeichnismodus mit Batch 1, DNSMOS P.835 mit kalibriertem OVRL, Verdoppelung kurzer Clips bis mindestens 9,01 s. [Details zu den drei Verfahren](../runde2/LIESMICH.md#automatische-bewertung-des-blindtests).

## Quellen, Versionen und Lizenzen

**Download insgesamt 3.482.303.502 Byte (3,482 GB)** an gespeicherten Nutzdaten. Davon 1.833.807.800 Byte für die 0,6B-Base-Dateien einschließlich Konfiguration und Vokabular, 1.639.878.592 Byte für die beiden GGUFs, 8.519.224 Byte für beide GitHub-Archive und 97.886 Byte für fünf Metadaten-Dateien. Kein Paketdownload. Nicht enthalten sind Protokollaufwand und die Anzeige der offiziellen Quellen bei der Recherche. Keine Verkehrsmessung. Der 682.293.092 Byte große Sprach-Tokenizer aus dem lokalen 1,7B-Base-Ordner wurde nach Prüfung gegen den SHA-256 der 0,6B-Revision nach Runde 3 kopiert. Alle vier Gewichte stimmen mit den HF-LFS-Prüfsummen überein.

- [QwenLM/Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS/tree/022e286b98fbec7e1e916cb940cdf532cd9f488e), `022e286b98fbec7e1e916cb940cdf532cd9f488e`, [qwen-tts 0.1.1](https://pypi.org/project/qwen-tts/0.1.1/), [Qwen 0.6B Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base/tree/5d83992436eae1d760afd27aff78a71d676296fc) samt Codec `5d83992436eae1d760afd27aff78a71d676296fc`, Apache-2.0. Vorhandenes Qwen-venv mit Python 3.12.15, Transformers 4.57.3, NumPy 2.5.4, psutil 7.2.2, Parselmouth 0.4.7 und soxr 1.1.0.
- [ServeurpersoCom/qwentts.cpp](https://github.com/ServeurpersoCom/qwentts.cpp/tree/f7e9ad57e01b2fb6a3f55785d683e09a19cc0153) `f7e9ad57e01b2fb6a3f55785d683e09a19cc0153`, MIT. [Dort verlinkte GGUFs](https://huggingface.co/Serveurperso/Qwen3-TTS-GGUF/tree/b7ee2e8c7459c3bea99da23e3d178125a7d1713c) `b7ee2e8c7459c3bea99da23e3d178125a7d1713c`, Apache-2.0 laut Modellkarte. Als vom Port unterstützten alternativen ggml-Quellbaum das unveränderte lokale Archiv aus Runde 2 neu entpackt, ggml 0.27.0, `a05c9922613c6a2230dbb1d0de679519ecafb4f0`, MIT. Keine zusätzliche Submodulquelle geladen. MSVC 19.51.36260.0, Ninja 1.12.0, CMake 4.0.0-rc5, Release, AVX-512, OpenMP aus. Beim ZIP-Build meldet die DLL intern „unknown“. Die Revision stammt aus der GitHub-API und dem archivierten Quellstand.
- Whisper wie [Runde 2](../runde2/LIESMICH.md), Python 3.14.7, faster-whisper 1.2.1 (MIT), CTranslate2 4.9.1, NumPy 2.5.5. Lokaler Large-v3-Turbo-Snapshot `0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf`, keine eigene Lizenzangabe im Snapshot. Alte Messreihen mit Qwen 1,7B Base `fd4b254389122332181a7c3db7f27e918eec64e3` (Apache-2.0) und Piper 1.8.0 (GPL-3.0-or-later, lokales E441-Gewicht ohne eigene Lizenzangabe).
- Bestehendes MOS-venv aus Runde 2 mit Python 3.12.15, PyTorch 2.9.1 CPU, Transformers 4.49.0, timm 1.0.15, ONNX Runtime 1.22.1, librosa 0.11.0, soxr 1.0.0, NumPy 2.2.6, Parselmouth 0.4.7. Lizenzangaben und Stände aus der [lokalen Dokumentation](../runde2/LIESMICH.md#messweise-quellen-und-lizenzen). UTMOSv2 1.3.1.dev0 `cc2700db57bb83ee13dc31ebe1b868c254e15d09`, Gewichte `506474f2b33dc77c234d668cc419be1861899cad`, MIT. NISQA-TTS v1.0 `fe84f0f252abec382b24367d5b22498a7ce34dbb`, Code MIT, **Gewichte CC BY-NC-SA 4.0, nur nichtkommerziell**. DNSMOS P.835 `785ab12275d5cf9341c5e946b0eee9f8825ece3b`, Code MIT, übrige Inhalte CC BY 4.0, keine gesonderte ONNX-Lizenz festgestellt. Nur lokale Auswertung.

### SHA-256

| Datei | SHA-256 |
|---|---|
| 0,6B model.safetensors | `180b3b10eb1c9f1b4db7806d5475bae3071c0243c299d49926bab1da3b6946f6` |
| speech_tokenizer/model.safetensors | `836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258` |
| qwen-talker-0.6b-base-Q8_0.gguf | `d54dbaf10591421fa764ed630d764efa717ae40cd959bd48c66d4eb1af226426` |
| qwen-tokenizer-12hz-F32.gguf | `b16b95557c7c7340a121757bd6855b9609e1cf4ad3fad0778b89393293ae5f3d` |
| Referenz 0966.wav | `7d4d6fad37e553df9b8eafd1fdd704e4a05c2088cd90b94dbb2ed786a74ed5cf` |
| Whisper model.bin | `e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da` |
| UTMOSv2 fold0_s42_best_model.pth | `c8149d988e4bbf3f347e6966b5d769de347a5f8c59ffca1dc4bd4bf5b8585e57` |
| NISQA nisqa_tts.tar | `c556a954cd9536360b4fe6f524ad432816509cd22f436f345b281a7851360656` |
| DNSMOS sig_bak_ovr.onnx | `269fbebdb513aa23cddfbb593542ecc540284a91849ac50516870e1ac78f6edd` |
| 1,7B Base, lokaler Bestand | `38fc7fc51c5e776e840414b6fd443962e9411b9654888fd7913e4da643cb857c` |
| Piper B, laut Runde 2 | `571c84c1b81383dc3a93027f553c29c2c13cd90b02cbe7e7c251070f103a2575` |

## Prüfung und Wiederholung

Aus `runde3` in einem eigenen PowerShell-Fenster starten. Für die Abnahme genügt der aktive Prüfaufruf. Die auskommentierten Schritte zeigen die Reihenfolge für eine Neueinrichtung oder Neuauswertung. Die Synthese verweigert das Überschreiben bereits vorhandener Originale. Die Auswertung schreibt die abgeleiteten Dateien neu.

```powershell
. ([scriptblock]::Create((Get-Content .\lokal.ps1 -Raw)))
# & $py -I -B -X utf8 quellen.py info
# & $py -I -B -X utf8 quellen.py base
# & $py -I -B -X utf8 quellen.py gguf
# & $py -I -B -X utf8 bau.py
# & .\build\test-abi-c.exe
# & $py -I -B -X utf8 -u messen.py qwen06-gpu
# & $py -I -B -X utf8 -u messen.py qwen06-cpu
# & $py -I -B -X utf8 -u messen.py qwen06-cpu-4t
# & $py -I -B -X utf8 -u auswerten.py pegel
# & $whisper -I -B -X utf8 -u auswerten.py whisper
# & $mos -I -B -X utf8 -u auswerten.py utmos
# & $mos -I -B -X utf8 -u auswerten.py mos
# & $py -I -B -X utf8 -u auswerten.py tabelle
& $py -I -B -X utf8 -u pruefen.py
```

[pruefen.py](pruefen.py) prüft 61 eindeutige Schlüssel, Originale, Pegelkopien, Messwerte, Blockzeiten, Zuordnung der Altwerte, Modellprüfsummen und HF-Tokenmuster. [Vorher](vorher.sha256) und [nachher](nachher.sha256) stimmen byteweise überein. Auch alle 231 Einträge aus dem vorhandenen MOS-Prüfbestand der Vorrunde stimmen. Das belegt die Integrität der geprüften Dateien. Es gibt keinen systemweiten Vorher-Nachher-Vergleich. Spätere Einträge in den persönlichen Bewertungsbogen ändern dessen Hash.

| Geschützte Datei in Runde 2 | SHA-256 vorher und nachher |
|---|---|
| ergebnisse.tsv | `f95ca15bcd38b572dddd0015040a3c3200fa8082fa6783401f318f47d1a9e90e` |
| ki-bewertung.csv | `b98f920762ff96e2ef0bad2fc7035467283544ba9fc638eeb2bf1a94d0dd931e` |
| blind/bewertung.csv | `07eb8922b1a76125d513582bba9ab254beced54cbb0d7fbd3d37cf25fc2c91b6` |

**Laufhinweise.** Die Gerätedaten stammen aus Registry und PyTorch, da die CIM-Abfrage mit „Zugriff verweigert“ endete. Die ersten Metadatenabrufe über curl scheiterten mit `SEC_E_NO_CREDENTIALS` vor der Datenübertragung. Python requests mit Zertifikatsprüfung funktionierte ohne HF-Token. Beim Build war `vswhere.exe` nicht im Suchpfad. Die direkte MSVC-Initialisierung, der Build und der ABI-Test waren erfolgreich. Meldungen zu fehlendem FlashAttention und SoX, alten Cache- und Modellparametern sowie abgeschalteten CUDA-Optionen bei UTMOS verhinderten keine Messung. Modell-, Cache-, Build- und Audiodateien bleiben lokal. Keine Verbindung zu PC 2, kein HA-Zugriff, kein Dienststart und keine Änderung der Produktivstimme.
