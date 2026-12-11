# Auftrag an Codex: "Hey Homi" v6 – echte Stimme (Issue 64), nur Entwurf + Tests

## Ziel
Eine Bewohnerin spricht freiwillig den Text `aktivierungswort/aufnahmen/VORLESETEXT.md` ein (iPhone-Sprachmemo, .m4a, 2–3 min). Daraus sollen
(a) die echten "Hey Homi"-Rufe und die Gegenbeispiele als einzelne Clips geschnitten werden,
(b) mit dem vorhandenen Qwen3-TTS-Base-Klon (wie `v5/erzeuge_v5.py`) viele Varianten in genau dieser Stimme erzeugt werden,
(c) alles im Format von v5 abgelegt werden, damit `v5/filter_v5.py` und das bestehende Training es nutzen können.

**Jetzt nur Code + Tests. Kein Modell laden, keine GPU, kein Whisper-Lauf, keine Erzeugung, kein Training.** Die Aufnahme existiert noch nicht.

## Arbeitsordner
`homi/aktivierungswort/v6/` (neu). Vorhandene Dateien in `v5/`, `training/` nicht ändern; importieren ist erlaubt.

## Dateien

### 1. `v6/texte_v6.py`
- `PERSON = "sprecher_a"` (nur als Dateipräfix).
- `TEIL3_RUFE`: die 12 Zeilen aus Teil 3 des Vorlesetexts (Text ohne Klammerhinweis, Nummer 1–12).
- `TEIL4_NEGATIVE`: die 10 Wörter/Phrasen aus Teil 4.
- `RUFE`, `BEFEHLE`, `HARTE_NEGATIVE`: aus `v5/texte_v5.py` übernehmen (importieren) und ergänzen um Teil-3- und Teil-4-Varianten (z. B. "Heeey Homi.", "Hey Homi, …" mit den Befehlen aus Teil 3; Teil-4-Wörter als harte Negative).
- **Zweckbindung:** Die nachgebildete Stimme darf nur Texte aus diesen Listen sprechen. Es gibt keinen Weg, freien Text zu übergeben (kein CLI-Argument für Text). Jeder Text in RUFE/BEFEHLE enthält "Homi" (oder Schreibvariante); HARTE_NEGATIVE enthält kein "Hey Homi". Ein Test prüft das.

### 2. `v6/schneide_aufnahme.py`
Eingang: eine Audiodatei (m4a/mp3/wav, Umwandlung per ffmpeg nach 16 kHz mono float, wie `training/echt_schneiden.py:lade`).
Ablauf:
1. Whisper mit Wort-Zeitstempeln (faster-whisper, Modell wie in `v5/filter_v5.py`, CPU, language de, beam 5). Ergebnis in Cache-JSON neben der Ausgabe, damit erneutes Schneiden ohne Whisper geht.
2. **Zuordnung zu den Teilen** des Vorlesetexts über unscharfen Wortvergleich (normalisieren wie filter_v5 `norm`, difflib). Reine Funktionen, testbar ohne Whisper:
   - `finde_rufe(woerter) -> list[(nr, start, ende, text)]`: jedes "Hey/He/Hei + Homi-ähnlich" (Regex `ANRUF`/`HOMI` aus filter_v5 übernehmen). Schnitt: Anfang des Anrufworts − 0,15 s bis Ende des Homi-Worts + 0,15 s (Rand nie in das Nachbarwort). Zuordnung zur Zeilennummer 1–12 in Reihenfolge; Versprecher/Wiederholungen: der letzte Versuch einer Zeile zählt.
   - `finde_negative(woerter) -> list[(name, start, ende, text)]`: die 10 Teil-4-Einträge, je ±0,15 s Rand.
   - `finde_referenzen(woerter) -> list[(start, ende, text)]`: 3 Stücke aus Teil 1, je 8–14 s, an Satzgrenzen (Wortende mit . ! ?) geschnitten, mit Whisper-Text als Transkript.
   - Die gesamte Sprache aus Teil 1 und 2 (auch die Referenzstellen) zusätzlich als 3-s-Stücke für allgemeine Negative.
3. Pegel-/Längenprüfung je Clip (nicht still, nicht übersteuert, Länge plausibel: Ruf 0,4–2,0 s). Auffälliges in den Bericht, nicht still verwerfen.
Ausgabe (alles 16 kHz mono PCM16) unter `--out` (Default `v6/daten_v6`):
- `echt/positiv/sprecher_a_ruf_NN.wav` (Training) und `echt/test_positiv/sprecher_a_ruf_NN.wav` (Abnahme): Zeilen 3, 6, 9, 12 gehen nach test_positiv, der Rest ins Training.
- `echt/negativ_hart/sprecher_a_neg_NN.wav` (Teil 4), `echt/negativ/sprecher_a_sprache_NNNN.wav` (3-s-Stücke).
- `referenzen/sprecher_a_ref_N.wav` + `referenzen/sprecher_a_ref_N.txt`.
- `echt/BERICHT_schnitt.md`: gefundene/fehlende Zeilen, Längen, Pegel, Whisper-Text je Clip, Warnungen.
Aufruf: `F:\whisper-mess\.venv\Scripts\python.exe schneide_aufnahme.py <aufnahme> [--out ...]`

### 3. `v6/erzeuge_v6.py`
Wie `v5/erzeuge_v5.py` Phase 2 (Base-Klon), aber mit den echten Referenzen statt VoiceDesign. Fortsetzbar, deterministisch.
- Referenzen: alle `referenzen/sprecher_a_ref_N.wav` mit ihrem `.txt`; Voice-Clone-Prompt je Referenz einmal bauen.
- Plan (Standardwerte per CLI änderbar, nur Anzahlen, kein Text): je Referenz `--rufe 200` aus RUFE, `--befehle 100` aus BEFEHLE, `--hart 130` aus HARTE_NEGATIVE; Seeds/Temperatur (0,7/0,8/0,9) wie v5. Stimmenname im Manifest: `sprecher_a_r<N>`. Jede 5. Variante je Referenz hat `test=1` (Abnahme), Rest `test=0`.
- Tempo-Variation: zusätzlich zur Qwen-Streuung je Clip deterministisch Faktor aus (0,9, 1,0, 1,0, 1,1) per Zeitstreckung **ohne Tonhöhenänderung** (z. B. `librosa.effects.time_stretch`, falls im Qwen-venv vorhanden; sonst einfache WSOLA in numpy, mit Test). Faktor ins Manifest (Spalte `beschreibung`, z. B. "echt-klon r1 tempo 1.1").
- Ausgabe exakt im v5-Format: `<out>/roh/{rufe,befehle,hart}/sprecher_a_r<N>_<nnn>.wav`, `<out>/manifest.csv` mit Spalten `datei,art,stimme,test,text,beschreibung`, damit `v5/filter_v5.py --out <out>` ohne Änderung läuft (prüfen, ob filter_v5 Ordner/Spalten fest erwartet, z. B. "nachrichten" – falls ja, eine leere Kategorie sauber behandeln, ohne filter_v5 zu ändern; notfalls kleinen Wrapper `v6/filter_v6.py`, der filter_v5 importiert).
- Sperre: Vor dem Laden des Modells abbrechen, wenn `OLLAMA_BELEGT.txt` (im Homi-Ordner auf PC 1 oder `F:\whisper-mess`) existiert oder ein Prozess mit `erzeuge_v5|nacht_v5|train|messe_` läuft oder mehr als 8 GB VRAM belegt sind (wie die Wartelogik in v5). Meldung, keine Wartefunktion nötig.
- `--trocken`: nur Plan + Manifest schreiben, Zählung und geschätzte Dauer (2,9 s je Clip, Messwert v5) ausgeben, kein Modell.
Aufruf: `F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv\Scripts\python.exe erzeuge_v6.py --out v6/daten_v6 [--trocken]`

### 4. `v6/LIESMICH.md`
Kurz: Zweck und Zweckbindung (Stimme nur für Aktivierungswort-Trainingsdaten, bleibt lokal), Anforderungen an die Aufnahme, Ablauf mit Befehlen, Ausgabeordner, geschätzte Rechenzeit. Was der Nutzer liefert: Datei in `aktivierungswort/aufnahmen/`.

### 5. `.gitignore` (im homi-Repo-Wurzelordner `homi/.gitignore`)
Ergänzen (bestehende Einträge nicht ändern):
```
# Issue 64: echte Stimmaufnahme und nachgebildete Stimme bleiben lokal
aktivierungswort/aufnahmen/*
!aktivierungswort/aufnahmen/VORLESETEXT.md
aktivierungswort/v6/daten_v6/
```

### 6. Tests `v6/test_v6.py` (pytest, ohne Modelle, ohne Netz, < 30 s)
- Zweckbindung der Textlisten (siehe oben).
- `finde_rufe`: synthetische Wortlisten (dict start/ende/wort) mit allen 12 Zeilen, mit Versprecher + Wiederholung, mit "Hey Romy" dazwischen (darf kein Ruf sein), Ränder kollidieren nicht mit Nachbarwort.
- `finde_negative`: alle 10 gefunden; fehlende werden gemeldet.
- `finde_referenzen`: 3 Stücke, je 8–14 s, enden an Satzende, Text passt.
- Schnitt-/Schreib-Pfad end-to-end mit erzeugtem Sinus-/Rauschsignal und gemocktem Whisper (Cache-JSON vorgeben): Dateien, Namen, Aufteilung Zeilen 3/6/9/12 → test_positiv, Bericht existiert.
- `erzeuge_v6.py --trocken` mit Dummy-Referenzen: Manifest-Spalten wie v5, Anzahlen, test-Anteil 20 %, Pfade im v5-Schema; Modell wird nicht importiert.
- Zeitstreckung: Länge ≈ Faktor, Grundfrequenz eines Sinus bleibt (±3 %).
- Sperre greift bei vorhandener OLLAMA_BELEGT.txt (tmp-Pfad per Parameter/Umgebungsvariable).

## Vorgaben
- Python 3.12, nur Pakete, die in `F:\whisper-mess\.venv` (Schneiden) bzw. im Qwen-venv (Erzeugen) schon vorhanden sind; Tests mit `F:\whisper-mess\.venv\Scripts\python.exe -m pytest v6 -q` lauffähig (pytest ggf. dort schon vorhanden; nichts installieren – wenn pytest fehlt, im Ergebnis melden).
- Keine Echtnamen außer dem Dateipräfix `sprecher_a`; keine IP-Adressen.
- Nichts committen, kein git.
- Deutsch in Kommentaren/Ausgaben, Stil wie v5.

## Fertig, wenn
- Alle Dateien oben existieren, `python -m pytest v6 -q` grün, `erzeuge_v6.py --trocken` läuft mit Dummy-Referenzen.
- Kurze Zusammenfassung: Dateien, Testergebnis, offene Punkte.
