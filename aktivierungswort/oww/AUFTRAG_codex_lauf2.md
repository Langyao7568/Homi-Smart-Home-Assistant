# Auftrag an Codex: openWakeWord Lauf 2 nach offiziellem Rezept (Issue #65)

## Ausgangslage
Lauf 1 lief vollständig, ist aber unbrauchbar (Bericht `oww/ABNAHME_oww.md`). Der Klassifikator war ein scikit-learn-MLP mit 64 Einheiten und 6000 Schritten. Er sah nur 14 % der ACAV100M-Fenster, ohne steigende Negativ-Gewichtung. Das Training dauerte rund 13 s.

Ergebnis: Bei Schwelle 0.95 lagen die Fehlstarts auf dinner_party bei 20,6 pro Stunde (110 Ereignisse), bei v2 dagegen bei 0,37 (2).

Datenaufbereitung, Ausschlussprüfung, Messung und Bericht funktionieren und bleiben.

## Ziel
Nur der Trainingsschritt wird ersetzt, durch das offizielle openWakeWord-Rezept (`openwakeword/train.py` im Upstream `dscripka/openWakeWord`, Version passend zu den Standard-Merkmalsmodellen v0.5.1). Alle Messungen laufen danach auf denselben Daten wie in Lauf 1.

## Vorgaben Training
- **Modell und Ablauf wie im Upstream:** PyTorch-DNN-Klassifikator (Upstream-Standard: `layer_size` 32–128, Blöcke laut `custom_model.yml`). Eingabe sind die 16 × 96 Embedding-Merkmale.
- **Negative:** volle ACAV100M-Features (liegen schon unter `/root/hey_homi/oww/quellen/`). Dazu kommen die eigenen deutschen Negative aus Lauf 1.
- **Gewichtung:** steigende Negativ-Gewichtung wie im Upstream (`max_negative_weight`). Die Auswahl des Checkpoints erfolgt über die Fehlauslösungen pro Stunde auf dem offiziellen Validierungsset (`target_false_positives_per_hour` wie im Upstream, z. B. 0.2), nicht über den Loss.
- **Schritte:** Größenordnung wie Upstream (`steps` ~50.000, bei Bedarf mehr), zuerst in einem Kurzlauf mit wenigen Schritten prüfen.
- **Rechnen:** PyTorch auf der CPU reicht. GPU nur nutzen, wenn sie ohne Systemänderung sofort geht.
- **Positiv- und Negativdaten:** dieselben Mengen wie in Lauf 1, also die vorhandenen Merkmale aus dem Schritt „features“ oder dieselbe Augmentierung. Den Upstream-Schritt mit der Piper-Generierung nicht ausführen.
- Wo du vom Upstream abweichst, das im Bericht kurz begründen.
- **Export:** nur ONNX (`hey_homi.onnx`), wie bisher mit `openwakeword.Model` auf einer WAV prüfen. TFLite ist nicht nötig.

## Vorgaben Messung und Bericht
- `abnahme_oww.py` bleibt inhaltlich gleich, damit Lauf 1, v2 und v5 vergleichbar bleiben. Einzige Änderung: Die Schwellenkurve reicht bis **0.99**, mit zusätzlichen Punkten 0.96, 0.97, 0.98 und 0.99.
- Die v2-/v5-Messwerte aus Lauf 1 dürfen wiederverwendet werden, wenn Daten und Programmstand der Messung identisch sind. Sonst neu messen.
- Der Bericht `oww/ABNAHME_oww_lauf2.md` enthält zusätzlich eine Zeile **„Lauf 1 @ 0.95“** zum Vergleich.
- **Abbruchkriterium**, vorab festgelegt und im Bericht automatisch ausgewertet: Eine Schwelle gilt als tablettauglich nur, wenn bei ihr gleichzeitig
  - die Fehlstarts auf dinner_party pro Stunde ≤ v2 @ 0.98 liegen **und**
  - die Treffer auf der alten Menge ≥ v2 @ 0.98 liegen.

  Der Bericht nennt die beste solche Schwelle oder schreibt klar „keine Schwelle erfüllt das Kriterium“.
- Der Platz für die Empfehlung (Claude) bleibt markiert.
- **Echte Tablet-Aufnahmen gibt es nicht:** Der Ordner `echt/roh` ist leer. Das gehört als Grenze in den Bericht, mit Verweis auf #64.

## Ablauf
- Lauf 2 als eigener Modus in `oww/oww_lauf.sh`, z. B. `--lauf2` und `--lauf2-kurz`, oder als eigenes Skript `oww/oww_lauf2.sh`. Fortsetzbar, mit `STATUS`, Log und Sperre wie gehabt.
- **Ausgabe:**
  - Hauptlauf: `oww/lauf2/` und `export_oww/lauf2/hey_homi.onnx`.
  - Kurzlauf: `oww/lauf2_kurz/`.
  - Lauf-1-Dateien nicht überschreiben.
- Das Skript muss den DiPCo-Pfad `/root/hey_homi/oww/quellen/dipco/Dipco/audio` als Standard nehmen; dort liegen dev/ und eval/.
- **Du hast keinen Zugriff auf WSL** (E_ACCESSDENIED in deiner Sandbox). Teste, was unter Windows geht, z. B. Syntaxprüfung und Unit-Tests mit synthetischen Eingaben. Kurzlauf und Hauptlauf startet Claude.
- Nenne am Ende die genauen Aufrufe für Kurzlauf und Hauptlauf sowie eine Dauer-Schätzung.

## Regeln
- Nur PC 1. Nichts an PC 2, Home Assistant oder den Tablets.
- Nichts committen; `homi/AGENTS.md` gilt.
- Vorhandene Dateien in `training/`, `v5/` und `export_v*` sowie die Lauf-1-Ergebnisse (`oww/ABNAHME_oww.md`, `export_oww/hey_homi.onnx`) nicht ändern.
- Downloads nur aus offiziellen Quellen: GitHub openWakeWord und PyPI (PyTorch-CPU-Index erlaubt).

## Fertig, wenn
- Code und Aufrufe stehen bereit, und die Windows-seitigen Tests sind grün.
- Am Ende steht eine Zusammenfassung „Umsetzung (Codex)“ mit:
  - Trainingsweg und Abweichungen vom Upstream
  - Aufrufen
  - Dauer-Schätzung
  - offenen und ungeprüften Punkten
