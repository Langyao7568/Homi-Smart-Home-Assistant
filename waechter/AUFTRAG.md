# Auftrag: Homi-Wächter (Proxy gegen Falschmeldungen)

## Ziel
Homi (HA-Ollama-Agent, Modell gemma4:12b-it-q4_K_M auf PC 2) behauptet bei verhörten Sätzen manchmal, ein Gerät geschaltet zu haben, ohne ein Werkzeug aufgerufen zu haben. Ein Beispiel: Eingabe „Hörer ausschalten.“, Antwort „Ich habe Sonos ausgeschaltet.“ ohne tool_call.
Baue einen kleinen HTTP-Proxy, der zwischen Home Assistant und Ollama sitzt und solche Antworten ersetzt.

## Ort und Technik
- Code in `F:\EZ Tech & Solutions\homi\waechter\` (Repo `homi`). Fasse dort nichts außerhalb von `waechter\` an. Kein Commit.
- Python 3.12, **nur Standardbibliothek** (http.server ThreadingHTTPServer, urllib/http.client, json, re). Kein pip.
- Lauscht auf `0.0.0.0:11435` und leitet an `http://127.0.0.1:11434` weiter (beides per CLI-Argument `--listen-port`, `--ollama` einstellbar).
- Alle Pfade und Methoden (GET/POST/DELETE/HEAD, z. B. /api/tags, /api/show, /api/version, /api/ps, /api/pull) **transparent durchreichen**, inklusive Statuscode, Header und Streaming-Antworten. Prüfen muss der Proxy nur `POST /api/chat`.

## Prüfregel für POST /api/chat
Die Ollama-Integration von HA sendet `messages` mit den Rollen system, user, assistant (eventuell mit `tool_calls`) und tool (content = JSON-Ergebnis des HA-Intents, z. B. `{"speech":{},"response_type":"action_done","data":{"success":[{"name":"Bad","type":"area","id":"bad"}, ...],"failed":[]}}`). Meist ist `stream: true`, dann kommt NDJSON, jede Zeile mit `message.content` und eventuell `message.tool_calls`, die letzte Zeile mit `done: true`.

1. Bestimme alle Nachrichten nach der **letzten** user-Nachricht.
2. „Erfolgreich geschaltet“ gilt, wenn darunter mindestens eine tool-Nachricht ist, deren JSON `response_type == "action_done"` und eine **nicht leere** Liste `data.success` hat.
3. Die Modellantwort wird so behandelt:
   - Enthält die Antwort `tool_calls`: unverändert durchreichen, Streaming ohne Verzögerung.
   - Reine Textantwort: Text puffern, bis `done`. Danach prüfen, ob er eine Schaltung behauptet (siehe 4).
     - Ist eine Schaltung behauptet, aber Regel 2 nicht erfüllt: den Text ersetzen. Gab es nach der letzten user-Nachricht gar kein Tool: `Das habe ich leider nicht verstanden. Welches Gerät meinst du?`. Gab es Tools, aber ohne Erfolg: `Das hat leider nicht geklappt.`
     - Sonst den Originaltext ausgeben.
   - Ausgabe danach als gültiges Ollama-NDJSON (bei stream) bzw. als ein JSON (bei stream false). Felder wie `model`, `created_at`, `done`, `done_reason`, Zählwerte aus der Originalantwort übernehmen. Bei stream: den geprüften Text in einer Content-Zeile vor der done-Zeile senden.
   - Erkennt der Proxy beim Streamen, dass eine Antwort tool_calls enthält, nachdem er schon Text gepuffert hat: Puffer und Rest unverändert durchreichen.
4. Behauptungs-Erkennung (deutsch, Groß-/Kleinschreibung egal). Lege die Wortliste als Konstante an und teste sie:
   - Partizipien: (ein|aus|an|um|ab|zu|hoch|runter|herunter)geschaltet, gedimmt, gestellt, gesetzt, geöffnet, geschlossen, gestartet, gestoppt, pausiert, zurückgeschickt, eingestellt, erhöht, verringert, aktiviert, deaktiviert, gesperrt, entsperrt.
   - Formulierungen wie „ist jetzt an/aus“, „ist nun an/aus“, „läuft jetzt“.
   - **Keine** Behauptung sind Fragen (Text endet auf „?“ und enthält keine Partizip-Aussage davor), Verneinungen wie „konnte … nicht“, „nicht gefunden“, „hat nicht geklappt“ und Zustandsauskünfte auf Nachfrage wie „Das Licht im Bad ist aus.“, wenn die letzte user-Nachricht eine Frage ist (endet auf „?“ oder beginnt mit ist/sind/wie/welche/was/wo/läuft). Halte die Regel einfach und dokumentiere die Grenzen.
5. Jede Ersetzung als JSON-Zeile in `logs\waechter.log` protokollieren (Zeit, letzte user-Nachricht, Originaltext, Ersatztext, Grund). Normale Anfragen nur zählen, nicht einzeln loggen.

## Betrieb auf PC 2 (Vorlage: `homi\stimme\dienst\setup-pc2.ps1` und `start.ps1`)
- `setup-pc2.ps1` (Root-Standard `C:\Homi\waechter`): Firewall-Regel „Homi Waechter“ für TCP 11435 eingehend, nur von HA-ADRESSE und PC1-ADRESSE. Geplante Aufgabe „Homi Waechter“ beim Systemstart bzw. bei der Anmeldung, wie beim Stimme-Dienst. Python-Pfad automatisch ermitteln (`py -3.12` oder `python`).
- `start.ps1` startet den Proxy.
- PowerShell-Dateien mit Umlauten als **UTF-8 mit BOM** speichern.
- `LIESMICH.md` kurz und auf Deutsch: Zweck, Prüfregel, Grenzen, Start, Rückbau (HA-Ollama-URL zurück auf :11434).

## Tests (unittest, Standardbibliothek)
- Behauptungs-Erkennung: mindestens je 10 positive und negative deutsche Sätze. Beispiele: „Ich habe Sonos im Schlafzimmer ausgeschaltet.“ (ja), „Licht ausgeschaltet“ (ja), „Ich habe Saugi zur Station zurückgeschickt.“ (ja), „Ich konnte Sonos leider nicht finden.“ (nein), „Welches Gerät meinst du?“ (nein), „Das freut mich sehr.“ (nein).
- Prüfregel: Verlauf ohne Tool → ersetzt. Tool mit leerem success → ersetzt durch „nicht geklappt“. Tool mit success → durchgereicht. Ein Erfolg aus einem **früheren** Zug (vor der letzten user-Nachricht) zählt nicht.
- End-to-End mit einem Fake-Ollama-Server im Test (Thread): streaming und non-streaming, eine tool_calls-Antwort wird unverändert durchgereicht, /api/tags geht transparent durch.

## Fertig, wenn
- `python -m unittest discover -s waechter` grün ist (aus `homi\` heraus, oder dokumentiere den Befehl).
- `LIESMICH.md`, `setup-pc2.ps1` und `start.ps1` vorhanden sind.
- Am Ende eine kurze Zusammenfassung ausgibst: Dateien, Testergebnis, bekannte Grenzen.
