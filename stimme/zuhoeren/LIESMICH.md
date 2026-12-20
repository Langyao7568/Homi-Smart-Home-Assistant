# Homi-Zuhören (Wyoming-STT auf der GPU)

Ein Wyoming-Spracherkennungsdienst für Home Assistant. Er nutzt Whisper large-v3-turbo auf der AMD-Grafikkarte (PyTorch-ROCm 7.2.1, transformers, fp16, beam 5, Deutsch, Vokabel-Hinweis wie im HA-Add-on). Ersetzt das Whisper-Add-on in der HA-VM, das nur auf der CPU läuft. Messung: [zuhoeren-messung.md](../zuhoeren-messung.md).

## Aufbau
| Datei | Aufgabe |
|---|---|
| `server.py` | Wyoming-Server (Describe/Transcribe/AudioStart/AudioChunk/AudioStop → Transcript). Entscheidet, ob eine Anfrage an die GPU oder die CPU geht, und regelt Ausfall, Neustart und Selbstprüfung. |
| `gpu_prozess.py` | GPU-Erkenner in einem eigenen Prozess (siehe unten), mit Zeitlimit; bei Hänger oder Absturz wird er beendet und neu gestartet. |
| `erkenner.py` | `GpuErkenner` (transformers, Encoder einmal gerechnet und für alle Versuche genutzt), `CpuErkenner` (faster-whisper turbo int8), `Sprachpruefer` (Silero-VAD). |
| `schutz.py` | Prüfung auf Halluzinationen (siehe unten) und Versuchsfolge mit Rückfall. |
| `aufwaermen.wav` | „Homi, wie spät ist es?“ – Aufwärmen beim Start und Selbstprüfung. |
| `start.ps1`, `setup-pc2.ps1` | Start bzw. Einrichtung auf PC 2 (venv, Aufgabe „Homi Zuhoeren“, Firewall). |

**Warum ein eigener GPU-Prozess:** PyTorch und CTranslate2 bringen je eine OpenMP-Laufzeit mit. In einem gemeinsamen Prozess bricht Python sofort ab („OMP: Error #15“). Außerdem lässt sich ein hängender Prozess beenden, ein hängender Thread nicht. Der Hauptprozess lädt deshalb nie torch.

## Ablauf einer Anfrage
1. **Sprachprüfung (VAD):** Ist keine Sprache erkennbar (Stille, reines Rauschen), kommt sofort ein leerer Text zurück. Das Modell wird dann gar nicht gefragt, kann also auch nichts erfinden wie „Untertitelung des ZDF“ oder den Vokabel-Hinweis.
2. **GPU-Erkennung mit Schutz.** Ein Ergebnis wird verworfen, wenn es
   - eine bekannte Halluzination ist (Untertitel…, „Danke fürs Zuschauen“ …),
   - wie ein nachgesprochener Vokabel-Hinweis aussieht: nur Hinweiswörter und mindestens drei davon, oder genau der Anfang des Hinweises („Homi, Saugi“); zwei Hinweiswörter wie „Wohnzimmer, Musik“ bleiben erlaubt,
   - eine Wortgruppe dreimal hintereinander wiederholt,
   - eine Kompressionsrate über 2,4 hat,
   - mehr als 6 Wörter pro Sekunde Sprechdauer enthält.
3. **Versuchsfolge**, bis ein Ergebnis die Prüfung besteht:
   1. wie das Add-on,
   2. mit Wiederholungssperre (`no_repeat_ngram_size=3`),
   3. ohne Vokabel-Hinweis,
   4. mit Temperatur 0,4.

   Besteht keiner, kommt ein leerer Text zurück.
4. **Zeitlimit** (Standard 5 s, normal sind 0,2–0,7 s): Antwortet der GPU-Prozess nicht oder ist er abgestürzt, wird er beendet. Die Anfrage geht dann an den CPU-Rückfall, und im Hintergrund startet der GPU-Prozess neu. Nach 3 Fehlern in Folge wird er ebenfalls neu gestartet.
5. **Ohne CPU-Rückfall** (`-CpuRueckfall $false`) bekommt HA einen Wyoming-Fehler. Der Dienst blockiert nie.

**Selbstprüfung:** Alle 10 Minuten läuft im Leerlauf der Aufwärmsatz über die GPU. Nach einem Ausfall wird dabei auch der Neustart erneut versucht.

**CPU-Rückfall im selben Dienst – Bewertung:** Er ist sinnvoll, weil HA nur einen Wyoming-Dienst je Pipeline kennt. Er kostet nur Platte; RAM belegt er erst beim ersten Ausfall (1,8 GB, ca. 3 s Ladezeit). Mit `-CpuVorladen` ist er sofort bereit, belegt die 1,8 GB aber dauerhaft. Auf der CPU dauert ein Befehl ca. 3 s, also etwa wie heute im Add-on.

## Aufnahmen mitschneiden

Für einen Testsatz mit echten Tablet-Anfragen können wir eine Woche lang die an den Dienst gesendeten Anfragen sammeln und die erkannten Texte von Hand korrigieren. **Standardmäßig ist der Mitschnitt aus.** Home Assistant und die Tablets bleiben unverändert.

**Vorher alle Mitbewohner informieren.** Sprache und erkannter Text können private Inhalte und Namen enthalten. WAV, JSON und CSV bleiben lokal auf dem Betriebsrechner, außerhalb des Repos und synchronisierter Ordner. Den Zugriff auf den Aufnahmeordner beschränken. Der Dienst übernimmt keine Geräte-, Netzwerk- oder Personenkennungen. Das bestehende Dienstlog enthält weiterhin die erkannten Texte.

**Einschalten nach Freigabe** in PowerShell auf PC 2 mit aktualisiertem Dienstordner. Die Aufgabe `Homi Zuhoeren` darf dabei nicht parallel auf demselben Port laufen. Der folgende manuelle Start gilt für die laufende Sitzung und ändert die Aufgabe nicht.

```powershell
& 'C:\Homi\zuhoeren\dienst\start.ps1' -AufnahmenOrdner 'C:\Homi\zuhoeren\aufnahmen' -AufnahmenMax 2000 -AufnahmenTage 14
```

**Ausschalten nach der Sammelwoche** mit Strg+C und regulärem Neustart über die Aufgabe `Homi Zuhoeren` oder mit `start.ps1` ohne `-AufnahmenOrdner`. Ein leerer Ordnerparameter schaltet den Mitschnitt ebenfalls aus. Die Tagesgrenze beendet den Mitschnitt nicht automatisch.

Nach der Antwort an HA schreibt der Dienst im Hintergrund je Anfrage `JJJJMMTT-hhmmss-mmm.wav` (16 kHz, Mono, 16 Bit, Eingang der Erkennung) und die gleichnamige JSON-Datei. Sie enthält Ortszeit mit UTC-Versatz bei AudioStop, Audiodauer und Erkennungszeit in Sekunden, Text, Sprache (`de`) und Weg (`gpu`, `cpu` bei reinem CPU-Betrieb, `rückfall` bei GPU-Ausfall, `vad` bei fehlender Sprache oder `fehler`). Aufwärmen und Selbstprüfungen werden nicht erfasst. Schreibfehler stehen im Log.

**Rotation** läuft bei aktivem Mitschnitt beim Start, nach jeder Aufnahme und stündlich. Im eigens dafür vorgesehenen Ordner bleiben höchstens 2000 Aufnahmen der letzten 14 Tage. Maßgeblich ist die Änderungszeit der Dateien. Die ältesten WAV/JSON-Paare werden zuerst gelöscht. Die entsprechenden Serveroptionen heißen `--aufnahmen-ordner`, `--aufnahmen-max` und `--aufnahmen-tage`.

**Auswerten** auf PC 2 mit der lokalen Python-Umgebung

```powershell
& 'C:\Homi\zuhoeren\.venv\Scripts\python.exe' 'C:\Homi\zuhoeren\dienst\aufnahmen_auswerten.py' 'C:\Homi\zuhoeren\aufnahmen'
```

Das Werkzeug zeigt Anzahl, Gesamtdauer und Median der Erkennungszeit und erstellt im Aufnahmeordner eine neue `testsatz-<Nummer>.aufnahmen.csv` (UTF-8, Komma). `leer` kennzeichnet fehlenden Text, `kurz` sonst eine Audiodauer unter einer Sekunde. Nach dem Anhören den tatsächlichen Wortlaut in `richtig` eintragen. Frühere CSV-Dateien bleiben erhalten. **Nach Abschluss WAV, JSON und CSV lokal löschen.** Die Rotation erfasst keine CSV und läuft bei ausgeschaltetem Mitschnitt nicht weiter.

## Namens-Hinweis aus Home Assistant (#82)

Whisper verhört eigene Namen leicht („Führerlicht“ statt „Bürolicht“). Ein längerer Vokabel-Hinweis mit den Raum-, Geräte- und Szenennamen aus HA hilft dagegen. `hinweis.py` holt die für den Sprachassistenten freigegebenen Namen über die HA-WebSocket-API und schreibt höchstens 40 Wörter in eine Textdatei. Bereiche mit Licht bekommen zusätzlich „<Bereich>licht“ (Bürolicht, Küchenlicht). Mit `--ohne` bleiben Fehlhörungen draußen, die als Alias in HA stehen.

```powershell
python hinweis.py --ha-url <HA-Adresse> --datei C:\Homi\zuhoeren\hinweis.txt --ohne "Führerlicht,Warschraum"
```

Das Token kommt aus der Umgebungsvariablen `HOMI_HA_TOKEN` (Benutzer). Mit `-HinweisDatei <Pfad>` in `start.ps1` liest der Dienst die Datei bei jeder Anfrage, wenn sie sich geändert hat; ein Neustart ist nicht nötig. Fehlt die Datei oder ist sie leer, gilt wieder der feste Hinweis. **Rückweg:** Datei löschen. `hinweis-einrichten.ps1` legt die Aufgabe „Homi Zuhoeren Hinweis“ an, die die Datei bei der Anmeldung und dann stündlich neu schreibt.

**Messung auf PC 1 (20.12.2026):** 22 echte Anfragen mit Namen, 36 echte Befehle, 350 synthetische Sätze mit Namen (6 Stimmen, sauber, fern, Störgeräusch) und 165 Störungen ohne Befehl.

| Variante | Namen echt | Namen synthetisch | WER synthetisch | Phantome mit Namen | Median / p90 |
|---|---|---|---|---|---|
| heute (5 Wörter) | 10/23 | 245/518 | 85,5 % | 15 | 0,22 / 1,22 s |
| ohne Hinweis | 10/23 | 204/518 | 91,3 % | 9 | 0,22 / 0,87 s |
| HA-Hinweis, alte Regel | 13/23 | 296/518 | 73,5 % | 17 | 0,24 / 1,24 s |
| **HA-Hinweis, neue Regel** | **14/23** | **310/518** | **70,7 %** | **19** | **0,23 / 1,22 s** |

Bürolicht wird mit dem HA-Hinweis in allen vier echten Fällen richtig erkannt (vorher keiner). Die zusätzlichen Phantome sind fast nur „Musik“ bei echter Hintergrundmusik. Die hohe WER der synthetischen Sätze kommt von schwachen Testvoices und dem Hall; aussagekräftig ist der Vergleich zwischen den Varianten.

## Tests (PC 1)
```powershell
# ohne Modell, ohne GPU
F:\whisper-mess\.venv-dienst\Scripts\python.exe -m pytest -q test_schutz.py test_server.py test_gpu_prozess.py
# mit echten Modellen: getrennte Läufe (torch und CTranslate2 nicht in einem Prozess)
$env:HOMI_MODELL_TEST='gpu'   # oder 'klein' (whisper-tiny auf der CPU, nur Code-Weg)
F:\whisper-mess\.venv-dienst\Scripts\python.exe -m pytest -q test_modell_gpu.py
F:\whisper-mess\.venv-dienst\Scripts\python.exe -m pytest -q test_modell_cpu.py
```
Lauf über alle Testdateien per Wyoming: Dienst starten (`start.ps1 -Root F:\whisper-mess\zuhoeren-root -Port 10399`), dann `F:\whisper-mess\messe_wyoming.py NAME 127.0.0.1 10399`.

## Log
Das Log liegt in `logs\homi-zuhoeren.log`. Pro Anfrage steht dort:
- die Audiodauer,
- die Rechenzeit,
- das Gerät (gpu/cpu/vad),
- die Zahl der Versuche,
- der erkannte Text,
- verworfene Versuche als WARNING.

Ausfälle stehen als ERROR im Log („GPU ausgefallen …“, „GPU nach Neustart … wieder in Betrieb“).

## Messergebnis Stufe 1 (PC 1, 10.12.2026)

192 Testdateien über das Wyoming-Protokoll (`messe_wyoming.py`, Zeit = AudioStop → Transcript), Wertung ohne die unverständliche MLS-Stimme:

| Variante | Median s | 90 % s | max s | sinngleich sauber % | sinngleich Lärm % | WER Lärm % | „Homi“ | Zahlen |
|---|---|---|---|---|---|---|---|---|
| Add-on-Äquivalent (CPU turbo float32, 8T) | 3.32 | 3.69 | 28.3 | 86.7 | 72.5 | 15.2 | 40/42 | 43/43 |
| GPU turbo fp16 (Rohmessung) | 0.30 | 0.70 | 1.9 | 85.8 | 67.5 | 35.3 | 39/42 | 43/43 |
| **homi-zuhoeren über Wyoming** | **0.23** | **0.49** | **1.5** | **85.8** | **70.0** | **16.1** | 39/42 | 43/43 |

- Gegenüber der GPU-Rohmessung ändert sich bei den gewerteten Stimmen nur eins: „Ja.“ in 5 dB Rauschen ist jetzt richtig (vorher „Homi, Saugi, Saugi…“). Sonst sind alle Texte identisch.
- 19 Versuche verworfen, fast alle auf der unverständlichen MLS-Stimme (Vokabel-Schleifen, „Hefefefe…“, isländische Schleife). Dort stehen jetzt kurze Fantasietexte statt Endlosschleifen; einmal kam ein leerer Text.
- VRAM des GPU-Prozesses: 2,5–3,5 GB. Start bis bereit: 10 s (Aufwärmen 3× „Homi, wie spät ist es?“ richtig).
- Tests: 48 ohne Modell, 6 CPU-Modell (turbo int8), 5 GPU-Modell (turbo fp16), alle grün.
