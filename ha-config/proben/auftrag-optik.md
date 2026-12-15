# Auftrag: Probe-Seite „Optik-Vorschläge“ für das Dashboard

## Ziel
Eine einzige, eigenständige HTML-Datei `ha-config/proben/optik-vorschlaege.html`, die dem Auftraggeber acht Verbesserungsvorschläge für das Homi-Dashboard zeigt. Je Vorschlag: Nummer, Titel, ein Satz „Was stört“, links das Vorher-Bild, rechts ein gebauter Entwurf „Nachher“ (HTML/CSS-Attrappe, kein Bild). Der Auftraggeber wählt danach aus. Es wird nichts am Generator und nichts an Home Assistant geändert.

## Bereich
- Neu: nur `ha-config/proben/optik-vorschlaege.html`. Sonst keine Datei anfassen (insbesondere nicht `gen_homi_orbit.py`, das läuft über einen eigenen Auftrag nach der Auswahl).
- Vorher-Bilder liegen nicht versioniert in `ha-config/lokal/optik/` und werden relativ eingebunden (`../lokal/optik/<name>.jpg`). Die Bilder sind klein (480–800 px breit); bitte mit `width: 100%` in einer Spalte zeigen, `image-rendering: auto`, mit dünnem Rahmen. Fehlt ein Bild, soll ein neutraler Platzhalter mit dem Dateinamen erscheinen (`onerror`).
- Kein Netz: keine externen Schriften, Skripte oder Bilder. Schrift: `'Space Grotesk', system-ui, sans-serif`.
- Öffentliches Repo: in der HTML keine Adressen, keine Personennamen, keine Geräte-Spitznamen. Für Attrappen neutrale Bezeichnungen nehmen („Deckenlicht“, „Luftreiniger“, „Lautsprecher“, „Gäste-WLAN“, „Milch“, „Brot“).

## Aussehen der Probe-Seite
- Oben ein Umschalter Tag/Nacht, der alle Nachher-Attrappen umfärbt (CSS-Variablen an einem Elternelement). Standard: Tag.
- Paletten des Dashboards (exakt übernehmen):
  - Tag: bg `#eaf1f4`, glass `rgba(255,255,255,0.82)`, line `rgba(14,154,167,0.25)`, text `#0d2430`, muted `#5a7380`, accent `#0aa3ae`, soft `rgba(10,163,174,0.08)`, roof `#077a83`, badge `#ffffff`.
  - Nacht: bg `#0f2a33`, glass `rgba(255,255,255,0.05)`, line `rgba(120,200,210,0.22)`, text `#e8f6f8`, muted `#7f98a3`, accent `#5cc6cd`, soft `rgba(92,198,205,0.10)`, roof `#2aa9b0`, badge `#0f2a33`.
- Jede Nachher-Attrappe ist ein Kasten im Seitenverhältnis 16:10 (wie das Tablet, 1280×800), der mit Container-Einheiten skaliert, Hintergrund `var(--o-bg)`. Für Vorschlag 8 zusätzlich Hochformat 10:16.
- Karten des Dashboards: „Blatt“ = `background: var(--o-glass)`, `border: 1px solid var(--o-line)`, `border-radius: 28px`; innere Zeilen `background: var(--o-soft)`, Radius 14–18 px; Knöpfe als Pillen.
- Die Figur Homi als einfaches Inline-SVG (türkises Häuschen: Korpus `#0e9aa7`, abgerundetes Quadrat; Dach als Dreieck in `var(--o-roof)`; zwei dunkle Augen mit weißem Glanzpunkt, rosa Wangen, kleiner lächelnder Mund; keine Arme). Einmal als `<symbol>` definieren und wiederverwenden. In einem Kreis mit zwei dünnen Ringen (`var(--o-line)`) dargestellt, wie auf den Detailseiten.
- Die drei wichtigsten Vorschläge (1–3) stehen oben und sind als „Zuerst“ markiert.

## Die acht Vorschläge

1. **Wecker und Timer im Tag-Modus hell und im gleichen Aufbau wie die anderen Seiten** – Vorher: `wecker-tag.jpg` und `timer-tag.jpg` (beide untereinander). Stört: Diese beiden Seiten bleiben im Tag-Modus dunkel und haben einen eigenen Aufbau ohne Figur.
   Nachher: Aufbau wie alle Detailseiten – links Zurück-Pille „Übersicht“ und die Figur im Ring, rechts das Blatt. Blatt Timer: Kopf (Symbol + „Timer“), große Restzeit „05:00“ in `var(--o-text)`, darunter „läuft“ in Akzent, sechs Dauer-Knöpfe (1, 3, 5, 10, 15, 30 min) im 3er-Raster, darunter „Abbrechen“. Farben aus der Palette, sodass der Umschalter Tag/Nacht wirkt. Daneben oder darunter klein die Wecker-Variante (Uhrzeit „07:00“, Knöpfe „Aus“/„An“).

2. **Detailseiten: Blatt und Figur auf einer Mittelachse, Einkaufsliste nutzt die Höhe** – Vorher: `einkauf-tag.jpg` und `geraet-klein-tag.jpg`. Stört: Das Blatt klebt oben, die Figur sitzt mittig, bei kurzen Blättern bleibt über die Hälfte der Seite leer; in der Einkaufsliste steht der Eintragstext mittig weit weg vom Kästchen.
   Nachher (Einkaufsliste): Zurück-Pille oben links in fester Position; Figur und Blatt vertikal zentriert auf gleicher Achse; das Blatt hat eine Mindesthöhe von etwa 70 % der Seitenhöhe; Eingabefeld oben als deutliches Feld (`var(--o-soft)`, 52 px hoch, Plus-Knopf rechts als runder Akzentknopf); Überschrift „Offen (3)“; Einträge linksbündig direkt neben dem Kästchen, Zeilenhöhe 52 px, Schrift 18 px; darunter „Erledigt (1)“ mit einem durchgestrichenen Eintrag in `var(--o-muted)`; die Liste scrollt innerhalb des Blatts.

3. **Schrift-Untergrenze: nichts unter 14 px** – Vorher: `uebersicht-tag.jpg`. Stört: Unterzeilen und Statuswörter sind 11–12 px groß und aus Armlänge am Wandtablet kaum lesbar.
   Nachher: Ausschnitt der linken Spalte der Übersicht (Uhr „16:22“, Datum, Wetterzeile, darunter 2×3 Schnellknöpfe mit Symbol, Name und Unterzeile) und der rechten Spalte („Favoriten“ mit drei Zeilen, „Gerade an“ mit drei Zeilen). Namen 16 px/600, Unterzeilen 14 px in `var(--o-muted)`, Abschnittsüberschriften 14 px mit Sperrung. Unter der Attrappe eine kleine Tabelle „vorher → nachher“: Unterzeile 11 → 14, Status 12 → 14, Name 14 → 16.

4. **Schieberegler: auch bei „aus“ als Regler erkennbar, mit Wert** – Vorher: `geraet-lichtgruppe-tag.jpg` und `geraet-licht-tag.jpg`. Stört: Bei ausgeschaltetem Gerät ist der Regler eine leere helle Fläche ohne Griff; die Beschriftung steht mittig über dem Regler und weit vom Symbol entfernt; der aktuelle Wert fehlt.
   Nachher: Geräteblatt „Deckenlicht“ mit Schalterzeile und zwei Reglern. Je Regler eine Kopfzeile: Symbol und Name linksbündig („Helligkeit“), rechts der Wert („60 %“ bzw. „aus“). Regler 48 px hoch, Spur `var(--o-soft)` mit Rand `var(--o-line)`, gefüllter Teil in Akzent, immer sichtbarer Griff (weißer senkrechter Strich). Zwei Zustände nebeneinander zeigen: an (60 %) und aus (0 %, Griff ganz links, Spur gedämpft).

5. **Raumseiten: Seitenspalten größer und ruhiger** – Vorher: `raum-schlafzimmer-tag.jpg`. Stört: Links steht über dem Raumnamen eine winzige Statuszeile, rechts zwei kleine Karten; beide Spalten wirken verloren neben dem großen Ring.
   Nachher: Links Zurück-Pille, Raumname groß (44 px), darunter drei Kennzahl-Plättchen nebeneinander („1 Gerät an“, „23,2 °C“, „44 %“) in 16 px. Rechts eine Karte mit Figur-Sprechblase „Hier läuft gerade etwas.“ in 16 px und darunter der Knopf „Raum aus“ als volle Akzent-Pille, 56 px hoch. In der Mitte der Ring nur angedeutet (zwei Kreise, sechs runde Geräteknöpfe mit Beschriftung außen).

6. **Wetter: Suchfeld ohne „(leerer Wert)“** – Vorher: `wetter-tag.jpg`. Stört: Im leeren Suchfeld steht der technische Text „(leerer Wert)“.
   Nachher: Zeile mit Pille „Zuhause“ (aktiv, Akzent-Rand) und Suchfeld mit Lupe und Platzhalter „Ort eingeben, z. B. Hamburg“ in `var(--o-muted)`; das kleine Etikett „Ort suchen“ entfällt.

7. **Gesicht: Hinweiszeile als lesbares Schild** – Vorher: `gesicht-tag.jpg`. Stört: Die Pflegehinweise unten stehen klein und dunkel auf Türkis, ebenso Datum und Wetter oben links.
   Nachher: Türkise Fläche (`#0e9aa7`) mit großem Gesicht (zwei Augen, Wangen, Mund – einfach gehalten). Oben links Uhr in Weiß (`#ffffff`), Datum und Wetter in `rgba(255,255,255,0.88)`. Unten mittig ein Schild: `background: rgba(4,18,26,0.82)`, Text `#ffe9a8`, 18 px, abgerundet, mit kleinem Warnsymbol, Text „Luftreiniger: Wassertank auffüllen · Filter wechseln“. Dieser Entwurf ist vom Tag/Nacht-Umschalter unabhängig.

8. **Hochformat: eigene Anordnung statt gequetschtem Querformat** – Vorher: `hoch-uebersicht.jpg`. Stört: Im Hochformat (800×1280) fehlt die Uhr, der Ring ist zusammengeschoben und die Beschriftungen überlappen. Hinweis im Text: nur nötig, falls ein Tablet hochkant hängt.
   Nachher (10:16): oben Uhr, Datum, Wetter über die volle Breite; darunter der Ring über die volle Breite (Kreis mit sieben Raumknöpfen, Figur in der Mitte); darunter zweispaltig links die Schnellknöpfe, rechts „Favoriten“ und „Gerade an“.

## Fertig, wenn
- Die Datei öffnet ohne Netz direkt im Browser (file://), ohne Konsolenfehler.
- Alle acht Abschnitte Vorher/Nachher zeigen; der Umschalter Tag/Nacht färbt die Attrappen 1–6 und 8 um.
- Keine Schrift in einer Nachher-Attrappe ist bei 1280 px Attrappenbreite kleiner als 14 px (Container-Einheiten entsprechend wählen).
- `python werkzeuge/pruefe_oeffentlich.py` meldet „Keine Befunde“.
- Kurze Zusammenfassung am Ende deiner Antwort: was gebaut wurde, bekannte Grenzen. Nichts committen.
