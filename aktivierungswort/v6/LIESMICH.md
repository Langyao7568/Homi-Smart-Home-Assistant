# Hey Homi v6 mit zwei freiwilligen Sprachaufnahmen

Die Aufnahmen und die daraus nachgebildeten Stimmen bleiben lokal. Die Stimmen sind für Trainingsdaten zum Aktivierungswort „Hey Homi“ zweckgebunden. Sie sprechen ausschließlich Texte aus den Ruf-, Befehls- und Gegenbeispiellisten, die `texte_v6.py` aus festen Vorgaben und dem jeweiligen Vorlesetext zusammenstellt.

## Aufnahme

Lege die freiwillig eingesprochenen Aufnahmen in `aktivierungswort/aufnahmen/` ab. Verwende für `sprecher_a` den ersten und für `sprecher_b` den zweiten Text. Aufnahmen in mehreren Dateien kannst du in einem eigenen Ordner je Sprecher ablegen. [Vorlesetext für sprecher_a](../aufnahmen/VORLESETEXT.md) · [Vorlesetext für sprecher_b](../aufnahmen/VORLESETEXT-2.md)

Je Sprecher genügt eine iPhone-Sprachmemo von etwa zwei bis drei Minuten. Lies den Text in einem ruhigen Raum aus etwa einer Armlänge Abstand und lass in Teil 3 nach jeder Zeile rund zwei Sekunden Pause. Bei einem Versprecher wiederhole die ganze Zeile. Der Schnitt akzeptiert OGG, Opus, M4A, MP3, WAV und AAC.

WhatsApp-Sprachnachrichten sind mit Opus komprimiert. Die Audiobandbreite von etwa 10 kHz reicht für die Zielabtastrate von 16 kHz. Höre die geschnittenen Stimmreferenzen vor der Erzeugung ab und achte auf hörbare Kompressionsartefakte.

## Ablauf auf dem Entwicklungsrechner

Starte im Homi-Ordner. Schnitt, Erzeugung und Filter mit echten Daten folgen nach Freigabe.

```powershell
Set-Location aktivierungswort
$whisperV6 = 'F:\whisper-mess\.venv\Scripts\python.exe'
$qwenV6 = 'F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv\Scripts\python.exe'

& $whisperV6 v6/schneide_aufnahme.py aufnahmen/sprecher_a --out v6/daten_v6 --sprecher sprecher_a --vorlesetext aufnahmen/VORLESETEXT.md
& $whisperV6 v6/schneide_aufnahme.py aufnahmen/sprecher_b.m4a --out v6/daten_v6 --sprecher sprecher_b --vorlesetext aufnahmen/VORLESETEXT-2.md
```

Anstelle von `aufnahmen/sprecher_a` kannst du eine einzelne Datei oder mehrere durch Leerzeichen getrennte Dateipfade angeben. Aus dem Ordner liest der Schnitt alle Audiodateien der genannten Formate in Namensreihenfolge ein. PyAV dekodiert die Dateien in der Whisper-Umgebung. Das lokale Whisper-Modell läuft auf der CPU und transkribiert jede Datei einzeln. Der Schnitt ordnet die Dateien anhand der Transkripte in Vorlesereihenfolge und fügt zwischen ihnen jeweils 1,5 Sekunden Stille ein. Bei unklarer Zuordnung behält eine Datei ihren Platz in der Namensreihenfolge. Für unveränderte Dateien verwendet der Schnitt die gespeicherten Wortzeitstempel erneut.

Prüfe je Sprecher `echt/BERICHT_schnitt.md` auf die erkannten Vorleseteile, fehlende Zeilen und Pegelwarnungen. Der Quellenpegel wird vor Downmix und Resampling gemessen. Clips mit einer Spitze über 0,99 werden beim Schreiben auf 0,95 skaliert. Für jeden Clip stehen dort auch der Name der Quelldatei und die Zeit in dieser Datei. Prüfe die WAV/TXT-Paare in `referenzen/` auf passende Transkripte.

```powershell
& $qwenV6 v6/erzeuge_v6.py --out v6/daten_v6 --sprecher sprecher_a --vorlesetext aufnahmen/VORLESETEXT.md --trocken
& $qwenV6 v6/erzeuge_v6.py --out v6/daten_v6 --sprecher sprecher_b --vorlesetext aufnahmen/VORLESETEXT-2.md --trocken
```

Der Trockenlauf schreibt den Plan als `manifest.csv` im Sprecherordner und meldet Anzahlen und Laufzeitschätzung. Mit drei Referenzen und den Standardanzahlen sind es pro Sprecher 1.290 Clips und rund 62 Minuten Erzeugungszeit. Für beide Sprecher zusammen sind es 2.580 Clips und rund 125 Minuten. Die Schätzung setzt 2,9 Sekunden pro Clip aus der v5-Messung an. Modellladen, Schnitt und Filter kommen hinzu.

Erzeuge und filtere das Material je Sprecher nacheinander. Führe den Filter jeweils nach erfolgreicher Erzeugung aus. Für eine Fortsetzung nutze dieselben Vorlesetexte, Referenzen und Anzahlen.

```powershell
& $qwenV6 v6/erzeuge_v6.py --out v6/daten_v6 --sprecher sprecher_a --vorlesetext aufnahmen/VORLESETEXT.md
& $whisperV6 v5/filter_v5.py --out v6/daten_v6/sprecher_a

& $qwenV6 v6/erzeuge_v6.py --out v6/daten_v6 --sprecher sprecher_b --vorlesetext aufnahmen/VORLESETEXT-2.md
& $whisperV6 v5/filter_v5.py --out v6/daten_v6/sprecher_b
```

Vor dem Laden des Modells prüft die Erzeugung die Sperrdatei `OLLAMA_BELEGT.txt`, laufende Arbeiten und den freien VRAM. Die VRAM-Belegung stammt aus dem Windows-Leistungszähler. Mit den Standardwerten `--vram-gesamt-gb 24` und `--vram-frei-gb 8` müssen mindestens 8 GB frei sein.

## Lokale Ausgabe je Sprecher in `v6/daten_v6/<sprecher>/`

| Ordner oder Datei | Inhalt |
|---|---|
| `echt/positiv/`, `echt/test_positiv/` | Echte Rufe für Training bzw. Abnahme. Zeilen 3, 6, 9 und 12 sind für die Abnahme reserviert. |
| `echt/negativ_hart/`, `echt/negativ/` | Echte Gegenbeispiele und 3-Sekunden-Stücke aus Teil 1 und 2. |
| `echt/BERICHT_schnitt.md` | Schnittbericht mit Angaben zu Quelldateien und Clips. |
| `aufnahme_whisper_cache.json`, `aufnahme_whisper_cache/<sha256>.json` | Gespeicherte Wortzeitstempel für Einzeldatei- bzw. Mehrdatei-Aufrufe. |
| `referenzen/` | Drei Stimmreferenzen als `<sprecher>_ref_N.wav` und Whisper-Transkript als `<sprecher>_ref_N.txt`. |
| `roh/`, `manifest.csv` | Klon-Clips und Plan im v5-Format. Der Stimmenname lautet `<sprecher>_r<N>`. Jede fünfte Variante je Referenz ist für die Abnahme markiert. |
| `daten/` | Gefilterte Klon-Clips, getrennt nach Training und Abnahme, mit Filterbericht. |

Bei einem eigenen `--out` wähle einen privaten Ordner außerhalb des Repos. Nutze für jede neue Aufnahme einen frischen Ausgabeordner. Für einen Rückbau lassen sich die neu hinzugekommenen v6-Skripte und diese Anleitung entfernen. Bewahre Aufnahme und Ergebnisdaten bei Bedarf lokal auf.

## Training v6

Starte im Ordner `aktivierungswort`. Der Trockenlauf liest die v5- und v6-Daten, prüft Zielnamen und vergleicht die SHA-256-Hashes der Trainings- mit denen der Messdateien. Er meldet die Mengen einschließlich der geplanten Fernfeld-Duplikate und der Validierungsmenge.

```bash
TROCKEN=1 bash v6/starte_v6.sh
```

Der Trockenlauf funktioniert auch mit Windows-Python direkt über `python -B v6/daten_training_v6.py --trocken`. Die Abnahme verwendet alle `test_*`-Ordner sowie `echt/negativ_hart/` und `echt/negativ/` beider Sprecher. Ins Training gehen aus v6 die positiven Klon-Clips und echten Rufe samt Fernfeld-Duplikaten sowie die negativen Klon-Clips. Ausgewählte v5- und v6-Clips landen über `HELDOUT.txt` in der Validierung für die Gewichtsauswahl.

Nach Freigabe startet der folgende Befehl in Git Bash auf dem Entwicklungsrechner Training und Abnahme nacheinander. Der Starter prüft laufende Messungen und belegt für beide Schritte `F:/whisper-mess/OLLAMA_BELEGT.txt`.

```bash
bash v6/starte_v6.sh
```

In `Ubuntu-homi` verwendet der Lauf `/root/hey_homi/v6s` für Daten und Merkmale. Ein erneuter Aufruf verwendet vorhandene Merkmale mit Marker `.merkmale_fertig` und setzt das Training aus vorhandenen Checkpoints fort. Die Statuszeilen stehen in `v6/STATUS.txt` und das vollständige Protokoll in `v6/training_v6.log`.

Die Abnahme schreibt das Raster der echten Rufe unter `v6/daten_v6/messung/` und den Vergleich von v2, v5 und v6 nach `v6/ABNAHME_v6.md`. Sie prüft Cutoffs ab 0,80 und wählt den kleinsten, der auf beiden v5-Dauernegativmengen die Fehlauslösungsrate von v2 bei 0,98 einhält. Der Export mit dem gewählten Cutoff landet in `export_v6/`. Falls kein Cutoff die Bedingung erfüllt, endet der Lauf nach dem Abnahmebericht mit einem Fehler.

## Tests

Im Ordner `aktivierungswort` laufen die Tests mit synthetischen Daten und gemockten Abfragen in temporären Ordnern.

```powershell
F:\whisper-mess\.venv-dienst\Scripts\python.exe -m pytest v6 -q -p no:cacheprovider
```

Falls der Testumgebung `soundfile` fehlt oder ihr Standard-Temp-Ordner gesperrt ist, setze vor dem Testlauf in einer separaten PowerShell die folgenden Variablen. Sie verweisen auf die vorhandene Whisper-Umgebung und einen frischen Temp-Ordner.

```powershell
$env:PYTHONPATH = 'F:\whisper-mess\.venv\Lib\site-packages'
$env:PYTEST_DEBUG_TEMPROOT = [System.IO.Directory]::CreateDirectory((Join-Path ([System.IO.Path]::GetTempPath()) ('homi-v6-pytest-' + [guid]::NewGuid()))).FullName
```
