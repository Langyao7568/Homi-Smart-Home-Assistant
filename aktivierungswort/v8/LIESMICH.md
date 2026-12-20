# „Hey Homi“ v8

Alle Befehle laufen auf dem Entwicklungsrechner in Git Bash ab `homi/aktivierungswort/`.
Der Lauf braucht die v7-Aufnahmen und ihre Zuordnung, die v5- und v6-Messdaten sowie die
WSL-Umgebung `Ubuntu-homi` mit den Exporten von v6 und v7. Die Arbeitsordner liegen
unter `/root/hey_homi`. Für die Transkripte wird das lokale faster-whisper in
`F:/whisper-mess/.venv` mit dem deutschen Modell des v7-Schnitts verwendet.

## Daten prüfen

```bash
TROCKEN=1 bash v8/starte_v8.sh
```

Der Trockenlauf liest die Daten ohne Inferenz, Merkmalsaufbau oder Training. Er meldet
die WAV-Mengen, die Spektrogramme je Mining-Quelle und das Ergebnis der Trennprüfung.
Die SHA-256-Prüfung liest auch die WAVs in `v7s/daten` und kann mehrere Minuten dauern.

- Die v7-Zuordnung und die v6-Prüfungen kontrollieren Rollen, Dateilisten, `HELDOUT.txt`
  und SHA-256 der Originale und Fernfeldvarianten gegen die Messdateien. Dazu gehören
  `v5/test_negativ` und beide `sprecher_*/echt/test_*` aus v7. Bei den älteren
  Basisnegativen werden die noch verfügbaren WAVs geprüft.
- Nur die unten genannten `training`-Verzeichnisse liefern Merkmale. Umgeleitete Pfade
  oder fremde Testsplits darin führen zum Abbruch. Die Prüfung vergleicht gleich lange
  Spektrogramme per SHA-256 mit den Messspuren aus `dinner_party_eval`.
- Wenn `v8s/features/hart_v7` schon vorliegt, wird jeder Clip anhand von `herkunft.json`
  aus Quellpfad, Spur und Fensterende rekonstruiert. Sein SHA-256 muss mit dem gespeicherten
  Clip übereinstimmen. Ein zusätzlicher Vergleich sucht identische Ausschnitte in den
  langen Messspuren. Bei fehlendem `hart_v7` meldet der Trockenlauf ausdrücklich, dass
  nur die Quellen geprüft wurden. Hashes erkennen identische Inhalte. Aus augmentierten
  Merkmalen lässt sich der Hash der ursprünglichen WAV nicht zurückgewinnen.

## Gesamtlauf nach Freigabe

```bash
bash v8/starte_v8.sh
```

Der Starter prüft laufende Prozesse und hält `v8/training.lock` und
`F:/whisper-mess/OLLAMA_BELEGT.txt` über alle Phasen. Eine vorhandene Belegung stoppt
den Start. Die Aufräumroutine entfernt beim Beenden die eigenen Sperren. Den Fortschritt
zeigen `v8/STATUS.txt` und `v8/training_v8.log`.

1. **Fehlstarts lokalisieren.** `fehlstarts_v7.py` verwendet dieselbe geglättete Kurve
   und Sperrzeit wie die Abnahme. `v8/FEHLSTARTS_v7.md` zeigt Datei oder Spur, Zeitpunkt
   und Höchstwert bei 0.97, 0.98 und 0.99. Für v5 wird pro Stelle ein dreisekündiger
   Ausschnitt transkribiert. Für die Dinner-Spuren liegen nur Merkmale vor. Der Bericht
   mit den automatischen Transkripten bleibt lokal.
2. **Harte Negative sammeln.** `daten_training_v8.py` prüft die Trennung und ruft
   `mining_v7.py` auf der CPU unter `nice -n 10` auf. Das quantisierte Streaming-Modell
   `export_v7/hey_homi.tflite` verarbeitet die RaggedMmap-Spektrogramme über
   [microWakeWord Model.predict_spectrogram](https://github.com/OHF-Voice/micro-wake-word/blob/main/microwakeword/inference.py).
   So entsprechen Skalierung, Quantisierung und Zustand dem abgenommenen Modell.
   Der Zustand wird vor jeder Spur zurückgesetzt. Jede einzelne Vorhersage im Abstand
   von drei Zeilen (30 ms) zählt, auch direkt benachbarte Treffer. `v8/MINING_v7.md`
   nennt die Fensterzahlen, Treffer ab 0.5 und 0.9 sowie die bei der Auswahl als
   entartet verworfenen und die ausgewählten Clips je Quelle.
3. **Merkmale speichern.** Pro Treffer ab 0.5 endet der Clip am rechten Rand des
   erkannten Fensters. Er umfasst 204 × 40 Werte wie die MixedNet-Eingabe von v7
   einschließlich Faltungskontext. Am Spuranfang wird links mit Nullen aufgefüllt.
   Die Auswahl geht nach absteigendem Wert weiter, bis 20.000 Clips vorliegen oder
   die passenden Funde erschöpft sind. Mindestens 102 Zeilen müssen aus der Spur
   stammen, damit höchstens die Hälfte aufgefüllt ist. Davon müssen mindestens
   20 Zeilen verschieden sein. Das verlangt Variation in rund einem Zehntel des
   Fensters und schließt konstante oder fast konstante Abschnitte aus. Die künstlichen
   Nullzeilen zählen dabei nicht mit.

   Aus `features/negative` und `v7s/features/negative` kommen zusammen höchstens
   10.000 Clips, da beide Quellen bereits mit Gewicht 6 im Training stehen.
   `HART_NEGATIV_ANTEIL` legt diese gemeinsame Grenze als Anteil des Limits fest
   (0 bis 1, Standard 0.5). Mit `HART_NEGATIV_ANTEIL=0.25` sind es maximal 5.000.
   Die übrigen Plätze sind für `speech`, `dinner_party` und `no_speech` verfügbar.
   Die geprüfte RaggedMmap liegt in `v8s/features/hart_v7/training/wakeword_mmap`
   und verwendet `truncate_start`. Ohne geeignete Treffer bricht der Lauf vor dem Training ab.
4. **Trainieren.** v8 verwendet die vorhandenen Merkmale einschließlich der echten
   Rufe und Fernfeldvarianten direkt aus `v7s`. Nur `hart_v7` entsteht neu.
   Der Trainer startet mit neuen Gewichten und 40.000 Schritten, ohne Restore.
   Das Gewicht von `hart_v7` lässt sich etwa mit `HART_GEWICHT=6.0 bash v8/starte_v8.sh`
   setzen. Es muss eine positive endliche Zahl sein.

   | Merkmalsordner relativ zu /root/hey_homi | Gewicht | Mining |
   |---|---:|---|
   | `features/positive` | 2.0 | nein |
   | `features/negative` | 6.0 | ja |
   | `negative_datasets/speech` | 10.0 | ja |
   | `negative_datasets/dinner_party` | 10.0 | ja |
   | `negative_datasets/no_speech` | 5.0 | ja |
   | `negative_datasets/dinner_party_eval` | 0.0 | nein, nur Auswertung wie v7 |
   | `v7s/features/positive` | 3.0 | nein |
   | `v7s/features/negative` | 6.0 | ja |
   | `v8s/features/hart_v7` | 8.0 | nein, Ergebnis |

5. **Abnehmen und exportieren.** `v8/ABNAHME_v8.md` vergleicht v6, v7 und v8.
   Die Raumvarianten der echten Testrufe liegen in `v8/daten_v8/messung/`.
   Gewählt wird der kleinste Cutoff von 0.80 bis 0.99 in Hundertsteln mit null
   Fehlstarts auf `dinner_party_eval` und höchstens den FA/h von v6 bei 0.97 auf
   `v5 test_negativ`. Ohne passende Schwelle meldet der Bericht **Regel nicht erfüllt**
   und der Export verwendet 0.99. `export_v8/hey_homi.tflite` und `export_v8/hey_homi.json`
   bleiben lokal. Der gewählte Cutoff steht im JSON unter `micro.probability_cutoff`.

## Nach einem Abbruch

Vor dem Training kann der Gesamtlauf neu starten. Nach dem Scan sichert das Mining
alle Funde ab 0.5 und die Statistik atomar in `$ARBEIT/v8s/mining_funde.json`.
Bei gleichem SHA-256 des v7-TFLite, gleicher Schrittweite und gleichen Mmap-Pfaden
mit jeweils gleicher Spuranzahl entfällt der Scan. Auswahl und Trennprüfung laufen
erneut, auch nach einer Änderung der Obergrenze. Wurden die Merkmale bei gleichem
Pfad und gleicher Spuranzahl ausgetauscht, muss der Cache vorher beiseitegelegt werden.
Der Trockenlauf schreibt weiterhin nichts.

Das Mining baut `hart_v7` temporär auf und übernimmt nur geprüfte Ergebnisse.
Bei identischen Ausschnitten in `dinner_party_eval` bricht es ab. Die Fehlermeldung
und `v8/MINING_v7.md` nennen für die ersten zehn betroffenen Clipindizes die Herkunft,
den Modellwert, die Anzahl verschiedener echter Zeilen, die Standardabweichung des
gesamten Clips, die Nullauffüllung und den ersten Fundort in der Messspur.
Die Positionen sind Zeilen ab 0 mit exklusivem Ende, eine Zeile entspricht 10 ms.

Ein unvollständiges Training in `trained_models/hey_homi_v8` oder ein unvollständiger
WSL-Export in `export_v8` stoppt den Starter.
Den Stand dann prüfen und vor einem Neubeginn separat sichern. Es wird kein Checkpoint
fortgesetzt. Bei vorhandenem Marker `.training_fertig` im Modellordner und beiden
vollständigen WSL-Exportdateien wiederholt der Starter nur Abnahme und lokalen Export.

## Tests mit künstlichen Daten

```bash
PYTHONPATH=F:/whisper-mess/.venv-dienst/Lib/site-packages F:/whisper-mess/.venv/Scripts/python.exe -m pytest v8 v7 v6 -q -p no:cacheprovider
bash -n v8/starte_v8.sh
bash -n v8/v8_training.sh
bash -n v6/starte_v6.sh
```

Für den Fall eines gesperrten pytest-Temp-Ordners beschreibt `v6/LIESMICH.md` die
Umgebungsvariable `PYTEST_DEBUG_TEMPROOT`.
