# Umsetzung (Codex)

- **D1 · Uhr.** `CLOCK` rendert Uhrzeit und Datum in einer eigenen `custom:button-card`. Die JavaScript-Vorlage nutzt `new Date()` wie die Ansicht `gesicht`. `update_timer: "1s"` aktualisiert die Karte unabhängig von Entitäten. Die Anzeige wechselt so im aktiven Browser am Minutenwechsel innerhalb des nächsten Takts. `do_not_eval` lässt die Vorlage in der Uhr selbst auswerten. Format, Schriftmaße und die Grid-Regeln für Hochformat und Handy stammen aus der bisherigen Übersicht. [Konfiguration von button-card 7.1.1](https://github.com/custom-cards/button-card/blob/v7.1.1/docs/source/config/main.md) · [Timer im Quellcode](https://github.com/custom-cards/button-card/blob/v7.1.1/src/button-card.ts#L1811-L1848) · [Verschachtelte Karten](https://github.com/custom-cards/button-card/blob/v7.1.1/src/button-card.ts#L1167-L1186)
- **D1 · Standard-Karten.** Die umgebenden Button-Cards für `todo-list`, `tile`, `entities` und `weather-forecast` vererben transparente Kartenflächen, rahmenlose Darstellung und Orbit-Textfarben bereits vor `card-mod`. Der Reglerplatz ist mindestens 56 px hoch, bei Farbtemperatur 48 px. Die Einkaufsliste füllt das vorhandene Blatt. Wetter-Eingabe und Vorhersage reservieren 60 bzw. 96 px. Die Vorhersage erhält ihre `--o-soft`-Fläche am umgebenden Feld. Der native Stack erzeugt weiterhin den `hui-card`-Container für das `card-mod` des Reglers. [Frontend 20261125.5 · ha-card](https://github.com/home-assistant/frontend/blob/20261125.5/src/components/ha-card.ts#L13-L53) · [Frontend 20261125.5 · Stack-Container](https://github.com/home-assistant/frontend/blob/20261125.5/src/panels/lovelace/cards/hui-stack-card.ts#L82-L104)
- **D2 · Raumknopf.** `orbit_roomoff` wertet `on`, `playing` und `buffering` für alle `toggles` aus. Bei laufenden Geräten bleibt „Raum aus“ gefüllt und ruft `homeassistant.turn_off` mit der bisherigen Geräteliste auf. Im Leerlauf zeigt die Werkstatt „Alles aus“ auf `--o-glass` mit `--o-muted` und `tap_action: none`. Räume mit Lampen behalten im Leerlauf „Raum an“. `room_view` setzt `triggers_update` auf die Geräteliste. Für 7.1.1 registriert das Lesen der Zustände die Entitäten automatisch. [Zustandsbeobachtung im Quellcode](https://github.com/custom-cards/button-card/blob/v7.1.1/src/button-card.ts#L307-L318) · [Änderung an triggers_update seit 7.0](https://github.com/custom-cards/button-card/blob/v7.1.1/CHANGELOG.md#700-2025-11-10) · [Aktionsvorlagen](https://github.com/custom-cards/button-card/blob/v7.1.1/docs/source/config/actions.md)
- **D3 · Wetterzeile.** Die Zeile reserviert bei 1280 × 800 px 29 px Höhe. Symbol und Temperatur stehen neben dem kleineren Nebentext. Die Wetterlage bleibt einzeilig und wird bei Überlänge mit Auslassungspunkten gekürzt. Ein Tipp öffnet weiterhin die Wetterseite.
- **D4 · Nachtpalette.** `orbit_screen` setzt `--o-muted` im Nachtmodus auf `#96aeb9`. Die Quelltextsuche im Generator ergab eine Definition der Nachtpalette.

## Kontrast im Nachtmodus

Für die Rechnung wird einfarbiger Hintergrund angenommen. Beim Mischen der Farben ergibt sich je sRGB-Kanal `C = α · C_vorne + (1 − α) · C_hinten`. `--o-glass` mischt Weiß mit 5 % Deckkraft über `--o-bg` zu RGB `(27; 52,65; 61,20)`. `--o-soft` mischt RGB `(92; 198; 205)` mit 10 % Deckkraft darüber zu RGB `(33,50; 67,185; 75,58)`.

Jeder durch 255 geteilte Kanalwert `c` wird linearisiert, bei `c ≤ 0,04045` als `c / 12,92`, sonst als `((c + 0,055) / 1,055)^2,4`. Die relative Leuchtdichte ist `L = 0,2126 · R + 0,7152 · G + 0,0722 · B`. Der Kontrast ergibt sich als `(L_hell + 0,05) / (L_dunkel + 0,05)`. [WCAG 2.2 · relative Leuchtdichte](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance) · [WCAG 2.2 · Kontrastverhältnis](https://www.w3.org/TR/WCAG22/#dfn-contrast-ratio)

| Untergrund | sRGB gerundet | `L` (vor Rundung der sRGB-Kanäle) | Vorher `#7f98a3` (L = 0,29613) | Neu `#96aeb9` (L = 0,40259) |
| --- | --- | ---: | ---: | ---: |
| `--o-bg` | `#0f2a33` | 0,01997 | 4,95 : 1 | 6,47 : 1 |
| `--o-glass` über `--o-bg` | `#1b353d` | 0,03087 | 4,28 : 1 | 5,60 : 1 |
| `--o-soft` über dem Blatt | `#22434c` | 0,04884 | 3,50 : 1 | 4,58 : 1 |

Auf dem Blatt ergibt sich beispielsweise `(0,40259 + 0,05) / (0,03087 + 0,05) ≈ 5,60`. Der neue Ton erreicht auf allen drei berechneten Flächen mindestens 4,5 : 1. [WCAG 2.2 · Mindestkontrast](https://www.w3.org/TR/WCAG22/#contrast-minimum)

## Prüfung

- `python ha-config/gen_homi_orbit.py` erzeugte in einer Kopie unter `lokal/paket-d/probe/` mit synthetischem Testwert 34 Ansichten. Der Vorher-Nachher-Vergleich bestätigte dieselben 34 Ansichtspfade und dieselbe Tag-Palette.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` meldete 22 erfolgreiche Tests. `python werkzeuge/pruefe_oeffentlich.py` meldete „Keine Befunde.“ Die vorhandenen Clean-Filter-Hinweise wurden separat ausgegeben.
- Die lokale Chromium-Probe prüfte 1280 × 800, 800 × 1280, 375 × 812 und 320 × 640 px. Die Schnellknöpfe blieben bei kurzem, überlangem und fehlendem Wettertext an derselben Stelle. Die Uhrvorlage lieferte `18:04`, `18:05` und beim Datumswechsel `00:00` mit dem passenden Wochentag. Die Probe wertete die Knopfvorlagen für Werkstatt und Schlafzimmer in je vier Zuständen aus. Sie prüfte außerdem die vier Standardkartentypen vor `card-mod` und die Platzhalterhöhen beider Reglervarianten.
- Der erste Generatorlauf meldete `ValueError: unsupported format character ';' (0x3b) at index 157`. Nach Maskierung des Prozentzeichens im CSS-Formatstring lief er erfolgreich. Die Browserprobe meldete beim ersten Positionsvergleich `AssertionError` für die Uhr, weil der Wettertext in der Vorher-Ansicht umbrach. Der Positionsvergleich verwendet jetzt auf beiden Seiten einen kurzen Text und prüft den Überlängenfall separat.

## Bekannte Grenzen

Die Chromium-Probe verwendet generierte Vorlagen mit nachgebildeten Karten. Das Ladeverhalten und die Ladezeiten aus BUG-19, der Minutentakt der installierten Karte und die Darstellung am Wandtablet sind im echten Dashboard ungeprüft. Wie im Gesicht gilt für die Uhr die Zeit und Zeitzone des Anzeigegeräts.

## Rückweg

Unter `lokal/paket-d/vorher/` liegen die Fassungen von `gen_homi_orbit.py` und `test_orbit_generator.py` vom Arbeitsbeginn. Ein Rückbau von Paket D verwendet diese Fassungen. Die generierten Dashboard-Proben liegen unter `lokal/paket-d/`.

`orbit_roomoff` liefert als Aktionsziel wieder eine kommagetrennte Zeichenkette aus `toggles` für „Raum aus“ und aus `lamps` für „Raum an“. `CLOCK` aktualisiert die Minutenanzeige alle fünf Sekunden, um die Last am Tablet zu senken.
