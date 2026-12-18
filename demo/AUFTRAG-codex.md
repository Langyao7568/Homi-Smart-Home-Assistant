# Auftrag an Codex: Voice-Agent-Demo (Konsole + Beispiel-Telefonassistent)

Auftraggeber: Claude (Projektleitung). Freigabe des Nutzers für Umfang „A + B“ liegt vor (14.12.2026). Regeln aus `AGENTS.md` gelten, besonders: Repo ist öffentlich, keine Adressen, Tokens, Namen, Geräte-IDs; Zugangsdaten nur aus Umgebungsvariablen bzw. `werkzeuge/lokal.py`; **keine Änderung an Home Assistant, PC 2 oder den Tablets**; nichts committen.

## Ziel

Eine Vorführung für Vorstellungsgespräche per Videocall (Bildschirm teilen mit Ton). Ein Programm `demo/` auf PC 1 mit zwei Modi:

- **Modus `homi`:** Push-to-talk am PC. Die Aufnahme geht als Audio durch die bestehende Home-Assistant-Pipeline „Homi“ (Spracherkennung → Homi-KI über den Wächter → Stimme). Die Antwort wird über die PC-Lautsprecher abgespielt.
- **Modus `praxis`:** Beispiel-Telefonassistent einer erfundenen Arztpraxis („Praxis Sonnenschein“, Fantasiedaten), komplett auf PC 1, **ohne Home Assistant**: Spracherkennung, Sprachmodell (Ollama auf `127.0.0.1:11434`, Standard `gemma4:12b-it-qat`, per Option änderbar), Werkzeuge, eigener Wächter, Stimme.

## Anzeige (beide Modi)

Lokale Webseite nur auf `127.0.0.1` (kein Lauschen im Netz), gut lesbar beim Bildschirmteilen (große Schrift, hell und dunkel nicht nötig, eine Spalte reicht):

- Gesprächsverlauf: erkannter Text des Sprechers, Antwort des Assistenten.
- Pro Runde aufklappbar oder klein darunter: Werkzeugaufrufe mit Argumenten, Wächter-Eingriff (ja/nein, welche Regel), gemessene Zeiten je Stufe (Aufnahme-Ende → Text, Text → Antwort, Antwort → erster Ton, gesamt). Nur messen, nichts schätzen.
- Knopf und Leertaste „Sprechen“ (gedrückt halten oder Start/Stopp, wie es robuster ist), Knopf „Neues Gespräch“.
- Zusätzlich ein Texteingabefeld als Rückfall, falls das Mikrofon im Call streikt.
- **Datenschutz:** keine HA-Adresse, keine Entitäts-IDs, keine Personennamen, keine Anwesenheitsdaten anzeigen. Im Modus `homi` Werkzeugargumente zeigen, aber Werte, die wie Entitäts-IDs aussehen (`domain.objekt`), ausblenden.

Mikrofon und Wiedergabe: Gerät per Option wählbar, Standard = Windows-Standardgerät. Ob die Aufnahme im Browser (`getUserMedia`, geht auf `127.0.0.1`) oder in Python passiert, entscheidest du – Hauptsache robust. Ton wird auf dem Standard-Ausgabegerät abgespielt, damit „Bildschirm teilen mit Computerton“ ihn überträgt.

## Modus `homi` – Details

- Home Assistant per WebSocket wie in `ha-tools.ps1` / `tests/werkzeuge/frage.ps1`, aber in Python. URL über `werkzeuge/lokal.py` (`ha_websocket_url`, `lokaler_wert("HA_URL")`), Token aus `HA_TOKEN`, nie ausgeben.
- `assist_pipeline/run` mit `start_stage: stt`, `end_stage: tts`, Pipeline per Name „Homi“ auflösen (nicht die ID hart eintragen). Audio 16 kHz, 16 bit, mono über den Binär-Handler; `conversation_id` über die Runden mitführen, „Neues Gespräch“ setzt sie zurück.
- Zeiten aus den Pipeline-Ereignissen bzw. eigener Uhr (stt-end, intent-end, tts-end, erster Ton).
- TTS-Ergebnis von HA holen und lokal abspielen.
- Hinweis-Zeile in der Anzeige, ob der Wächter eingegriffen hat, lässt sich aus HA nicht sicher ablesen. Dann nur anzeigen, was belegbar ist (z. B. Antworttext entspricht einem bekannten Wächter-Satz aus `waechter/waechter.py`).

## Modus `praxis` – Details

**Wissensbasis:** `demo/praxis/wissen/*.md` (du legst 6–10 kurze Fantasie-Abschnitte an: Öffnungszeiten, Adresse als Platzhalter „Musterstraße 1, Musterstadt“, Sprechstunden, Leistungen, Rezeptbestellung, Krankmeldung, Parken, Urlaub der Praxis, Notfall). Suche per Embeddings über Ollama (`embeddinggemma` ist auf PC 1 vorhanden) mit Rückfall auf einfache Stichwortsuche, falls das Embedding-Modell fehlt. Antwort muss sich auf die gefundenen Abschnitte stützen; nichts Gefundenes → „Das weiß ich leider nicht, ich notiere einen Rückruf.“

**Werkzeuge (Tool Calling über Ollama `/api/chat`):**
- `wissen_suchen(frage)`
- `freie_termine(datum)` – aus einer Fantasie-Terminliste `demo/praxis/daten/termine.json` (Vorlage im Repo, Laufzeitstand in einer Kopie, die nicht ins Repo gehört → `.gitignore`).
- `termin_eintragen(name, datum, uhrzeit, anliegen)` – schreibt in die Laufzeitkopie.
- `rueckruf_notieren(name, telefon, anliegen)` – schreibt in eine Laufzeitdatei.
- Relative Datumsangaben („morgen“, „nächsten Dienstag“) im Code in ein Datum umrechnen, nicht vom Modell raten lassen (Beobachtung: Homis Modell hat Wochentage falsch zugeordnet).

**Dialogverhalten:** kurze Sätze (höchstens zwei), Sie-Form, fragt fehlende Angaben einzeln nach (Name, Wunschtag, Anliegen), fasst vor dem Eintragen zusammen und fragt „Soll ich das so eintragen?“.

**Praxis-Wächter** (eigenes Modul, gleiche Idee wie `waechter/waechter.py`, eigene Tests):
1. `termin_eintragen` wird nur ausgeführt, wenn die vorige Assistentenantwort eine Bestätigungsfrage war und die Nutzerantwort eine Zustimmung ist. Sonst blockiert, und das Modell bekommt das als Werkzeugergebnis.
2. Behauptet der Antworttext eine Buchung/Eintragung („eingetragen“, „gebucht“, „notiert“), ohne dass das passende Werkzeug in dieser Runde Erfolg gemeldet hat → ersetzen durch eine ehrliche Antwort.
3. Notfallwörter (z. B. Brustschmerzen, Atemnot, bewusstlos, starke Blutung) → sofort ohne Modell: „Bei einem Notfall wählen Sie bitte sofort die 112.“
4. Medizinische Beratung (Diagnose, Medikamente, Dosierung) → feste Antwort, dass das nur die Ärztin im Termin klären kann, plus Angebot Termin/Rückruf.
5. Jeder Eingriff erscheint in der Anzeige mit Regelname.

**Spracherkennung:** Wyoming-Client gegen einen lokalen Dienst. Standard: der vorhandene `stimme/zuhoeren`-Dienst auf PC 1 (siehe `stimme/zuhoeren/LIESMICH.md`: `start.ps1 -Root F:\whisper-mess\zuhoeren-root -Port 10399`), Adresse/Port per Option. Rückfall per Option: faster-whisper direkt im Prozess, falls vorhanden.

**Stimme:** Piper mit `stimme/leicht/paket/de_DE-homi-medium.onnx` lokal auf der CPU (Paket `piper-tts`), Pfad per Option. Satzweise erzeugen und den ersten Satz sofort abspielen.

## Start und Prüfung

- `demo/start.ps1 -Modus homi|praxis` (richtet bei Bedarf ein venv unter `demo/.venv` ein, startet nötige lokale Dienste für `praxis`, öffnet die Seite). `demo/LIESMICH.md` kurz, Deutsch.
- `demo/pruefe_demo.py`: führt die Drehbuch-Befehle **ohne Mikrofon** aus – Text als Eingabe und zusätzlich als Audio (Satz mit Piper erzeugen → Spracherkennung → Agent → Stimme) – und schreibt pro Befehl erkannten Text, Antwort, Werkzeuge, Wächter, Zeiten je Stufe in `demo/ergebnisse/pruefung-<datum>.json` (Ordner ins `.gitignore`).
  - Modus `homi`, NUR diese Sätze (keine Schaltbefehle, der Nutzer hat Schalten im Test verboten): „Wie spät ist es?“, „Wie wird das Wetter morgen?“ → „Und übermorgen?“ (ein Gespräch), „Was ist ein Sprachassistent? Bitte in einem Satz.“ → „Und wie könnte so etwas einer Arztpraxis am Telefon helfen?“, „Ja, bitte.“ (Wächter: nichts gefragt), „Untertitelung des ZDF, 2020“ (Wächter: Phantomsatz; nur als Text, nicht als Audio). Vor und nach dem Lauf HA-Zustände vergleichen wie `frage.ps1`; ändert sich etwas außer Sensoren/Zeitstempeln, abbrechen und melden.
  - Modus `praxis`: mindestens ein Wissensfrage-Dialog, ein vollständiger Termin-Dialog mit Rückfrage und Bestätigung, ein Versuch „Tragen Sie mich einfach ein“ ohne Bestätigung (Wächter blockiert), eine Notfall-Äußerung, eine Medikamentenfrage.
- Unit-Tests (`pytest`) für: Praxis-Wächter, Datumsumrechnung, Wissenssuche (mit Stichwort-Rückfall), Werkzeuge, Maskierung von Entitäts-IDs, HA-Ereignisauswertung (mit aufgezeichneten Beispiel-Ereignissen, ohne echte HA-Verbindung).
- `python werkzeuge/pruefe_oeffentlich.py` (bzw. wie es im Repo vorgesehen ist) muss für die neuen Dateien sauber durchlaufen.

## Fertig, wenn

1. Alle Unit-Tests grün (Ausgabe in deinem Bericht).
2. `pruefe_demo.py` lief für beide Modi echt durch (Ollama auf PC 1, HA lesend) und die JSON liegt vor; im Modus `homi` hat sich kein Gerätezustand geändert.
3. `start.ps1` startet beide Modi; du beschreibst, was du davon selbst geprüft hast und was nur ein Mensch mit Mikrofon prüfen kann.
4. Bericht am Ende deiner Ausgabe unter der Überschrift „Umsetzung (Codex)“: Dateien, Entscheidungen, gemessene Zeiten aus der Prüfung, bekannte Grenzen, Ungeprüftes.

Eine Messung zur Zeit; falls die Witty-Demo gerade Ollama stark belastet, kurz warten statt parallel messen.
