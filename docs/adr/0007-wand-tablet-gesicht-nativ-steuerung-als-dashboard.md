# Auf dem Wand-Tablet laufen Gesicht und Kopplung in der App, die Steuerung bleibt ein HA-Dashboard

Die eigene Homi-App für Wand-Tablets ersetzt Kiosk Satellite (siehe ADR 0006). Bisher zeigt die App nur ein HA-Dashboard an. Homis Gesicht ist dort ein Bildschirmschoner, und ein Einrichtungsassistent fragt nach Panel-ID, Server-Adresse und Dashboard. Für Kunden soll das Tablet aber Homi selbst sein. Im Ruhezustand zeigt es das **Ruhebild**, nachts ist es dunkel, und die **Kopplung** schafft auch ein Kunde allein.

Deshalb bauen wir Gesicht, **Ruhebild**, Nachtverhalten, **Kopplung** und **Einführung** direkt in die App ein. So bleiben sie flüssig, laufen auch ohne Verbindung und können die Kamera lokal zum Aufwachen nutzen. Die Raumsteuerung und die Übersicht „Alles“ bleiben ein HA-Dashboard aus dem Orbit-Generator, weil sie sich aus der **Zuhause-Beschreibung** und den Geräten in HA ergeben. Das Gesicht ist ein austauschbares Paket, damit eine eigene **Persönlichkeit** kein Umbau der App ist. Das Standardpaket übernimmt Homis heutiges Aussehen aus dem Orbit-Dashboard 1:1, mit Animationen, Wetter-Szenen und Mund. Kopplung und Einführung folgen demselben Stil.

Verworfen haben wir zwei Wege. Alles als HA-Dashboard wäre am billigsten, aber Animationen, Nachtverhalten und Kopplung wären im Browser zu begrenzt. Alles direkt in der App wäre am schönsten, aber dann müssten wir jede Geräteansicht doppelt pflegen.

## Consequences

Das Gesicht gibt es während des Umbaus zweimal: im Orbit-Dashboard für Kiosk Satellite und in der App. Sobald die App im **Test-Zuhause** Kiosk Satellite ersetzt hat, entfällt das Gesicht im Dashboard. Die Kopplung bestätigt man mit einem Code auf einem schon gekoppelten Tablet oder am Handy über den **Kundenzugang**. Das erste Tablet bestätigen wir bei der **Einrichtung** über den **Admin-Zugang**.
