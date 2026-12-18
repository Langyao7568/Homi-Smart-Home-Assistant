# Homi – Hörproben auf PC 1

Messung vom 17.12.2026 unter Windows mit der Radeon RX 7900 XTX und ROCm. Die [27 WAVs](proben/) sind nach `<variante>-satzN.wav` benannt. Die fünf Zeilen in [saetze.txt](saetze.txt) entsprechen der Reihe nach `satz0` bis `satz4`. Die [Einzelmessungen](ergebnisse.tsv) enthalten auch Solltext und Whisper-Transkript. Für den Hörvergleich jeweils dieselbe Satznummer öffnen.

## Mittelwerte

| Variante | Gerät | n | Erstes Audio (s) | Gesamt (s) | Audio (s) | RTF | VRAM-Spitze (MiB) | F0-Median (Hz) | Whisper |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| piper-e441-B | CPU | 5 | 0,078 | 0,078 | 4,581 | 0,018 | – | 321,6 | 0,893 |
| qwen17-g3 | GPU | 5 | 5,360 | 5,360 | 4,800 | 1,050 | 5890,4 | 356,4 | 0,909 |
| cosyvoice3-klon | GPU | 5 | 4,310 | 4,310 | 4,688 | 0,930 | 4036,4 | 254,8 | 0,920 |
| qwen17-korpusref | GPU | 5 | 4,977 | 4,977 | 4,448 | 1,129 | 5620,4 | 310,6 | 0,931 |
| cosyvoice3-stream | GPU | 5 | 2,070 | 6,245 | 4,688 | 1,366 | 4060,0 | 255,8 | 0,920 |
| cosyvoice3-cpu | CPU | 2 | 204,847 | 204,847 | 4,840 | 48,983 | – | 199,4 | 1,000 |

Alle Spalten sind arithmetische Mittel der Einzelwerte. Die VRAM-Spalte mittelt die je Satz reservierten Spitzen, die F0-Spalte die Mediane der stimmhaften Abschnitte. Der RTF ist die Rechenzeit geteilt durch die Audiodauer. Werte unter 1 bedeuten, dass der Satz schneller erzeugt wurde, als seine Wiedergabe dauert.

**Streaming.** Bei allen fünf Eingaben lieferte CosyVoice zwei oder drei Audioblöcke. Der erste Block kam nach 1,913–2,113 s und enthielt jeweils 1,04 s Audio. Laut Laufprotokoll folgte der zweite Block erst 2,07–2,29 s später. Eine sofortige Wiedergabe ab dem ersten Block hätte daher bei allen fünf Sätzen eine Pause verursacht. Die WAVs enthalten die aneinandergefügten Audiodaten ohne Wartezeiten.

**CPU-Zusatztest.** Für `satz1` brauchte CosyVoice 158,448 s bei 2,52 s Audio (RTF 62,876), für `satz3` 251,247 s bei 7,16 s Audio (RTF 35,090). Einschließlich Laden und Aufwärmen blieb der Lauf unter zehn Minuten. Die CPU-Zeile umfasst nur diese beiden Sätze.

**Zahlensatz.** Bei `satz4` schrieb Whisper in allen fünf Varianten „21,5 Grad“ und „20.32 Uhr“. Das ergibt jeweils 0,727 gegen den ausgeschriebenen Solltext.

## Stimmen und Referenzen

- **A · piper-e441-B** verwendet `..\leicht\paket-e441\de_DE-homi-medium.onnx` ohne Referenz zur Laufzeit. Die Synthese überschreibt die Modellvorgaben mit `noise_scale=0.4`, `noise_w_scale=0.5` und `length_scale=1.0`. ONNX Runtime läuft ausschließlich über den CPU-Provider mit acht Intra-Op-Threads und einem Inter-Op-Thread.
- **B · qwen17-g3** verwendet `..\kandidaten\de-1.wav` und das Transkript „Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. Soll ich gute Nacht sagen?“ Nach der Synthese senkt `lower_pitch` aus `..\dienst\tonhoehe.py` die Tonhöhe per PSOLA um 2,5 Halbtöne. Die Zeit dafür ist enthalten.
- **C · cosyvoice3-klon** verwendet Fun-CosyVoice3-0.5B-2512 in FP32 für Zero-Shot-Synthese. Die deutsche Referenz und die deutschen Eingabetexte geben die Sprache vor. Wie im lokalen Beispiel beginnt der Referenztext mit `You are a helpful assistant.<|endofprompt|>`. Die Synthese läuft mit `text_frontend=False`. Die vorberechneten Referenzmerkmale bleiben im Speicher. Die ONNX-Vorverarbeitung erfolgt auf der CPU. Sprachmodell, Flow und Vocoder laufen auf der GPU.
- **D · qwen17-korpusref** verwendet dieselbe Aufnahme und dasselbe Transkript wie C, ohne nachträgliche Tonhöhenänderung. B und D nutzen `VoiceEngine` aus `..\dienst\server.py` mit Qwen3-TTS-12Hz-1.7B-Base, Deutsch, bfloat16, SDPA und deaktiviertem MIOpen. Der Server wird dabei nicht gestartet.
- **E · cosyvoice3-stream** verwendet C mit `stream=True`. Die anfängliche Blockgröße wird vor jeder Eingabe auf 25 Tokens zurückgesetzt, da die lokale Implementierung sie während der Ausgabe erhöht. Die WAV enthält alle Blöcke in Reihenfolge.
- **cosyvoice3-cpu** verwendet C ohne Streaming für die beiden geforderten Sätze. Die GPU war für den Prozess ausgeblendet. PyTorch war auf acht Intra-Op-Threads eingestellt. Der Lauf hatte ein Zeitlimit von 590 Sekunden.

**Gemeinsame G3-Referenz für C, D, E und den CPU-Test** ist [0966.wav](../leicht/korpus/wav/0966.wav) mit 6,80 s. Der Text aus `..\leicht\korpus\erzeugt.tsv` lautet „Hersteller sollten verpflichtet werden, für Geräte, die am Internet hängen, jahrelang Sicherheitsupdates bereitzustellen.“ In `whisper.tsv` hat der Clip einen Treffer von 1,000. Die normalisierten Wortlisten von Referenz und Testsätzen haben keine gemeinsamen Wörter. Der G3-Korpus enthält bereits die PSOLA-Absenkung.

## Messweise

Ein Prozess pro Variante, alle Läufe nacheinander. Vor jeder Serie wurde „Hallo, hier ist Homi.“ einmal vollständig synthetisiert. Modellstart, Referenzaufbereitung, Aufwärmen, Dateischreiben und Auswertung zählen nicht zur Synthesezeit. Qwen und CosyVoice starten jeden Satz mit Seed 7. Einzelmessungen können durch Auslastung und Sampling schwanken.

Die Zeitmessung mit `perf_counter` umfasst pro Eingabe die vollständige Synthese einschließlich Zusammenfügen der Audiodaten. Außer bei E wird der komplette Text einer Zeile als eine Ausgabe behandelt, auch wenn Piper intern mehrere Teilsätze erzeugt. Bei E zählt der erste nicht leere, im CPU-Speicher verfügbare Block. Die Spalte `chunks` zählt die ausgegebenen Blöcke. Die GPU wird vor und nach der Messung synchronisiert. Vor jedem Satz werden die Spitzenzähler zurückgesetzt. `torch.cuda.max_memory_reserved()` schließt Modell und bereits reservierten PyTorch-Speicher ein. Andere Prozesse und Speicher außerhalb des PyTorch-Allocators sind darin nicht enthalten.

Alle Dateien sind Mono-PCM mit 16 Bit, Piper mit 22.050 Hz und die übrigen Modelle mit 24.000 Hz. Die Auswertung liest die gespeicherten WAVs. Parselmouth ermittelt wie in `direkt.py` den Median der positiven Frequenzen aus `to_pitch_ac` mit 10 ms Schrittweite und 120–1.200 Hz.

Whisper läuft lokal mit `mobiuslabsgmbh/faster-whisper-large-v3-turbo`, Snapshot `0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf` aus dem HF-Cache, CPU int8 und 16 Threads. Wie in `filter_whisper.py` werden die Daten linear auf 16 kHz umgerechnet und mit `language="de"`, `beam_size=1` transkribiert. Der Treffer ist die Ähnlichkeit der kleingeschriebenen Wortlisten nach Ersetzen der Satzzeichen durch Leerzeichen (`SequenceMatcher.ratio()`, 0 bis 1). Ziffern und ausgeschriebene Zahlen bleiben verschieden. Dieser Wert allein erlaubt keine Aussage zur Aussprache oder zum Klang.

## Lokale Umgebungen und Wiederholung

Alle Pfade beziehen sich auf PC 1. Die Modelle für Qwen und CosyVoice liegen jeweils im Ordner `models` neben der zugehörigen `.venv`. CosyVoice nutzt die vorhandenen Quellen in `sources\CosyVoice` einschließlich der Windows-Anpassungen für SoundFile und ONNX.

| Zweck | Python | Umgebung |
|---|---|---|
| Piper 1.8.0, ONNX Runtime 1.32.0 | 3.12.11 | `F:\piper-train\.venv` |
| Qwen 0.1.1, Parselmouth 0.4.7 | 3.12.15 | `F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv` |
| CosyVoice3 | 3.12.15 | `F:\Wuxia\neues-spiel-konzepte\audio\stimmen-cosyvoice\.venv` |
| faster-whisper 1.2.1 | 3.14.7 | `F:\EZ Tech & Solutions\virtueller-prototyp\voice\.venv` |

Beide GPU-Umgebungen enthalten PyTorch 2.9.1+rocm7.2.1. Der Starter ruft jede Umgebung mit `-I -B -X utf8` auf. Die Skripte nutzen lokale Modellpfade und Offline-Modi, leiten temporäre Dateien und Caches nach `.laufzeit\` und schreiben die Rohmessungen nach `messdaten\`.

In PowerShell aus dem Arbeitsordner starten. Ein vollständiger Lauf überschreibt die gleichnamigen WAVs, Rohdaten und die TSV. Die Prüfung gibt die aktuellen Tabellenzeilen aus. Diese Dokumentation hält den ursprünglichen Messlauf fest.

```powershell
$py = 'F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv\Scripts\python.exe'
& $py -I -B -X utf8 .\skripte\start.py
& $py -I -B -X utf8 .\skripte\pruefen.py
```

Für eine erneute Auswertung vorhandener Aufnahmen genügt `& $py -I -B -X utf8 .\skripte\start.py median whisper`. Einzelne Varianten können mit ihrem Namen vor `median whisper` angegeben werden.

## Hinweise zum Lauf

Alle vorgesehenen Messungen einschließlich Streaming und CPU-Zusatztest gelangen lokal. Es gab keine Downloads, Installationen oder Verbindungen zu PC 2 oder Home Assistant.

- Qwen meldete fehlendes FlashAttention und SoX. Die lokale Synthese lief mit PyTorch-SDPA und WAV-Eingaben durch.
- CosyVoice meldete fehlende Textnormalisierung und eine Warnung zum Sliding Window bei SDPA. Die Eingaben wurden wie vorgesehen direkt verarbeitet. Beim CPU-Test meldete ROCm nach Ausblenden der GPU `Failed to get device count`. Die Geräteprüfung bestätigte CPU-Betrieb.
- Windows blockierte einen ersten PowerShell-Starter mit „Ausführung von Skripts auf diesem System deaktiviert“. Der Python-Starter ersetzt ihn. Die Systemrichtlinie blieb unverändert.
