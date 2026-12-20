# Issue #61 – Wecker und Timer am Tablet

Lokaler Entwurf zur Prüfung und Freigabe.

## Dashboard

- `time_shortcuts()` ergänzt in `overview_view()` die Einstiege zu `wecker`
  und `timer`. Auf dem Schlafzimmer-Tablet zeigt der Wecker-Einstieg dank
  `homiT2` und `ALARM_STATE_JS` „Wecker um HH:MM“ oder „kein Wecker“ an.
- `time_view()` baut die beiden Unteransichten als dunkle Karten mit
  `time_controls()`. Die Eingabeelemente haben mindestens 64 × 64 CSS-Pixel
  Tippfläche.
- Die Wecker-Karte liest Uhrzeit und Schalter direkt aus den vorhandenen
  HA-Helfern. So zeigt sie auch per Sprache vorgenommene Änderungen und das
  Ausschalten durch die Weckautomation an. Ein Tipp auf die Stunde oder
  Minute öffnet das zugehörige Rollrad mit 64 Pixel hohen Zeilen. Der Wert
  in der Mitte rastet ein. Wischen, Mausrad und Antippen wählen in
  Einerschritten von 00 bis 23 oder von 00 bis 59. Jede Folge läuft am
  Ende wieder bei 00 weiter.
- Nach rund 400 ms Ruhe oder über „Fertig“ übernimmt `ALARM_CONTROLS_JS`
  den gewählten Teil per `input_datetime.set_datetime` mit Sekunden `00`.
  „Fertig“ schließt das Rad. HA-Updates bewegen ein gerade bedientes Rad
  nicht. Die große Anzeige und der Status zeigen den bestätigten Stand.
  Beim Speichern wird der andere Teil der Uhrzeit aus dem aktuellen
  Helferstand übernommen. An und Aus verwenden `input_boolean.turn_on` und
  `input_boolean.turn_off`. Eine Änderung der Uhrzeit lässt den Wecker aus,
  wenn er aus war.
- `TIMER_CONTROLS_JS` startet den Timer für 1, 3, 5, 10, 15 oder 30 Minuten
  über `timer.start`. Eine erneute Schnellwahl setzt die Laufzeit neu. Die Karte
  zeigt die Restzeit sekündlich aus `finishes_at` an, bei Pause aus `remaining`.
  „Abbrechen“ verwendet `timer.cancel`. Fehlt der Helfer oder ist sein Zustand
  unverfügbar, zeigt die Karte das an und sperrt die Bedienung.
- Die Bedienung bleibt im Ruhemodus verfügbar. Falls der Bildschirm aus ist,
  muss er zuerst wie gewohnt aufgeweckt werden. Bei sichtbarem Homi-Gesicht
  führt ein Tipp wie bisher zurück zur Übersicht.
- Die Vorschauseite zeigt die Karten mit simuliertem Zustand und anklickbaren
  Tasten. Sie lässt sich lokal im Browser öffnen.
  [wecker-timer.html](../../proben/wecker-timer.html)

## Home Assistant

- Der Wecker verwendet `input_datetime.homi_weckzeit` (nur Uhrzeit) und
  `input_boolean.homi_wecker_aktiv`. Die Automation „Homi: Wecker“ löst zur
  eingestellten Uhrzeit aus und schaltet den Wecker danach aus.
- Homi speichert Sprach-Timer als fällige Einträge namens „Timer“ in
  `todo.homi_erinnerungen`. Setzen, Abfragen und Löschen laufen über
  `script.homi_erinnerung_stellen`, `script.homi_erinnerungen_abfragen` und
  `script.homi_erinnerung_loeschen`.
  `automation.homi_erinnerungen_und_timer_ansagen` prüft die Fälligkeit einmal pro
  Minute und nach dem HA-Start. Die eingebauten Assist-Timer der Tablets haben
  keinen Entitätszustand, den das Dashboard lesen könnte.
  [ENTWURF.md](../ENTWURF.md#a-timer-und-erinnerungen-gebaut)
- Für den Tablet-Timer ist der HA-Helfer `timer.homi_tablet_timer` vorgesehen
  (**neu, braucht Freigabe**). Der Entwurf rechnet mit einem gemeinsamen Timer
  für die Dashboards. Die Sprach-Timer bleiben im vorhandenen Ablauf.
  [Home Assistant Timer](https://www.home-assistant.io/integrations/timer/)
- Eine Option „Täglich wiederholen“ wäre eine spätere Erweiterung. Dafür wären
  ein neuer Helfer, z. B. `input_boolean.homi_wecker_taeglich` (**neu, braucht
  Freigabe**), und eine Änderung an „Homi: Wecker“ nötig. Bei aktiver Wiederholung
  müsste die Automation den aktiven Wecker für den nächsten Tag eingeschaltet
  lassen. Der Entwurf enthält dafür keine Bedienung.

## Offene Fragen

- Soll nach Ablauf des Tablet-Timers zusätzlich eine Ansage oder Meldung kommen?
  Dafür wäre eine freizugebende Automation mit Auslöser `timer.finished` nötig.
  Gegebenenfalls ist dabei das Verhalten im Ruhemodus festzulegen.
- Soll der Tablet-Timer nach einem HA-Neustart weiterlaufen? Diese Einstellung
  ist beim Anlegen des Helfers zu entscheiden.

## Lokal prüfen

- Den Generator in einen separaten lokalen Ordner mit einem leeren Unterordner
  `proben` kopieren. Dort erzeugt der übliche Aufruf die Dashboard-Datei und die
  Wetter-Vorschau, ohne die vorhandene Vorschau im Repo zu überschreiben.

  ```powershell
  uv run --quiet python gen_homi_orbit.py dashboard-homi-neu.json
  ```

- In der HTML-Vorschau Stunde und Minute antippen, das Rad drehen,
  einen Wert antippen und die Übergänge 23 → 00 und 59 → 00 prüfen.
  Auf die automatische Übernahme warten, mit „Fertig“ abschließen
  und den Wecker ein- und ausschalten.
- Für die Nacharbeit lokal geprüft sind die Generator-Ausgabe mit 34 Ansichten
  und die Offline-Vorschau in Chromium mit Mausrad, Tastatur, Antippen und
  emulierter Touch-Eingabe. Beide Übergänge, die entprellte Übernahme, „Fertig“
  und An/Aus funktionieren. Der Timer lässt sich weiterhin starten und abbrechen.
  Mit simulierten HA-Helfern wurde auch geprüft, dass das Rad während der
  Auswahl stehen bleibt, im Ruhezustand bestätigte Änderungen übernimmt und
  pro Übernahme genau einen Dienstaufruf mit Sekunden `00` auslöst.
- Nach Freigabe auf den Tablets den Zugriff im Ruhemodus, den Abgleich mit den
  tatsächlichen HA-Helfern und das einmalige Wecken tagsüber prüfen.

## Rückweg

`ha-config/gen_homi_orbit.vor-issue-61.py` ist die bytegleiche Sicherung des
Generatorstands vor dem Auftrag. Sie enthält die damals bereits vorhandenen
lokalen Änderungen und ist wie die anderen `*.vor-*`-Sicherungen von Git
ausgenommen. Für den Rückweg spätere Änderungen am aktuellen Generator
zuerst sichern und dann die Sicherung zurückkopieren.

```powershell
Copy-Item -LiteralPath 'ha-config/gen_homi_orbit.vor-issue-61.py' `
    -Destination 'ha-config/gen_homi_orbit.py'
```

Generator bei Bedarf erneut lokal ausführen. Vorschauseite und Notiz sind nur
Entwurfsdateien und können unabhängig davon aus dem Arbeitsstand entfernt werden.

Die Originalstände der Automation `homi_tablet_timer_ansagen` liegen unter
`lokal/timer_ansagen_*.json`. Für den Rückweg nach Freigabe den passenden
Originalstand über ihren Automations-Konfigurationsendpunkt wieder einspielen.

## Wiederholen: Einmal / Werktags / Täglich (20.12.2026, eingespielt)

Entscheidung des Auftraggebers: drei Stufen statt eines einfachen Schalters.

- **Helfer** `input_select.homi_wecker_wiederholen` mit `Einmal`, `Werktags`, `Täglich` (Start: `Einmal`, also wie bisher).
- **Automation „Homi: Wecker“** (live gelesen und nur an zwei Stellen ergänzt, `wiederholen.py`):
  - zusätzliche Bedingung: bei `Werktags` nur Montag bis Freitag;
  - das Ausschalten von `homi_wecker_aktiv` nach dem Wecken nur noch bei `Einmal` (fehlt der Helfer, gilt `Einmal`).
- **Dashboard:** Auswahl „Wiederholen“ unter An/Aus in der Wecker-Ansicht; Status und Einstieg in der Übersicht zeigen „Wecker um HH:MM · werktags/täglich“. Vorschau: `ha-config/proben/wecker-wiederholen.html`.
- **Tests:** `test_wiederholen.py` (18 Fälle: Patch idempotent, Wochentage, Ausschalten nur bei Einmal).

### Verhalten der Sprache (unverändert)
- „Weck mich um 6“ setzt Zeit und An, die Wiederholung bleibt, wie sie ist. Bei `Täglich` gilt die neue Zeit also auch für die Folgetage.
- „Kein Wecker“ bzw. „ausschlafen“ auf die Gute-Nacht-Frage schaltet den Wecker ganz aus, auch einen täglichen. Danach am Tablet wieder einschalten.

### Grenzen
- Feiertage zählen bei `Werktags` als Werktag (kein Kalender verbunden).

### Rückweg
- Automation: `python wiederholen.py --rueckweg` (schreibt `lokal/homi_wecker.vor-wiederholen.json` zurück).
- Dashboard: `ha-config/lokal/backup-dashboard-homi-vor-issue61-wiederholen.json`, Generator: `ha-config/lokal/gen_homi_orbit.vor-issue61-wiederholen.py`.
- Der Helfer kann bleiben; ohne Automation und Karte hat er keine Wirkung.
