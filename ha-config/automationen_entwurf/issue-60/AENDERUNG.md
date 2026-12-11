# Fix Issue #60

Beide HMS-Auslöser warten 30 Sekunden, nachdem der Sensor auf `on` gewechselt ist.
Anschließend wertet die Automation die aktuellen HMS-Einträge aus. So bleibt die
Erste-Schicht-Prüfung wie jeder andere Hinweis mit `common` oder `info` stumm und
belegt die 120-Sekunden-Sperre des Druckers nicht.

Bei `serious` oder `fatal` spricht Homi den ersten Satz aus `N-Error` des
schwersten Eintrags. `fatal` hat Vorrang. Bei gleichem Schweregrad zählt der
erste Eintrag. Fehlt der Klartext, bleibt die allgemeine HMS-Fehlermeldung.
Reine Attributänderungen bei bestehendem `on` starten keinen neuen Durchlauf.

**Rückweg.** Nach Freigabe den Originalstand aus `lokal/vorher.json` über den
Automations-Konfigurationsendpunkt für `homi_drucker_waechter` wieder einspielen.
Die beiden JSON-Dateien im Entwurfsordner verwenden Platzhalter für die Drucker.
