# Hey Homi mit openWakeWord

Der Lauf verwendet die Standardmodelle für Melspektrogramm und Embedding von openWakeWord v0.5.1 mit der Python-Bibliothek v0.6.0. Ein kleiner binärer Klassifikator lernt darauf aus den deutschen WAVs und den offiziellen ACAV100M-Merkmalen. Der Klassifikator wird als ONNX und bei verfügbarer, erfolgreicher TFLite-Prüfung auch als TFLite exportiert. [Upstream-Release](https://github.com/dscripka/openWakeWord/releases/tag/v0.5.1) · [Offizielle Negativ- und Validierungsmerkmale](https://huggingface.co/datasets/davidscripka/openwakeword_features)

## Lauf 1 auf PC 1

Die folgenden Aufrufe sind für PowerShell. Unter Ubuntu-homi ist `/root/hey_homi` der Standard-Datenordner. Die alte `.venv` liefert die bisherige microWakeWord-Inferenz. Das Skript richtet für openWakeWord eine eigene Umgebung unter `/root/hey_homi/oww/.venv` ein.

```powershell
wsl -d Ubuntu-homi -- bash -lc 'cd /mnt/f/EZ\ Tech\ \&\ Solutions/homi/aktivierungswort && bash oww/oww_lauf.sh --kurz'
```

Der Kurzlauf verwendet vier WAVs je Trainingsquelle, zwölf Trainingsschritte und zusammen höchstens 6 MiB der beiden offiziellen Feature-Dateien. Die Abnahme verwendet je zwei Clips pro Gruppe und Rasterbedingung sowie bis zu zwölf Sekunden pro Störspur. Bericht, geprüfte Modelle, Log und Fortschritt landen in `oww/kurzlauf/`.

Der Hauptlauf lädt rund 17,5 GB offizielle Merkmale. Die Daten bleiben unter `/root/hey_homi/oww/quellen/` und unvollständige Downloads werden fortgesetzt. Für die komplette Verarbeitung sind grob 30–120 Minuten Rechenzeit plus etwa 25–50 Minuten für den ersten Download bei 50–100 Mbit/s anzusetzen. Die Schätzung beruht auf Datenmenge und Umfang der Inferenz. Die Laufzeit auf PC 1 muss noch gemessen werden.

```powershell
wsl -d Ubuntu-homi -- bash -lc 'cd /mnt/f/EZ\ Tech\ \&\ Solutions/homi/aktivierungswort && bash oww/oww_lauf.sh --hauptlauf'
```

Der Hauptlauf schreibt `oww/STATUS.txt` und `oww/oww_lauf.log` mit Zeitstempeln im Status. Nach erfolgreicher Abnahme entstehen `oww/ABNAHME_oww.md` und die Modelle in `export_oww/`. Der letzte Statuseintrag lautet `FERTIG`. Derselbe Aufruf setzt einen unterbrochenen Lauf fort. Der Lauf hält pro Arbeitsordner eine Sperre und startet mit `nice -n 10`. Für geänderte WAVs im selben Datenpfad kann `OWW_DATENSTAND` auf einen neuen Wert gesetzt werden.

Für TFLite unterstützt die automatische Installation Ubuntu mit Python 3.10 oder 3.11 und einem verfügbaren `tflite-runtime`-Rad. Mit `OWW_PYTHON=python3.11` lässt sich bei der ersten Einrichtung ein bereits installiertes Python 3.11 wählen. Fehler beim optionalen Export oder seiner WAV-Prüfung stehen im Log. ONNX wird separat mit `openwakeword.Model` geprüft.

## Gemeinsame dinner_party-Spur

Die bisherigen `dipco_u01_ch1_mmap`-Daten enthalten vorberechnete microWakeWord-Merkmale. Für die gemeinsame Abnahme müssen die zugehörigen lokalen **DiPCo-Roh-WAVs für U1/CH1** vorliegen. Das Skript sucht standardmäßig unter `/root/hey_homi/negative_datasets/` nach den zehn Mono-Sitzungen in 16 kHz, beispielsweise `S01_U01.CH1.wav`. Für einen anderen lokalen Ordner oder eine daraus erstellte gemeinsame Mono-WAV kann `DINNER_PARTY` im WSL-Aufruf gesetzt werden. Der Kurzlauf braucht nur eine Sitzung. [Quelle der vorberechneten Merkmale](https://huggingface.co/datasets/kahrendt/microwakeword) · [DiPCo-Originaldatensatz](https://zenodo.org/records/8122551)

Die ältere Abnahme benutzte vorverarbeitete DiPCo-Abschnitte. Bei der neuen Messung laufen alle drei Modelle auf denselben PCM-Daten pro Sitzung. Die dabei neu berechneten v2- und v5-Raten sind die Vergleichswerte. Die offizielle openWakeWord-Validierung enthält ebenfalls DiPCo und wird erst nach dem Training als Diagnose ausgewertet.

## Lauf 2 auf PC 1 (Issue #65)

Lauf 2 richtet unter `/root/hey_homi/oww/.venv_lauf2` eine eigene Python-Umgebung mit PyTorch für die CPU ein. Er nutzt die bereits vorhandenen vollständigen ACAV100M- und Validierungsmerkmale unter `/root/hey_homi/oww/quellen/`. Der Standardpfad für die DiPCo-WAVs ist `/root/hey_homi/oww/quellen/dipco/Dipco/audio`. Die Abnahme verwendet die bestehende microWakeWord-Umgebung und misst v2, v5, Lauf 1 und Lauf 2 auf denselben PCM-Dateien.

Zuerst den Kurzlauf in PowerShell starten. Er verwendet vier WAVs je Trainingsquelle, kleine Ausschnitte der offiziellen Merkmale und eine verkürzte Abnahme. ONNX, Bericht, Status und Log landen in `oww/lauf2_kurz/`.

```powershell
wsl -d Ubuntu-homi --cd '/mnt/f/EZ Tech & Solutions/homi/aktivierungswort' -- bash oww/oww_lauf2.sh --kurz
```

Wenn der Kurzlauf mit `FERTIG` abschließt, den Hauptlauf starten.

```powershell
wsl -d Ubuntu-homi --cd '/mnt/f/EZ Tech & Solutions/homi/aktivierungswort' -- bash oww/oww_lauf2.sh --hauptlauf
```

Der Hauptlauf schreibt Status, Log und Trainingsmetadaten nach `oww/lauf2/`. Der Bericht liegt unter `oww/ABNAHME_oww_lauf2.md` und der geprüfte ONNX-Export unter `export_oww/lauf2/hey_homi.onnx`. Der bekannte Export aus Lauf 1 (`export_oww/hey_homi.onnx`) ist die Eingabe für die Vergleichsmessung.

Der Hauptlauf übernimmt vorhandene Trainingsmerkmale und vollständige PCM-Caches aus einem passenden Zwischenstand zum Lauf-1-ONNX unter `/root/hey_homi/oww/hauptlauf/`. Passen mehrere Zwischenstände mit unterschiedlichen PCM-Manifesten, legt `OWW_LAUF1_ZUSTAND` den ursprünglichen Zwischenstand fest. Fehlt ein passender vollständiger Zwischenstand, bereitet das Skript die lokalen WAVs mit demselben Verfahren auf. Bei einer Änderung der WAV-Quellen lassen sich `V5_DATEN`, `DINNER_PARTY` und `OWW_DATENSTAND` im WSL-Aufruf setzen. Dieselbe Eingabe setzt den Lauf an noch offenen Schritten fort. Kurz- und Hauptlauf teilen sich die Sperre mit Lauf 1.

Für den Kurzlauf sind etwa 5–10 Minuten plus die erstmalige Einrichtung der Python-Umgebung veranschlagt. Für den Hauptlauf sind mit den vorhandenen Zwischenständen rund 45–90 Minuten angesetzt. Eine erneute Aufbereitung der WAVs und Merkmale braucht etwa 15–20 Minuten zusätzlich. Das sind Schätzungen aus den Lauf-1-Messzeiten und einem synthetischen CPU-Test unter Windows. Die Laufzeit unter WSL ist noch offen.
