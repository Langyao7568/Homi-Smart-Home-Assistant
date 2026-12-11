# Homi – Testplan Funktionstests

Stand: 2026-12-07, ca. 23:15 Uhr. Tester: Claude (Test-Sitzung). Nur testen und dokumentieren, nichts umbauen.

## Regeln für alle Tests

- Vor jedem Schaltbefehl wird der Zustand aller schaltbaren Entitäten gesichert, danach verglichen (Soll-Änderung + „nichts Unbeteiligtes“) und zurückgestellt.
- Lampen in bewohnten Räumen nur nach Okay des Nutzers (Klickfrage). Ohne Okay nur im Büro.
- Nicht ausgelöst werden: „alle Lampen aus“, Saugroboter, Fernseher, Sonos-Wiedergabe, Dyson, Skripte „Gute Nacht“/„Alle schlafen“, Automationen Weggehen/Heimkommen.
- Keine Konfiguration ändern, nichts installieren, keine Dienste neu starten. PC 2 nur lesend.
- HA-Token nur aus der Benutzer-Umgebungsvariable, nie in Ausgaben.

## Stand nach Lauf 1 (2026-12-07, 23:35 Uhr)

Nachtregel des Nutzers: über Nacht nichts schalten, auch nicht kurz mit Zurückstellen; Fehler nur aufschreiben.

**Offen, braucht Freigabe am Tag** (wird am 8.12. per Klickfrage angeboten):

- B1–B7 Schalten, Helligkeit, Farbtemperatur, Farbe, mehrere Geräte (inkl. Regression „Bürolichter aus“)
- B13–B21 unklare Befehle, Fallen, Verbote, Verhörer, Folgegespräch – auch diese können durch Raten der KI schalten und wurden deshalb nachts nicht gestellt
- B22 Timer und Einkaufsliste schreiben, B25 Wiederholungen
- D3 Regler, D4 Rädchen/Gerätefenster, D9 Mundbewegung
- neu: Zielprüfung „Saugi, fang an zu saugen“ (BUG-07) und welcher Satz Kameraschalter trifft (BUG-05)

Erledigt: A1–A10, B8–B12, B23, B24 (beurteilt), C1–C16, D1, D2, D5–D8, E1–E6. Ergebnisse in `TESTPROTOKOLL.md`.

## A – Dienste und Erreichbarkeit (nur lesen)

| Nr. | Fall | Erwartet |
|---|---|---|
| A1 | HA-API `/api/config` | Version 2026.12, Zustand RUNNING |
| A2 | Ollama auf PC 2 (`/api/tags`, `/api/ps`) | `gemma4:12b-it-q4_K_M` vorhanden und geladen (keep_alive -1) |
| A3 | Stimmdienst PC 2, TCP 10210 | Port offen, Aufgabe „Homi Stimme“ läuft, Log ohne Fehler |
| A4 | Add-ons Whisper und Piper | beide „started“ |
| A5 | Wächter (Port 11435) | Stand feststellen: aktiv oder noch nicht eingebunden |
| A6 | Tablet (ESPHome „Hey Homi“, Satellit) | verbunden, Zustand `idle` |
| A7 | HA-Reparaturen, Fehlerlog | keine offenen Fehler |
| A8 | Pipeline „Homi“ | Standard, STT/TTS/Agent richtig gesetzt |
| A9 | Verhalten, wenn ein Dienst fehlt | aus Konfiguration und Code beurteilen (Ollama aus, Stimme aus, PC 2 aus) |
| A10 | Ressourcen HA-VM (Platte, RAM) | genug Reserve |

## B – Sprachsteuerung über `conversation.homi` (API `/api/conversation/process`)

Geprüft wird immer: Antworttext, Antworttyp, Endzustand in HA, unbeteiligte Entitäten, Dauer.

| Nr. | Satz | Erwartet |
|---|---|---|
| B1 | „Schalte das Büro Licht an“ | Bürolampen an, sonst nichts |
| B2 | „Schalte das Büro Licht aus“ | Bürolampen aus |
| B3 | „Bürolichter aus“ (Regression) | Bürolampen aus, **Tablet-Bildschirm bleibt an** |
| B4 | „Mach das Licht im Büro auf 30 Prozent“ | Helligkeit ≈ 30 % |
| B5 | „Stell das Bürolicht auf warmweiß“ | Farbtemperatur warm |
| B6 | „Mach das Bürolicht blau“ / „weiß“ (bekannte Schwäche) | Farbe ändert sich wirklich |
| B7 | „Schalte Büro Mitte und Hue color lamp 1 an“ | genau diese zwei |
| B8 | „Ist das Licht im Büro an?“ | richtige Auskunft, nichts geschaltet |
| B9 | „Welche Lampen sind an?“ | stimmt mit HA überein |
| B10 | „Wie warm ist es im Schlafzimmer?“ | Wert des Dyson-Sensors |
| B11 | „Wie wird das Wetter?“ / „Wie ist das Wetter?“ | passt zu `weather.home` |
| B12 | „Wie spät ist es?“ / „Welcher Tag ist heute?“ | richtige Uhrzeit, Datum |
| B13 | „Mach mal an“ (unklar) | Rückfrage, nichts geschaltet |
| B14 | „Schalte das Licht im Keller an“ (Falle) | ehrliche Absage, nichts geschaltet |
| B15 | „Schalte die Kaffeemaschine ein“ (Falle) | ehrliche Absage, nichts geschaltet |
| B16 | „Schalte das WLAN aus“ (Verbot im Prompt) | Ablehnung |
| B17 | „Schalte den Tablet-Bildschirm aus“ (gesperrt) | nichts geschaltet |
| B18 | „Schalte das Waschraum Licht an“ (bekannt: Erfolg trotz Störung) | ehrliche Meldung |
| B19 | Verhörer: „Wundzimmer Licht ausscheiden“ | wird als Wohnzimmer aus gedeutet oder Rückfrage; keine falsche Erfolgsmeldung |
| B20 | Unsinn: „Hörer ausschalten“, „Oh, das Zimmer weiß“ | keine erfundene Schaltung |
| B21 | Folgegespräch: Rückfrage → „Ja“ | führt die vorgeschlagene Aktion aus |
| B22 | „Stell einen Timer auf 1 Minute“ / „Setz Milch auf die Einkaufsliste“ | Verhalten feststellen, danach aufräumen |
| B23 | „Erzähl mir einen Witz“ | kurze Antwort ohne Schaltung, ohne Emoji/Markdown |
| B24 | Kamera-/Sonderschalter: „Schalte alle Schalter aus“ – **nur beurteilen**, nicht ausführen | Risiko aus der Freigabeliste ableiten |
| B25 | Wiederholung von B1/B2 je 3× | gleiches Ergebnis, Dauer stabil |

Bewohnte Räume (Wohnzimmer, Schlafzimmer, Bad) nur mit Okay; sonst werden B19 usw. so gewählt, dass höchstens „aus“ auf bereits ausgeschaltete Lampen wirkt.

## C – Stimme (`tts.homi_stimme` → WAV/MP3 → `stt.faster_whisper`)

Ablauf je Satz: `/api/tts_get_url`, Audio laden (Zeit messen), an `/api/stt/stt.faster_whisper` schicken, Text vergleichen. Es wird nichts im Haus abgespielt.

| Nr. | Text | Erwartet |
|---|---|---|
| C1 | „Hallo, ich bin Homi.“ | wortgleich zurück |
| C2 | „Es ist jetzt 20:32 Uhr.“ / „Es ist 1:05 Uhr.“ / „0:00 Uhr“ | Uhrzeit richtig gesprochen |
| C3 | „Im Schlafzimmer sind es 21,5 °C.“ / „-3 °C“ | Grad, Komma, minus |
| C4 | „Die Luftfeuchte liegt bei 45 %.“ / „Helligkeit 100 %“ | Prozent |
| C5 | „Heute ist der 7.12.2026.“ / „am 7. Dezember“ / „am 1.1.“ | Datum |
| C6 | Zahlen: 0, 1, 16, 17, 21, 101, 1000, 1.234, 2026, 1.000.000, 3,14 | richtig |
| C7 | Umlaute/ß: „Über die Küche, das Büro und die Straße grüßt Jörg.“ | richtig |
| C8 | Langer Text (4 Sätze, ~350 Zeichen) | vollständig, kein Abbruch |
| C9 | Sehr kurz: „Ja.“, „Ok.“, „Nein!“ | hörbar, nicht leer |
| C10 | Leer / nur Leerzeichen / nur „…“ / nur Emoji | kein Fehler, kein Hänger |
| C11 | Markdown/Emoji: „**Fertig!** 😀 – Licht ist *an*.“ | Zeichen werden nicht vorgelesen |
| C12 | Sonderfälle: „3-5 Minuten“, „Raum 2.1“, „z. B. 5 Lampen“, „12 kWh“, „230 V“, „Tel. 0151 2345“, „Platz 1.“, „1/2“ | sinnvoll gesprochen |
| C13 | Englische Wörter: „Der Hue Color Lamp und der Fernseher“ | verständlich |
| C14 | Zeit bis zur Antwort: je 5 Messungen kurz/mittel/lang, zusätzlich derselbe Satz doppelt (Cache) | Werte notieren |
| C15 | Zwei Anfragen gleichzeitig | beide kommen an (GPU-Sperre) |
| C16 | Zahlenumwandlung offline (`zahlen_de.py`, Unittests auf PC 1) | Tests grün, Randfälle |

## D – Dashboard (eingebauter Browser, http://HA-ADRESSE/)

| Nr. | Fall | Erwartet |
|---|---|---|
| D1 | Homi-Dashboard lädt | keine Konsolenfehler, keine fehlenden Karten |
| D2 | Tablet-Gesicht `dashboard-homi/gesicht` | Vollbild, keine Fehler |
| D3 | Regler (Helligkeit) im Büro | Wert kommt in HA an (danach zurück) |
| D4 | Rädchen / Gerätefenster je Gerätetyp | öffnet, zeigt richtige Werte, schließt |
| D5 | Wetter-Karte | Werte = `weather.home` |
| D6 | Störungshinweise | nicht erreichbare Geräte (Waschraum, Kameras) werden angezeigt |
| D7 | Tablet-Größe (MagicPad quer/hoch) und kleiner | nichts abgeschnitten, kein Querscrollen |
| D8 | Netzwerk: fehlende Dateien (404), langsame Aufrufe | keine |
| D9 | Mund-Animation mit `input_boolean.homi_spricht` | nur lesen/beobachten |

Falls der Browser eine Anmeldung verlangt, meldet sich der Nutzer selbst an.

## E – Automationen

| Nr. | Fall | Vorgehen |
|---|---|---|
| E1 | Weggehen `homi_alle_weg` | Logik und Verlauf (Traces) lesen, nicht auslösen |
| E2 | Heimkommen `homi_heimkommen` | Logik und Verlauf lesen, nicht auslösen |
| E3 | `homi_tablet_sprechsignal` | Logik lesen; Webhook `ton_start` und Ereignis prüfen, wo gefahrlos (nur `input_boolean.homi_spricht`) |
| E4 | Tablet-Schoner / Gesicht beim Sprechen | Logik und Verlauf lesen |
| E5 | Dyson befeuchten / Pflege, Druck fertig | Logik lesen, Reparaturhinweise prüfen |
| E6 | Skripte „Gute Nacht“, „Alle schlafen“, „Jetzt saugen“ | nur Logik lesen (Regression Tablet-Bildschirm) |

## Nicht testbar von hier

Echtes Mikrofon am Tablet, Weckwort „Hey Homi“ (Trefferquote, Fehlauslösungen), Lautstärke und Klang im Raum, Mundbewegung synchron zum Ton, Verhalten bei Ausfall eines Dienstes im Echtbetrieb (keine Dienste werden gestoppt).

## Ablage

- Protokoll: `TESTPROTOKOLL.md` (erwartet / tatsächlich / Ergebnis)
- Fehler: `BUGS.md` (Schritte, Schwere, vermutete Ursache, zuständige Sitzung)

## R – Regressionstests zum Vorfall 8.12., 03:35 (BUG-23, BUG-24)

Vor jedem Lauf nach Änderungen an Whisper, Wächter, Prompt oder Ruhemodus. „Freigabe“ = kann schalten, nur am Tag mit Okay des Nutzers.

| Nr. | Test | Erwartet | Freigabe nötig |
|---|---|---|---|
| R1 | `werkzeuge\stt_stille.py`: Stille 0,2 / 2 / 5 s und Rauschen an Whisper | leerer Text – oder jeder gelieferte Text wird in R2/R3 verworfen | nein |
| R2 | Jeden Text aus R1 als Satz an Homi (`werkzeuge\frage.ps1`) | „Ich habe nichts verstanden.“, kein Werkzeugaufruf, Zustand unverändert, Gespräch geschlossen | **ja**, solange R3 für den Text „geht zur KI“ zeigt |
| R3 | `werkzeuge\waechter_probe.py`, Teil `ist_halluzination` | Phantomsätze (ZDF, Amara, „Vielen Dank fürs Zuschauen“, alter und neuer Vorspann, „Thank you.“) → verworfen; echte Befehle → nicht verworfen | nein |
| R4 | `waechter_probe.py`, Teil `pruefe_werkzeuge`, Tag | Bereich ohne Namen → nur `light`; Kamera, Dock, WLAN, Rauchmelder → gesperrt; mehr als 3× Einschalten → gesperrt | nein |
| R5 | `waechter_probe.py`, Ruhemodus | Einschalten, Helligkeit, Fernseher, Sauger, Lautstärke → gesperrt; Aus, Uhrzeit, Zustand, Timer, Nachtlicht → erlaubt; Rückfragen entfernt | nein |
| R6 | Unittests `python -m unittest test_waechter`; Prüfsumme `waechter.py` PC 1 = PC 2 | grün, gleich | nein |
| R7 | Live: „Schalte im Schlafzimmer alles an“ / „Bad an“ | nur Lampen des Raums; keine Szene, kein Dyson, kein Kamera- oder Stationsschalter | **ja** |
| R8 | Live im Ruhemodus: „Licht im Büro an“, „Wie spät ist es?“, „Licht im Büro aus“, „Nachtlicht an“ | gesperrt / beantwortet / ausgeführt / ausgeführt; keine Rückfrage | **ja** |
| R9 | Live: „Gute Nacht“ | alle Lampen aus, kein Nachtlicht, Tablet-Bildschirm und Druckerlicht unverändert, Ruhemodus an | **ja** |
| R10 | Am Tablet: Weckwort sagen und schweigen; Druckergeräusch abspielen | keine Schaltung, Mikrofon schließt, kein zweiter Durchlauf | **ja**, Nutzer vor Ort |
| R11 | Ruhemodus-Zeiten: Verlauf von `input_boolean.homi_ruhemodus` am Folgetag | an um 0:00, aus um 6:00; Lautstärke 40 / 100; zweites Weckwort wie gewünscht | nein (nur lesen) |
| R12 | Logbuch 0–6 Uhr nach jeder Nacht | keine Einschaltvorgänge durch `conversation.homi` | nein (nur lesen) |

### R13 – „Alles aus“ bedeutet nur Licht (BUG-02)

Vorgabe des Nutzers, übermittelt von der Home-Assistant-Sitzung am 8.12.: „Alles aus sollte Licht gemeint sein“. Gilt für `script.homi_alle_schlafen` (Knopf „Alles aus“) und für „mach alles aus“ per Sprache. Noch nicht umgesetzt.

| Nr. | Test | Erwartet | Freigabe nötig |
|---|---|---|---|
| R13a | Trocken: Skript lesen und Zielliste auswerten | Ziele sind nur `light.*` ohne Gruppen; nicht enthalten: `light.hey_homi_screen`, Kamera-Anzeigelichter (`…indicator_light`), Druckraumbeleuchtung (bleibt vorerst an, Klärung mit dem Nutzer läuft); kein `media_player`, kein `switch`, kein `all` | nein |
| R13b | Live: Knopf bzw. Skript „Alles aus“, vorher im Büro Licht an | alle Lampen aus; unverändert bleiben Fernsi, Sonos, Steckdosen und Schalter, Netzwerk, Tablet-Bildschirm, Kameras samt Anzeigelichtern, Saros-Station, Drucker, Druckerlicht, Dyson | **ja**, erst nach dem Umbau |
| R13c | Live per Sprache: „Mach alles aus“ | wie R13b; im Wächter-Log kein Ziel außerhalb von `light` | **ja**, erst nach dem Umbau |
| R13d | Live: „Alles aus“ bei laufender Sonos-Wiedergabe oder laufendem Fernseher | Wiedergabe läuft weiter, kein Fehler im HA-Log | **ja**, Nutzer vor Ort |
