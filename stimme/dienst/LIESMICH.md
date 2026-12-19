# Homi-Stimme

Homi-Stimme stellt die geklonte deutsche Stimme DE 1 (`homi-de1`) per Wyoming-TTS bereit. Das lokale Modell Qwen3-TTS-12Hz-1.7B-Base berechnet den Klon-Prompt beim Start. Der Dienst lauscht nach einem kurzen Aufwärmsatz auf TCP-Port `10210` und protokolliert dann `bereit`.

Server und Benchmark deaktivieren MIOpen unter ROCm standardmäßig über `torch.backends.cudnn.enabled`. MIOpen sucht und kompiliert bei neuen Faltungsgrößen Kernel, was die erste Synthese eines Satzes auf der lokalen Radeon verzögert hat. Für einen gezielten Vergleich lässt sich das Backend mit `--miopen` bei `server.py` und `bench.py` einschalten. MIOpen-Cache-Variablen sind nur für solche Läufe relevant.

## Qwen06 auf der CPU

Mit `--engine qwen06` spricht derselbe Wyoming-Dienst als `homi-de1` mit Qwen3-TTS 12 Hz 0,6B Base. Ohne Engine-Argument bleibt G3 aktiv. Piper und G3 erzeugen weiterhin ganze Sätze. Qwen06 streamt auch bei einer einzelnen `Synthesize`-Anfrage innerhalb des Satzes.

Lokaler Start aus `dienst` mit dem Dienst-Python und den bereits vorhandenen Dateien aus [Runde 3](../vergleich-2026-12/runde3/LIESMICH.md). Das Beispiel deaktiviert auch einen über die Umgebung gesetzten Stimmwechsel-Webhook.

```powershell
$r3 = '..\vergleich-2026-12\runde3'
$env:HOMI_QWEN_LIB = Join-Path $r3 'build\qwen.dll'
$env:HOMI_QWEN_TALKER = Join-Path $r3 'modelle\gguf\qwen-talker-0.6b-base-Q8_0.gguf'
$env:HOMI_QWEN_CODEC = Join-Path $r3 'modelle\gguf\qwen-tokenizer-12hz-F32.gguf'
python -B server.py --uri tcp://localhost:10210 --engine qwen06 --qwen-threads 8 --ha-stimmwechsel-webhook=
```

| Argument | Vorgabe oder Umgebungsvariable |
|---|---|
| `--qwen-lib` | `HOMI_QWEN_LIB`, native Bibliothek mit ABI 6 |
| `--qwen-talker` | `HOMI_QWEN_TALKER`, Base Q8_0 als GGUF |
| `--qwen-codec` | `HOMI_QWEN_CODEC`, 12-Hz-Tokenizer F32 als GGUF |
| `--qwen-ref-audio` | `HOMI_QWEN_REF_AUDIO`, sonst `../leicht/korpus/wav/1376.wav`, mono mit 24 kHz und 16 Bit PCM |
| `--qwen-ref-text` | `HOMI_QWEN_REF_TEXT`, sonst das Transkript zu 1376 aus `erzeugt.tsv` |
| `--qwen-threads` | 8 CPU-Threads. Der Build aus Runde 3 liest dafür beim Laden `HOMI_THREADS`. |
| `--qwen-start` | `HOMI_QWEN_START`, standardmäßig `adaptiv`, alternativ `fest` |
| `--qwen-start-max-ms` | `HOMI_QWEN_START_MAX_MS`, Frist für `adaptiv` ab Synthesebeginn des ersten Satzes, standardmäßig 2250 ms |
| `--qwen-puffer-ms` | Nur bei `fest`. Ohne Angabe automatisch bis 560 ms. Eine Zahl wählt eine feste Wartezeit ab dem ersten hörbaren Block, 0 schaltet sie aus. |
| `--seed` | 8 je Satz bei Qwen06, weiterhin 7 bei G3 |

Argumente gehen den Umgebungsvariablen vor. Bei abweichender Referenz immer Aufnahme und wortgetreuen Text gemeinsam setzen. Die Referenz bleibt lokal. In `start.ps1` wählt `-Engine qwen06` die Engine mit denselben Umgebungsvariablen, `-QwenThreads` und optional `-QwenPufferMs`. Die zusätzliche Kommateilung ist dort für Qwen06 standardmäßig aus. Der Wrapper verwendet die vorhandenen Betriebs- und Webhook-Einstellungen. Für einen reinen Loopback-Test den direkten Aufruf oben verwenden.

**Abhängigkeiten.** Getestet mit 64-Bit-Python 3.12, NumPy, regex und Wyoming. Die Bindung nutzt `ctypes` aus Python. Kein PyTorch, ROCm oder GPU-Modell für Qwen06 erforderlich. Nur den passenden [CPU-Build](../vergleich-2026-12/runde3/bau.py) für die Zielhardware einsetzen. Der lokale Build nutzt AVX-512, unveränderte Upstream-Builds kennen die Thread-Anpassung nicht. Bibliothek und GGUFs werden weder mitgeliefert noch heruntergeladen. Qwen3-TTS und die GGUFs stehen unter Apache-2.0, qwentts.cpp und ggml unter MIT. [Versionen und Herkunft](../vergleich-2026-12/runde3/LIESMICH.md#quellen-versionen-und-lizenzen).

**Ablauf.** Die Engine lädt einmalig den Talker und den Codec, berechnet Sprechereinbettung und Referenzcodes und spricht „Hallo, hier ist Homi.“ vor dem Öffnen des Ports. Der Codec liefert zunächst 80, 160 und 320 ms, danach bis 640 ms Audio je Callback. Pro Satz bleiben vor dem ersten 10-ms-Fenster ab −40 dBFS RMS höchstens 30 ms erhalten. Innenpausen bleiben erhalten. Der Dienst sendet Mono-PCM mit 24 kHz. Der Ton-Webhook folgt dem ersten tatsächlich gesendeten Block.

**Tonlage.** Für Qwen06 bestimmen Referenz und Seed die Tonlage. `--pitch` ist ein Alias für `--tonhoehe`. Qwen06 akzeptiert hier nur 0, da PSOLA auf einzelnen Blöcken größere Signalsprünge an den Übergängen erzeugte. Die Angaben zur satzweisen Absenkung weiter unten gelten für G3. [Messwerte, Lastgrenzen und Hörproben](../vergleich-2026-12/stufe2/LIESMICH.md).

### Startpuffer adaptiv

Bei `Synthesize` und beim Wyoming-Streaming beginnt die Frist, sobald der Dienst den ersten vollständigen Satz an Qwen06 übergibt. Sie beträgt standardmäßig 2250 ms (`-QwenStartMaxMs`). Braucht das Sprachmodell nach `SynthesizeStart` zwei Sekunden für diesen Satz, stehen danach noch die vollen 2250 ms zur Verfügung. Das Log zeigt die Wartezeit bis zur ersten Audioausgabe sowohl ab Anfrageeingang als auch ab Synthesebeginn des ersten Satzes.

Qwen06 erzeugt die Sätze fortlaufend und sendet das Audio in Reihenfolge. Der Dienst schätzt den nötigen Vorrat aus den Längen der bereits bekannten Sätze und den letzten vier Blockintervallen. Auch während der Synthese eintreffende vollständige Folgesätze zählen bis zur ersten Ausgabe mit. Sobald der Vorrat einschließlich Sicherheitszuschlag reicht, kann die Ausgabe schon vor `SynthesizeStop` beginnen. Spätere Sätze lösen keinen neuen Startpuffer aus.

Ab dem ersten hörbaren Block gilt einmalig mindestens die bisherige automatische Wartezeit von 640 ms abzüglich der Blocklänge, begrenzt auf 0 bis 560 ms. Das gilt auch bei ausreichendem Vorrat, fertiger Antwort oder erreichter Frist. Die Wartezeit läuft parallel zur weiteren Synthese. Spätestens nach Frist plus dieser Auto-Wartezeit gibt der Dienst vorhandenes PCM frei. Trifft der erste hörbare Block erst danach ein, sendet er ihn sofort. PCM und Stimmkennung bleiben unverändert.

**Rückweg** mit `-QwenStart fest` in `start.ps1` oder `--qwen-start fest` in Python. Dann gilt wieder `-QwenPufferMs` bzw. `--qwen-puffer-ms`. Ohne Angabe wartet der Dienst ab dem ersten nutzbaren Block 640 ms abzüglich dessen Länge, mindestens 0 und höchstens 560 ms.

## HA-Cache nach Engine-Wechsel

Home Assistant kann einen früher gesprochenen Satz aus dem Speicher oder
aus `/config/tts` abspielen, bevor eine Anfrage den Stimmdienst erreicht.
Daher meldet der Dienst einen Stimmwechsel einmalig an eine HA-Automation.
Die Wyoming-Integration bleibt unverändert. In beiden Pipelines bleibt
`homi-de1` (**DE 1**) die einzige Stimme.

### Warum die Version allein nicht genügt

In HA 2026.12.1 besteht der [Schlüssel für vollständige Sätze](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/tts/__init__.py#L1394-L1424)
aus dem SHA-1 des Texts, der Sprache, dem [Optionshash](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/tts/__init__.py#L961-L968)
(BLAKE2s mit fünf Byte, ohne Optionen `-`) und der TTS-Entität.
Ein [laufender Texteingabestream](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/tts/__init__.py#L1351-L1368)
erhält eine eigene ULID.

Wyoming unterstützt `voice`, `speaker` und `audio_output`, hat aber
[`default_options = {}`](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/wyoming/tts.py#L52-L60).
Die [Optionsverarbeitung](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/tts/__init__.py#L1202-L1226)
ergänzt deshalb keine Modellkennung. Ohne ausgewählte Stimme
[lässt Assist die Option weg](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/assist_pipeline/default_pipeline.py#L1098-L1131).
HA fragt [alle 30 Sekunden](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/wyoming/coordinator.py#L20-L53)
per `Describe` nach und [aktualisiert die TTS-Entität](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/wyoming/tts.py#L82-L101).
Die [Stimmenliste](https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/wyoming/tts.py#L103-L138)
übernimmt Name und Beschreibung. Die Kennung in `voice.version` dient der
Diagnose und ändert den Cache-Schlüssel nicht.

### Wann der Dienst HA benachrichtigt

Die Kennung besteht aus Engine und 20 Hexstellen eines SHA-256. Sie erfasst
Tonhöhe, Satzteilung und je nach Engine folgende Daten.

- **Piper** berücksichtigt ONNX und die zugehörige JSON-Datei.
- **Qwen06** berücksichtigt Talker, Codec, Referenzaufnahme, Referenztext und Seed.
- **G3** berücksichtigt Gewichte, Konfiguration, Tokenizer, Datentyp,
  Referenzaufnahme, Referenztext und Seed.

Dateien bis 50 MiB werden vollständig gehasht. Bei größeren Dateien
zählen Dateiname, Größe und die ersten und letzten 16 MiB. Änderungen
nur im Mittelteil bei gleichem Namen und gleicher Größe bleiben unentdeckt.

Beim Start vergleicht der Dienst die Kennung mit der letzten bestätigten
Kennung in `dienst/.stimmkennung` (von Git ignoriert). Den Pfad ändern
`--stimmkennung-datei`, `HOMI_STIMMKENNUNG_DATEI` oder `-StimmkennungDatei`
in `start.ps1`. Für alle Engines derselben Installation dieselbe Datei verwenden.

Beim ersten Start und bei Änderungen sendet der Dienst im Hintergrund einen
JSON-POST mit `ereignis` = `stimmwechsel`, `alt` (anfangs `null`) und `neu`.
Erst nach einer direkten HTTP-2xx-Antwort ersetzt er die Zustandsdatei.
Bei Fehlern warnt er und versucht es bis zu fünf weitere Male im Abstand
von 30 Sekunden. Bleibt die Bestätigung aus, meldet er die Änderung beim
nächsten Start erneut. Ohne Webhook warnt er einmal und speichert nichts.
Start und Sprachausgabe warten nicht auf HA.

### Einmalige Einrichtung und Ausrollen nach Freigabe

1. In HA eine neue leere Automation anlegen und den [YAML-Entwurf](ha-entwurf/stimmwechsel.yaml)
   in den YAML-Editor übernehmen. Den Platzhalter nur in HA durch eine eigene
   zufällige Webhook-ID ersetzen und die Automation aktivieren. Der Auslöser
   akzeptiert nur lokale POST-Anfragen. **`tts.clear_cache` leert den
   gemeinsamen Cache aller TTS-Stimmen.**
2. Die vollständige Webhook-URL in der Umgebung des Dienstkontos als
   `HOMI_HA_STIMMWECHSEL_WEBHOOK` setzen. Der Dienst liest sie auch beim
   Start über `start.ps1`. Die Argumente `--ha-stimmwechsel-webhook` bzw.
   `-HaStimmwechselWebhook` haben Vorrang. Die URL aus Skripten und dem
   Repo heraushalten. Für lokale Tests den Webhook deaktivieren.
3. Laufende Ansagen abschließen und den Dienst neu starten. Bei jedem
   Wechsel das Log auf `Stimmwechsel-Webhook bestätigt` prüfen. Bis zur
   Leerung kann HA noch alte Aufnahmen abspielen. Bei unveränderter
   bestätigter Kennung entfällt der Aufruf.
4. Eine 2xx-Antwort bestätigt nur den Empfang. HA antwortet auch bei einer
   unbekannten Webhook-ID mit 200. Die Automation muss deshalb stehen, bevor
   der Dienst mit Webhook startet, sonst speichert er die Kennung, ohne dass
   der Cache geleert wurde. Dann die Zustandsdatei löschen und den Dienst neu
   starten. Die Ausführung von `tts.clear_cache`
   im Automationsverlauf prüfen und einen bereits gesprochenen Satz testen.
   Bei einem Aktionsfehler nach erfolgreichem Empfang den Cache nach der
   Korrektur einmal manuell leeren.

**Rückweg.** Die Webhook-Konfiguration entfernen, den Dienst neu starten
und die neue Automation deaktivieren oder entfernen. Vorher gab es keine
solche Automation. Gelöschte Aufnahmen erzeugt HA bei Bedarf neu.
Vor einer erneuten Einrichtung die lokale Zustandsdatei bei gestopptem
Dienst entfernen, damit die erste Meldung erneut erfolgt.

## Diensttests auf PC 1

Im Ordner `dienst` mit dem Dienst-Python ausführen. Die Tests für Qwen06
und die Webhooks verwenden Attrappen. Vier Piper-Tests laden ein echtes
Modell, wenn `piper-tts` und das Modell verfügbar sind. Sonst werden sie
übersprungen.

```powershell
python -B -m unittest discover -s . -p 'test_*.py'
```

Bei der früheren Messung aus `vergleich-2026-12/stufe2` mit `python -B messen.py qwen06 --client-test` lieferten beide Aufrufe aus `test_client.py` am echten Dienst 24 kHz. Der erste Block kam bei Einzelanfrage nach 892 ms und bei Texteingabe in Teilen nach 857 ms, noch vor dem restlichen Text und `SynthesizeStop`.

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
3. Einmalig die [Automation für den HA-Cache](#ha-cache-nach-engine-wechsel) einrichten.

## Lokal testen

Im Ordner `dienst` den vorhandenen Interpreter verwenden. Das folgende Beispiel startet den Server auf dem Loopback-Interface.

```powershell
python -B .\server.py --uri tcp://localhost:10210 --ha-stimmwechsel-webhook=
```

In einer zweiten PowerShell mit demselben Interpreter `test_client.py` ausführen. Der Client verwendet unterschiedliche neue Sätze für `Synthesize` und Streaming. `bench.py` misst `bfloat16` und `float32` ohne Server, standardmäßig mit MIOpen aus. Die Ergebnisse stehen in [MESSUNG.md](MESSUNG.md), die WAV-Dateien unter `proben\`.
