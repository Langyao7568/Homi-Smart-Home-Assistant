# Auftrag Codex v7-1: Schnitt, Training und Abnahme für „Hey Homi“ v7 vorbereiten (NICHT starten)

## Ziel
v7 = das v6-Rezept plus **echte Tablet-Aufnahmen** beider Sprecher. v6 überhört die beiden echten Sprecher zu oft,
vor allem wenn das Tablet auf „Niedrig“ steht (Schwelle 0,99). Du schreibst nur Skripte und Tests.
**Starte kein Training, keine Merkmalsberechnung und keinen großen Whisper-Lauf.** Das macht Claude.

Alle Pfade relativ zu `homi/aktivierungswort`. Neuer Ordner `v7/`. Vorhandene v6-Module (`v6/schneide_aufnahme.py`,
`v6/daten_training_v6.py`, `v6/v6_training.sh`, `v6/starte_v6.sh`, `v6/abnahme_v6.py`, `v6/wsl_*.sh`,
`training/trainieren_v.sh`, `v5/fernfeld_v5.py`) **importieren oder parametrisieren statt kopieren**, wo es
sauber geht. v6-Verhalten darf sich nicht ändern; die v6-Tests müssen grün bleiben.

## Eingang
- `aufnahmen/v7/roh/*.m4a`: 8 Aufnahmen vom Büro-Tablet (AAC, 48 kHz Stereo). Der Rekorder setzt Sprechpausen
  teilweise auf digitale Null (bis 44 % der Samples). Der Schnitt muss damit umgehen.
- `aufnahmen/v7/zuordnung.json`: Datei → Sprecher, Abstand, Art (`rufe` = nur „Hey Homi“ mit Pausen;
  `befehl` = 10× „Hey Homi, <Befehl>“ in der dort gelisteten Reihenfolge), Rolle `train`/`test`.
  Die Rufe-Dateien enthalten etwa 10–15 Rufe, nicht immer genau „Hey Homi“ (einmal „Hallo Homi“, einmal nur „Hoi“).
  Die Befehle sind manchmal ohne „Hey Homi“ gesprochen (besonders sprecher_a 2 m).

## 1. Schnitt `v7/schneide_v7.py`
- Audio mono 16 kHz dekodieren. Achtung: `faster_whisper.decode_audio` scheitert mit der installierten PyAV-Version
  (`metadata_errors`); selbst mit `av` + `AudioResampler` dekodieren.
- Rufe finden mit Whisper-Wortzeitstempeln (Modell wie `v5/filter_v5.py`, CPU int8, `word_timestamps=True`)
  **plus** Energie-/VAD-Segmentierung. Hinweis: Whisper fasst wiederholte „Hey Homi“ in einem Rutsch oft zu einem
  zusammen. Deshalb Segmente aus der VAD/Energie nehmen und jedes Segment einzeln transkribieren.
- Positiv-Clip = genau ein „Hey Homi“ (bzw. „Hallo Homi“/„Ey Homi“ zulassen, „Hoi“ und Unklares verwerfen),
  Länge wie v6 (gleiche Ränder/Gesamtlänge wie `schneide_aufnahme.py`), 16 kHz mono WAV.
  Bei `befehl`: nur der Teil bis Ende „Homi“ + Rand als Positiv; **der Befehlsteil danach** (ohne „Homi“) als
  echtes Sprach-Negativ.
- Digitale Null nicht als „Stille“-Clip verwenden. Ränder, die in Null fallen, sind ok.
- Ausgabe `v7/daten_v7/<sprecher>/echt/{positiv,test_positiv,negativ,verworfen}` nach der Rolle aus `zuordnung.json`
  (test-Dateien → `test_positiv`; deren Befehlsteile → `test_negativ`, nicht ins Training).
  Dateinamen ohne echte Namen: `<sprecher>_<abstand>_<art>_<nr>.wav`.
- Bericht `v7/SCHNITT_v7.md`: je Datei Zahl gefundener Rufe, verworfene mit Grund und Text, Dauer der Clips.
  Ein kleiner Hörprobensatz (je Sprecher 3 Clips) nach `v7/daten_v7/hoerprobe/`.
- Whisper-Ergebnisse cachen (wie v6), damit ein zweiter Lauf schnell ist.

## 2. Trainingsdaten `v7/daten_training_v7.py`
Wie `v6/daten_training_v6.py`, zusätzlich:
- **positiv:** v7 `S/echt/positiv` beider Sprecher mit Präfix `v7ea_`/`v7eb_`. Weil es nur ca. 30–40 Clips je
  Sprecher sind, je Clip **5 Fernfeld-Varianten** (verschiedene Trainingsräume `rirs[:230]`, Abstände, Pegel,
  Trainings-Hintergründe, deterministischer Seed) wie in `fernfeld_v5.py`. Die v6-Echtclips bleiben wie in v6.
- **negativ:** v7 `S/echt/negativ` (Befehlsteile) mit Präfix.
- Messdaten **strikt raus**: v7 `S/echt/test_positiv`, `S/echt/test_negativ`, alle v6-Messmengen (siehe
  `v6/AUFTRAG-codex-7.md`), alle v5 `test_*`. SHA-256-Prüfung Training gegen Messung wie in v6 (Abbruch bei
  Überschneidung). Zusätzlich prüfen, dass kein Clip aus einer `test`-Datei laut `zuordnung.json` im Training landet.
- HELDOUT wie v6, zusätzlich v7-Echtclips mit laufender Nummer `% 10 == 3` (nur Gewichtsauswahl).

## 3. Training `v7/v7_training.sh` + `v7/starte_v7.sh`
- Wie v6: WSL `Ubuntu-homi`, root, `ARBEIT=/root/hey_homi`, Arbeitsordner `$ARBEIT/v7s`, `VERSION=v7`,
  `SCHRITTE=40000`, `NEG_GEWICHT=6.0`, `SPEECH_GEWICHT=10.0`, ZUSATZ_FEATURES wie v6. Fortsetzbar, Status in
  `v7/STATUS.txt`, eigene Sperrdatei und WSL-Prozessprüfung wie `starte_v6.sh` (Sperre auch bei Abbruch löschen),
  `F:\whisper-mess\OLLAMA_BELEGT.txt` während der Rechenphasen anlegen und am Ende löschen.
- Export nach `export_v7/` (tflite + json mit gewähltem Cutoff). `export_v7/` in `aktivierungswort/.gitignore`
  aufnehmen (wie `export_v6/`), ebenso `v7/daten_v7/`.

## 4. Abnahme `v7/abnahme_v7.py` → `v7/ABNAHME_v7.md`
Modelle v2, v6, v7 nebeneinander, gleiche Merkmale/Fenster/Cooldown wie `abnahme_v6.py`.
Cutoffs: **0.97 (App „Normal“), 0.98, 0.99 (App „Niedrig“)** und der für v7 gewählte. Regel für den v7-Cutoff:
kleinster Cutoff, dessen Fehlauslösungen (FA/h auf v5 `test_negativ` + dinner_party) die von **v6@0.97** nicht
übersteigen; gibt es keinen, 0.99 mit Vermerk „Regel nicht erfüllt“ (wie v6).

Pro Sprecher und gesamt:
1. **Neue echte Rufe (Hauptmaß):** v7 `S/echt/test_positiv` trocken und als Raum-Raster (Testräume `rirs[230:]`,
   Testhintergründe, wie v6), Trefferquote.
2. Alte v6-Messmengen wie in `ABNAHME_v6.md` (echte Rufe trocken + Raster, harte Gegenbeispiele, normale Sprache).
3. Neue Befehlsteile `S/echt/test_negativ`: Auslösungen.
4. Ohne Sprecherbezug: FA/h auf v5 `test_negativ` und dinner_party.
Oben im Bericht eine Kurztabelle: v6@0.97, v6@0.99, v7@0.97, v7@0.99, v7@gewählt mit Hauptmaß, FA/h, harte
Gegenbeispiele. Mengen (n) immer angeben.

## Vorgaben
- Keine echten Namen, IPs oder Geräte-IDs in Code, Berichten oder Dateinamen. Audios bleiben lokal (gitignored).
- Nichts auf PC 2, nichts in HA, nichts auf das Tablet, nicht committen.
- Python-Tests für Schnitt-Logik (Segmentierung mit Null-Pausen, Befehl-Aufteilung, Rollen-Trennung),
  Datenzusammenstellung (Hash-/Rollen-Trennung, Fernfeld-Zahl) und Cutoff-Regel mit kleinen synthetischen Daten,
  ohne Whisper-/TF-Modell.
- Shell-Skripte mit LF-Zeilenenden (`.gitattributes` gilt).

## Fertig, wenn
- `python -m pytest v7 v6 -q` grün (aus `homi/`-Wurzel bzw. wie die v6-Tests laufen).
- `python v7/schneide_v7.py --trocken` (o. ä.) listet ohne Whisper die 8 Dateien mit Rolle und Zielordnern.
- `bash -n` für alle neuen `.sh` ohne Fehler.
- Kurze `v7/LIESMICH.md`: Reihenfolge der Befehle für Claude (Schnitt → Sichtung → Daten → Training → Abnahme).
