# Auftrag 3 an Codex: Schnitt mit mehreren Teil-Dateien und OGG/Opus

Bezug: `AUFTRAG-codex.md`, `AUFTRAG-codex-2.md` (erledigt). Weiterhin: kein Whisper-Lauf, keine Erzeugung, kein Modell; nichts committen, kein git (auch kein `git status`).

## Lage
Die Aufnahme von `sprecher_a` kam als vier WhatsApp-Sprachnachrichten: `aktivierungswort/aufnahmen/sprecher_a/teil_01.ogg` … `teil_04.ogg` (Opus, 48 kHz mono, ~18 kbit/s, 53 s / 15 s / 31 s / 14 s). Die Zuordnung zu Teil 1–4 des Vorlesetexts ist **nicht** sicher; sie soll sich aus dem Transkript ergeben, nicht aus dem Dateinamen. Spitzenpegel der dekodierten Opus-Daten liegen teils **über 0 dBFS** (bis +2 dB). `ffmpeg` ist auf PC 1 nicht im PATH; `lade()` fällt bereits auf PyAV zurück – das muss für OGG/Opus funktionieren.

## Änderungen in `v6/schneide_aufnahme.py`
1. **Eingang:** `aufnahme` darf eine Datei, mehrere Dateien oder ein Ordner sein (Ordner → alle Audiodateien `*.ogg|*.opus|*.m4a|*.mp3|*.wav|*.aac` sortiert nach Name). Aufruf z. B. `schneide_aufnahme.py aufnahmen/sprecher_a --sprecher sprecher_a --vorlesetext aufnahmen/VORLESETEXT.md --out v6/daten_v6`.
2. **Zusammenfügen:** Teile in Sortierreihenfolge mit 1,5 s Stille dazwischen zu einem Signal verbinden; Whisper läuft **je Teil** (damit nichts über Dateigrenzen verschmiert), Zeitstempel werden auf das Gesamtsignal verschoben. Cache je Teil (Schlüssel: sha256 der Datei), damit ein erneuter Lauf ohne Whisper geht. Die bestehende Zuordnungslogik (`_analyse`) arbeitet auf der zusammengefügten Wortliste und ist damit unabhängig davon, welche Datei welchen Teil enthält. Falls die Reihenfolge der Dateien nicht der Vorlesereihenfolge entspricht (z. B. Teil 3 vor Teil 1), soll die Zuordnung trotzdem funktionieren: Bestimme je Datei anhand des Transkripts, welchen Vorlesetext-Teil (1–4) sie überwiegend enthält, und ordne die Dateien vor der Analyse in Vorlesereihenfolge. Das Ergebnis (Datei → Teil, Trefferquote) in den Bericht.
3. **Pegel:** Dekodierte Werte über 1,0 nicht hart abschneiden. Je Datei: Anteil Samples mit |x| ≥ 0,99 (vor jeder Skalierung) messen und im Bericht nennen (Warnung ab 0,1 %). Beim Schreiben eines Clips: wenn Spitze > 0,99, Clip auf Spitze 0,95 skalieren (statt PCM-Überlauf) und das im Bericht vermerken.
4. **Bericht** (`echt/BERICHT_schnitt.md`) zusätzlich oben: Tabelle je Quelldatei mit Name, Dauer, Codec, Abtastrate, Kanäle, Bitrate, Anteil |x|≥0,99, erkannter Vorlesetext-Teil; Gesamtdauer. Je Clip zusätzlich Quelldatei und Zeit in der Quelldatei (nicht nur im Gesamtsignal).
5. Einzeldatei-Aufruf wie bisher muss weiter funktionieren.

## Tests (`v6/test_v6.py`, nur tmp_path, < 30 s)
- Ordner mit 4 synthetischen OGG/Opus-Dateien (mit PyAV erzeugt; falls Opus-Encoder in PyAV fehlt: WAV + ein OGG/Vorbis- oder Opus-Test, der sauber übersprungen wird mit Grund) und gemocktem Whisper-Cache je Teil: Rufe/Negative/Referenzen werden gefunden, Zeitversatz korrekt, Quelldatei/Quellzeit im Bericht.
- Vertauschte Reihenfolge (Datei mit Teil 3 alphabetisch zuerst): Zuordnung bleibt richtig, Bericht nennt Datei → Teil.
- Pegel > 1,0: kein Überlauf im geschriebenen PCM, Warnung im Bericht.
- Bestehende 25 Tests bleiben grün.
- Testlauf: `F:\whisper-mess\.venv-dienst\Scripts\python.exe -m pytest v6 -q -p no:cacheprovider` (bei fehlendem `soundfile`/Temp-Problem wie in `LIESMICH.md` beschrieben).

## Doku
`LIESMICH.md`: Aufruf mit Ordner, Hinweis WhatsApp/Opus (komprimiert, Bandbreite ~10 kHz, reicht für 16-kHz-Ziel; Referenzqualität prüfen).

## Fertig, wenn
Tests grün, kurze Zusammenfassung mit offenen Punkten. **Nicht** auf die echten Dateien in `aufnahmen/sprecher_a/` laufen lassen – das macht Claude.
