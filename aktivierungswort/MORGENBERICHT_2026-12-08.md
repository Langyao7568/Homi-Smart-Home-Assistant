# Hey Homi – Nachttraining, Bericht 2026-12-08

Das Training ist **fertig**. Es lief auf PC 1 (WSL Ubuntu-homi), nur mit dem Prozessor und nur mit künstlichen Stimmen.
PC 2, HA und das Tablet wurden nicht angefasst.
Ich habe nach v4 aufgehört, weil zwei Läufe hintereinander (v3, v4) keine Verbesserung gebracht haben.

## Alle Versionen (gleiche Testdaten)

Testdaten:
- 1179 Sprachproben mit „Hey Homi“: erste Proben 375, LibriTTS 724, Thorsten 80
- 942 ähnlich klingende Sätze („Hey Home“, „Hey Romi“ …)
- 5,3 h Umgebungsgeräusche

| Version | Cutoff | Erkennung gesamt | erste Proben (dt.) | Thorsten (dt.) | ähnliche Sätze lösen aus | Fehlalarme/h |
|---|---|---|---|---|---|---|
| v1 (alt, PC 2) | 0.97 | 66.8 % | 88.0 % | 37.5 % | 4.9 % | 0.37 |
| **v2** | **0.98** | **90.5 %** | **90.1 %** | **82.5 %** | **6.2 %** | **0.19** |
| v2 | 0.97 | 92.3 % | 91.7 % | 88.8 % | 6.8 % | 0.56 |
| v3 (stärker auf Negative) | 0.90 | 89.6 % | 85.6 % | 73.8 % | 6.4 % | 0.00 |
| v4 (Negative + Feinschliff) | 0.90 | 88.4 % | 85.1 % | 80.0 % | 5.8 % | 0.00 |
| v4 | 0.97 | 82.0 % | 77.6 % | 70.0 % | 3.3 % | 0.00 |

Was die Werte bedeuten:
- **Erkennung:** Anteil der „Hey Homi“-Proben, bei denen Homi aufwacht.
- **Fehlalarme/h:** wie oft Homi pro Stunde Hintergrundgeräusch fälschlich aufwacht.

## Empfehlung

Aufs Tablet soll **v2 mit Cutoff 0.98**:
- Homi erkennt etwa 9 von 10 Rufen.
- Es gibt etwa 1 Fehlalarm in 5 Stunden.

Warum nicht v3 oder v4:
- Beide haben weniger Fehlalarme.
- Sie erkennen aber die deutschen Stimmen schlechter, besonders die ersten Proben, die deiner echten Aussprache am nächsten kommen.

Wenn Homi im Alltag zu oft nicht reagiert, setze den Cutoff auf 0.97. Das gibt mehr Erkennung, aber auch etwas mehr Fehlalarme.

Upload-fertig liegen hier:
- Datei: `homi\aktivierungswort\empfehlung_tablet\` mit `hey_homi.tflite` und `hey_homi.json` (cutoff 0.98)
- Hochladen über `:2324`

Die Originale bleiben unverändert in `export_v2`, `export_v3` und `export_v4`.

## Schwachstelle

Die meisten falschen Auslöser kommen von ähnlich klingenden Rufen: „Hey Home“, „Hey Hoomie“, „Hey Romi“, je etwa 20–40 %.

Ein weiterer Lauf mit denselben Daten hilft nicht. Besser wäre:
- echte Aufnahmen deiner Stimme
- mehr gezielte Fast-Treffer als Negativbeispiele

## Aufräumen (nur mit deinem OK)

- PC 2: Export-Kopie `C:\Homi\wsl-export\ubuntu-homi.tar` (56,9 GB) kann weg, sobald v2 läuft.
- PC 2: Ubuntu-24.04 ist gestoppt, nichts gelöscht. Der Task „Homi Weckwort Nachtraining“ ist deaktiviert.

Details:
- WSL `/root/hey_homi/vergleich_bis_v4.md`
- WSL `/root/hey_homi/analyse_neg_bis_v4.txt`
