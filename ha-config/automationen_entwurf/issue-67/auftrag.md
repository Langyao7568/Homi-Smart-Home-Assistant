# Auftrag Issue 67: Einkaufsliste im Tag-Modus nicht lesbar

## Ziel
Auf der Dashboard-Seite „Einkaufsliste“ (Pfad `einkauf`) ist die eingebettete Standard-Karte `todo-list` im hellen Modus nicht lesbar:
- Abschnittsüberschrift „Aktiv“ / „Erledigt“ und das Drei-Punkte-Menü: hellgrau auf Weiß.
- Listeneinträge (offen und abgehakt), Häkchen: hellgrau auf Weiß.
- Eingabefeld „Eintrag hinzufügen“: bleibt dunkel.

Ursache (von mir eingegrenzt): Das Dashboard setzt seine Farben selbst über `--o-*`-Variablen (Vorlage `orbit_screen`, `extra_styles`: Nacht-/Tag-Palette je nach `input_select.homi_modus` und `sun.sun`). Home Assistant selbst läuft weiter im dunklen Thema. Die `todo-list`-Karte in `einkauf_view()` bekommt nur `ha-card { background: transparent … }` und erbt deshalb `--primary-text-color` usw. aus dem dunklen HA-Thema.

## Bereich
- Nur `ha-config/gen_homi_orbit.py` (Funktion `einkauf_view()`, bei Bedarf eine kleine gemeinsame Hilfskonstante).
- Home Assistant ist Version 2026.12.1. Bitte im Quelltext des HA-Frontends (github.com/home-assistant/frontend, passender Stand) nachsehen, welche CSS-Variablen `hui-todo-list-card` und seine Bausteine tatsächlich benutzen: Überschriften, Menü-Knopf, Listeneinträge, Checkbox (an/aus), durchgestrichene erledigte Einträge, Beschreibung/Fälligkeit, Eingabefeld samt Platzhalter, Rahmen und Plus-Knopf, Trennlinien, Ziehgriff. Nicht raten.

## Vorgaben
- Die Karte soll in beiden Modi den `--o-*`-Farben folgen: Text `var(--o-text)`, Nebentext `var(--o-muted)`, Akzent/Checkbox `var(--o-accent)`, Linien `var(--o-line)`, Feld-Hintergrund `var(--o-soft)` oder transparent. Keine festen Farbwerte, damit Nacht-Modus automatisch weiter passt.
- Möglichst über vererbte CSS-Variablen auf `ha-card` (die wirken durch Shadow-DOM hindurch); card-mod-Pfade in Shadow-Roots nur dort, wo es ohne nicht geht. Vorbild im selben Generator: `weather_search()` (Karte `entities` mit Eingabefeld) und die `tile`-Karte.
- Nacht-Modus soll sichtbar unverändert bleiben (dort sind die HA-Themenfarben und die `--o-*`-Farben praktisch gleich; kleine Abweichungen sind in Ordnung, bitte nennen).
- Auch das aufklappende Drei-Punkte-Menü und Dialoge (Eintrag bearbeiten) bedenken: Die hängen am Dokument, nicht an der Karte, und bleiben im dunklen HA-Thema – das ist in Ordnung, sie dürfen nur nicht durch geerbte Variablen unlesbar werden. Kurz begründen, warum sie es nicht werden.
- Die anderen eingebetteten Standard-Karten im Generator auf denselben Fehler durchsehen und, wo nötig, genauso beheben: `markdown` (CLOCK), `entities` (`weather_search`), `weather-forecast` (`forecast_section`), `tile` (Schieberegler). Für jede kurz angeben: in Ordnung oder geändert, mit Grund.
- Repo ist öffentlich: keine Adressen, Namen, Geräte-IDs. Nichts committen. Home Assistant nicht anfassen, nichts einspielen.
- Sonst nichts ändern. Der Generator wird auch von anderen bearbeitet – nur die nötigen Stellen anfassen.

## Fertig, wenn
- `python ha-config/gen_homi_orbit.py` läuft durch (schreibt `ha-config/dashboard-homi-orbit.json` und `ha-config/lokal/dashboard-homi-orbit.json`).
- Der Unterschied in der erzeugten JSON beschränkt sich auf die betroffenen Karten.
- `python werkzeuge/pruefe_oeffentlich.py` meldet „Keine Befunde“.
- Ergebnis als Text in `ha-config/automationen_entwurf/issue-67/umsetzung.md` unter der Überschrift „Umsetzung (Codex)“: was geändert wurde, welche Frontend-Variablen/Selektoren mit Fundstelle (Datei im Frontend-Repo), Befund zu den anderen Karten, bekannte Grenzen.
