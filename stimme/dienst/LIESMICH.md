# Homi-Stimme

Homi-Stimme stellt die geklonte deutsche Stimme DE 1 (`homi-de1`) per Wyoming-TTS bereit. Das lokale Modell Qwen3-TTS-12Hz-1.7B-Base berechnet den Klon-Prompt beim Start. Der Dienst lauscht nach einem kurzen Aufwärmsatz auf TCP-Port `10210` und protokolliert dann `bereit`.

Server und Benchmark deaktivieren MIOpen unter ROCm standardmäßig über `torch.backends.cudnn.enabled`. MIOpen sucht und kompiliert bei neuen Faltungsgrößen Kernel, was die erste Synthese eines Satzes auf der lokalen Radeon verzögert hat. Für einen gezielten Vergleich lässt sich das Backend mit `--miopen` bei `server.py` und `bench.py` einschalten. MIOpen-Cache-Variablen sind nur für solche Läufe relevant.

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
