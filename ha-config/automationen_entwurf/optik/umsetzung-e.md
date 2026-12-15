# Umsetzung (Codex)

## Raumringe

`room_view` erzeugt einen Knoten pro Gerät oder Szene. Der erste Knoten liegt oben, die übrigen folgen mit gleichem Winkelabstand auf der Ellipse. Die Verbindungslinien und Zahnräder verwenden die Positionen derselben Knoten. Auf schmalen Handys bleiben die Beschriftungsfelder und Zahnräder innerhalb des verfügbaren Platzes. Bei null Knoten zeigt der Ringbereich nur Homi in der Mitte. `min_nodes`, `empty_node` und die Platzhaltervorlage sind entfernt.

| Raum | Knoten vorher | Knoten jetzt |
| --- | ---: | ---: |
| Wohnzimmer | 5 | 5 |
| Schlafzimmer | 8 | 8 |
| Küche | 4 | 1 |
| Bad | 6 | 5 |
| Werkstatt | 4 | 3 |
| Technik | 4 | 3 |
| Büro | 7 | 7 |

## Übersicht

Die zweispaltigen Schnellknöpfe stehen unter „Schnell“ und „Szenen“. Beide Überschriften verwenden dieselbe Vorlage wie „Favoriten“.

- **Schnell** enthält Wecker, Timer, Alles aus, Saugen, Modus und Licht aus. „Alles aus“ und „Saugen“ stehen hier, weil ihre Skripte direkt abschalten beziehungsweise einen Saugvorgang anstoßen.
- **Szenen** enthält Gute Nacht, Arbeiten, Film, Gemütlich, Zocken und Feierabend. Auf dem Schlafzimmer-Tablet folgen auf Gute Nacht wie bisher die Schlafzimmer-Szenen. Dort steht „Nachtlicht“ bei „Szenen“, da die Variante des Knopfs „Licht aus“ diese Szene aufruft.

Der Vergleich beider Gerätebelegungen mit Paket D bestätigte dieselben Aktionen, Entitäten, Texte, Symbole und Schriftgrößen. Im Hochformat folgt die linke Spalte mit beiden Gruppen unter dem Ring.

## Prüfung

- `python ha-config/gen_homi_orbit.py` erzeugte in der lokalen Arbeitskopie 34 Ansichten mit denselben Ansichtspfaden wie Paket D.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` meldete 24 erfolgreiche Tests. Die ergänzten Tests prüfen die Gruppen, die Knopfhöhen sowie Winkel, Verbindungszuordnung und Zahnradpositionen für die Raumringe. Für null und zwei Knoten nutzen sie zusätzliche synthetische Räume.
- `python werkzeuge/pruefe_oeffentlich.py` meldete „Keine Befunde.“ Die vorhandenen Clean-Filter-Hinweise wurden ebenfalls ausgegeben.
- In der lokalen Chromium-Probe reichte die linke Spalte bei 1280 × 800 px von rund 91 bis 709 px. Wecker und Timer waren 64 px hoch, die übrigen Knöpfe 60 px. Langer oder fehlender Wettertext änderte die Position der Gruppen nicht. Die Probe prüfte beide Belegungen bei 701, 800 und 1000 px im Hochformat sowie bei 320, 375 und 381 px am Handy.
- Die ersten schmalen Browserproben meldeten `AssertionError [ERR_ASSERTION]: 320×640 schlafzimmer: Überlappung Sonos und Chromecast` sowie `AssertionError [ERR_ASSERTION]: 381×812 schlafzimmer: Rand Licht`. Nach der Korrektur der Zahnradposition und des vertikalen Freiraums lagen die Beschriftungen in allen geprüften Formaten innerhalb des Ringbereichs. Die Probe bestätigte die Ausrichtung der Verbindungslinien und prüfte die Zahnradpositionen bei null bis acht Knoten.

## Bekannte Grenzen und Rückweg

Die Browserprobe rendert generierte Vorlagen mit synthetischen Zuständen und nachgebildeten Karten. Darstellung und Touch-Bedienung im installierten Lovelace-Dashboard auf den Tablets sind ungeprüft.

Für eine Hervorhebung fehlt ein verlässlicher Zustand im Generator. Dafür wäre ein Zustand nötig, der die wirksame Szene meldet und sich bei einem Szenenwechsel oder bei manuellen Änderungen der betroffenen Geräte aktualisiert. Der Betriebsmodus allein liefert diese Information nicht.

Für den Rückweg liegen Generator und Testdatei vor Paket E unter `lokal/paket-e/vorher/`. Beide Dateien daraus wiederherstellen, um zum Stand von Paket D zurückzukehren. Die lokalen Ausgaben und die Browserprobe liegen unter `lokal/paket-e/`.
