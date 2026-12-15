# Auftrag Optik 2, Paket E: leere Ringplätze, Schnellknöpfe in Gruppen

Vom Auftraggeber freigegeben („alle umsetzen“). Pakete A–D sind live; darauf aufbauen, nichts zurücknehmen.

## Bereich
- Nur `ha-config/gen_homi_orbit.py`; Tests in `tests/werkzeuge/test_orbit_generator.py` ergänzen.
- Home Assistant nicht anfassen (keine neuen Helfer, Sensoren, Automationen), nichts einspielen, nichts committen. Repo ist öffentlich.
- Zielgerät: Wandtablet quer 1280×800; Hochformat (701–1000 px breit) und Handy nicht verschlechtern.

## E1. Leere Plätze in den Raumringen (`room_view`, `empty_node`)
Ist: Räume mit wenigen Geräten werden über `min_nodes` mit Platzhaltern „Platz frei“ (Plus-Zeichen) aufgefüllt, z. B. Werkstatt. Das wirkt unfertig.
Soll: Keine Platzhalter mehr im Ring. Die vorhandenen Geräte und Szenen werden gleichmäßig auf dem Ring verteilt (auch bei 1, 2 oder 3 Knoten: sinnvolle Startwinkel, der erste Knoten oben, Beschriftungen dürfen weder den Rand noch die Mitte noch einander überdecken). Verbindungslinien, Zahnrad-Knöpfe und Beschriftungen müssen zur neuen Lage passen. Ein Raum ganz ohne Geräte zeigt nur die Figur in der Mitte. `empty_node` entfernen, wenn es danach nirgends mehr gebraucht wird. Prüfen, ob `orbit_card` mit weniger als 4 Knoten rechnerisch zurechtkommt (Winkel, Slots).

## E2. Schnellknöpfe auf der Übersicht (linke Spalte unter Uhr und Wetter)
Ist: Zwölf gleich aussehende Knöpfe in zwei Spalten, gemischt: Wecker, Timer, Gute Nacht, Alles aus, Saugen, Modus, Arbeiten, Film, Gemütlich, Licht aus, Zocken, Feierabend.
Soll:
- Zwei beschriftete Gruppen mit kleiner Überschrift im Stil der vorhandenen Überschrift „Favoriten“ (rechte Spalte): **„Schnell“** (Wecker, Timer, Alles aus, Saugen, Modus, Licht aus) und **„Szenen“** (Gute Nacht, Arbeiten, Film, Gemütlich, Zocken, Feierabend). Reihenfolge innerhalb der Gruppen wie angegeben; falls ein Knopf nach seiner Aktion eindeutig in die andere Gruppe gehört (Szene/Skript gegen Schalter/Navigation), so einordnen und im Bericht nennen.
- Alle Aktionen, Entitäten und Texte der Knöpfe bleiben unverändert.
- Platz: Bei 1280×800 muss die linke Spalte (Uhr, Datum, Wetterzeile, beide Gruppen mit Überschriften) vollständig in die Höhe passen, ohne Scrollen und ohne dass Knöpfe unter 56 px Höhe fallen; nötigenfalls Abstände verkleinern, nicht die Schrift. Hochformat-Anordnung aus Paket C beibehalten (dort stehen die Knöpfe links unter dem Ring).
- **Aktive Szene hervorheben** nur, wenn es dafür schon einen verlässlichen Zustand gibt (z. B. ein vorhandener Helfer oder eine Entität, die der Generator bereits kennt; Szenen selbst haben in Home Assistant keinen „aktiv“-Zustand). Gibt es keinen, die Hervorhebung weglassen und im Bericht sagen, was dafür nötig wäre. Nichts raten, keine neuen Helfer.

## Fertig, wenn
- `python ha-config/gen_homi_orbit.py` läuft; 34 Ansichten.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` grün.
- `python werkzeuge/pruefe_oeffentlich.py`: „Keine Befunde“.
- Bericht in `ha-config/automationen_entwurf/optik/umsetzung-e.md` („Umsetzung (Codex)“): was geändert, welche Räume jetzt wie viele Knoten haben, bekannte Grenzen.
- Lokale Proben nur unter `ha-config/automationen_entwurf/optik/lokal/`.
