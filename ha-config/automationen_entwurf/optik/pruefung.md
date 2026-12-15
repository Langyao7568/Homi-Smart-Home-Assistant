# Prüfung (Claude) – Optik, acht Vorschläge

Umsetzung durch Codex in vier Läufen (`auftrag-a.md`, `-b.md`, `-c.md`, `-c2.md`, Berichte `umsetzung-*.md`). Geändert: `ha-config/gen_homi_orbit.py`, `tests/werkzeuge/test_orbit_generator.py`, erzeugte `ha-config/dashboard-homi-orbit.json`.

## Geprüft
- Diffs aller vier Läufe gelesen; keine Änderung an Entitäten, Diensten, Aktionen oder `triggers_update`.
- Nach jedem Lauf: Generator (34 Ansichten), 20 Tests grün, `pruefe_oeffentlich.py` „Keine Befunde“.
- Jeder Stand wurde eingespielt und im echten Dashboard im Browser angesehen (1280×800, Nacht-Modus echt; Tag-Modus für Wecker/Timer nur im Browser umgestellt). Hochformat 800×1280: Übersicht, eine Raumseite, eine Geräteseite.
- Gesehen und in Ordnung: Wecker, Timer, Wetter (Suchfeld „Ort eingeben“), Gesicht (helle Schrift), Einkaufsliste (Text neben dem Kästchen, Blatt nutzt die Höhe), Geräteseiten (eine Kopfzeile je Regler mit Wert, Blatt und Figur auf einer Achse, Drucker-Blatt scrollt), Raumseiten (Status-Plättchen, Knopf volle Breite), Übersicht (größere Schrift), Hochformat (Uhr oben, Ring volle Breite, zwei Spalten darunter).
- Am Ende: Live == Generator-Ausgabe; beide Tablets über ihre Neu-laden-Knöpfe neu geladen.

## Nicht geprüft / Grenzen
- Nichts an den Tablets selbst gesehen (Touch, echte Größe, Ladezeit).
- Tag-Modus nach den Paketen B und C nicht mehr echt gesehen (es war Abend); nur Wecker/Timer mit im Browser umgestelltem Modus.
- Gesicht: Das Hinweis-Schild für Pflegehinweise war bei der Prüfung nicht sichtbar (nachts aus); nur Diff gelesen.
- Regler bei „aus“: kein Griff möglich, ohne das Verhalten des Reglers zu ändern; stattdessen Rand, gedämpfte Spur und „aus“ in der Kopfzeile.
- Nicht jede der 34 Ansichten einzeln angesehen; Geräteseiten teilen sich die Vorlagen.
- Im Browser laden Uhr, Einkaufsliste und Regler nach einem vollen Neuladen teils erst nach 10–20 s (Uhr ist als Fehler bekannt, `tests/BUGS.md`). Ob das an den Tablets genauso ist, ist offen; die Pakete haben daran nichts geändert, soweit erkennbar.
- Auf der Übersicht bricht eine lange Wetterzeile („5 °C, Teilweise bewölkt“) jetzt auf zwei Zeilen um.

## Rückweg
Nicht versioniert in `ha-config/lokal/`: `gen_homi_orbit.vor-optik.py` und `backup-dashboard-homi-vor-optik.json` (Stand vor allen Paketen), dazu Zwischenstände `gen_homi_orbit.nach-optik-a/b/c.py` und `dashboard-homi-nach-optik-a/b/c.json`.

# Prüfung (Claude) – Optik 2, sechs weitere Punkte (Pakete D und E)

Umsetzung durch Codex (`auftrag-d.md`, `auftrag-e.md`, Berichte `umsetzung-d.md`, `umsetzung-e.md`).

## Geprüft
- Diffs gelesen. Nach jedem Lauf: Generator (34 Ansichten), 24 Tests grün, `pruefe_oeffentlich.py` „Keine Befunde“.
- Beide Pakete eingespielt und im echten Dashboard im Browser angesehen (1280×800, Nacht-Modus): Übersicht, Werkstatt, Küche, Bad, Wohnzimmer, eine Geräteseite, Wetter, Einkaufsliste, Timer; Übersicht zusätzlich 800×1280.
- In Ordnung: Uhr als eigene Karte, Wetterzeile einzeilig mit fester Höhe, Werkstatt-Knopf ruhig „Alles aus“, Wohnzimmer-Knopf gefüllt „Raum aus“, Ringe ohne „Platz frei“ und gleichmäßig verteilt, Gruppen „Schnell“ und „Szenen“ (linke Spalte endet bei 709 von 800 px, Knöpfe mindestens 60 px hoch), Nebentext nachts heller (`#96aeb9`, laut Rechnung 5,6 : 1 auf dem Blatt).
- Am Ende: Live == Generator-Ausgabe; beide Tablets neu geladen.

## Nicht erreicht / Grenzen
- **Ladezeit nicht verkürzt:** Im Browser bleiben Seiten nach vollem Neuladen weiterhin bis etwa 20 s dunkel. Die Uhr hängt jetzt nicht mehr an einer Standard-Karte, die Ursache der langen ersten Ladezeit liegt aber offenbar woanders (nicht untersucht). Ob das dunkle Aufblitzen der Standard-Karten weg ist, ließ sich im Browser nicht sicher beobachten.
- **Aktive Szene wird nicht hervorgehoben:** Szenen haben in Home Assistant keinen „aktiv“-Zustand; dafür wäre ein neuer Helfer nötig.
- **Raum-Knopf nicht getippt:** Das Ziel der Aktion wird jetzt aus Variablen gebildet (wieder als kommagetrennte Liste wie zuvor). Ich habe nichts geschaltet; das Ausschalten eines Raums ist am Gerät noch zu bestätigen.
- **Hochformat:** Die Übersicht ist bei 800×1280 höher als der Bildschirm (Einkaufsliste und Gäste-Modus erst nach Scrollen).
- Küche zeigt nur noch einen Knoten im Ring.
- Tag-Modus und Tablets selbst nicht gesehen.

## Rückweg
`ha-config/lokal/gen_homi_orbit.vor-optik2.py` und `backup-dashboard-homi-vor-optik2.json` (Stand vor D und E); Zwischenstände `nach-optik-d`, `nach-optik-e`.

# Nachtrag (Claude) – Ladezeit untersucht

Befund: Die lange Dunkelphase (bis ca. 20 s) war ein Messfehler meines Prüf-Browsers, kein Fehler des Dashboards.
- Der Browser-Bereich, in dem ich prüfe, war versteckt; versteckte Seiten zeichnen gedrosselt (gemessen: 238 Bilder in 20 s, ca. 12 pro Sekunde statt 60). Bildschirmfotos zeigten deshalb lange eine dunkle Fläche.
- In der Seite selbst gemessen: alle 121 Dateien nach 0,24 s geladen, keine langen Rechenblöcke. Übersicht mit allen 37 Karten spätestens nach 2,5 s (erster Aufruf) bzw. 0,6 s (weitere) aufgebaut; Einkaufsliste und Geräteseite samt Reglern nach 0,66 s.
- Uhr: bei drei Ladevorgängen jeweils sofort beim ersten Messpunkt da (0,6–2,5 s). BUG-19 („Uhr fehlt oft“) trat mit der neuen Uhr-Karte nicht mehr auf; die damaligen Zeiten stammen vermutlich teils aus demselben Messfehler.
- Grenze: Das sagt nichts über die Tablets (schwächere Geräte, anderer Browser). Dort nicht gemessen.
