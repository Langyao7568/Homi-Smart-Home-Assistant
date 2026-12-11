# Auftrag Codex 7: v6-Training und Abnahme vorbereiten (NICHT starten)

## Ziel
„Hey Homi“ v6 nach dem bewährten v5-Ablauf (`v5/v5_synth.sh`, `training/trainieren_v.sh`, `v5/fernfeld_v5.py`,
`v5/abnahme_v5.py`) trainieren und messen. Der Unterschied zu v5: Zu den v5-Daten kommen die geklonten Clips der beiden
Sprecher und deren echte Trainingsaufnahmen hinzu. Du schreibst nur die Skripte und Tests. **Starte kein Training und
keine Merkmalsberechnung.** Das macht Claude.

## Daten (alle Pfade relativ zu `homi/aktivierungswort`)
- v5: `v5/daten_v5/daten/{positiv,positiv_fern,negativ,negativ_homi,test_*}`
- v6 je Sprecher S in {sprecher_a, sprecher_b}: `v6/daten_v6/S/daten/{positiv,test_positiv,negativ,test_hart}` (Klone, gefiltert)
  und `v6/daten_v6/S/echt/{positiv,test_positiv,negativ_hart,negativ}` (echte Aufnahmen)

### Ins Training (positiv)
- v5 positiv + v5 positiv_fern
- v6 S/daten/positiv + S/echt/positiv (beide Sprecher)
- dazu je ein Fernfeld-Duplikat dieser neuen v6-Positiven. Dafür nur die Trainingsräume nehmen, genau wie in
  `fernfeld_v5.py` (`rirs[:230]` nach `random.Random(55)`-Shuffle). Am besten die Funktionen aus `fernfeld_v5.py`
  importieren statt kopieren.

### Ins Training (negativ)
- v5 negativ + v5 negativ_homi
- v6 S/daten/negativ (beide Sprecher)

### Strikt NICHT ins Training (Messgrundlage)
- S/echt/test_positiv, S/echt/negativ_hart, S/echt/negativ (normale Sprache der echten Sprecher, dient zum Messen
  der Fehlauslösungen)
- S/daten/test_positiv, S/daten/test_hart
- alle v5 test_*
- Das Skript muss das prüfen: SHA-256 aller Trainingsdateien gegen alle Messdateien vergleichen. Bei einer
  Überschneidung bricht es mit einer Meldung ab. Das Gleiche gilt für Dateinamen-Kollisionen beim Zusammenkopieren
  (Präfix je Quelle vergeben, z. B. `v6a_`, `v6b_`, `v6ea_`, `v6eb_`).

### Validierung (nur Gewichtsauswahl, wie in v5)
- HELDOUT.txt wie in v5, zusätzlich die v6-Klon-Clips mit laufender Nummer `% 10 == 3`.

## Training
- Neues `v6/v6_training.sh` (läuft in WSL `Ubuntu-homi` als root, ARBEIT=/root/hey_homi, VERSION=v6, SCHRITTE=40000,
  NEG_GEWICHT=6.0, SPEECH_GEWICHT=10.0, ZUSATZ_FEATURES wie in v5). Arbeitsordner `$ARBEIT/v6s`.
- Fortsetzbar wie v5 (Marker `.merkmale_fertig`, vorhandener Trainingsordner wird weiterverwendet).
- Statuszeilen mit Zeitstempel in `v6/STATUS.txt`; Log über den Aufrufer.
- Am Ende: Modell nach `aktivierungswort/export_v6/` kopieren (tflite + json mit gewähltem Cutoff).

## Abnahme `v6/abnahme_v6.py` (WSL, Modelle v2, v5, v6 nebeneinander)
Nach dem Muster von `abnahme_v5.py` (gleiche Merkmale, Fenster und Cooldown). Ergebnis als `v6/ABNAHME_v6.md`.
Es braucht drei Cutoffs: 0.98 (so ist das Tablet eingestellt, Bezug v2@0.98), 0.97 und den für v6 gewählten.
Den v6-Cutoff wählt das Skript nach derselben Regel wie v5 (kleinster Cutoff, dessen Fehlauslösungen die von v2@0.98
nicht übersteigen).

Pro Sprecher, zusätzlich gesamt:
1. **Echte Rufe:** S/echt/test_positiv trocken, dazu ein Raum-Raster daraus (Abstand × Pegel × Hintergrund wie
   `fernfeld_v5.py`, nur Testräume `rirs[230:]`, Testhintergründe). Das Raster wird in einen eigenen Ordner unter
   `v6/daten_v6/messung/` geschrieben, nicht in die Trainingsordner. Ausgabe: Trefferquote.
2. **Echte harte Gegenbeispiele:** S/echt/negativ_hart, Anteil mit Auslösung.
3. **Normale Sprache der echten Sprecher:** S/echt/negativ, Auslösungen absolut und pro Stunde.
4. **Klon-Testmenge:** S/daten/test_positiv (Treffer), S/daten/test_hart (Anteil Auslösung).

Ohne Sprecherbezug:
5. **Fehlauslösungen pro Stunde:** v5 test_negativ (Nachrichten Qwen + Homis Piper-Stimme) und dinner_party_eval
   (Dauergeräusch).
6. **Regressionscheck:** v5-Synthetiktest (test_fern-Raster, test_positiv, test_hart), damit v6 dort nicht hinter
   v5 zurückfällt.

Bei den echten Mengen stehen die Stichprobengrößen in der Tabelle (n=…), denn es sind nur 4 echte Rufe je Sprecher.

## Rahmen
- Im öffentlichen Repo: keine echten Namen, keine IPs. Stimmdaten und Modelle bleiben lokal: `export_v6/` in
  `homi/.gitignore` aufnehmen (daten_v6 ist schon drin). Nichts committen.
- Zweckbindung bleibt: Klonstimme nur für Aktivierungswort-Training.
- Kein Training starten, kein `merkmale.py` laufen lassen, nichts auf PC 2 oder dem Tablet.

## Fertig, wenn
- `v6/v6_training.sh` und `v6/abnahme_v6.py` existieren, dazu ein Windows-Starter `v6/starte_v6.sh` (Git-Bash), der
  1. abbricht, wenn `F:\whisper-mess\OLLAMA_BELEGT.txt` existiert oder ein Prozess mit `model_train|merkmale|messe_|erzeuge_v|filter_v5`
     läuft (eigene Prozesse/Vorfahren ausnehmen),
  2. dann `F:\whisper-mess\OLLAMA_BELEGT.txt` mit Inhalt „v6-Training (Issue 64), Start <Zeit>“ anlegt,
  3. `wsl -d Ubuntu-homi -u root -- bash .../v6/v6_training.sh` startet, danach die Abnahme ausführt und
  4. die Sperrdatei per `trap` auf EXIT/INT/TERM wieder löscht, auch bei Fehler oder Abbruch.
- Ein Trockenlauf-Schalter (`TROCKEN=1`) baut nur die Dateilisten, prüft die Testtrennung (SHA-256) und meldet die Mengen,
  ohne Merkmale, Training oder Kopie.
- pytest-Tests für die Zusammenstellung und Testtrennung, mit kleinen synthetischen Ordnern im tmp-Verzeichnis
  (nicht in daten_v6). `v6/LIESMICH.md` ist um den Abschnitt „Training v6“ ergänzt.
- Zum Schluss den Trockenlauf einmal auf den echten Daten ausführen und die Mengen ausgeben (er liest nur).
