# Auftrag 2 an Codex: v6 auf mehrere Sprecher umstellen + Korrekturen

Bezug: `AUFTRAG-codex.md` (erledigt; Dateien `texte_v6.py`, `schneide_aufnahme.py`, `erzeuge_v6.py`, `test_v6.py`, `LIESMICH.md` existieren). Weiterhin: kein Modell, keine GPU, kein Whisper, keine Erzeugung; nichts committen, kein git.

## 1. Mehrere Sprecher, neutrale Bezeichner
Es kommen zwei Aufnahmen: `aufnahmen/VORLESETEXT.md` und `aufnahmen/VORLESETEXT-2.md`. Gleicher Aufbau; Teil 3 Zeilen 1–6 und Teil 4 sind gleich, **Teil 3 Zeilen 7–12 (Befehle) und Teil 1/2 unterscheiden sich**.
- Keine echten Namen mehr in Code, Dateinamen, Manifest, Doku. `PERSON = "..."` entfernen. Sprecher heißen `sprecher_a`, `sprecher_b` (Regex `^sprecher_[a-z]$`).
- `texte_v6.py`: neue Funktion `lese_vorlesetext(pfad) -> Vorlesetext` (dataclass: `teil1: tuple[str]` Sätze, `teil2: tuple[str]`, `teil3: tuple[str]` 12 Zeilen ohne Nummer und ohne Klammerhinweis, `teil4: tuple[str]`). Parser für das Markdown-Format beider Dateien (Überschriften „## Teil 1…4“, Teil 3 nummerierte Liste, Teil 4 eine Zeile mit Sätzen, getrennt nach „. “/„? “). Feste Listen RUFE/BEFEHLE/HARTE_NEGATIVE bleiben, aber per Funktion `textlisten(vorlesetext)` je Sprecher ergänzt (Teil 3 Zeilen 1–6 → RUFE, 7–12 → BEFEHLE, Teil 4 → HARTE_NEGATIVE). Zweckbindungs-Prüfung (jeder Ruf/Befehl enthält Homi-Variante, kein harter Negativer enthält „Hey Homi“) gilt für das Ergebnis von `textlisten` und wird beim Erzeugen erzwungen.
- `schneide_aufnahme.py`: Aufruf `schneide_aufnahme.py <aufnahme> --sprecher sprecher_a --vorlesetext ../aufnahmen/VORLESETEXT.md [--out daten_v6]`. Alle bisher fest eingebauten Teil-1/2/3/4-Texte (TEIL1_ANFANG, TEIL1_ENDE, TEIL2_ANFAENGE, TEIL2_ENDE, TEIL3_RUFE, TEIL4_NEGATIVE) kommen aus dem übergebenen Vorlesetext (Anfang/Ende von Teil 1 = erste/letzte ~6 Wörter, Teil-2-Anfänge = erste Wörter jeder Zeile, usw.). Ausgabe nach `<out>/<sprecher>/echt/...` und `<out>/<sprecher>/referenzen/<sprecher>_ref_N.{wav,txt}`; Dateinamen `<sprecher>_ruf_NN.wav`, `<sprecher>_neg_NN.wav`, `<sprecher>_sprache_NNNN.wav`. Whisper-Cache je Sprecher im Sprecherordner.
- `erzeuge_v6.py`: Aufruf `erzeuge_v6.py --out daten_v6 --sprecher sprecher_a --vorlesetext ../aufnahmen/VORLESETEXT.md [--trocken]`. Arbeitet in `<out>/<sprecher>/` (Referenzen dort, `roh/`, `manifest.csv` dort, damit `v5/filter_v5.py --out daten_v6/<sprecher>` pro Sprecher läuft). Stimmenname im Manifest `<sprecher>_r<N>`. Texte aus `textlisten(lese_vorlesetext(...))`.
- Optional `--sprecher` mehrfach ist nicht nötig; ein Lauf je Sprecher reicht.

## 2. GPU-Sperre auf AMD/Windows reparieren
`nvidia-smi` gibt es auf PC 1 nicht (Radeon RX 7900 XTX, 24 GB) – die Sperre bricht so immer ab. Ersetzen durch den Windows-Leistungszähler: `powershell -NoProfile -Command "(Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage').CounterSamples | Measure-Object CookedValue -Sum | % Sum"` (Bytes). Regel: abbrechen, wenn **freier** VRAM (`--vram-gesamt-gb`, Default 24, minus belegt) unter `--vram-frei-gb` (Default 8) liegt. Hintergrund: Ollama hält auf PC 1 im Leerlauf ca. 10 GB, das darf die Erzeugung nicht blockieren, ein laufendes Training oder LLM-Nachtlauf schon. Abfrage als eigene Funktion, im Test mockbar.
- `OLLAMA_BELEGT.txt`-Prüfung bleibt (Pfade wie bisher).

## 3. Tests
- Tests dürfen nichts in `daten_v6/` schreiben: nur `tmp_path`. Den Ordner `daten_v6/pytest-tests` (nur synthetische Testdateien aus dem letzten Lauf) darfst du löschen, falls erlaubt; sonst melden.
- Neue Tests: Parser für **beide** echten Vorlesetext-Dateien (12 Teil-3-Zeilen, 10 Teil-4-Einträge, Teil-3-Befehle unterscheiden sich zwischen den Dateien, keine Klammerhinweise im Text); `textlisten` erfüllt Zweckbindung für beide; Schnitt-End-to-End mit gemocktem Whisper für `sprecher_b` mit den Texten aus `VORLESETEXT-2.md` (Zeilen 7–12 werden erkannt); Ausgabe-Pfade im Sprecherordner; kein „sprecher_a“ mehr in `v6/*.py`, `v6/LIESMICH.md` (grep-Test, Groß/klein egal); GPU-Sperre mit gemocktem Zähler (z. B. 10 GB belegt → läuft, 18 GB belegt → bricht ab).
- Testlauf: `F:\whisper-mess\.venv-dienst\Scripts\python.exe -m pytest v6 -q -p no:cacheprovider` (dort ist pytest vorhanden). Alle grün.

## 4. Doku, .gitignore
- `LIESMICH.md`: auf zwei Sprecher umschreiben (Befehle je Sprecher), Rechenzeit je Sprecher und gesamt, Testbefehl wie oben.
- `homi/.gitignore`: zusätzlich `!aktivierungswort/aufnahmen/VORLESETEXT-2.md`.
- In `AUFTRAG-codex.md` nichts ändern.

## Fertig, wenn
Tests grün, `erzeuge_v6.py --trocken` läuft für `sprecher_a` und `sprecher_b` mit Dummy-Referenzen in einem tmp-Ordner (Ausgabe der Zählung in der Zusammenfassung), kurze Zusammenfassung mit offenen Punkten.
