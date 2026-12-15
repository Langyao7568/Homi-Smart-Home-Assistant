# Auftrag Optik, Paket C: Nacharbeit zu B, Schrift-Untergrenze, Hochformat

Pakete A und B sind umgesetzt und live. Darauf aufbauen, nichts zurücknehmen. Attrappen: `ha-config/proben/optik-vorschlaege.html`, Abschnitte 3 und 8.

## Bereich
- Nur `ha-config/gen_homi_orbit.py`; bei Bedarf Tests in `tests/werkzeuge/test_orbit_generator.py`.
- Keine Änderung an Logik (Entitäten, Dienste, Aktionen, `triggers_update`, JS-Zustandslogik). Nur Aussehen und Anordnung.
- Home Assistant nicht anfassen, nichts einspielen, nichts committen. Repo ist öffentlich.
- Keine Kopien kompletter Dashboards im versionierten Bereich hinterlassen (lokale Proben nur unter `ha-config/automationen_entwurf/optik/lokal/`).

## C0. Nacharbeit zu Paket B (im echten Dashboard gesehen, 1280×800)
1. **Doppelte Regler-Beschriftung:** Über jedem Schieberegler steht jetzt die neue Kopfzeile (Symbol, Name links, Wert rechts) und direkt darunter noch die alte Zeile der `tile`-Karte (Symbol links, Name mittig), z. B. „Helligkeit 60 %“ und darunter noch einmal „Helligkeit“. Die alte Zeile (Inhaltsbereich der tile-Karte: Symbol + Name) muss weg, sodass nur Kopfzeile und Regler bleiben. Im Frontend-Quelltext (Stand 20261125.5, `hui-tile-card.ts`) nachsehen, wie der Inhaltsbereich heißt, und ihn per card-mod ausblenden; der Regler (`hui-card-features`) bleibt. Abstand Kopfzeile → Regler 6–8 px, Abstand zwischen zwei Reglerblöcken 14–16 px.
2. **Raumseite, Knopf „Raum an/aus“:** Der Knopf ist schmaler als die Sprechblasen-Karte darüber. Er soll dieselbe Breite haben (volle Breite der rechten Spalte).

## 3. Schrift-Untergrenze
Ist: Im erzeugten Dashboard gibt es Schriftgrößen von 11, 12 und 13 px (z. B. Unterzeilen der Schnellknöpfe auf der Übersicht, „Ruhig“/„2 an“ unter den Raumknöpfen, „Szene“/„Aus“ unter den Geräteknöpfen im Raumring, Abschnittsüberschrift „Favoriten“, Statuswörter rechts in „Favoriten“/„Gerade an“, Etiketten der Kennzahl-Kacheln auf Geräteseiten, „Quelle“/„Modus“/„Farbe“-Überschriften, Wettervorhersage-Beschriftungen).
Soll bei 1280×800 (Skalierungsfaktor `--o-s` = 1):
- Keine Schrift unter 14 px. Unterzeilen und Statuswörter 14 px, Namen in Schnellknöpfen und Listen 16 px, Abschnittsüberschriften 14 px.
- Die Skalierung über `s(...)`/`--o-s` bleibt; die Untergrenze gilt für den Faktor 1. Für kleinere Faktoren (schmale Container) eine Untergrenze von 12 px über `max(12px, …)` sicherstellen.
- Danach prüfen, dass nichts überläuft oder abgeschnitten wird: Schnellknöpfe links auf der Übersicht (2 Spalten, 6 Zeilen) müssen bei 800 px Höhe weiter ohne Scrollen passen – notfalls Innenabstände/Zeilenabstände leicht verkleinern, nicht die Schrift. Beschriftungen im Ring dürfen sich nicht überlappen. Lange Namen umbrechen oder mit Auslassungspunkten kürzen, nicht abschneiden.
- Bitte am Ende im Bericht auflisten: welche Größen vorher/nachher, und ein Zähler aller `font`-Größen in der erzeugten JSON (vorher/nachher).

## 8. Hochformat (Containerbreite etwa 701–900 px bei Höhe größer als Breite, Referenz 800×1280)
Ist (im echten Dashboard gesehen, 800×1280): Die Übersicht behält das dreispaltige Querformat-Raster; die Uhr verschwindet, der Ring wird auf ca. 170 px zusammengeschoben, die Raumbeschriftungen überlappen. Raumseiten: Ring ebenfalls zusammengeschoben und überlappend. Detailseiten (Gerät, Wetter, Einkauf, Wecker, Timer) funktionieren, sitzen aber mit viel leerem Raum in der Mitte.
Soll:
- Übersicht im Hochformat: oben Uhr, Datum, Wetter über die volle Breite; darunter der Ring über die volle Breite (quadratisch, so groß wie die Breite erlaubt, höchstens ca. 640 px); darunter zweispaltig links die Schnellknöpfe, rechts „Favoriten“, „Gerade an“, Einkaufsliste/Gäste-Modus. Alles ohne Überlappung; die Seite darf scrollen, wenn es nicht passt.
- Raumseiten im Hochformat: oben Zurück-Pille, Raumname und Status-Plättchen; darunter der Ring über die volle Breite; darunter Sprechblase und Knopf „Raum an/aus“ nebeneinander oder untereinander.
- Detailseiten im Hochformat: Figur oben mittig (kleiner, ca. 200 px), Blatt darunter über die volle Breite (max. 640 px, mittig).
- Umsetzung über Container-Abfragen an den vorhandenen Stellen (Vorlage `orbit_screen`, `detail_screen`, Raumseite). Eine Bedingung wählen, die das Querformat-Tablet (1280×800) und das Handy-Layout (bis 700 px Breite, existiert schon) nicht verändert – z. B. `@container (min-width: 701px) and (max-width: 1000px)` kombiniert mit `@media (orientation: portrait)`. Bitte begründen.
- Querformat 1280×800 muss nach diesem Paket bis auf die Schriftgrößen aus Abschnitt 3 und die Nacharbeit C0 unverändert aussehen.

## Fertig, wenn
- `python ha-config/gen_homi_orbit.py` läuft; 34 Ansichten.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` grün.
- `python werkzeuge/pruefe_oeffentlich.py`: „Keine Befunde“.
- Bericht in `ha-config/automationen_entwurf/optik/umsetzung-c.md` („Umsetzung (Codex)“): was geändert, Fundstellen im Frontend, Schriftgrößen-Zähler, was nicht ging, bekannte Grenzen.
