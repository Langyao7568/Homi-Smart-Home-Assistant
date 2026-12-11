Auftrag: Gerätefenster, Wetter und Homi-Reaktionen im Homi-Dashboard (vom Nutzer freigegeben)

Ziel
Im Live-Dashboard "Homi" (Generator gen_homi_orbit.py) sollen sich die einzelnen Geräte einstellen lassen, es soll eine Wetteransicht geben, und Homi (das animierte Maskottchen in der Mitte) soll sichtbar auf Aktionen reagieren. Vorlage für Aussehen und Inhalte: F:\EZ Tech & Solutions\homi\design\preview\geraetefenster.html (Meer-Look, Tag/Nacht, Space Grotesk). Bitte zuerst diese Datei und gen_homi_orbit.py vollständig lesen.

Arbeitsordner: F:\EZ Tech & Solutions\homi\ha-config
Zu ändern: nur gen_homi_orbit.py. Vorher Sicherung als gen_homi_orbit.vor-geraetefenster.py anlegen.
Ausgabe erzeugen mit: uv run --quiet python gen_homi_orbit.py dashboard-homi-neu.json
NICHT einspielen, keine Verbindung zu Home Assistant (das macht Claude nach Prüfung). Keine neuen HACS-Karten verwenden: verfügbar sind nur custom:button-card 7.1.1, card-mod 4.2.1, Kiosk Mode und die eingebauten Karten von Home Assistant 2026.12.

Umsetzung
1. Geräteseiten statt Pop-up: Für jedes Gerät der Arten light, media, tv, vacuum eine eigene Unteransicht (subview: true, type panel, path "geraet-<kurzname>", back_path zur Raumansicht des Geräts). Aufbau wie die bestehenden Seiten über screen(left, mitte, right) bzw. eine passende eigene Anordnung:
   - links: Zurück-Knopf (wie orbit_back, aber zurück zum Raum) und groß das animierte Homi, das zum Gerät passend reagiert (siehe 4).
   - rechts bzw. Mitte: das Gerätefenster aus der Vorlage als Karte im Meer-Look: Kopf mit Gerätegesicht, Name, Raum; An/Aus-Schalter; Hauptregler; Zusatzknöpfe.
   - Lampe: Helligkeit (eingebaute tile-Karte mit Feature light-brightness), Lichtfarbe (Feature light-color-temp) nur wenn supported_color_modes color_temp enthält, Farbpunkte (button-card, light.turn_on mit hs_color) nur bei hs/xy. Schlafzimmerlampe hat nur brightness.
   - Sonos/Chromecast (kind media): Titel/Status, Lautstärke (Feature media-player-volume-slider), Zurück/Pause/Weiter (button-card, media_player.media_previous_track/media_play_pause/media_next_track).
   - Fernsi (kind tv): An/Aus, Lautstärke, Quellen-Chips aus source_list (erste 5, media_player.select_source), Abspielen/Pause.
   - Saugi/Saros (vacuum): Status + Akku (Saros: sensor.bad_saros_20_sonic_batterie, Saugi: Attribut oder passender Sensor, falls keiner bekannt, weglassen), Knöpfe Saugen/Pause/Zur Station/Finden/Stopp (vacuum.start/pause/return_to_base/locate/stop), Saugstärke-Chips nur wenn fan_speed_list vorhanden (Saros: quiet, balanced, turbo, max, smart_mode -> Leise, Normal, Turbo, Max, Smart; vacuum.set_fan_speed).
   - tile-Karten per card_mod an den Meer-Look anpassen (transparent/Glas, Akzentfarbe var(--o-accent), Radius, Schrift). Die CSS-Variablen --o-* werden heute auf der Bildschirmkarte gesetzt; sorge dafür, dass sie auch in den Geräteseiten für alle Karten gelten (Tag/Nacht nach input_select.homi_modus wie bisher).
2. Einstieg: In den Raumansichten bekommt jeder Geräteknoten (orbit_node) ein kleines Rädchen (rund, ca. 30 px, oben rechts am Knoten), das zur Geräteseite navigiert. Antippen des Knotens selbst schaltet weiter an/aus. Wichtig: Antippen des Rädchens darf das Gerät NICHT umschalten (z. B. Rädchen als eigene verschachtelte button-card mit eigenem tap_action und Ereignis-Weitergabe verhindern, oder Knoten so aufteilen, dass sich die Klickflächen nicht überlappen). hold_action am Knoten ebenfalls zur Geräteseite statt more-info. Für Szenen und safe-Geräte kein Rädchen.
3. Wetter: Unteransicht "wetter". Einstieg: Antippen der Uhr/Temperatur auf der Übersicht (CLOCK ist eine markdown-Karte; dafür in eine button-card mit navigate einpacken oder ersetzen, Aussehen gleich lassen). Inhalt nach Vorlage: aktuelle Temperatur groß, Zustand deutsch, gefühlte Temperatur/Wind/Luftfeuchte soweit Attribute vorhanden, Homi-Tipp (button-card-JS nach Temperatur und Zustand, z. B. unter 3 °C "Jacke und Mütze nehmen", Regen "Schirm nicht vergessen", sonnig und warm "Perfektes Wetter zum Lüften"), stündliche und tägliche Vorhersage mit der eingebauten weather-forecast-Karte (forecast_type hourly bzw. daily, show_current false) per card_mod im Meer-Look. Links Homi, passend zum Wetter (siehe 4).
4. Homi reagiert (ANIM_CSS / MASCOT_ANIM / mood_center_js erweitern, bestehende Stimmungen beibehalten):
   - Übersicht: Wenn ein beobachtetes Licht in den letzten 10 s eingeschaltet wurde (last_changed, Zustand on), spielt Homi einmal eine Reaktion: eine leuchtende Glühbirne erscheint über dem Kopf, Homi hüpft kurz und lächelt (Animation einmalig, endet von selbst über animation-fill-mode). Ausgeschaltet in den letzten 10 s: kurzes Gähnen mit kleinem Mond. Medien beginnen zu spielen: Musiknoten steigen auf. Saugen bleibt wie bisher.
   - Wetter-Zubehör auf der Übersicht dauerhaft: unter 3 °C trägt Homi einen Schal, bei rainy/pouring/lightning-rainy einen kleinen Schirm.
   - Geräteseiten: Homi zeigt den Zustand des Geräts: Lampe an -> Glühbirne über dem Kopf leuchtet (Deckkraft nach Helligkeit), aus -> Birne grau; Medien spielen -> Noten; Saugen -> bestehende Saug-Stimmung; Station -> Ruhe.
   - Wetterseite: Schal/Schirm/Sonnenbrille (sunny und über 20 °C) passend.
   - prefers-reduced-motion respektieren (wie bestehendes ANIM_CSS).
5. Alles weitere unverändert lassen (Übersicht, Favoriten, "Gerade an", Kiosk, Raumansichten bis auf das Rädchen).

Prüfen (Pflicht)
- Generator läuft fehlerfrei, dashboard-homi-neu.json ist gültiges JSON.
- Ein kleines Python-Prüfskript (nur lokal, nicht abgeben) oder Ausgabe am Ende: Liste aller neuen Ansichten-Pfade, und für jede Raumansicht, dass jeder Geräteknoten außer Szenen/safe ein Rädchen mit navigate auf eine existierende Ansicht hat.
- Alle navigation_path-Ziele existieren als Ansicht.
- In JS-Strings keine Python-%-Formatierungsfehler (z. B. "100%%" in nicht formatierten Strings).

Fertig, wenn
- dashboard-homi-neu.json erzeugt ist und die Prüfungen oben bestanden,
- eine kurze Zusammenfassung auf Deutsch vorliegt: neue Ansichten, wie das Rädchen gegen versehentliches Umschalten gesichert ist, welche Teile nicht umsetzbar waren.
