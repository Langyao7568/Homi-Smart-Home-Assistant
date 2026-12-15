# Umsetzung (Codex)

## Änderungen

- **C0.** Bei den nativen Tiles mit Regler blendet `card-mod` die Inhaltszeile mit Symbol und Name aus. Die Regel am Tile blendet zusätzlich beide Slots aus und setzt ihre Zeilenhöhe auf null, falls der Einstieg in die innere Shadow Root ausbleibt. Der Regler beginnt 8 px unter der Kopfzeile. Zwei Reglerblöcke haben 16 px Abstand, auch bei den nebeneinanderliegenden Dyson-Reglern. Sprechblase und Raumknopf füllen dieselbe Spalte.
- **Schrift.** Skalierte Schriftgrößen haben die Form `max(12px, calc(… * var(--o-s, 1)))`. Die Schnellknöpfe haben schmalere horizontale Innenabstände. Längere Ring- und Listennamen erhalten Auslassungspunkte. Der Text der Wecker-Kachel kann umbrechen.
- **Hochformat.** Auf der Übersicht stehen Uhr, Datum und Wetter über dem quadratischen Ringbereich. Unter dem Ring stehen die Schnellknöpfe links und Favoriten, aktive Geräte, Einkaufsliste und Gäste-Modus rechts. Auf den Raumseiten folgen auf die Zurück-Pille, den Raumnamen und die Status-Plättchen der Ring und die beiden raumweiten Karten. Detailseiten ordnen die 200 px breite Figur mittig über dem bis zu 640 px breiten Blatt an.
- Die Hochformatregeln greifen bei einer Containerbreite über 700 bis einschließlich 1000 px und einem Seitenverhältnis des Browserfensters unter 1:1. Bis 700 px gilt das vorhandene Handy-Raster. Bei 1280 × 800 gilt das dreispaltige Querformatraster. Der Ringbereich ist auf 640 × 640 px begrenzt. Ringgrafik und Knoten liegen darin auf derselben proportional skalierten Fläche von 608 × 744 Einheiten.

## Fundstellen im Frontend 20261125.5

- `hui-tile-card.ts` rendert in `ha-tile-container` die Slots `icon` und `info` sowie `hui-card-features` im Slot `features` für unten angeordnete Features. `ha-tile-container.ts` setzt `icon` und `info` in `.row > .content`, `features` folgt nach `.row`. Die Mindesthöhe von `.content` liest `--row-height`. [Tile-Karte](https://raw.githubusercontent.com/home-assistant/frontend/20261125.5/src/panels/lovelace/cards/hui-tile-card.ts), [Tile-Container](https://raw.githubusercontent.com/home-assistant/frontend/20261125.5/src/components/tile/ha-tile-container.ts)
- `hui-vertical-stack-card.ts` liest für den Abstand zwischen Kopfkarte und Tile `--vertical-stack-card-gap`. [Vertikaler Stack](https://raw.githubusercontent.com/home-assistant/frontend/20261125.5/src/panels/lovelace/cards/hui-vertical-stack-card.ts)
- `.forecast-day-header` und `.forecast-item-label` verwenden `--ha-font-size-s`. Der Generator setzt diesen Wert im Bildschirmcontainer auf die skalierte Untergrenze. Das Home-Assistant-Standardmaß für diesen Schriftgrößenwert sind 12 px. [Wettervorhersage](https://raw.githubusercontent.com/home-assistant/frontend/20261125.5/src/panels/lovelace/cards/hui-weather-forecast-card.ts), [Home-Assistant-Typografie](https://contributors.home-assistant.io/design/foundations/typography/)

## Schriftgrößen bei `--o-s: 1`

| Text | Vorher | Nachher |
|---|---:|---:|
| Schnellknopf-Namen, Wecker und Timer | 13 px | 16 px |
| Schnellknopf-Unterzeilen | 11 px | 14 px |
| Ring-Status und Zählerplaketten | 12 / 13 px | 14 px |
| Listen-Namen in „Favoriten“ und „Gerade an“ | 15 px | 16 px |
| Status und Raumangaben rechts in den Listen | 13 / 15 px | 14 px |
| Überschriften „Favoriten“, „Gerade an“ und Wetterabschnitte | 12 / 17 px | 14 px |
| Überschriften „Quelle“, „Modus“ und „Farbe“ | 14 px | 14 px |
| Raumstatus-Plättchen und Werte im Reglerkopf | 15 px | 14 px |
| Drucker- und Luftwerte-Etiketten, kleingesetzte Einheiten | 13 / 12 px | 14 px |
| Wetterquellen und native Vorhersage-Beschriftungen | 12 px | 14 px |

### Zähler aus der erzeugten Dashboard-JSON

Gezählt wurden alle Vorkommen von `font` und `font-size`, auch in eingebetteten JavaScript-Karten und SVGs, sowie die gesetzten `--ha-font-size-*`-Werte. Für skalierte CSS-Größen gilt Faktor 1. Die 12 px in `max(12px, …)` sind die Untergrenze derselben Deklaration. `clamp()`, relative Größen und Verweise stehen mit ihrem CSS-Ausdruck in der Tabelle.

| CSS-Größe oder Ausdruck | Vorher | Nachher |
|---|---:|---:|
| 11 px | 12 | 0 |
| 12 px | 6 | 0 |
| 13 px | 8 | 0 |
| 14 px | 88 | 137 |
| 15 px | 80 | 55 |
| 16 px | 3 | 8 |
| 17 px | 4 | 3 |
| 18 px | 3 | 3 |
| 19 px | 2 | 2 |
| 20 px | 2 | 2 |
| 22 px | 25 | 25 |
| 24 px | 1 | 1 |
| 26 px | 1 | 1 |
| 32 px | 1 | 1 |
| 44 px | 1 | 1 |
| 84 px | 1 | 1 |
| `.38em` | 1 | 1 |
| `clamp(15px, 2.6vh, 26px)` | 3 | 3 |
| `clamp(16px, 2.6vh, 26px)` | 1 | 1 |
| `clamp(16px, 3vh, 30px)` | 1 | 1 |
| `clamp(28px, 6vh, 60px)` | 1 | 1 |
| `clamp(44px, 6vw, 64px)` | 1 | 1 |
| `clamp(54px, 12vw, 82px)` | 2 | 2 |
| `inherit` | 1 | 1 |
| `var(--ha-font-size-m)` | 1 | 1 |
| `var(--ha-font-size-xs)` | 0 | 1 |
| **Summe CSS** | **250** | **253** |

Die Schriftgrößen in den Homi-Grafiken sind in ihrem SVG-Koordinatensystem angegeben. Dazu gehören die Schlafzeichen, die Musiknoten und die kleine Timeranzeige im Gesicht.

| SVG-Größe | Vorher | Nachher |
|---|---:|---:|
| 5 | 1 | 1 |
| 5,6 | 1 | 1 |
| 7 | 1 | 1 |
| 8 | 33 | 33 |
| 9 | 1 | 1 |
| 10 | 33 | 33 |
| 13 | 33 | 33 |
| 16 | 33 | 33 |
| 19 | 33 | 33 |
| 21 | 1 | 1 |
| **Summe SVG** | **170** | **170** |
| **Gesamtsumme CSS und SVG** | **420** | **423** |

## Prüfung

- `python ha-config/gen_homi_orbit.py` erzeugte vorher und nachher in isolierten Arbeitskopien je 34 Ansichten. Der Vergleich der bereinigten Kartenkonfigurationen bestätigte dieselben Entitäten, Aktionen, Dienste, Aktualisierungen und JavaScript-Zustandsvorlagen. Die vollständigen Ausgaben liegen im ignorierten Ordner `lokal/paket-c/`.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` lief mit 19 erfolgreichen Tests durch. Die Tests prüfen auch die native Reglerkonfiguration und die Hochformatanordnung der drei Seitentypen.
- `python werkzeuge/pruefe_oeffentlich.py` meldete „Keine Befunde“.
- Die lokale Chromium-Probe nutzte die erzeugten Stile mit synthetischen Zuständen und nachgebildeten Karten. Bei 1280 × 800 px lagen alle sechs Schnellknopfzeilen innerhalb der Seite. Uhr, Schnellknopfzeilen und Ring hatten dort dieselben Positionen wie in der Vorher-Probe. Bei 800 × 1280 px war der Ringbereich 640 × 640 px groß. Die gemessenen Ringbeschriftungen blieben bei den Referenzformaten und in den Handyproben überlappungsfrei. Die Browserprobe bestätigte auch die Breiten des Raumknopfs und der Sprechblase sowie die Reglerabstände.

## Grenzen und Rückweg

- Die Installation der Playwright-CLI scheiterte beim Paketabruf mit `EACCES`. Die Layoutmessungen liefen mit dem vorhandenen Chromium. Die Darstellung und Touch-Bedienung mit den installierten Lovelace-Erweiterungen auf dem Wandtablet sind ungeprüft.
- Bei 800 × 650 px nutzt die Übersicht das Querformatraster. Die Vorher- und Nachher-Proben zeigen dort überlappende Ringbeschriftungen.
- Für den Rückweg liegen Generator und Testdatei vor Paket C in `lokal/paket-c/vorher/`. Die beiden Dateien aus diesem Stand wiederherstellen, um zum Ausgangsstand von Paket B zurückzukehren.
