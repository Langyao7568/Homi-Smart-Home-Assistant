# Auftrag v8, Runde 2: Abbruch bei der Trennprüfung beheben

## Befund
Der echte Lauf am 19.12. um 10:20 hat das Mining vollständig durchlaufen, in etwa 20 Minuten. In `v8/training_v8.log` steht danach diese Meldung:

```
v8-Datenprüfung fehlgeschlagen: SHA-256-Überschneidung hart_v7 mit dinner_party_eval [0]
```

Die harten Clips stammen nachweislich nur aus Trainings-Mmaps. Vermutlich ist der Treffer kein echtes Datenleck, sondern entartete Ausschnitte: Stille oder konstante Merkmalszeilen, auch mit Nullauffüllung bei kurzen Spuren. Solche Ausschnitte sind in der Trainingsquelle und in der dinner_party_eval-Spur zufällig bytegleich. Gefunden wurden über 900.000 Fenster ≥ 0.5, viele davon in `features/negative` und `v7s/features/negative`.

## Aufgaben
1. **Funde zwischenspeichern.** Das Mining sichert die Fundliste (Fund-Tupel und Statistik) unter `$ARBEIT/v8s/mining_funde.json`. Ein erneuter Start mit denselben Quellen und demselben v7-Modell überspringt den 20-Minuten-Scan. Die Gültigkeit prüft ein Schlüssel aus dem SHA-256 des v7-TFLite und den Quellpfaden mit ihrer Länge.
2. **Diagnose statt nacktem Abbruch.** Bei einer Überschneidung nennt die Meldung für die ersten 10 betroffenen Clips: Index, Quelle, Spur, Ende, Wert, die Anzahl verschiedener Merkmalszeilen, die Standardabweichung, den Anteil Nullauffüllung und die Position in der dinner_party_eval-Spur. Die Meldung geht auch nach `v8/MINING_v7.md`.
3. **Entartete Clips ausschließen.** Clips mit sehr wenig Information werden vor dem Speichern verworfen, etwa mit weniger als 20 verschiedenen Zeilen oder mehr als 50 % Auffüllung. Die Schwelle legst du begründet fest. Anschließend wird bis zum Limit von 20000 aus den nächstbesten Funden aufgefüllt. `MINING_v7.md` zählt die verworfenen Clips je Quelle.
   Die Trennprüfung gegen dinner_party_eval bleibt hart: Überschneidet sich danach noch ein informativer Clip, bricht der Lauf ab.
4. **Quellen ausgewogen halten.** Höchstens 50 % der 20000 Clips dürfen aus `features/negative` und `v7s/features/negative` zusammen kommen. Diese Mengen stecken schon gewichtet im Training. Wichtig sind Gespräch, Sprache und Geräusche, also `speech`, `dinner_party` und `no_speech`. Der Anteil ist per Umgebungsvariable einstellbar.
5. **Tests** für Cache-Treffer und Cache-Ungültigkeit, für das Verwerfen entarteter Clips mit Nachfüllen, für die Quellenobergrenze und für die Diagnosemeldung.

## Vorgaben
- Kein Training, kein Mining, keine langen WSL-Läufe. Den echten Lauf startet Claude.
- Der Starter muss nach dem Abbruch sauber neu starten können. Prüfe, ob von 10:20 Reste in `/root/hey_homi/v8s` oder `trained_models/hey_homi_v8` den Start blockieren würden, falls dein Zugriff das zulässt. Sonst beschreibe es.
- Nichts aufs Tablet, nichts in Home Assistant, nichts committen.

## Fertig, wenn
- `PYTHONPATH=F:/whisper-mess/.venv-dienst/Lib/site-packages F:/whisper-mess/.venv/Scripts/python.exe -m pytest v8 v7 v6 -q -p no:cacheprovider` grün ist.
- `bash -n` für alle geänderten `.sh` fehlerfrei ist.
- Du kurz meldest, welche Schwellen du gewählt hast und warum.
