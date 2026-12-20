# „Hey Homi“ v7 vorbereiten und prüfen

Alle Befehle laufen auf dem Entwicklungsrechner in Git Bash ab `homi/aktivierungswort/`.
Rechenläufe nur einzeln starten. Die Zuordnung steht lokal in `aufnahmen/v7/zuordnung.json`,
die acht M4A-Dateien liegen daneben in `roh/`.

## 1. Schnitt

```bash
python v7/schneide_v7.py --trocken
/f/whisper-mess/.venv/Scripts/python.exe v7/schneide_v7.py
```

Der erste Aufruf prüft die Pfade und listet die Rollen. Der zweite dekodiert mit PyAV und
transkribiert jeden Energieabschnitt einzeln. Der lokale Cache unter `v7/daten_v7/` gilt
je Aufnahme-Hash und Abschnitt. Ein erneuter Schnitt ersetzt die erzeugten Clips.

## 2. Sichtung

`v7/SCHNITT_v7.md` und je drei WAVs in `v7/daten_v7/hoerprobe/` prüfen. Bei den Befehlen
die Reihenfolge mit der Zuordnung vergleichen und die Schnittgrenzen abhören. In den
Negativen darf kein „Homi“ bleiben. Unklare Abschnitte stehen unter `<sprecher>/echt/verworfen/`.
Fehlt bei einem Sprecher jeder Testruf, weist die Abnahme dafür `n=0` aus.

## 3. Daten prüfen

```bash
TROCKEN=1 bash v7/starte_v7.sh
```

Der Trockenlauf prüft Rollen, Zielnamen und SHA-256 gegen die Messmengen und meldet die
geplanten Mengen. Die fünf Raumvarianten je Trainingsruf folgen dem Original auch bei der
Gewichtsauswahl (Endziffer 3). Die Testdateien bleiben vollständig außerhalb des Trainings.

## 4. Training und anschließende Abnahme

```bash
bash v7/starte_v7.sh
```

Der Starter prüft Windows und WSL und hält `v7/training.lock` und
`F:/whisper-mess/OLLAMA_BELEGT.txt` für beide Phasen. In `Ubuntu-homi` entstehen unter
`/root/hey_homi/v7s` zuerst die WAVs und Merkmale. Derselbe Aufruf setzt einen
unterbrochenen Lauf mit unveränderten Daten fort. Fortschritt und Log stehen in
`v7/STATUS.txt` und `v7/training_v7.log`.

Die Abnahme vergleicht v2, v6 und v7 in `v7/ABNAHME_v7.md`. Sie wählt wie v6 ab 0,80
in Hundertsteln und prüft beide FA/h-Werte einzeln gegen v6 bei 0,97. Bei „Regel nicht erfüllt“
wird 0,99 exportiert. TFLite und JSON bleiben lokal in `export_v7/`. Es erfolgt keine Installation.
