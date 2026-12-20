# Auftrag Codex v7-2: Schnitt verwirft zu viele echte Rufe

Der echte Schnitt (`v7/schnitt.log`, `v7/SCHNITT_v7.md`) hat 33 Abschnitte verworfen, fast alle mit
„kein eindeutiger Ruf“ und erkanntem Text `hey …` (1,2–1,8 s) oder `hey … <bekannter Befehl>`.
Das sind echte „Hey Homi“-Rufe, bei denen Whisper das Wort „Homi“ nur unsicher erkennt. Genau diese
Aussprache überhört v6 – wir dürfen sie nicht wegwerfen. Bei sprecher_b blieben dadurch nur 3 von 10 Testrufen.

## Ändern in `v7/schneide_v7.py` (+ Tests)
1. **Rufe-Dateien (`art: rufe`):** Die Sprecher haben nur „Hey Homi“ gesagt. Ein Abschnitt von 0,7–2,2 s, dessen
   erstes erkanntes Wort `hey`/`ey`/`hei`/`hallo` ist oder dessen Text nur aus unsicheren Wörtern (`…`) besteht,
   gilt als Ruf. Ende des Positivclips: Ende des letzten Sprachframes im Abschnitt (VAD/Energie) + Rand wie bisher,
   nicht das Wort-Ende eines unsicheren Whisper-Worts. Weiter verwerfen: Abschnitte ohne Sprache, kürzer als 0,7 s
   oder länger als 2,2 s ohne Aufteilung, sowie reine „hoi“ ohne „hey“ (gelten als abgebrochene Rufe; im Bericht
   als `verworfen` mit Grund lassen).
2. **Befehl-Dateien (`art: befehl`):** Der Text ist bekannt (`befehle` in `zuordnung.json`, gleiche Reihenfolge).
   Abschnitte per Sequenz-Abgleich (z. B. `difflib`) den 10 Befehlen zuordnen, auch wenn „Homi“ unsicher erkannt
   ist. Beginnt der Abschnitt mit `hey`/`ey` (auch nach `…`), ist der Teil vor dem ersten sicher erkannten
   Befehlswort der Ruf. Liegt kein sicheres Befehlswort vor, die Grenze per Pause/Energieminimum nach ~0,6–1,2 s
   bestimmen. Abschnitte, die laut Abgleich zwei Befehle enthalten (z. B. 6,4 s „… wärmer hey homie gute nacht“),
   an der Pause dazwischen teilen. Abschnitte ganz ohne `hey` bleiben „Befehl ohne Ruf“ → nur Negativ.
3. Im Negativ (Befehlsteil) darf kein „Homi“ stecken: der Befehlsteil beginnt frühestens am ersten Befehlswort.
4. Bericht: zusätzlich eine Spalte „Regel“ (sicher / unsicheres Homi / Befehlsabgleich / geteilt), damit ich
   gezielt die unsicheren Fälle anhören kann. Hörprobe: je Sprecher zusätzlich 3 Clips aus „unsicheres Homi“.
5. Cache weiterverwenden (kein erneuter Whisper-Lauf für unveränderte Abschnitte, wo möglich).

## Fertig, wenn
- Tests für die neuen Regeln (synthetisch, ohne Whisper) grün; alle v6/v7-Tests grün.
- `python v7/schneide_v7.py --trocken` läuft. Den echten Schnitt startet Claude.
- Nichts committen, nichts auf PC 2/HA/Tablet.
