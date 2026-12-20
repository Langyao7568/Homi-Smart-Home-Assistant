# Auftrag v8: „Hey Homi“ mit gezielt gesammelten harten Gegenbeispielen

## Ziel
v7 erkennt die echten Rufe gut. Bei 0.99 trifft es 88 % der 16 neuen Tablet-Testrufe, v6 trifft 25 %.
v7 löst aber fälschlich aus. Bei 0.99 sind es 2 Fehlstarts in 5,3 h `dinner_party_eval` und 2 in 20 min `v5 test_negativ`, v6 hat jeweils 0.
v8 soll die Fehlstarts auf v6-Niveau senken und die Trefferquote bei den echten Rufen möglichst halten.
Erreicht wird das durch Hard-Negative-Mining: v7 läuft über alle **Trainings**-Negativmerkmale, und die Fenster, bei denen v7 anspringt, kommen als eigene harte Negativmenge mit hohem Gewicht ins v8-Training.

## Bereich
- Neuer Ordner `homi/aktivierungswort/v8/`. Er folgt dem Muster von `v7/`: `v8_training.sh` bindet über `VERSION=v8` die Datei `../v6/v6_training.sh` ein. Dazu kommen `starte_v8.sh`, `daten_training_v8.py`, `abnahme_v8.py`, Tests und `LIESMICH.md`.
- Gemeinsame Teile in `v6/` und `training/` darfst du parametrisieren. Das Verhalten für v6 und v7 muss dabei gleich bleiben.
- Merkmale und Training liegen in WSL `Ubuntu-homi` unter `/root/hey_homi`, der v8-Arbeitsordner ist `/root/hey_homi/v8s`. v8 verwendet dieselben Trainingsdaten wie v7: echte Rufe, Fernfeldvarianten und Negative aus `v7s`, wiederverwendet oder per Symlink. Neue Merkmale werden nur für die harten Negative berechnet.

## Schritte
1. **Fehlstart-Analyse, nur für den Bericht.** Ein Skript findet, an welchen Stellen in `dinner_party_eval` und in `v5 test_negativ` v7 bei 0.97, 0.98 und 0.99 auslöst. Es schreibt Datei, Zeitpunkt und Höchstwert nach `v8/FEHLSTARTS_v7.md`. Wo Audio vorliegt, transkribiert es pro Stelle 3 s mit faster-whisper. Wo nur Merkmale vorliegen, reicht die Zeitangabe.
   **Diese Evaluationsdaten dürfen nie ins Training.**
2. **Mining.** v7 läuft über alle Trainings-Negativmengen der Konfiguration in `training/trainieren_v.sh`:
   - `negative_datasets/speech`, `dinner_party` und `no_speech`, ausdrücklich **nicht** `dinner_party_eval`
   - `features/negative`
   - die zusätzlichen v7-Negativmerkmale
   - Grundlage ist das v7-Checkpoint `best_weights` oder das TFLite-Modell aus `export_v7`. Nimm das, was das microWakeWord-Datenformat (RaggedMmap, Spektrogrammfenster) sauber unterstützt, und begründe die Wahl.

   Jedes Fenster mit einer Wahrscheinlichkeit ≥ 0.5 wird als Clip in ein neues Merkmalsverzeichnis `features/hart_v7` übernommen, im selben Format und mit `truncate_start` oder dem passenden Modus. Ein Clip besteht aus der Spektrogrammsequenz um das Fenster in der Länge der normalen Trainingsclips.
   Vorgaben:
   - Pro Quelle wird gezählt: wie viele Fenster geprüft wurden, wie viele ≥ 0.5 und wie viele ≥ 0.9 lagen.
   - Bei mehr als 20000 Funden werden die höchsten Werte behalten.
   - Die Ausgabe geht nach `v8/MINING_v7.md`.
   - Das Mining läuft auf der CPU unter `nice -n 10`.
3. **Trennung.** Ein Test beweist, dass `hart_v7` keine Daten aus `dinner_party_eval`, `v5 test_negativ` oder den echten Testrufen (`v7 sprecher_*/echt/test_*`) enthält. Geprüft wird über die Quellpfade und, wo möglich, über SHA-256. Der Trockenlauf (`TROCKEN=1`) gibt die Mengen und das Ergebnis der Trennprüfung aus.
4. **Training v8.** Es geht von vorn mit 40000 Schritten und den v7-Gewichten für alle bisherigen Mengen. Dazu kommt `hart_v7` mit `sampling_weight` 8.0, als Umgebungsvariable einstellbar. Kein Restore aus v7 und kein Fortsetzen über Abbrüche: Existiert `trained_models/hey_homi_v8` schon und ist der Lauf nicht vollständig, bricht der Starter mit einer klaren Meldung ab, statt still Checkpoints zu mischen.
5. **Abnahme `v8/ABNAHME_v8.md`.** Die Tabellen entsprechen `v7/abnahme_v7.py`, mit v6, v7 und v8 bei 0.97, 0.98 und 0.99 und dem gewählten Cutoff. Die neuen echten Tablet-Rufe werden je Sprecher und gesamt ausgewiesen, trocken und im Raster.
   Die Auswahlregel für v8 hat drei Bedingungen:
   - `dinner_party_eval` hat 0 Fehlstarts.
   - `v5 test_negativ` hat höchstens so viele FA/h wie v6 bei 0.97.
   - Unter allen Cutoffs von 0.80 bis 0.99, die beide Bedingungen erfüllen, wird der kleinste gewählt.

   Erfüllt kein Cutoff die Regel, wird 0.99 exportiert. Der Bericht sagt dann deutlich „Regel nicht erfüllt“.
   Oben steht eine kurze Zusammenfassung mit der Trefferquote bei den echten Testrufen (trocken und Raster) und den Fehlstarts für v6@0.99, v7@0.99 und v8@gewählt.
6. **Export** nach `export_v8/` mit `hey_homi.tflite` und `hey_homi.json` und dem gewählten Cutoff, wie bei v7.

## Vorgaben
- **Jetzt NICHT trainieren, NICHT minen und keine langen WSL-Läufe starten.** PC 1 ist eventuell belegt. Schreibe nur Code und Tests, die Tests mit kleinen künstlichen Daten. Gestartet wird später von Claude mit `bash v8/starte_v8.sh`.
- Der Starter führt Mining, Merkmale, Training, Abnahme und Export in einem Lauf aus. Er hält `v8/training.lock` und `F:/whisper-mess/OLLAMA_BELEGT.txt`. Er bricht ab, wenn `OLLAMA_BELEGT.txt` schon existiert, und räumt per trap auf.
  Ein abgebrochenes Mining darf beim nächsten Start sauber neu beginnen.
- Nichts aufs Tablet, nichts in Home Assistant, nichts committen. Im Code stehen keine echten Namen, nur `sprecher_a` und `sprecher_b`.
- `.gitignore` ergänzen um `/export_v8/`, `/v8/daten_v8/`, `/v8/STATUS.txt` und `/v8/training.lock`.

## Fertig, wenn
- `PYTHONPATH=F:/whisper-mess/.venv-dienst/Lib/site-packages F:/whisper-mess/.venv/Scripts/python.exe -m pytest v8 v7 v6 -q -p no:cacheprovider` grün ist.
- `bash -n` für alle neuen `.sh` fehlerfrei ist.
- `v8/LIESMICH.md` die Abfolge beschreibt.
- Du am Ende kurz meldest: welche Dateien neu oder geändert sind, welches Modellformat das Mining nutzt, welche Mengen gemint werden und wie die Trennung geprüft wird.
