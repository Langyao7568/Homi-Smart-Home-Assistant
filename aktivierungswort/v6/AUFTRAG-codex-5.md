# Auftrag 5 an Codex: Teil 3/4 nach Sprachabschnitten (VAD) schneiden

Bezug: AUFTRAG-codex-3.md und der MP4-Nachtrag (erledigt). Weiterhin: kein git, nichts committen, kein Klonen/Qwen. Whisper darf in Tests nicht laufen (mocken).

## Befund aus dem echten Schnitt (Claude, 10.12.)
Whisper-Wortzeitstempel über eine ganze Datei sind bei der Kette „Hey Homi, hey Homi, …“ unbrauchbar:
- sprecher_a `teil_03.ogg` (Teil 3): Whisper liefert nur 6 „hey Homie“ vor „mach“, verschoben um ~1,5 s; der Schnitt fand dadurch nur Zeilen 7–12. Silero-VAD (faster_whisper.vad, `min_silence_duration_ms=350, speech_pad_ms=60, threshold=0.5`) findet 13 Abschnitte: 0.5–1.3, 1.7–2.7, 3.7–4.5, 6.2–7.3, 8.8–9.6, 10.5–12.0 (= Zeilen 1–6), 13.5–15.6, 16.2–18.0, 18.4–19.2 + 19.6–22.7 (Zeile 9, durch Pause geteilt), 23.2–25.9, 26.2–27.9, 28.2–30.9 (Zeilen 7–12; am Ende evtl. Gemurmel).
- sprecher_b `teil_02.mp4` (Teil 3 + Teil 4 in einer Datei): Whisper-Wörter mit Länge 0 (mehrere „hey/Homie“ bei 12,8 s und 15,0 s). VAD: 6 kurze Abschnitte 1.2–12.9 (Zeilen 1–6), dann 14.9–17.2, 18.2–20.6, 21.2–24.0, 25.9–27.8 + 28.3–29.7, 30.6–32.4, 33.3–34.0 + 34.4–35.7 (Zeilen 7–12), dann Teil 4 ab 38.9 s in 10–11 Abschnitten (letzter Abschnitt 50.8–52.6 enthält evtl. „sei so lieb“ + „Heimweg“ zusammen). Whisper hört „Heu holen“ als „heulen“.
- sprecher_b `teil_01.mp4` (5 s) ist ein Fehlstart mit nur dem ersten Satz von Teil 1 (auch in `teil_03.mp4` enthalten) → darf weder Referenz noch doppelte Negative liefern; im Bericht als „Fehlstart/Doppel, nicht verwendet“ kennzeichnen.
- Die Teil-1/2-Zuordnung und die Referenzen funktionieren bereits.

## Änderung in `v6/schneide_aufnahme.py`
1. Für den Bereich von Teil 3 und Teil 4 (Datei bzw. Zeitbereich, den die bestehende Teilerkennung liefert): **VAD-Abschnitte** bilden (Parameter wie oben, als Konstanten). Abschnitte mit Lücke < 0,45 s, die zusammen zu einer Vorlesezeile gehören, dürfen zusammengefasst werden (Zeile 9/10/12 oben).
2. **Whisper je Abschnitt** (Abschnitt ±0,3 s, eigener kurzer Lauf mit `word_timestamps=True`, Prompt mit dem erwarteten Vorlesetext des Teils erlaubt) → Text und Wortzeiten innerhalb des Abschnitts; Cache-Schlüssel: Datei-sha256 + Abschnittsgrenzen.
3. **Zuordnung Abschnitt → Zeile** in Vorlesereihenfolge (Dynamische Programmierung/Sequenzabgleich auf Text-Ähnlichkeit, wie `_zuordnen`), robust gegen: geteilte Zeilen, Wiederholungen (letzter Versuch zählt), Gemurmel am Ende (verwerfen, im Bericht nennen), zwei Teil-4-Einträge in einem Abschnitt (dann über die Wortzeiten des Abschnitts trennen), Hörfehler („heulen“ ↔ „Heu holen“, „Homie“ ↔ „Homi“, „Heimweh“ ↔ „Heimweg“) – Ähnlichkeit auf Lautebene (norm + difflib), Schwelle so, dass „Hey Romy“ nie als Ruf zählt.
4. **Ruf-Clip:** Zeilen 1–6 = ganzer Abschnitt (±0,15 s, nicht über Nachbarabschnitt hinaus). Zeilen 7–12 = Anfang des Abschnitts bis Ende des Homi-Worts aus der abschnittsweisen Wortzeit + 0,15 s; ist diese Wortzeit unplausibel (Länge 0, Homi-Ende > 1,8 s nach Abschnittsanfang), dann Ende = erste Pause > 120 ms im Energieverlauf zwischen 0,5 und 1,8 s nach Abschnittsanfang; im Bericht vermerken, welche Methode.
5. Ruf-Clips 0,4–2,0 s; Teil-4-Clips 0,3–2,5 s; außerhalb → Warnung.
6. Fehlstart-Erkennung: Datei, deren Text vollständig (≥ 90 %) in einer anderen Datei desselben Sprechers vorkommt und kürzer ist → nicht verwenden, Bericht.
7. Bericht je Zeile: Abschnittsgrenzen (Quellzeit), Whisper-Text des Abschnitts, Ähnlichkeit, Schnittmethode.

## Tests (nur tmp_path, Whisper/VAD gemockt)
- Abschnittsfolgen nach den beiden Befunden oben nachbauen (Zeitgrenzen wie angegeben, Texte inkl. Hörfehler): alle 12 Zeilen und 10 Teil-4-Einträge gefunden, Zeile 9 aus zwei Abschnitten, Gemurmel verworfen, zusammengefasster Teil-4-Abschnitt getrennt, „Hey Romy“ nie Ruf.
- Homi-Ende-Rückfall über Energiepause mit synthetischem Signal.
- Fehlstart-Erkennung.
- Alle bisherigen Tests bleiben grün (`F:\whisper-mess\.venv-dienst\Scripts\python.exe -m pytest aktivierungswort/v6 -q -p no:cacheprovider`, Umgebung laut LIESMICH).

## Fertig, wenn
Tests grün, kurze Zusammenfassung. Nicht auf die echten Aufnahmen laufen lassen – das macht Claude.
