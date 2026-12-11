# vsWakeWord: „Hey Homi“ ohne Training? (Issue #65, nur Recherche)

**Kurz:** Ein Weg ohne Training ist **nicht dokumentiert, aber plausibel**. `hey_homi.json` ist ein ungetesteter Vorschlag; nichts ist hochgeladen.

## Was belegt ist
Quelle: Projekt `jxlarrea/voice-satellite-card-integration`, Dateien `src/wake-word/vww/ctc-decoder.js`, `manifest-cache.js`, `models.js`, Modelle unter `custom_components/voice_satellite/models/vswakeword/`; dazu kiosksatellite.com/docs/custom-wake-words. Gelesen am 10.12.2026.

- **Was das Modell tut.** vsWakeWord im Format `vs-wake-word-ctc-v1` ist ein Phonem-Erkenner (CTC). Das `.onnx` liefert für jedes Zeitfenster Wahrscheinlichkeiten über 52 Lautzeichen, eine IPA-ähnliche Liste. Ein allgemeiner Decoder vergleicht die erkannte Lautfolge per Editierdistanz mit den Folgen in `wake_word_targets` aus der JSON. **Die Phrase steht also in der JSON, nicht im Code.**
- **Was die App verlangt.** Kiosk Satellite braucht `name.json` **und** `name.onnx`. Beim Import muss die JSON lesbar sein und das Modell laden.
- **Einzelnes Modell je Weckwort.** Jedes mitgelieferte Weckwort hat ein eigenes `.onnx` (ok_nabu, hey_jarvis, hey_luna, …). Ob die Gewichte gleich sind oder je Wort trainiert, ist **nicht dokumentiert**.
- **Lautzeichen.** Es gibt keine Betonungszeichen. Ein Doppellaut wird aus zwei Zeichen zusammengesetzt; im Englischen „ei“ etwa als `e` + `ɪ`. Lange Vokale werden mit `ː` markiert.
- **Sprache und Training.** Die Beispiele sind nur englisch, und die Trainingssprache ist nicht genannt. Ein öffentlicher Trainer für vsWakeWord fehlt.
- **Lizenz.** Die Manifeste stehen unter AGPL-3.0; die Lizenz der `.onnx`-Dateien ist nicht angegeben.

## Vorschlag `hey_homi.json`
- Die Felder für Merkmale, Eingang und Ausgang sind 1:1 aus `hey_jarvis.json` übernommen. Die Datei passt also nur zu einem `.onnx` dieser Bauart: Eingang [1,128,40], Ausgang [1,64,52].
- **Vier Lautfolgen** für deutsches „Hey Homi“:
  - `h ɛ ɪ _ h o ː m i`
  - `h e ɪ _ h o ː m i`
  - `h e ɪ _ h o m i` (ohne Längenzeichen, streng)
  - `ɛ ɪ _ h o ː m i` (ohne erstes h, streng)
- **Feste Ankerstellen:** „h“ und „m“ von „Homi“ müssen genau stimmen. Das soll „Hey Romi“ oder „Hey Home“ abwehren.
- **Schwellen** wie bei hey_jarvis: Abweichung 1 bei den vollen Folgen, 0 bei den verkürzten.

## Ungetestet und offen
1. **Welches `.onnx`:** Für einen Versuch müsste man eine Kopie eines mitgelieferten Modells, z. B. `hey_jarvis.onnx`, als `hey_homi.onnx` danebenlegen. Ob dieses Modell die Laute von „Homi“ überhaupt ausgibt, ist offen. Ein Modell, das nur auf „Hey Jarvis“ trainiert wurde, tut es vermutlich nicht.
2. **Deutsche Aussprache:** Ob ein offenbar englisch trainiertes Modell deutsches „oː“ und „ɛɪ“ sauber trennt, ist unbekannt.
3. **Fehlauslösungen:** Bei einer kurzen Lautfolge mit Abweichung 1 ist das Risiko eher hoch.

**Prüfweg, falls gewünscht:**
1. `inference.js` und `backend.js` des Projekts lesen.
2. Am Tablet mit dem Wake Word Tester der App prüfen, ob „Hey Homi“ erkannt wird.
3. Danach dieselbe Mitschrift-Messung wie bei #53 laufen lassen.
