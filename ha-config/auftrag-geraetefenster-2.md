Nacharbeit Gerätefenster (Prüfung im Live-Dashboard durch Claude, HA 2026.12, 1280x800)

Bitte in gen_homi_orbit.py beheben, dann wieder erzeugen: uv run --quiet python gen_homi_orbit.py dashboard-homi-neu.json. Nicht einspielen. Vorher Sicherung gen_homi_orbit.vor-nacharbeit.py.

1. Regler zu schmal: Die eingebauten tile-Karten (Helligkeit, Lichtfarbe, Lautstärke) sind in den custom_fields der button-card nur ca. 84–92 px breit (gemessen: hui-tile-card width 83.6 px, Elternelement DIV gleich breit). Sie müssen die volle Breite des Gerätefensters einnehmen (Feld-Styles z. B. width: 100%, justify-self: stretch, align-self: stretch, und die tile-Karte selbst 100 %). Der Regler soll wie in der Vorlage geraetefenster.html eine breite Pille sein (Höhe ca. 56 px für den Hauptregler, ca. 28–40 px für Lichtfarbe). Name/Icon/Status der tile-Karte ausblenden, nur das Feature zeigen (z. B. hide_state, show_entity_picture false, vertical, oder card_mod die Kopfzeile ausblenden), damit kein leeres Quadrat rechts/links neben dem Regler erscheint (bei Sonos-Lautstärke sichtbar).
2. Rädchen zu klein: Das Symbol ist nur ca. 14–16 px groß und schwer zu treffen. Klickfläche mindestens 34 px rund (auf dem Tablet antippbar), Symbol ca. 18–20 px, gut sichtbar (Akzentfarbe auf Glas-Hintergrund mit Rand var(--o-line)). Weiterhin darf ein Tipp aufs Rädchen das Gerät nicht schalten (das funktioniert aktuell, bitte beibehalten).
3. Wetterseite:
   - Die große Temperatur (-1,5 °C) und der Text unter "Homi meint" sind kaum sichtbar (sehr hellgrau auf weiß). Farbe var(--o-text) bzw. für den Tipp var(--o-text), nicht muted/transparent.
   - Die beiden weather-forecast-Karten (Stunden, Tage) haben einen schwarzen Hintergrund. Sie sollen transparent bzw. Glas im Meer-Look sein, Schrift var(--o-text)/var(--o-muted), ohne Rahmen/Schatten, Radius wie die anderen Felder.
4. Saros Saugstärke: Es erscheinen rohe Werte (max_plus, off, custom) und "custom" ist ausgewählt. Nur diese Chips zeigen: quiet=Leise, balanced=Normal, turbo=Turbo, max=Max, smart_mode=Smart. Ausgewählt ist der Chip, dessen Wert gleich dem Attribut fan_speed ist; ist fan_speed keiner davon, keiner ausgewählt.
5. Tag/Nacht: Prüfe, dass Gerätefenster, Wetter und die tile-/weather-forecast-Karten bei input_select.homi_modus = Nacht (und Auto nachts) die Nacht-Farben nutzen.

Fertig, wenn alles erzeugt ist und die bisherigen Prüfungen (gültiges JSON, alle Navigationsziele existieren, Rädchen je Gerät) weiter bestehen. Kurze Zusammenfassung auf Deutsch.
