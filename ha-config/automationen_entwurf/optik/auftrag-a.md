# Auftrag Optik, Paket A: Wecker/Timer, Wetter-Suchfeld, Gesicht

Der Auftraggeber hat acht Optik-Vorschläge freigegeben. Die Entwürfe stehen als Attrappen in `ha-config/proben/optik-vorschlaege.html` (Abschnitte 1, 6, 7 gehören zu diesem Paket). Die Attrappen zeigen die Richtung; maßgeblich ist, dass es im echten Dashboard stimmig aussieht und zu den vorhandenen Vorlagen passt.

## Bereich
- Nur `ha-config/gen_homi_orbit.py`; bei Bedarf Tests in `tests/werkzeuge/test_orbit_generator.py` ergänzen.
- Keine Änderung an Logik: Entitäten, Dienste, `tap_action`, `triggers_update`, die Timer-Merkfunktion (`localStorage homiTimerEnd`), Klingeln und Ton bleiben, wie sie sind. Nur Aussehen und Anordnung.
- Home Assistant nicht anfassen, nichts einspielen, nichts committen. Repo ist öffentlich: keine Adressen, Namen, Geräte-IDs.

## 1. Wecker und Timer (`time_view`, Ansichten `wecker` und `timer`)
Ist: Beide Seiten definieren in ihrem `:host` eine feste dunkle Palette (`--o-bg: #0f2a33` …) und haben einen eigenen, mittig gesetzten Aufbau ohne Figur.
Soll:
- Farben folgen dem Tag-/Nacht-Modus wie alle anderen Seiten (dieselbe Palettenlogik wie Vorlage `orbit_screen`: `input_select.homi_modus`, `sun.sun`). Keine feste Palette mehr; alle Farben in den Steuerelementen über `--o-*`.
- Aufbau wie die anderen Detailseiten: `detail_screen("Übersicht", "homi", sheet)` mit Zurück-Pille und Figur links, Blatt rechts (`detail_sheet`, `detail_head`). Die vorhandenen Steuerelemente (`TIMER_CONTROLS_JS`, `ALARM_CONTROLS_JS`) wandern ins Blatt; ihre Funktionen bleiben unverändert.
- Große Ziffern der Zeit in `var(--o-text)`, Statuszeile in `var(--o-accent)`, Knöpfe als Pillen/Flächen mit `var(--o-soft)` und Rand `var(--o-line)`, aktiver Knopf gefüllt in `var(--o-accent)` mit Text `var(--o-badge)`. Knöpfe mindestens 48 px hoch.
- Prüfen, dass im Tag-Modus nirgends mehr helle Schrift auf hellem Grund oder dunkle Flächen übrig bleiben (auch Zustände „läuft“, „kein Timer“, deaktiviertes „Abbrechen“).

## 6. Wetter: Suchfeld (`weather_search`)
Ist: Im leeren Feld steht „(leerer Wert)“, darüber das kleine Etikett „Ort suchen“.
Soll: Leeres Feld zeigt einen Platzhalter „Ort eingeben“ in `var(--o-muted)`; der Text „(leerer Wert)“ erscheint nicht mehr. Bitte im Frontend-Quelltext (Stand 20261125.5, `hui-input-text-entity-row.ts`, `ha-input.ts`) nachsehen, woher der Text kommt, und die sauberste Lösung wählen (z. B. Name/Label der Zeile, Platzhalter über CSS). Die Suchfunktion selbst bleibt unverändert.

## 7. Gesicht (Ansicht `gesicht`, `FACE_CSS`)
Ist: Uhr/Datum/Wetter oben links (`.tface-info`, `.tface-clock`, `.tface-date`) stehen dunkel und halbtransparent auf Türkis; die Pflegehinweise unten stehen klein und dunkel auf Türkis.
Soll:
- Uhr in Weiß, Datum/Wetter in `rgba(255,255,255,0.88)`, ohne zusätzliche `opacity`. Im Nacht-/Schlaf-Zustand des Gesichts darf die vorhandene Abdunklung bleiben; bitte prüfen, dass es dort nicht blendet.
- Pflegehinweise als Schild: `background: rgba(4,18,26,0.82)`, Text `#ffe9a8`, Schrift mindestens `clamp(16px, 2.6vh, 26px)`, Innenabstand, Radius 999 px, mittig unten, mit Abstand zum Rand; mehrere Hinweise mit „ · “ getrennt, bei Überlänge umbrechen statt abschneiden. Es gibt im Generator bereits ein Element mit genau diesen Farben (Suche nach `#ffe9a8`) – wenn möglich denselben Stil wiederverwenden.

## Fertig, wenn
- `python ha-config/gen_homi_orbit.py` läuft; 34 Ansichten.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` grün.
- `python werkzeuge/pruefe_oeffentlich.py`: „Keine Befunde“.
- Bericht in `ha-config/automationen_entwurf/optik/umsetzung-a.md` („Umsetzung (Codex)“): was geändert, welche Ansichten in der erzeugten JSON sich unterscheiden, bekannte Grenzen.
