Auftrag (vom Nutzer freigegeben): Wetterseite mit Ortssuche und Homi in einer Wetter-Umgebung. Nur gen_homi_orbit.py ändern, vorher Sicherung gen_homi_orbit.vor-wetter2.py. Danach erzeugen (uv run --quiet python gen_homi_orbit.py dashboard-homi-neu.json) und die bekannten Prüfungen laufen lassen. Nicht einspielen, keine Verbindung zu HA. Alle bisherigen Funktionen erhalten (Drucker, Raum-Homi, farbige Birne usw.).

1. Ortssuche auf der Wetterseite (Ansicht "wetter"):
   - Oben ein Suchfeld im Meer-Look, gebunden an den vorhandenen Helfer input_text.wetter_ort (eingebaute entities-/tile-Karte mit card_mod oder eine passende eingebaute Karte; Eingabe + Enter speichert den Text in den Helfer). Daneben Chips: "Zuhause" (setzt input_text.wetter_ort auf leer über input_text.set_value) und bis zu 4 zuletzt gesuchte Orte (im localStorage des Browsers gemerkt, Antippen setzt den Helfer).
   - Ist input_text.wetter_ort leer -> wie bisher weather.home (Met.no) mit der eingebauten weather-forecast-Karte.
   - Ist ein Ort eingetragen -> im Browser per fetch: Geocoding https://geocoding-api.open-meteo.com/v1/search?name=<Ort>&count=1&language=de , dann https://api.open-meteo.com/v1/forecast?latitude=..&longitude=..&current=temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code,is_day&hourly=temperature_2m,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=5 . Ergebnis im Speicher (window-Cache je Ort, 15 min gültig) halten und die Karte nach Eintreffen neu zeichnen (z. B. this.update()/requestUpdate oder eine verlässliche button-card-Methode; prüfen, dass es ohne Endlosschleife funktioniert). Anzeige im selben Stil wie die Zuhause-Ansicht: Ortsname (aus Geocoding, z. B. "Paris, Frankreich"), Temperatur, gefühlt, Wind, Luftfeuchte, nächste 6 Stunden, nächste 5 Tage (eigene button-card-Darstellung, da die eingebaute Karte keine fremden Daten kann). WMO-weather_code auf dieselben Zustände wie HA mappen (sunny/clear-night/partlycloudy/cloudy/fog/rainy/pouring/snowy/snowy-rainy/lightning/lightning-rainy/hail/windy bei wind_speed_10m > 40 km/h). Ladezustand "Homi schaut nach ..." und Fehler "Ort nicht gefunden" bzw. "Kein Internet" freundlich anzeigen.
   - Datenschutz: Nur Ortsname bzw. Koordinaten an Open-Meteo, keine anderen Daten, keine Cookies/Keys.
2. Homi interagiert mit dem Wetter (linke Seite der Wetterseite, für den gerade angezeigten Ort): Hinter Homi eine kleine animierte Szene im Mittelkreis, je Zustand:
   - sunny: Sonne mit sich drehenden Strahlen, Homi mit Sonnenbrille, zufrieden, leichtes Wippen.
   - clear-night: Mond, funkelnde Sterne, Homi entspannt, Augen halb zu.
   - partlycloudy/cloudy: Wolken ziehen langsam vorbei (cloudy: mehr/dunkler), Homi schaut den Wolken nach.
   - rainy/pouring: Regentropfen fallen (pouring dichter/schneller), Homi unter einem Schirm, kleine Pfütze mit Ringen; pouring: Homi etwas besorgt.
   - snowy/snowy-rainy: Schneeflocken fallen, Homi mit Schal und Mütze, kleiner Schneehaufen, Homi freut sich.
   - windy: Blätter wehen quer durchs Bild, Homi lehnt sich gegen den Wind, Antenne wackelt stark.
   - fog: Nebelschwaden ziehen, Homi blinzelt.
   - lightning/lightning-rainy/hail: Blitz blitzt kurz auf (nicht grell, kein Stroboskop: höchstens alle 4 s ein sanftes Aufhellen), Regen, Homi zuckt kurz und hält den Schirm fest.
   Temperaturgefühl zusätzlich: unter 3 °C Schal, über 25 °C kleiner Schweißtropfen und Eis am Stiel.
   Der Homi-Tipp passt sich an (für den gerade angezeigten Ort, mit Ortsname bei Fremdorten).
   Szene sauber im Mittelkreis geclippt, nichts ragt heraus; prefers-reduced-motion: statische Szene ohne Animation.
3. Übersicht und Uhr bleiben bei Zuhause-Wetter.
Prüfungen: gültiges JSON, Navigationsziele, Rädchen; lokale Vorschau-Datei proben\wetter-szenen.html, die alle Zustände nebeneinander statisch+animiert zeigt (damit Claude sie im Browser prüfen kann); lokaler Test der WMO-Zuordnung.
Fertig: erzeugt, Prüfungen grün, Vorschau vorhanden, kurze deutsche Zusammenfassung.
