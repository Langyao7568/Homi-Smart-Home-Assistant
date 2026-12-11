# Abnahme „Hey Homi“ · Lauf 2

## Training

Der Trainingspfad von openWakeWord v0.6.0 verwendet einen PyTorch-DNN mit 32 Einheiten und einem zusätzlichen Block. Die 16 × 96 Embedding-Merkmale stammen aus den Standardmodellen v0.5.1. Die Adam-Lernrate folgt einer Aufwärm-, Halte- und Cosinusphase. Das Training berechnet die gewichtete binäre Kreuzentropie für schwierige Beispiele.
Die Portierung beschränkt sich auf die Klassifikation bereits berechneter Merkmale. Kleine Gruppen schwieriger Beispiele sammeln ihre Gradienten bis zum nächsten Optimierungsschritt. [Trainingscode](https://github.com/dscripka/openWakeWord/blob/v0.6.0/openwakeword/train.py) · [Konfiguration](https://github.com/dscripka/openWakeWord/blob/v0.6.0/examples/custom_model.yml)

Die Merkmalsaufbereitung aus Lauf 1 ersetzt die Piper-Generierung und bringt die deutschen Negativbeispiele ein. Die ACAV100M-Merkmale werden zyklisch aus der vorhandenen Datei gelesen, damit der Hauptlauf alle Fenster mit begrenztem Arbeitsspeicher nutzen kann.
Die Trainingsphasen umfassen 50000 + 5000 + 5000 Schritte mit 1024 ACAV100M-Negativen, 50 deutschen Negativen und 50 Positiven pro Batch. Das Negativgewicht steigt je Phase ab 1 auf die Obergrenzen 1500, 3000, 6000. Die nächste Obergrenze verdoppelt sich, wenn selbst die beste Rate der vorherigen Phase das Ziel verfehlt.

| WAV-Quelle | Vorhanden | Nach Prüfung | Verwendet | Merkmalsfenster |
|---|---:|---:|---:|---:|
| v5 positiv | 2722 | 2722 | 2722 | 8166 |
| v5 positiv fern | 2722 | 2600 | 2600 | 7800 |
| v5 negativ | 1486 | 1486 | 1486 | 4458 |
| v5 negativ Homi | 1489 | 1489 | 1489 | 4467 |
| Alte Rufe (train) | 7107 | 6867 | 6867 | 20601 |
| Alte harte Negative (train) | 7146 | 7026 | 7026 | 21078 |

Die Prüfung verglich 22672 Trainingskandidaten mit 9645 Test-WAVs. Nach der Filterung blieben 0 gemeinsame normalisierte Dateinamen, 0 gemeinsame Dateipfade und 0 gemeinsame zurückgehaltene Stimmen aus den Ruf-, Satz- und Qwen-Testdaten.
Ausgeschlossen wurden 0 Kandidaten mit gleichem Namen oder Pfad, 360 mit zurückgehaltener Stimme und 122 voraugmentierte v5-Fernclips mit Musik aus der v5-Testmenge.
Die verlangten Trainingsnegative und die Störspur homi_piper verwenden dieselbe synthetische Stimme. Die Störspur besteht aus getrennt zurückgehaltenen Satzpositionen.
Der Trainingspool enthält 230 MIT-Impulsantworten, 450 AudioSet-WAVs und 188 FMA-WAVs. Gemeinsame Dateien der Trainings- und Testpools (MIT, AudioSet, FMA) 0/0/0.
Die Zuordnung der Musik zu den voraugmentierten v5-Fernclips beruht auf dem Seed, der Dateireihenfolge und den WAV-Längen aus dem v5-Generator. Sie setzt denselben lokalen Augmentierungsbestand voraus.

60000 Trainingsschritte nutzten 5625000 von 5625000 verfügbaren ACAV100M-Merkmalsfenstern.

### Offizielles openWakeWord-Validierungsset

Die ausgewertete Menge umfasst 10.697 h und 481345 Merkmalsrahmen. Die Checkpoint-Auswahl wertet 481330 Fenster in Teilmengen aus. Sie zählt Fenster mit einem Score ab 0.50 und teilt die Zahl durch die tatsächliche Dauer. Das Ziel von höchstens 0.20 Fehlauslösungen pro Stunde wurde verfehlt.
Unter Checkpoints, die das Ziel erreichen, entscheidet der Recall auf den vorhandenen Trainingspositiven. Bei verfehltem Ziel entscheidet die geringste Fehlerrate. Der Export übernimmt einen einzelnen Checkpoint, damit die gemessene Rate diesem Modell zugeordnet bleibt.
Der exportierte Checkpoint aus Schritt 38815 erzielte 1.12 Fehlauslösungen pro Stunde (12 Fehlfenster) und 45.5% Recall auf den Trainingspositiven.

### Export

- Der ONNX-Export (Opset 13) lud mit `openwakeword.Model` und verarbeitete 30 WAV-Blöcke (höchster Score 0.0038).

## Gemeinsame Messergebnisse

Spurdauern dinner_party 320.09 min, homi_piper 8.69 min, nachrichten_qwen 11.50 min.
Fehlauslösungen pro Stunde beziehen sich auf die tatsächliche WAV-Dauer. Die Ereigniszahlen stehen in Klammern.

| Modell @ Schwelle | Treffer alt | Treffer Raster | Treffer trocken | Treffer TV | Ähnliche Sätze | Harte Negative alt | dinner_party Fehl/h (n) | homi_piper Fehl/h (n) | nachrichten_qwen Fehl/h (n) |
|---|---|---|---|---|---|---|---|---|---|
| v2 @ 0.98 | 84.9% (1001/1179) | 74.8% (5253/7020) | 95.4% (372/390) | 59.4% (1391/2340) | 18.8% (21/112) | 6.4% (60/942) | 0.37 (2) | 6.90 (1) | 0.00 (0) |
| v5 @ 0.99 | 77.5% (914/1179) | 93.3% (6549/7020) | 98.7% (385/390) | 86.8% (2032/2340) | 14.3% (16/112) | 5.6% (53/942) | 0.56 (3) | 0.00 (0) | 0.00 (0) |
| Lauf 1 @ 0.95 | 52.4% (618/1179) | 75.2% (5282/7020) | 85.4% (333/390) | 62.3% (1458/2340) | 8.0% (9/112) | 4.4% (41/942) | 20.62 (110) | 0.00 (0) | 0.00 (0) |

## Abbruchkriterium für den Tablet-Test

Eine Schwelle erfüllt das Kriterium, wenn ihre Rate auf dinner_party höchstens der Rate von v2 @ 0.98 entspricht und ihre Trefferzahl auf der alten Menge mindestens so hoch ist wie bei v2 @ 0.98.
v2 @ 0.98 erreichte 1001 von 1179 Treffern auf der alten Menge und 0.37 (2) Fehlauslösungen pro Stunde (Ereignisse) auf dinner_party.

Für Lauf 2 lautet das Ergebnis „keine Schwelle erfüllt das Kriterium“.

## openWakeWord-Schwellenkurve

| Schwelle | Treffer alt | Treffer Raster | Treffer trocken | Treffer TV | Ähnliche Sätze | Harte Negative alt | dinner_party Fehl/h (n) | homi_piper Fehl/h (n) | nachrichten_qwen Fehl/h (n) |
|---|---|---|---|---|---|---|---|---|---|
| 0.10 | 55.4% (653/1179) | 74.3% (5214/7020) | 94.4% (368/390) | 57.4% (1344/2340) | 6.2% (7/112) | 1.5% (14/942) | 1.87 (10) | 0.00 (0) | 0.00 (0) |
| 0.15 | 53.9% (635/1179) | 72.8% (5108/7020) | 94.1% (367/390) | 55.5% (1299/2340) | 5.4% (6/112) | 1.5% (14/942) | 1.50 (8) | 0.00 (0) | 0.00 (0) |
| 0.20 | 52.5% (619/1179) | 71.4% (5011/7020) | 93.8% (366/390) | 53.9% (1261/2340) | 4.5% (5/112) | 1.5% (14/942) | 1.50 (8) | 0.00 (0) | 0.00 (0) |
| 0.25 | 50.7% (598/1179) | 70.1% (4920/7020) | 93.1% (363/390) | 52.5% (1229/2340) | 4.5% (5/112) | 1.5% (14/942) | 1.50 (8) | 0.00 (0) | 0.00 (0) |
| 0.30 | 50.0% (590/1179) | 69.2% (4856/7020) | 92.8% (362/390) | 51.6% (1207/2340) | 4.5% (5/112) | 1.4% (13/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.35 | 49.7% (586/1179) | 68.3% (4792/7020) | 91.8% (358/390) | 50.8% (1189/2340) | 4.5% (5/112) | 1.2% (11/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.40 | 48.9% (577/1179) | 67.2% (4718/7020) | 91.5% (357/390) | 49.8% (1165/2340) | 4.5% (5/112) | 1.1% (10/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.45 | 48.3% (570/1179) | 66.2% (4648/7020) | 91.3% (356/390) | 48.9% (1145/2340) | 4.5% (5/112) | 1.0% (9/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.50 | 47.3% (558/1179) | 65.3% (4587/7020) | 91.3% (356/390) | 48.0% (1124/2340) | 4.5% (5/112) | 1.0% (9/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.55 | 46.6% (550/1179) | 64.3% (4514/7020) | 90.8% (354/390) | 47.0% (1100/2340) | 4.5% (5/112) | 0.8% (8/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.60 | 46.1% (543/1179) | 63.5% (4458/7020) | 89.7% (350/390) | 46.2% (1082/2340) | 4.5% (5/112) | 0.8% (8/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.65 | 45.3% (534/1179) | 62.7% (4399/7020) | 89.2% (348/390) | 45.5% (1064/2340) | 4.5% (5/112) | 0.8% (8/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.70 | 44.3% (522/1179) | 61.7% (4333/7020) | 87.7% (342/390) | 44.8% (1049/2340) | 4.5% (5/112) | 0.8% (8/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.75 | 43.4% (512/1179) | 60.7% (4261/7020) | 86.7% (338/390) | 44.1% (1031/2340) | 4.5% (5/112) | 0.8% (8/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.80 | 42.2% (498/1179) | 59.4% (4167/7020) | 85.4% (333/390) | 42.7% (999/2340) | 4.5% (5/112) | 0.8% (8/942) | 1.12 (6) | 0.00 (0) | 0.00 (0) |
| 0.85 | 40.5% (478/1179) | 57.4% (4027/7020) | 84.1% (328/390) | 40.9% (958/2340) | 4.5% (5/112) | 0.7% (7/942) | 0.94 (5) | 0.00 (0) | 0.00 (0) |
| 0.90 | 38.9% (459/1179) | 54.5% (3823/7020) | 81.8% (319/390) | 38.1% (891/2340) | 4.5% (5/112) | 0.5% (5/942) | 0.75 (4) | 0.00 (0) | 0.00 (0) |
| 0.95 | 35.5% (419/1179) | 48.4% (3396/7020) | 77.7% (303/390) | 32.8% (768/2340) | 2.7% (3/112) | 0.4% (4/942) | 0.19 (1) | 0.00 (0) | 0.00 (0) |
| 0.96 | 34.1% (402/1179) | 46.3% (3248/7020) | 75.9% (296/390) | 30.7% (718/2340) | 1.8% (2/112) | 0.4% (4/942) | 0.00 (0) | 0.00 (0) | 0.00 (0) |
| 0.97 | 31.6% (373/1179) | 43.2% (3033/7020) | 72.1% (281/390) | 27.9% (653/2340) | 1.8% (2/112) | 0.3% (3/942) | 0.00 (0) | 0.00 (0) | 0.00 (0) |
| 0.98 | 27.6% (325/1179) | 37.4% (2622/7020) | 66.7% (260/390) | 23.0% (539/2340) | 0.9% (1/112) | 0.1% (1/942) | 0.00 (0) | 0.00 (0) | 0.00 (0) |
| 0.99 | 18.7% (220/1179) | 20.2% (1416/7020) | 48.2% (188/390) | 9.6% (225/2340) | 0.9% (1/112) | 0.1% (1/942) | 0.00 (0) | 0.00 (0) | 0.00 (0) |

## Messverfahren und Grenzen

- Die alte Menge enthält einmalig mit festen Seeds augmentierte WAVs. Dafür kommen zurückgehaltene Raumimpulse und Hintergrunddateien zum Einsatz. Die neue Menge enthält trockene Rufe, 18 Rasterbedingungen und ähnliche Sätze. TV bezeichnet die Rasterbedingungen mit Fernseh-/Nachrichtensprache.
- Alle verglichenen Modelle bekommen dieselben Mono-PCM-Daten bei 16 kHz. Die Einzelclips haben je 0,5 s Stille am Anfang und Ende. Die Geräuschspuren laufen fortlaufend je Datei.
- microWakeWord verwendet fünf Prognosen pro gleitendem Mittel und 25 Schritte Cooldown bei 30 ms pro Schritt. openWakeWord verwendet 80-ms-Blöcke und zwei Sekunden Cooldown. Den letzten angebrochenen Block füllt openWakeWord mit Nullen auf.
- dinner_party verwendet das DiPCo-Rohmaterial (U1/CH1). Das offizielle openWakeWord-Validierungsset enthält ebenfalls DiPCo und beeinflusst die Checkpoint-Auswahl. Die Checkpoint-Auswahl und die Abnahme teilen damit die Datenquelle.
- Die Testclips sind synthetisch oder augmentiert und teilen Teile der Erzeugung mit dem Training. Echte Tablet-Aufnahmen fehlen. Der Ordner `echt/roh` ist leer (siehe #64).
- Die Zuordnung der Empfindlichkeitsstufen der App zu numerischen Schwellen bleibt unbestätigt.

## Empfehlung (Claude)

**Ergebnis: Lauf 2 ist nicht besser als v2. Kein Tablet-Test.** Das vorab festgelegte Kriterium erfüllt keine Schwelle.

- **Fehlstarts:** Lauf 2 hat sie im Griff. Ab 0.96 gibt es auf dinner_party null Ereignisse in 5,3 h; auch ähnliche Sätze und harte Negative lösen selten aus. Lauf 1 kam bei 0.95 noch auf 110.
- **Erkennung:** Dafür verfehlt Lauf 2 zu viele Rufe.
  - Bei 0.96, der ersten Schwelle auf v2-Niveau oder besser, trifft er auf der alten Menge 34 % (v2: 85 %), im Raster 46 % (v5: 93 %) und mit TV 31 % (v2: 59 %).
  - Selbst bei 0.10 bleibt er auf der alten Menge bei 55 %.
  - Damit wäre „Hey Homi“ am Tablet für die meisten Rufe taub.
- **Ursache, vermutlich:** Die Auswahl des Checkpoints hat das Ziel von 0,2 Fehlstarts pro Stunde nicht erreicht. Sie nahm deshalb den Stand mit den wenigsten Fehlstarts (Schritt 38815, nur 45 % Recall auf den Trainingspositiven). Die hohe Negativ-Gewichtung hat das Modell sehr vorsichtig gemacht.
- **Einschränkung zugunsten von Lauf 2:** Das Validierungsset der Checkpoint-Auswahl enthält DiPCo. Die dinner_party-Werte von Lauf 2 sind dadurch eher zu günstig.

**Zusammen mit Lauf 1:** Die beiden Läufe bilden die Pole. Lauf 1 erkennt gut und löst ständig aus; Lauf 2 löst kaum aus und erkennt schlecht. Mit den vorhandenen, rein synthetischen Daten ergab openWakeWord bei keiner Schwelle beides zugleich so gut wie v2. Ein dritter Lauf, zum Beispiel ein Checkpoint zwischen beiden Polen, wäre möglich, wurde aber vereinbarungsgemäß nicht gestartet.

**Empfehlung:**
- Bei microWakeWord bleiben.
- Statt weiterer synthetischer Läufe zuerst echte Aufnahmen vom Tablet sammeln (#64): gezielte Rufe und lange Leerlaufspuren aus der Wohnung. Sie sind die einzige Datenquelle, die den Fehlschlag von v5 im Echtbetrieb erklären und künftige Modelle ehrlich messen kann.
- **Nebenbefund:** Auf identischen Daten ist v2 auf der alten Menge besser als v5 (85 % gegen 78 %), bei gleichen Fehlstarts auf dinner_party (2 gegen 3 Ereignisse).

**vsWakeWord:** Siehe `../vsww/LIESMICH.md` (Recherche, ungetestet).
