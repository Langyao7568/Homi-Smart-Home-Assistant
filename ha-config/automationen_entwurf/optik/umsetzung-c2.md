# Umsetzung (Codex)

- `orbit_roomhead` hält den Raumnamen einzeilig. Die Schriftgröße folgt mit `clamp(30px, 14cqi, 44px)` der Breite des Kopfbereichs. Der längste Name aus `ROOMS` ist „Schlafzimmer“.
- `orbit_roomoff` übernimmt die volle Breite seines Felds über den Host und den Block-Wrapper. Die Angabe `width` in `styles.card` löste bei `button-card` eine Begrenzung auf `max-width: fit-content` am Host aus. Symbol und Text sind mittig, die Mindesthöhe beträgt 56 px. [Quellcode von button-card](https://github.com/custom-cards/button-card/blob/v7.0.1/src/button-card.ts#L1205-L1233)

## Prüfung

| Lokale Chromium-Probe für „Schlafzimmer“ | Schriftgröße | Breite von Knopf und Sprechblase | Knopfhöhe |
| --- | ---: | ---: | ---: |
| 1280 × 800 px | 39,2 px | 280 px | 64 px |
| 800 × 1280 px | 44 px | 743,7 px | 56,3 px |

- Die Probe mit nachgebildeten Karten prüfte sieben Räume in 56 Fällen, darunter beide Knopfzustände und Handybreiten ab 320 px. Die Vorher-Probe zeigte die zu schmale Schaltfläche. Der Raumname blieb dort mit der lokalen Schrift bereits einzeilig. Die Prüfung am echten Dashboard steht aus.
- Der Generator erzeugte mit einem synthetischen Testwert 34 Ansichten. Der Vergleich der beiden Ausgaben zeigt Änderungen an den zwei Kartenvorlagen.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` meldete 20 erfolgreiche Tests. `python werkzeuge/pruefe_oeffentlich.py` meldete „Keine Befunde.“

## Rückweg

Die Sicherung liegt unter `lokal/paket-c2/vorher/`. Für den Rückweg `ha-config/gen_homi_orbit.py` und `tests/werkzeuge/test_orbit_generator.py` durch die gesicherten Fassungen ersetzen.
