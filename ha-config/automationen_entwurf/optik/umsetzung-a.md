# Umsetzung (Codex)

## Änderungen

- `wecker` und `timer` nutzen `detail_screen`, `detail_sheet` und `detail_head` mit Zurück-Pille und Homi links sowie den Bedienelementen rechts. `orbit_screen` wählt die Palette über `input_select.homi_modus` und `sun.sun`. Die Ziffern, Statuszeilen und mindestens 64 px hohen Tasten verwenden die Orbit-Farben. Beim laufenden oder pausierten Timer markiert die Ansicht die zur gemeldeten Dauer passende Schnellwahl. Die Schaltfläche „Abbrechen“ verwendet im Leerlauf die gedämpfte Textfarbe auf der hellen Tastenfläche.
- `wetter` verwendet „Ort eingeben“ als native Feldbeschriftung. Die Entitätszeile setzt den lokalisierten Text „(leerer Wert)“ als Platzhalter und `ha-input` reicht ihn an `wa-input` weiter. Das CSS blendet diesen Platzhalter aus und zeigt die Beschriftung im leeren Feld vor dem Fokussieren in `var(--o-muted)` an seiner Stelle. Bei Fokus und Eingabe rückt sie nach oben. [Entitätszeile 20261125.5](https://github.com/home-assistant/frontend/blob/20261125.5/src/panels/lovelace/entity-rows/hui-input-text-entity-row.ts), [Eingabekomponente 20261125.5](https://github.com/home-assistant/frontend/blob/20261125.5/src/components/input/ha-input.ts)
- `gesicht` zeigt die Uhr in Weiß sowie Datum und Wetter in leicht transparentem Weiß. Im Nachtmodus sind die Schriftfarben gedimmt. Die Pflegehinweise verwenden die Farben und die Form der vorhandenen Jubel-Pille. Das Schild sitzt mittig mit Abstand zum unteren Rand, trennt mehrere Hinweise mit „ · “ und bricht langen Text um.

## Prüfung

- `python ha-config/gen_homi_orbit.py` erzeugte in einer lokalen Kopie 34 Ansichten. Im Vergleich zum Arbeitsstand vor Paket A unterscheiden sich `wetter`, `gesicht`, `wecker` und `timer`. Die öffentliche JSON mit Platzhaltern liegt unter `lokal/paket-a/nachher/ha-config/dashboard-homi-orbit.json`, relativ zu diesem Bericht.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` lief mit 17 erfolgreichen Tests durch. Der ergänzte Test prüft Detailvorlage, Rücknavigation und Aktualisierung der Wecker- und Timer-Steuerung. Der Exporttest prüft die Anzahl der Ansichten.
- `python werkzeuge/pruefe_oeffentlich.py` meldete „Keine Befunde“.
- Die lokale Chromium-Probe nutzte die erzeugten Vorlagen und simulierte Zustände. Geprüft wurden Tag und Nacht, der laufende, pausierte und inaktive Timer, die deaktivierte Schaltfläche „Abbrechen“, das Weckerrad, das leere und gefüllte Wetterfeld sowie das wache und schlafende Gesicht. Bei 340 px Breite brachen die Pflegehinweise auf zwei Zeilen um.

## Grenzen und Rückweg

Die Darstellung mit den installierten Lovelace-Erweiterungen und die tatsächliche Helligkeit im Schlafzustand sind auf den Tablets ungeprüft.

Die Sicherung des vorherigen Generators und seine JSON-Ausgabe liegen unter `lokal/paket-a/vorher/ha-config/`. Für den Rückweg im Generator die Änderungen aus Paket A anhand dieser Sicherung zurücknehmen. In `tests/werkzeuge/test_orbit_generator.py` den ergänzten Test für die Detailvorlage und die feste Anzahlprüfung entfernen.
