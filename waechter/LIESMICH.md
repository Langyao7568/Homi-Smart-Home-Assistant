# Homi-Wächter

Kleiner Proxy zwischen Home Assistant und Ollama auf PC 2. Homi (gemma4:12b) behauptet bei verhörten Sätzen manchmal eine Schaltung, ohne ein Werkzeug aufgerufen zu haben, zum Beispiel „Hörer ausschalten.“ → „Ich habe Sonos ausgeschaltet.“ Der Wächter fängt solche Antworten ab.

## Prüfregel (nur `POST /api/chat`)
- Ausgewertet werden die Nachrichten nach der letzten user-Nachricht. Ein Erfolg liegt vor, wenn ein Werkzeug `action_done` meldet und dabei Ziele unter `success` stehen oder nichts unter `failed` steht. Das zweite deckt z. B. Timer ab.
- Antworten mit `tool_calls` werden gepuffert und nach den Schutzregeln unten gefiltert.
- Bei Anfragen mit Werkzeugliste prüft der Wächter auch auf abgebrochene Textantworten, mit und ohne Streaming. Ein nicht leerer Text ohne Werkzeugaufruf gilt bei `done_reason: "length"` oder einem offenen Satzende wie „Heute ist es“ als abgebrochen. Uhrzeiten und kurze Antworten wie „Alles klar“ brauchen keinen Punkt.
- Der Wächter wiederholt die Anfrage einmal unverändert, bevor er etwas an HA sendet. Für die zweite Antwort gelten alle Schutzregeln. Bei erneutem Abbruch oder Fehler sagt Homi „Das habe ich gerade nicht vollständig hinbekommen, frag bitte noch einmal.“
- Reine Textantworten werden bis zum Ende gepuffert. Behauptet der Text eine Schaltung (Partizipien wie „ausgeschaltet“, „gedimmt“, „gestellt“ oder „ist jetzt an“), obwohl es keinen Erfolg gab, ersetzt der Wächter ihn:
  - Kein Schaltwerkzeug versucht: „Das habe ich leider nicht verstanden. Welches Gerät meinst du?“
  - Werkzeug ohne Erfolg: „Das hat leider nicht geklappt.“
- Alle anderen Pfade (`/api/tags`, `/api/show`, `/api/pull` …) gehen unverändert durch.
- `logs\waechter.log` enthält pro Ollama-Chatantwort eine JSON-Zeile mit Versuch, `done_reason`, `eval_count` und `total_duration` (Nanosekunden). Ersetzungen stehen separat im selben Log, bei Abbruch mit dem Grund „abgebrochene Antwort“. `gesprochen.jsonl` bleibt dem TTS-Zwischenspeicher vorbehalten.

## Schutzregeln (seit 2026-12-08, nach dem Vorfall 03:35)

Auslöser war ein Vorfall um 03:35: Whisper gab bei Stille seinen eigenen Vokabel-Hinweis aus, und Homi schaltete daraufhin ganze Räume ein, darunter Kameras und das Saros-Dock.

**Halluzinationen:** Die letzte Nutzernachricht wird verworfen, ohne dass das Modell gefragt wird, wenn sie
- „Untertitel …“, „Vielen Dank fürs Zuschauen“ oder Teile des alten Whisper-Hinweises enthält,
- eine reine Aufzählung von mindestens 4 kurzen Teilen ist, oder
- dasselbe Wortpaar dreimal wiederholt, oder
- nur „Hörer aus(schalten)“ lautet (Whisper-Phantomsatz, BUG-28), oder
- ein Echo des Whisper-Hinweises „Ja, Homi. Saugi, Saros, Dyson und Sonos.“ ist: nur Hinweiswörter plus „ja“ und mindestens zwei Gerätenamen (BUG-36). „Ja.“ allein bleibt gültig.

Die Antwort ist dann „Ich habe nichts verstanden.“, ohne Fragezeichen, damit das Gespräch zu bleibt.

**Bereichsbefehle:** `HassTurnOn` oder `HassTurnOff` mit `area`/`floor`, aber ohne `name`, wirkt nur auf `light`, `cover`, `fan` oder `media_player`. Fehlt der Typ, gilt `light`.

**Zustimmung ohne Rückfrage (BUG-38):** Ist die letzte Nutzernachricht nur eine Zustimmung („Ja.“, „Ja, bitte.“, „Okay, mach das.“, höchstens 5 Wörter) und endete Homis letzte Antwort im Gespräch nicht mit einer Frage (bzw. gibt es keine), antwortet der Wächter ohne Modell „Ich habe gerade nichts gefragt.“. So kann ein falsch erkanntes „Ja“ nichts schalten.

**Weißtöne (BUG-27):** `HassLightSet` mit `color` „weiß/white/ffffff“ wird zu `temperature` 4000 K, „warmweiß/warmwhite“ zu 2700 K, „kaltweiß/coolwhite“ zu 6500 K. HA kennt „weiß“ nicht als Farbe. Sagt der Nutzer ausdrücklich „warmweiß“ oder „kaltweiß/Tageslicht“, gilt 2700 bzw. 6500 K, auch wenn die KI selbst eine andere `temperature` schickt.

**Deutsche Farbnamen:** `HassLightSet` kennt nur englische CSS-Farbnamen. Lila, türkis, rosa, violett, braun, hellblau usw. übersetzt der Wächter (`FARBEN_DE`).

**Büro-Gruppe (BUG-30):** `HassLightSet` mit Farbe oder Farbtemperatur an „Büro“/„Bürolicht“ wird auf `area` Büro, `domain` light umgeschrieben. Grund: Steht „Büro Mitte“ (keine Original-Hue-Lampe) einzeln im Weißton-Modus, erreicht ein Farbbefehl an die Hue-Raumgruppe sie nicht; Einzelbefehle wirken. Weitere Gruppen bei Bedarf in `gruppe_zu_bereich` der Zuhause-Regeln eintragen.

**Druckerabfragen:** `GetLiveContext` mit „X1C“ oder „X2D“ im Filter (z. B. „X1C Name der Aufgabe“) wird auf den reinen Druckernamen umgeschrieben. So sieht das Modell auch Druckstatus, Fortschritt und Restzeit und sagt bei „finish“ nicht mehr „druckt gerade“. Ganz ohne Filter ist der Kontext zu groß, dann verliert das Modell die Frage.

**Gesperrte Geräte:** Kamera, Dock, Router, WLAN, FRITZ, Internetzugang, Heizung, Thermostat, Rauchmelder. Das gilt fürs Ein- und Ausschalten.

**Massenschaltung:** Mehr als 3 `HassTurnOn` in einer Antwort werden alle gesperrt.

**Ruhemodus:** Er gilt, wenn im Systemprompt „RUHEMODUS AN“ steht (die Zeile erscheint, wenn `input_boolean.homi_ruhemodus` an ist) oder wenn es 0–6 Uhr ist. Dann:
- Erlaubt sind nur Ausschalten, Abfragen (`Get…`), Timer, Medien pausieren, Einkaufsliste und `HassTurnOn` für „Nachtlicht“.
- Fragesätze werden aus der Antwort gestrichen.

**Antworten bei Sperre:**
- Bleibt nichts erlaubt, antwortet Homi „Das darf ich per Sprache nicht schalten.“ bzw. nachts „Nachts schalte ich nur das Nachtlicht.“
- Bleibt ein Teil erlaubt, geht nur dieser Teil an HA.

Jede Sperre steht mit `gesperrt`/`erlaubt` im Log.

## Grenzen
- Die Erkennung arbeitet mit einer Wortliste. Verneinte Sätze („konnte … nicht“) und Fragen gelten nicht als Behauptung, ein Satz wie „Das Licht ist an.“ ohne „jetzt“ ebenfalls nicht.
- Auf eine Nutzerfrage darf Homi einen Zustand melden („Ja, das Licht ist eingeschaltet.“). Der Wächter prüft den Werkzeugerfolg auch bei Fragen, wenn „ich habe“ oder „habe ich“ im selben Satzteil steht wie ein Partizip aus der Wortliste („Ich habe das Licht eingeschaltet.“).
- Textantworten kommen erst vollständig bei HA an. Bei kurzen Sätzen kostet das kaum Zeit.
- Befehle, die HA ohne KI erledigt (lokale Intents), laufen nicht durch den Wächter.

## Betrieb auf PC 2
Dateien liegen unter `C:\Homi\waechter`. Einrichten als Administrator:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'C:\Homi\waechter\setup-pc2.ps1'
```

Das legt die geplante Aufgabe „Homi Waechter“ an. Sie startet bei der Anmeldung, wie „Homi Stimme“. Dazu kommt eine Firewall-Regel für TCP 11435, nur von HA-ADRESSE (HA) und PC1-ADRESSE (Hauptrechner). In HA zeigt die Ollama-Integration auf `http://PC2-ADRESSE:11435`.

Tests: `python -m unittest test_waechter` im Ordner `waechter`.

Stand 2026-12-08: Der Wächter lauscht auf `PC2-ADRESSE:11434`; Ollama selbst läuft nur auf `localhost:11434`.

Ohne `-ListenHost` liest das Startskript `PC2_HOST` über `werkzeuge\lokal.ps1`. Der Wächter übernimmt die Regeln aus der Datei unter `HOMI_REGELN` sowie die Persönlichkeit aus `HOMI_NAME` und `HOMI_ERKENNUNGSHINWEIS`. Ohne diese Angaben gelten die Standardwerte.

Für das Mund-Signal die vollständige Webhook-ID lokal in der Umgebungsvariable `HOMI_TON_WEBHOOK_ID` der geplanten Aufgabe hinterlegen. Die Basisadresse kommt wie bisher aus `HA_URL`. Das Argument `--ton-webhook` mit der vollständigen URL hat Vorrang. Ohne ID oder URL bleibt das Signal aus.

Beim Neustart beendet `start.ps1` alte Python-Prozesse, die direkt dieselbe `waechter.py` aus dem Installationsordner ausführen. Die PIDs stehen in `logs\waechter-start.log`. Das Skript wartet bis zu zehn Sekunden, bis die Wächter-Adresse frei ist. Unter Windows bindet der Wächter sie exklusiv. Bleibt sie belegt, endet der Start mit Exitcode 1 und einer Meldung in `logs\waechter-fehler.log`.

Einspielen: Den neuen Stand als `waechter_neu.py` und `test_waechter_neu.py` ins Benutzerverzeichnis auf PC 2 kopieren, dann `waechter_einspielen.ps1` ausführen. Das Skript
- sichert den laufenden Stand einmalig unter dem Namen in `$s` (zuletzt `*.vor-farben.py`; der Stand vor allen Schutzregeln liegt als `*.vor-ruhemodus.py`),
- lässt die Tests laufen und setzt bei roten Tests zurück,
- startet die Aufgabe „Homi Waechter“ neu.

## Rückbau
- Nur BUG-30-Regel und „Tageslicht“ zurück: `waechter.vor-bug30.py` nach `waechter.py` kopieren und die Aufgabe neu starten.
- Nur BUG-27/28 und Druckerregel zurück: `waechter.vor-bug27.py` nach `waechter.py` kopieren und die Aufgabe neu starten.
- Schutzregeln zurück: `C:\Homi\waechter\waechter.vor-ruhemodus.py` nach `waechter.py` kopieren und die Aufgabe „Homi Waechter“ neu starten.
- Wächter ganz weg: Ollama wieder auf `PC2-ADRESSE:11434` lauschen lassen und die Aufgabe deaktivieren.
