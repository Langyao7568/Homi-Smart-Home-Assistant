# Auftrag Optik 2, Paket D: Ladeverhalten, Werkstatt-Knopf, Wetterzeile, Nacht-Nebentext

Der Auftraggeber hat sechs weitere Verbesserungen freigegeben („alle umsetzen“). Dieses Paket enthält vier davon. Die Optik-Pakete A–C2 sind live; darauf aufbauen, nichts zurücknehmen.

## Bereich
- Nur `ha-config/gen_homi_orbit.py`; Tests in `tests/werkzeuge/test_orbit_generator.py` bei Bedarf ergänzen.
- Home Assistant nicht anfassen (keine neuen Helfer, Sensoren, Automationen), nichts einspielen, nichts committen. Repo ist öffentlich.
- Zielgerät: Wandtablet quer 1280×800; Hochformat (701–1000 px breit) und Handy nicht verschlechtern.

## D1. Ladeverhalten der Standard-Karten
Beobachtet im echten Dashboard (HA 2026.12.1, Frontend 20261125.5, button-card 7.1.1, card-mod 4.2.1): Nach vollem Neuladen erscheinen eingebettete Standard-Karten spät – die Uhr (`markdown`, `CLOCK`/`clock_card`) teils erst nach 10–20 s (bekannter Fehler in `tests/BUGS.md`, Suche nach „Uhrzeit“), ebenso `todo-list` (Einkauf), `tile` mit Regler (Geräteseiten), `entities`/`weather-forecast` (Wetter). Kurz vor dem Erscheinen blitzt die Karte ungestylt auf (dunkle Fläche des HA-Themas, bevor card-mod greift).
Soll:
- **Uhr ohne Standard-Karte:** Uhrzeit und Datum auf der Übersicht als `custom:button-card` (JS-Vorlage mit `new Date()`), nicht mehr als `markdown`. Aktualisierung jede Minute sicherstellen, ohne neuen Sensor in Home Assistant (`sensor.time` gibt es nicht): z. B. button-card-Option `update_timer` (bitte in der Doku/Quelle von button-card 7.1.1 prüfen, wie sie heißt und funktioniert) – nicht raten; Alternative: ein kleines `setInterval` in der Vorlage, das genau einmal pro Karteninstanz angelegt wird und nur den Text aktualisiert. Format unverändert: „18:04“ groß, darunter „Fr, 11. Dez“. Schrift, Größe, Farben und Position wie bisher (inklusive der Hochformat-Regeln aus Paket C). Die gleiche Technik nutzt die Ansicht `gesicht` bereits für ihre Uhr – dort nachsehen, wie sie aktualisiert wird, und möglichst denselben Weg nehmen.
- **Kein dunkles Aufblitzen:** Die Behälter, in denen `todo-list`, `tile`, `entities`, `weather-forecast` sitzen, bekommen vom umgebenden button-card aus (das sofort da ist) die HA-Variablen gesetzt, die das ungestylte `ha-card` benutzt (`--ha-card-background`/`--card-background-color: transparent`, `--ha-card-border-width: 0`, `--ha-card-box-shadow: none`, `--primary-text-color: var(--o-text)`, `--secondary-text-color: var(--o-muted)`), sodass die Karte schon vor card-mod zur Palette passt. CSS-Variablen vererben sich durch Shadow-Roots; das gilt also ohne card-mod.
- **Ruhiger Platzhalter:** Solange eine solche Karte noch nicht da ist, behält ihr Platz eine sinnvolle Mindesthöhe (Regler 56 px bzw. 48 px, Einkaufsliste füllt ohnehin), damit das Blatt nicht springt. Kein Lade-Kringel nötig.

## D2. Werkstatt: Knopf „Raum aus“ (`room_view`, Vorlage `orbit_roomoff`)
Ist: In Räumen ohne Lampen (z. B. Werkstatt) ist der Knopf fest „Raum aus“ und seit Paket B immer in `var(--o-accent)` gefüllt – auch wenn nichts läuft („Alles aus“ steht links). In Räumen mit Lampen wechselt er richtig zwischen „Raum aus“ (gefüllt) und „Raum an“ (ruhig).
Soll: Auch ohne Lampen richtet sich das Aussehen nach dem Zustand: Läuft eines der schaltbaren Geräte (`toggles`, gleiche Zustandsliste wie bei `any_on`), ist der Knopf gefüllt „Raum aus“; läuft nichts, ist er eine ruhige Glasfläche (`var(--o-glass)`, Text `var(--o-muted)`), Beschriftung „Alles aus“, und ein Tippen bewirkt nichts (`tap_action: none` in diesem Zustand, damit er nicht wie ein aktiver Knopf wirkt). `triggers_update` entsprechend setzen. Die Schaltlogik bei laufenden Geräten bleibt unverändert.

## D3. Wetterzeile auf der Übersicht (unter Uhr und Datum)
Ist: Eine Zeile „5 °C, Teilweise bewölkt“ mit Symbol; lange Texte brechen auf zwei Zeilen um und schieben die Schnellknöpfe nach unten.
Soll: Feste Höhe, zwei Ebenen: Symbol und Temperatur groß (wie bisher, ca. 22–24 px, 600), die Wetterlage klein daneben oder darunter (14–16 px, `var(--o-muted)`), einzeilig mit Auslassungspunkten bei Überlänge. Die Zeile bleibt antippbar und führt weiter zur Wetterseite.

## D4. Nebentext im Nacht-Modus
Ist: `--o-muted` in der Nacht-Palette ist `#7f98a3`; auf dem Blatt (`--o-glass` über `--o-bg` = ca. `#1b353d`) ergibt das 4,3 : 1.
Soll: Einen etwas helleren Ton wählen, der auf dem Blatt und auf `--o-bg` mindestens 4,5 : 1 (besser ca. 5 : 1) erreicht und zur Palette passt; Kontrast im Bericht vorrechnen (WCAG-Formel), auch für Nebentext auf einer `--o-soft`-Fläche über dem Blatt. Alle Stellen ändern, an denen die Nacht-Palette definiert ist (Vorlage `orbit_screen` und ggf. weitere feste Nacht-Paletten – bitte suchen). Tag-Palette unverändert.

## Fertig, wenn
- `python ha-config/gen_homi_orbit.py` läuft; 34 Ansichten.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` grün.
- `python werkzeuge/pruefe_oeffentlich.py`: „Keine Befunde“.
- Bericht in `ha-config/automationen_entwurf/optik/umsetzung-d.md` („Umsetzung (Codex)“): was geändert, Fundstellen (button-card, Frontend), Kontrastrechnung, bekannte Grenzen.
- Keine Kopien kompletter Dashboards im versionierten Bereich (lokale Proben nur unter `ha-config/automationen_entwurf/optik/lokal/`).
