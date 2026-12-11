# Auftrag 6 an Codex: drei Korrekturen am VAD-Schnitt (nach echtem Lauf)

Weiterhin: kein git, nichts committen, kein Klonen, Tests nur mit tmp_path und gemocktem Whisper/VAD. Nicht auf echte Aufnahmen laufen lassen.

Befund echter Lauf (Berichte unter v6/daten_v6/<sprecher>/echt/BERICHT_schnitt.md, dort nur lesen):

1. **Positionelle Zuordnung.** Fünf Abschnitte blieben unzugeordnet, weil Whisper sich verhört hat, obwohl sie in der Vorlesereihenfolge eindeutig zwischen zugeordneten Zeilen liegen:
   - sprecher_a Teil 4: Abschnitt „Sei so lieb, heim will!“ (12.42–14.39 s) nach Zeile 8 → Zeilen 9+10 (ein Abschnitt, über Wortzeiten trennen wie schon bei sprecher_b).
   - sprecher_b Teil 3: zwei Abschnitte „Herr Homies setzt Batterien aus.“ + „Auf die Einkaufsliste.“ zwischen Zeile 9 und 11 → Zeile 10.
   - sprecher_b Teil 4: „Ok, Commit!“ zwischen 3 und 5 → Zeile 4; „Heu heulen?“ zwischen 5 und 7 → Zeile 6.
   Regel: Liegen zwischen zwei zugeordneten Zeilen genau so viele Lücken-Zeilen, wie unzugeordnete Abschnitte(-gruppen) dazwischen passen (geteilte Zeilen erlaubt: aufeinanderfolgende Abschnitte mit Lücke < 0,8 s bilden eine Gruppe), dann positionell zuordnen, sofern die Textähnlichkeit ≥ 0,35 ist (Lautebene) und – für Teil-3-Zeilen – der Abschnitt mit einem Anrufwort-ähnlichen Wort beginnt (hey/he/hei/herr/hä …, Regex ANRUF erweitern um „herr“ nur für diese Prüfung, nicht global). Schnittmethode im Bericht: „positionell (Text unsicher)“ und eine Warnung. Gemurmel am Ende eines Teils (nach der letzten Zeile) wird weiterhin verworfen.
2. **Ruf-Ende bei Befehlszeilen (7–12).** Clip sprecher_b_ruf_09 enthält den Anfang des Folgeworts („Herr Homist“ ← „Hey Homi stellt“). Ende = Homi-Wortende + min(0,15 s, halbe Lücke bis zum Start des nächsten Worts); liegt das nächste Wort näher als 40 ms, Ende = Homi-Wortende + 0,02 s. Gilt nur für den Schnitt nach Homi-Wortzeit.
3. **Fehlstart-Erkennung unscharf.** sprecher_b `teil_01.mp4` (5 s, Whisper: „Gersten Abend habe ich noch lange am Schreibtisch gegessen.“) ist ein Fehlstart des ersten Satzes von `teil_03.mp4` („Gestern Abend habe ich noch lange am Schreibtisch gesessen.“), wurde aber nicht erkannt (Trefferquote 77,8 %). Regel: kürzere Datei (< 15 s), deren normalisierter Text mit einem gleich langen Wortfenster einer anderen Datei desselben Sprechers eine difflib-Ähnlichkeit ≥ 0,75 hat → Fehlstart, nicht verwenden (keine Negative, keine Referenz), im Bericht in der Quelltabelle als „Fehlstart (Doppel von <datei>), nicht verwendet“.

Tests (neu, gemockt) für alle drei Punkte mit genau diesen Texten/Zeiten; alle bisherigen Tests grün (`F:\whisper-mess\.venv-dienst\Scripts\python.exe -m pytest aktivierungswort/v6 -q -p no:cacheprovider`, Umgebung laut LIESMICH). Kurze Zusammenfassung.
