# Issue #61 – Timer-Ende am Büro-Tablet

`timer_ende.json` ist der lokale Entwurf für den Home-Assistant-Endpunkt
`/api/config/automation/config/homi_tablet_timer_ende`.

## Zweck

Beim Ereignis `timer.finished` für `timer.homi_tablet_timer` wechselt das
Büro-Tablet zum Homi-Gesicht. Dort läuft die bestehende 60-Sekunden-Klingelanimation.
Danach folgt die Ansage „Dein Timer ist abgelaufen.“ Die Ansage wird auch bei
einem Fehler im Ansichtswechsel versucht. Beim Abbrechen bleibt die Automation inaktiv.

## Bekannte Grenzen

- Ansichtswechsel und Ansage sind auf das Büro-Tablet beschränkt.
- Die Automation versucht die Ansage auch im Ruhemodus.
- Der ältere Entwurf `tablet-timer-ansagen.json` hat denselben Auslöser. Werden
  beide Entwürfe aktiviert, kann Homi außerhalb des Ruhemodus doppelt ansagen.

## Rückweg

Nach einer späteren Freigabe und Übernahme die neu angelegte Automation
„Homi Tablet: Timer abgelaufen“ mit der ID `homi_tablet_timer_ende` in Home
Assistant löschen.
