# Homi-Stimme

Homi-Stimme stellt die geklonte deutsche Stimme DE 1 (`homi-de1`) per Wyoming-TTS bereit. Das lokale Modell Qwen3-TTS-12Hz-1.7B-Base berechnet den Klon-Prompt beim Start. Der Dienst lauscht nach einem kurzen Aufwärmsatz auf TCP-Port `10210` und protokolliert dann `bereit`.

Server und Benchmark deaktivieren MIOpen unter ROCm standardmäßig über `torch.backends.cudnn.enabled`. MIOpen sucht und kompiliert bei neuen Faltungsgrößen Kernel, was die erste Synthese eines Satzes auf der lokalen Radeon verzögert hat. Für einen gezielten Vergleich lässt sich das Backend mit `--miopen` bei `server.py` und `bench.py` einschalten. MIOpen-Cache-Variablen sind nur für solche Läufe relevant.

## Qwen06 auf der CPU

Mit `--engine qwen06` spricht derselbe Wyoming-Dienst als `homi-de1` mit Qwen3-TTS 12 Hz 0,6B Base. Ohne Engine-Argument bleibt G3 aktiv. Piper und G3 erzeugen weiterhin ganze Sätze. Qwen06 streamt auch bei einer einzelnen `Synthesize`-Anfrage innerhalb des Satzes.

Lokaler Start aus `dienst` mit dem Dienst-Python und den bereits vorhandenen Dateien aus [Runde 3](../vergleich-2026-12/runde3/LIESMICH.md). Der direkte Start setzt keine Webhooks.

```powershell
$r3 = '..\vergleich-2026-12\runde3'
$env:HOMI_QWEN_LIB = Join-Path $r3 'build\qwen.dll'
$env:HOMI_QWEN_TALKER = Join-Path $r3 'modelle\gguf\qwen-talker-0.6b-base-Q8_0.gguf'
$env:HOMI_QWEN_CODEC = Join-Path $r3 'modelle\gguf\qwen-tokenizer-12hz-F32.gguf'
python -B server.py --uri tcp://localhost:10210 --engine qwen06 --qwen-threads 8
```

| Argument | Vorgabe oder Umgebungsvariable |
|---|---|
| `--qwen-lib` | `HOMI_QWEN_LIB`, native Bibliothek mit ABI 6 |
| `--qwen-talker` | `HOMI_QWEN_TALKER`, Base Q8_0 als GGUF |
| `--qwen-codec` | `HOMI_QWEN_CODEC`, 12-Hz-Tokenizer F32 als GGUF |
| `--qwen-ref-audio` | `HOMI_QWEN_REF_AUDIO`, sonst `../leicht/korpus/wav/1376.wav`, mono mit 24 kHz und 16 Bit PCM |
| `--qwen-ref-text` | `HOMI_QWEN_REF_TEXT`, sonst das Transkript zu 1376 aus `erzeugt.tsv` |
| `--qwen-threads` | 8 CPU-Threads. Der Build aus Runde 3 liest dafür beim Laden `HOMI_THREADS`. |
| `--qwen-puffer-ms` | Ohne Angabe automatisch bis 560 ms. Eine Zahl wählt eine feste Wartezeit ab dem ersten hörbaren Block, 0 schaltet sie aus. |
| `--seed` | 8 je Satz bei Qwen06, weiterhin 7 bei G3 |

Argumente gehen den Umgebungsvariablen vor. Bei abweichender Referenz immer Aufnahme und wortgetreuen Text gemeinsam setzen. Die Referenz bleibt lokal. In `start.ps1` wählt `-Engine qwen06` die Engine mit denselben Umgebungsvariablen, `-QwenThreads` und optional `-QwenPufferMs`. Die zusätzliche Kommateilung ist dort für Qwen06 standardmäßig aus. Der Wrapper verwendet die vorhandenen Betriebs- und Webhook-Einstellungen. Für einen reinen Loopback-Test den direkten Aufruf oben verwenden.

**Abhängigkeiten.** Getestet mit 64-Bit-Python 3.12, NumPy, regex und Wyoming. Die Bindung nutzt `ctypes` aus Python. Kein PyTorch, ROCm oder GPU-Modell für Qwen06 erforderlich. Nur den passenden [CPU-Build](../vergleich-2026-12/runde3/bau.py) für die Zielhardware einsetzen. Der lokale Build nutzt AVX-512, unveränderte Upstream-Builds kennen die Thread-Anpassung nicht. Bibliothek und GGUFs werden weder mitgeliefert noch heruntergeladen. Qwen3-TTS und die GGUFs stehen unter Apache-2.0, qwentts.cpp und ggml unter MIT. [Versionen und Herkunft](../vergleich-2026-12/runde3/LIESMICH.md#quellen-versionen-und-lizenzen).

**Ablauf.** Die Engine lädt einmalig den Talker und den Codec, berechnet Sprechereinbettung und Referenzcodes und spricht „Hallo, hier ist Homi.“ vor dem Öffnen des Ports. Der Codec liefert zunächst 80, 160 und 320 ms, danach bis 640 ms Audio je Callback. Pro Satz bleiben vor dem ersten 10-ms-Fenster ab −40 dBFS RMS höchstens 30 ms erhalten. Innenpausen bleiben erhalten. Während der einmaligen Wartezeit pro Antwort rechnet der Codec weiter. Automatisch wartet der Dienst höchstens 560 ms und zieht die Länge des ersten nutzbaren Blocks von 640 ms ab, mindestens bis auf null. Danach sendet er die Blöcke direkt als Mono-PCM mit 24 kHz. Der Ton-Webhook folgt dem ersten tatsächlich gesendeten Block.

**Tonlage.** Für Qwen06 bestimmen Referenz und Seed die Tonlage. `--pitch` ist ein Alias für `--tonhoehe`. Qwen06 akzeptiert hier nur 0, da PSOLA auf einzelnen Blöcken größere Signalsprünge an den Übergängen erzeugte. Die Angaben zur satzweisen Absenkung weiter unten gelten für G3. [Messwerte, Lastgrenzen und Hörproben](../vergleich-2026-12/stufe2/LIESMICH.md).

### Diensttests auf PC 1

Im Ordner `dienst` mit dem gemeinsamen Python-Suchpfad für Dienst und Piper, lokalem Piper-Modell und praat-parselmouth. Die Qwen06-Unit-Tests verwenden Attrappen. Alle Tests liefen ohne Überspringen.

```powershell
python -B -m unittest discover -s . -p 'test_*.py'
```

```text
........................................................
----------------------------------------------------------------------
Ran 56 tests in 3.372s

OK
```

Zusätzlich aus `vergleich-2026-12/stufe2` mit `python -B messen.py qwen06 --client-test` die beiden Aufrufe aus `test_client.py` am echten Dienst geprüft. Beide lieferten 24 kHz. Der erste Block kam bei Einzelanfrage nach 892 ms und bei Texteingabe in Teilen nach 857 ms, noch vor dem restlichen Text und `SynthesizeStop`.

## Zahlen und Uhrzeiten

`zahlen_de.py` schreibt jeden fertigen Satz vor Qwen in deutsche Sprechform um: `20:32 Uhr` wird zu „zwanzig Uhr zweiunddreißig“, `-0,5` zu „minus null Komma fünf“, `°C` zu „Grad“, `%` zu „Prozent“ und `7.12.` zu „siebter Zwölfter“. Daten wie „am 7. Dezember“ beenden im Streaming keinen Satz. Tests: `python -m unittest test_zahlen_de` mit dem Interpreter des Dienstes.

## Tonhöhe

`tonhoehe.py` senkt jeden fertigen Satz per PSOLA (praat-parselmouth) um 2,5 Halbtöne. Die Klangfarbe und die Satzmelodie bleiben dabei erhalten. Der Faktor wird pro Satz nachgeregelt, die Pitch-Grenzen liegen bei 180 bis 1000 Hz. Eine Obergrenze von 650 Hz hatte „Hallo!“ und „Homi!“ um eine Oktave gedrückt. Einstellbar ist das mit `--tonhoehe` (Halbtöne, `0` = aus). Schlägt die Absenkung fehl oder ist der Clip kürzer als 0,15 s, läuft der Satz unverändert weiter. Tests: `python -m unittest test_tonhoehe`. Die Hörproben liegen unter `proben\tiefer\`.

## Ton-Start für Home Assistant

Mit `--ha-webhook <URL>` schickt der Dienst pro Antwort genau einmal `POST {"ereignis": "ton_start"}` an die URL. Das passiert in dem Moment, in dem der erste Audio-Chunk nach der Tonhöhen-Absenkung an den Client geht. Homis Mund auf dem Tablet startet damit erst, wenn wirklich Ton kommt. Der Aufruf läuft in einem eigenen Thread mit 1 s Timeout, Fehler werden nur geloggt, die Synthese wartet nie darauf. `start.ps1` setzt standardmäßig den Home-Assistant-Webhook `homi-ton-…`, `-HaWebhook ''` schaltet ihn ab. Tests: `python -m unittest test_ton_webhook`.

## Auf PC 2 starten

Unter `C:\Homi\stimme` liegen `dienst\`, `model\Qwen3-TTS-12Hz-1.7B-Base\` und `ref\de-1.wav`. Mit `-Root` lässt sich ein anderer Basisordner verwenden. `uv` muss für die Einrichtung auf dem `PATH` liegen. In Windows PowerShell als Administrator unter dem Benutzerkonto ausführen, das den Dienst betreiben soll.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'C:\Homi\stimme\dienst\setup-pc2.ps1' -Root 'C:\Homi\stimme'
```

Die geplante Aufgabe `Homi Stimme` startet bei der nächsten Anmeldung. Für einen manuellen Start `dienst\start.ps1` mit demselben `-Root` aufrufen. Das Log liegt unter `logs\homi-stimme.log`. Die Firewall-Regel erlaubt TCP `10210` von `HA-ADRESSE` und `PC1-ADRESSE`.

## In Home Assistant einbinden

1. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** die Integration **Wyoming Protocol** wählen. Als Host `PC2-ADRESSE` und als Port `10210` eintragen. [Wyoming-Dokumentation](https://www.home-assistant.io/integrations/wyoming/)
2. Unter **Einstellungen → Sprachassistenten** Homis Assist-Pipeline öffnen. Bei **Text-zu-Sprache** den Dienst `homi-stimme` und die Stimme `homi-de1` (**DE 1**) für Deutsch auswählen. [Anleitung zur Assist-Pipeline](https://www.home-assistant.io/voice_control/voice_remote_local_assistant/)

## Lokal testen

Im Ordner `dienst` den vorhandenen Interpreter verwenden. Das folgende Beispiel startet den Server auf dem Loopback-Interface.

```powershell
$python = 'F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv\Scripts\python.exe'
& $python -B .\server.py --uri tcp://127.0.0.1:10210
```

In einer zweiten PowerShell mit demselben Interpreter `test_client.py` ausführen. Der Client verwendet unterschiedliche neue Sätze für `Synthesize` und Streaming. `bench.py` misst `bfloat16` und `float32` ohne Server, standardmäßig mit MIOpen aus. Die Ergebnisse stehen in [MESSUNG.md](MESSUNG.md), die WAV-Dateien unter `proben\`.
