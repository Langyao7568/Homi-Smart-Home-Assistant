# Auftrag an Codex: „Hey Homi“ als openWakeWord-Modell (Issue #65)

## Ziel
Ein openWakeWord-Klassifikator „Hey Homi“ (deutsche Aussprache), der in der Android-App Kiosk Satellite als eigenes Modell laufen kann, plus eine Messung gegen die vorhandenen microWakeWord-Modelle v2 und v5 auf denselben Testdaten.

Die App nimmt openWakeWord-Modelle als `name.onnx` oder `name.tflite` ohne Manifest. Der Schwellwert ist am Tablet nur als globale Empfindlichkeit einstellbar. Darum braucht der Bericht eine Kurve über viele Schwellwerte.

## Umgebung (nur PC 1, dieser Rechner)
- WSL-Distribution `Ubuntu-homi`, Arbeitsordner `/root/hey_homi`. 30 GB RAM und ~890 GB frei.
- Vorhanden in `/root/hey_homi`: `clips/` (alte Daten mit train/test-Splits), `mit_rirs`, `audioset_16k`, `fma_16k`, `negative_datasets`, `export_v2/hey_homi.tflite`, `export_v5/hey_homi.tflite`, `.venv` (microWakeWord, TensorFlow 2.22).
- **`/root/hey_homi/.venv` nicht verändern.** Für openWakeWord eine eigene venv anlegen, z. B. `/root/hey_homi/oww/.venv`. Die Messskripte, die microWakeWord-Modelle auswerten, nutzen weiter die alte `.venv`.
- Windows-Seite: `F:\EZ Tech & Solutions\homi\aktivierungswort\` (in WSL `/mnt/f/EZ Tech & Solutions/homi/aktivierungswort/`).
- Vorhandene Daten und Skripte zum Lesen und Wiederverwenden:
  - `v5/daten_v5/daten/` mit `positiv`, `positiv_fern`, `negativ`, `negativ_homi` (Training) sowie `test_fern`, `test_positiv`, `test_hart` und `test_negativ` (Test).
  - `v5/abnahme_v5.py` ist die neue Abnahme: 390 Rufe × 18 Bedingungen, 112 ähnliche Sätze, Geräuschspuren homi_piper, nachrichten_qwen und dinner_party. Woher die Spuren kommen, steht im Skript.
  - `training/vergleich.py` ist die alte Abnahme: 1179 Rufe aus `clips/positive/test`, 942 harte Negative aus `clips/negative/test` und dinner_party.
  - `v5/v5_synth.sh` und `training/trainieren_v.sh` zeigen den bisherigen Ablauf. Die vorhandenen Skripte nicht ändern; bei Bedarf in `oww/` kopieren.

## Aufgaben
1. **Trainingsweg aufsetzen** in `aktivierungswort/oww/`, aufrufbar aus WSL:
   - Verwende den Upstream `dscripka/openWakeWord` mit `train.py` und eigenen WAVs. Der Wakesmith-Port oder eine schlanke eigene Umsetzung mit openWakeWord-Features (melspectrogram + embedding) und einem kleinen Klassifikator ist ebenso zulässig. Wähle, was zuverlässig läuft, und begründe die Wahl kurz im Bericht.
   - Die Melspektrogramm- und Embedding-Modelle müssen die Standardmodelle von openWakeWord sein, damit das Ergebnis zur App passt.
   - **Positive:** `v5 positiv` + `positiv_fern` sowie die alten `clips/positive/train` (oder das Gegenstück).
   - **Negative:** `v5 negativ` + `negativ_homi` sowie die alten harten Negative aus dem Training.
   - Allgemeine Negativ-Features: ACAV100M-Features aus dem openWakeWord-Datensatz bei Hugging Face. Der Download ist erlaubt (~17 GB). Dazu das ~11-h-Validierungsset für die Fehlauslösungen.
   - Augmentierung mit `mit_rirs`, `audioset_16k` und `fma_16k`.
   - **Kein Testmaterial ins Training:** nichts aus `test_*` von v5 und nichts aus `clips/*/test`. Teststimmen und Testräume bleiben draußen. Das im Code prüfen (Schnittmenge der Dateinamen bzw. Stimmen = leer) und im Bericht nennen.
   - **Export:** `hey_homi.onnx`, und wenn möglich auch `hey_homi.tflite` im openWakeWord-Format. Beide Dateien mit `openwakeword.Model(wakeword_models=[...])` laden und auf einer WAV ausführen. Gelingt der TFLite-Export nicht, das ehrlich vermerken; ONNX reicht für die App.
2. **Messskript** `oww/abnahme_oww.py`. Es misst v2 @ 0.98, v5 @ 0.99 und das oww-Modell auf **beiden** Testmengen und denselben Geräuschspuren. Alle Modelle bekommen dieselben Audiodaten.
   - Falls die alte Menge in `vergleich.py` die Augmentierung erst zur Laufzeit erzeugt, die augmentierten WAVs einmal mit festem Seed erzeugen und speichern. Dann laufen alle drei Modelle auf identischen Daten, und die v2-/v5-Werte werden auf diesen Daten neu berechnet.
   - Die microWakeWord-Inferenz bleibt wie in `abnahme_v5.py`: Fenster 5, Cooldown, 0,5 s Rand.
   - Die openWakeWord-Inferenz läuft als Stream in 80-ms-Blöcken (1280 Samples) wie in der App, mit gleichem Rand und einer Sperrzeit nach jeder Auslösung von etwa 2 s.
   - **Kennzahlen je Modell:**
     - Treffer gesamt (alte Menge, neue Menge Raster, neue Menge trocken)
     - Treffer mit Fernseher im Hintergrund
     - Anteil ausgelöster ähnlicher Sätze (neue Menge) und harter Negative (alte Menge)
     - Fehlauslösungen pro Stunde **und Ereigniszahl** je Spur: dinner_party, homi_piper, nachrichten_qwen
   - **oww-Schwellwerte:** Kurve über 0.1 bis 0.95 in sinnvollen Schritten. Gewählter Schwellwert: der niedrigste, bei dem die Fehlauslösungen pro Stunde auf dinner_party nicht über v2 @ 0.98 liegen. Zusätzlich angeben, was das bei den anderen Spuren bedeutet.
3. **Ablauf in zwei Stufen:**
   - (a) **Kurzlauf** mit wenigen Daten und Schritten. Er weist nach, dass Training, Export, Laden und Messskript durchlaufen.
   - (b) **Hauptlauf** als ein fortsetzbares Skript `oww/oww_lauf.sh`. Es schreibt Fortschritt mit Zeitstempel nach `oww/STATUS.txt` und ein Log, läuft mit `nice -n 10`, überspringt beim Neustart fertige Schritte und endet mit `FERTIG`.
   - **Du führst nur den Kurzlauf aus.** Den Hauptlauf startet Claude. Schätze im Ergebnis seine Dauer.
4. **Bericht-Vorlage:** `oww_lauf.sh` schreibt am Ende `oww/ABNAHME_oww.md` und kopiert die Modelle nach `aktivierungswort/export_oww/`.
   - Der Bericht enthält die Tabelle (Spalten wie oben), die Schwellwert-Kurve und die Trainingsdaten-Mengen.
   - Er nennt die Grenzen offen: rein synthetische bzw. augmentierte Testdaten, keine echten Tablet-Aufnahmen. Die Testmengen stammen teils aus derselben Erzeugung wie das Training; bei v5 hat die Laborabnahme die Fehlstarts im Echtbetrieb nicht vorhergesagt. Außerdem ist nicht bestätigt, welchem Zahlenwert die Empfindlichkeitsstufen der App entsprechen.
   - Die Empfehlung schreibt Claude; lass dafür einen markierten Platz.

## Regeln
- Nur PC 1. Nichts an PC 2, Home Assistant oder den Tablets. Kein SSH.
- **Eine Rechenaufgabe zur Zeit.** Der Kurzlauf soll klein bleiben (Minuten, nicht Stunden).
- Nichts committen. Keine privaten Daten (IP-Adressen, Namen, Tokens) in Dateien. `homi/AGENTS.md` gilt.
- Vorhandene Dateien in `training/`, `v5/` und `export_v*` nicht ändern.
- Downloads nur aus den offiziellen Quellen: openWakeWord-GitHub-Releases und Hugging Face `davidscripka/openwakeword_features` bzw. die in `train.py` genannten Quellen sowie PyPI.

## Fertig, wenn
- Der Kurzlauf ist vollständig durchgelaufen: Training, Export der ONNX-Datei, Laden mit openwakeword und ein Messskript, das eine Tabelle schreibt. Die Ausgabe liegt in `oww/kurzlauf/`.
- `oww/oww_lauf.sh` ist bereit für den Hauptlauf.
- Am Ende eine kurze Zusammenfassung unter der Überschrift „Umsetzung (Codex)“ mit:
  - gewähltem Trainingsweg
  - Datenmengen
  - Kurzlauf-Ergebnis
  - Dauer-Schätzung für den Hauptlauf
  - offenen Punkten und dem, was ungeprüft ist
