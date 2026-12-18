# Prüfung (Claude)

## Ursache
Das Dashboard schaltet seine eigenen Farben (`--o-*`) zwischen Tag und Nacht um, Home Assistant selbst bleibt im dunklen Thema. Die Listen-Karte hatte nur einen durchsichtigen Hintergrund bekommen und nahm deshalb Textfarben aus dem dunklen Thema: heller Text auf hellem Blatt.

## Geprüft
- Diff gelesen: Änderung nur in `einkauf_view()`, `weather_search()` und der neuen Konstante `ORBIT_INPUT_STYLE`.
- Erzeugtes Dashboard gegen den Live-Stand verglichen: Unterschiede nur in den Stilen der Einkaufsliste und der Wettersuche, 34 Ansichten.
- Quellenangaben stichprobenartig im Frontend-Quelltext (Stand 20261125.5) nachgeschlagen: `hui-todo-list-card.ts`, `ha-input.ts`, `wa-input-mixin.ts`, `ha-checkbox.ts`. Die verwendeten Variablen und Klassen (`.addButton`, `.handle`, `.header`, `ha-list-item-option`, `--ha-checkbox-*`, `--ha-color-form-background*`, `--ha-color-neutral-60`, `--ha-color-border-neutral-loud`) stehen dort.
- `python werkzeuge/pruefe_oeffentlich.py`: Keine Befunde.
- Eingespielt; vorher Live == Sicherung, nachher Live == Generator. Beide Tablets über ihre Neu-laden-Knöpfe neu geladen.

## Berechneter Kontrast (WCAG)
Blatt = `--o-glass` über `--o-bg`.

| Element | Farbe | Tag | Nacht |
| --- | --- | --- | --- |
| vorher: Text aus dunklem Thema auf hellem Blatt | `#e1e1e1` | 1,3 : 1 | – |
| Überschrift, Einträge (offen und erledigt), Menü-Knopf, eingegebener Text | `--o-text` | 15,6 : 1 | 11,7 : 1 |
| Platzhalter „Eintrag hinzufügen“, Beschreibung, Fälligkeit | `--o-muted` | 4,9 : 1 | 4,3 : 1 |
| Checkbox-Rand, Häkchen-Fläche, Plus-Knopf (Bedienelement, Richtwert 3 : 1) | `--o-accent` | 3,0 : 1 | 6,4 : 1 |

## Grenzen
- Kein Bildschirmfoto: die Darstellung im laufenden Home Assistant und auf den Tablets habe ich nicht gesehen. Die Werte sind aus den Paletten gerechnet, nicht am Gerät gemessen.
- Nebentext im Nacht-Modus liegt mit 4,3 : 1 knapp unter 4,5 : 1. Das ist die bestehende Nacht-Palette (`--o-muted`), gilt auf allen Seiten und wurde hier nicht geändert.
- Der Akzent im Tag-Modus erreicht genau 3,0 : 1 – ausreichend für Bedienelemente, nicht für Text. Er wird in der Liste nicht für Text benutzt.
- Im Nacht-Modus ist die Feldfläche des Eingabefelds jetzt durchsichtig statt dunkelgrau; Checkbox und Linien folgen dem Türkis des Dashboards. Kleine sichtbare Änderung.
- Das aufklappende Menü und der Bearbeiten-Dialog bleiben im dunklen Thema von Home Assistant.
- Abgehakte Einträge: nur aus dem Quelltext abgeleitet (gleiche Textfarbe, durchgestrichen), nicht am Gerät geprüft.

## Rückweg
Sicherungen (nicht versioniert): `ha-config/lokal/gen_homi_orbit.vor-issue67.py` und `ha-config/lokal/backup-dashboard-homi-vor-issue67.json`.
