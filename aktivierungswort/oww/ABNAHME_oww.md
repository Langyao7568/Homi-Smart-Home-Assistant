# Abnahme „Hey Homi“

## Training

Ein kleiner Klassifikator lernt auf den 16 × 96 Merkmalen der Standardmodelle von openWakeWord. So lassen sich die vorhandenen deutschen WAVs wiederverwenden. Der Export enthält den Klassifikator für die gemeinsame Vorverarbeitung in openWakeWord.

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

6000 Trainingsschritte nutzten 768000 von 5625000 offiziellen ACAV100M-Merkmalsfenstern.

### Offizielles openWakeWord-Validierungsset

Nach dem Training wurden 10.697 h (481330 Fenster) ausgewertet. Das offizielle Set enthält DiPCo. Die Auswertung dient als zusätzliche Diagnose nach dem Training. Die Schwellwertwahl für die Abnahme verwendet die gemeinsamen WAVs.

| Schwellwert | Ereignisse | Fehl/h |
|---:|---:|---:|
| 0.10 | 11657 | 1089.79 |
| 0.30 | 7541 | 704.99 |
| 0.50 | 5021 | 469.40 |
| 0.70 | 2824 | 264.01 |
| 0.90 | 618 | 57.78 |
| 0.95 | 177 | 16.55 |

### Export

- ONNX lud mit `openwakeword.Model` und verarbeitete 30 WAV-Blöcke (höchster Score 0.8102).
- Für TFLite fehlt eine erfolgreiche Export- und WAV-Prüfung. Das Log enthält den Befund.

## Gemeinsame Messergebnisse

Spurdauern dinner_party 320.09 min, homi_piper 8.69 min, nachrichten_qwen 11.50 min.
Fehlauslösungen pro Stunde beziehen sich auf die tatsächliche WAV-Dauer. Die Ereigniszahlen stehen in Klammern.

| Modell @ Schwelle | Treffer alt | Treffer Raster | Treffer trocken | Treffer TV | Ähnliche Sätze | Harte Negative alt | dinner_party Fehl/h (n) | homi_piper Fehl/h (n) | nachrichten_qwen Fehl/h (n) |
|---|---|---|---|---|---|---|---|---|---|
| v2 @ 0.98 | 84.9% (1001/1179) | 74.8% (5253/7020) | 95.4% (372/390) | 59.4% (1391/2340) | 18.8% (21/112) | 6.4% (60/942) | 0.37 (2) | 6.90 (1) | 0.00 (0) |
| v5 @ 0.99 | 77.5% (914/1179) | 93.3% (6549/7020) | 98.7% (385/390) | 86.8% (2032/2340) | 14.3% (16/112) | 5.6% (53/942) | 0.56 (3) | 0.00 (0) | 0.00 (0) |

Keine getestete openWakeWord-Schwelle erreicht auf dinner_party die Rate von v2 @ 0.98. Die Kurve zeigt alle gemessenen Kandidaten.

## openWakeWord-Schwellenkurve

| Schwelle | Treffer alt | Treffer Raster | Treffer trocken | Treffer TV | Ähnliche Sätze | Harte Negative alt | dinner_party Fehl/h (n) | homi_piper Fehl/h (n) | nachrichten_qwen Fehl/h (n) |
|---|---|---|---|---|---|---|---|---|---|
| 0.10 | 99.7% (1176/1179) | 99.7% (6998/7020) | 100.0% (390/390) | 99.1% (2318/2340) | 76.8% (86/112) | 76.4% (720/942) | 1207.17 (6440) | 207.02 (30) | 130.39 (25) |
| 0.15 | 99.5% (1173/1179) | 99.4% (6981/7020) | 100.0% (390/390) | 98.5% (2304/2340) | 69.6% (78/112) | 72.7% (685/942) | 1078.96 (5756) | 151.82 (22) | 73.02 (14) |
| 0.20 | 99.1% (1168/1179) | 99.4% (6975/7020) | 100.0% (390/390) | 98.2% (2298/2340) | 63.4% (71/112) | 68.9% (649/942) | 975.67 (5205) | 124.21 (18) | 52.16 (10) |
| 0.25 | 98.7% (1164/1179) | 99.2% (6961/7020) | 100.0% (390/390) | 97.6% (2285/2340) | 58.0% (65/112) | 64.6% (609/942) | 890.76 (4752) | 110.41 (16) | 36.51 (7) |
| 0.30 | 98.4% (1160/1179) | 98.9% (6944/7020) | 100.0% (390/390) | 97.0% (2270/2340) | 54.5% (61/112) | 60.8% (573/942) | 810.34 (4323) | 82.81 (12) | 31.29 (6) |
| 0.35 | 98.0% (1156/1179) | 98.7% (6930/7020) | 100.0% (390/390) | 96.6% (2260/2340) | 50.9% (57/112) | 56.8% (535/942) | 737.80 (3936) | 62.11 (9) | 31.29 (6) |
| 0.40 | 97.2% (1146/1179) | 98.5% (6914/7020) | 100.0% (390/390) | 96.1% (2249/2340) | 47.3% (53/112) | 53.2% (501/942) | 674.07 (3596) | 62.11 (9) | 26.08 (5) |
| 0.45 | 96.6% (1139/1179) | 98.3% (6901/7020) | 100.0% (390/390) | 95.6% (2238/2340) | 44.6% (50/112) | 49.8% (469/942) | 615.02 (3281) | 55.21 (8) | 20.86 (4) |
| 0.50 | 96.0% (1132/1179) | 98.0% (6877/7020) | 100.0% (390/390) | 94.9% (2221/2340) | 43.8% (49/112) | 47.0% (443/942) | 563.28 (3005) | 48.31 (7) | 10.43 (2) |
| 0.55 | 95.1% (1121/1179) | 97.5% (6845/7020) | 99.5% (388/390) | 94.0% (2199/2340) | 37.5% (42/112) | 43.2% (407/942) | 489.43 (2611) | 41.40 (6) | 10.43 (2) |
| 0.60 | 94.1% (1109/1179) | 97.1% (6817/7020) | 99.2% (387/390) | 93.0% (2176/2340) | 35.7% (40/112) | 39.1% (368/942) | 428.13 (2284) | 34.50 (5) | 10.43 (2) |
| 0.65 | 93.4% (1101/1179) | 96.7% (6787/7020) | 99.0% (386/390) | 91.9% (2151/2340) | 30.4% (34/112) | 35.7% (336/942) | 368.52 (1966) | 34.50 (5) | 10.43 (2) |
| 0.70 | 92.1% (1086/1179) | 96.1% (6747/7020) | 99.0% (386/390) | 90.5% (2118/2340) | 28.6% (32/112) | 32.3% (304/942) | 311.92 (1664) | 27.60 (4) | 10.43 (2) |
| 0.75 | 90.0% (1061/1179) | 95.4% (6694/7020) | 97.9% (382/390) | 88.9% (2081/2340) | 26.8% (30/112) | 27.1% (255/942) | 249.68 (1332) | 27.60 (4) | 5.22 (1) |
| 0.80 | 86.3% (1017/1179) | 94.2% (6615/7020) | 97.9% (382/390) | 86.8% (2030/2340) | 24.1% (27/112) | 22.8% (215/942) | 190.45 (1016) | 0.00 (0) | 5.22 (1) |
| 0.85 | 81.5% (961/1179) | 91.9% (6453/7020) | 96.9% (378/390) | 82.9% (1940/2340) | 15.2% (17/112) | 17.3% (163/942) | 131.59 (702) | 0.00 (0) | 0.00 (0) |
| 0.90 | 71.5% (843/1179) | 87.5% (6141/7020) | 93.8% (366/390) | 76.5% (1789/2340) | 13.4% (15/112) | 11.3% (106/942) | 71.98 (384) | 0.00 (0) | 0.00 (0) |
| 0.95 | 52.4% (618/1179) | 75.2% (5282/7020) | 85.4% (333/390) | 62.3% (1458/2340) | 8.0% (9/112) | 4.4% (41/942) | 20.62 (110) | 0.00 (0) | 0.00 (0) |

## Messverfahren und Grenzen

- Die alte Menge enthält einmalig mit festen Seeds augmentierte WAVs. Dafür kommen zurückgehaltene Raumimpulse und Hintergrunddateien zum Einsatz. Die neue Menge enthält trockene Rufe, 18 Rasterbedingungen und ähnliche Sätze. TV bezeichnet die Rasterbedingungen mit Fernseh-/Nachrichtensprache.
- Alle drei Modelle bekommen dieselben Mono-PCM-Daten bei 16 kHz. Die Einzelclips haben je 0,5 s Stille am Anfang und Ende. Die Geräuschspuren laufen fortlaufend je Datei.
- microWakeWord verwendet fünf Prognosen pro gleitendem Mittel und 25 Schritte Cooldown bei 30 ms pro Schritt. openWakeWord verwendet 80-ms-Blöcke und zwei Sekunden Cooldown. Den letzten angebrochenen Block füllt openWakeWord mit Nullen auf.
- dinner_party wird aus dem DiPCo-Rohmaterial (U1/CH1) für alle Modelle neu berechnet. Die ältere Abnahme bezog ihre Werte aus vorbereiteten microWakeWord-Features. [Datenquelle der mWW-Features](https://huggingface.co/datasets/kahrendt/microwakeword)
- Die Testclips sind synthetisch oder augmentiert. Echte Tablet-Aufnahmen fehlen. Die Testmengen teilen Teile der Erzeugung mit dem Training. Die Laborabnahme von v5 hat die Fehlauslösungen im Echtbetrieb nicht vorhergesagt.
- Die openWakeWord-Validierungsfeatures enthalten DiPCo. Sie dienen nur zur Diagnose nach dem Training. Die hier ausgewiesene Abnahme verwendet die gemeinsamen Roh-WAVs. [openWakeWord-Validierungsdaten](https://huggingface.co/datasets/davidscripka/openwakeword_features)
- Die Zuordnung der Empfindlichkeitsstufen der App zu numerischen Schwellen bleibt unbestätigt.

## Empfehlung (Claude)

**Dieses openWakeWord-Modell (Lauf 1) nicht am Tablet testen.** Es erkennt gut, löst aber viel zu oft aus.

- Bei Schwelle 0.95 trifft es noch 75 % im Raster (v5: 93 %). Gleichzeitig hat es auf dinner_party **20,6 Fehlstarts pro Stunde (110 in 5,3 h)**. v2 hat dort 0,37 (2), v5 0,56 (3).
- Bei 0.80, mit Treffern etwa wie v5, sind es 190 pro Stunde. Das offizielle Validierungsset zeigt dasselbe Bild (16,6 pro Stunde bei 0.95).
- Am Tablet wäre das ein Fehlstart alle paar Minuten. Die Fehlstarts in der leeren Wohnung (#53) würden damit schlimmer, nicht besser.
- Keine Schwelle bis 0.95 erreicht v2 auf dinner_party. Werte darüber wurden nicht gemessen; bei 0.95 fällt aber die Trefferquote schon unter v2.

**Warum, und was das bedeutet:** Das Ergebnis sagt wenig über openWakeWord selbst. Es zeigt vor allem, dass dieser Trainingsweg zu schwach ist.
- Lauf 1 hat einen kleinen scikit-learn-Klassifikator trainiert: eine verdeckte Schicht mit 64 Einheiten, 6000 Schritte, rund 13 Sekunden Training.
- Dabei wurden nur 14 % der ACAV100M-Negativfenster gesehen, ohne die im Upstream-Rezept übliche, steigende Gewichtung der Negative.
- Das offizielle Rezept (`openwakeword/train.py`) trainiert ein größeres PyTorch-Netz über Zehntausende Schritte. Es steuert die Fehlauslösungen gezielt über das Validierungsset.
- Ob openWakeWord für „Hey Homi“ besser ist als v2/v5, ist damit **offen, nicht widerlegt**.

**Nebenbefund zu v2 und v5:** Auf identischen PCM-Daten ist v5 auf der neuen Menge klar besser: Raster 93,3 % gegen 74,8 %, TV 86,8 % gegen 59,4 %. Auf der alten Menge ist v5 aber schwächer: 77,5 % gegen 84,9 %. Auf dinner_party liegen beide fast gleich auf (3 gegen 2 Ereignisse). Das passt zum Echtbetrieb: Die neue Testmenge bevorzugt v5, weil sie aus derselben Erzeugung stammt.

**Vorschlag:** Ein zweiter Lauf nach dem offiziellen openWakeWord-Rezept: PyTorch-Netz, volle ACAV100M-Negative mit steigender Gewichtung, Auswahl über die Fehlauslösungen auf dem Validierungsset, Schwellenkurve bis 0.99. Daten, Ausschlussprüfung und Messung bleiben gleich. Der Aufwand liegt bei einigen Stunden Rechenzeit auf PC 1.

**vsWakeWord (nur Recherche):** Siehe `../vsww/LIESMICH.md`.
- Eine Weckphrase lässt sich dort als Lautfolge in einer JSON festlegen; ein Entwurf liegt als `../vsww/hey_homi.json` bereit.
- Die App braucht dazu aber ein passendes `.onnx`, und für eigene Wörter gibt es keinen öffentlichen Trainer.
- Ob ein englisches Modell „Homi“ erkennt, ist ungetestet.
