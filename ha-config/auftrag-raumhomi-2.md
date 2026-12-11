Auftrag (Nutzerwunsch): Wohnzimmer-Homi und Schlafzimmer-Homi wirken komisch und sollen neu gestaltet werden. Nur gen_homi_orbit.py ändern, vorher Sicherung gen_homi_orbit.vor-raumhomi2.py. Danach erzeugen (uv run --quiet python gen_homi_orbit.py dashboard-homi-neu.json) und die bekannten Prüfungen laufen lassen. Nicht einspielen, keine Verbindung zu HA. Die farbige Glühbirne aus dem letzten Auftrag muss erhalten bleiben.

Befund (Live-Screenshot, Mittelkreis der Raumansicht):
- Wohnzimmer: Die Fernbedienung ist ein winziger dunkler Klotz am rechten Rand des Körpers, nicht als Fernbedienung erkennbar, wirkt wie ein Fehler.
- Schlafzimmer: Die Schlafmütze sitzt schief seitlich auf dem Dach und hängt über die linke Dachkante, das sieht verrutscht aus.

Neu:
1. Wohnzimmer: Homi hält mit beiden kleinen Händen (runde Stummel links und rechts unten am Körper) einen gut erkennbaren Popcorn-Becher vor dem Bauch: rot-weiß gestreift, oben weiße/gelbe Popcorn-Wölkchen, deutlich größer als die alte Fernbedienung (ca. 35-40 % der Körperbreite), mittig unter dem Mund, Mund bleibt sichtbar. Fernsi an: Augen leicht größer, ab und zu hüpft ein Popcorn aus dem Becher (sanfte Animation alle paar Sekunden), dazu ein weiches bläuliches TV-Flimmern als Lichtschein auf der Vorderseite. Fernsi aus: ruhig, kein Flimmern. Alte Fernbedienung entfernen.
2. Schlafzimmer: Statt der Mütze eine Schlafmaske. Wach: Maske sitzt hochgeschoben auf der Stirn direkt unter der Dachkante, gerade und symmetrisch (lila/blau, kleine aufgedruckte Augen-Bögen), dazu ein kleiner Stern und Mond, die neben dem Kopf schweben. Schläft (Schlafzimmer-Licht aus oder Nacht): Maske über den Augen, Mund klein und entspannt, Zzz steigen auf, sanftes Atmen (Körper skaliert minimal). Medien spielen: kleine Noten wie bisher. Alte Schlafmütze entfernen.
3. Allgemein: Zubehör immer symmetrisch und innerhalb der Silhouette bzw. klar daran befestigt, nichts darf über den Mittelkreis hinausragen. In den anderen Räumen nichts ändern. prefers-reduced-motion beachten.
Prüfung zusätzlich: Für beide Räume das Homi-SVG (Wohnzimmer an/aus, Schlafzimmer wach/schlafend) als einzelne HTML-Datei proben\raumhomi-vorschau.html rendern (statisches Markup + ANIM_CSS), damit Claude es im Browser ansehen kann.
Fertig: erzeugt, Prüfungen grün, Vorschau-Datei vorhanden, kurze deutsche Zusammenfassung.
