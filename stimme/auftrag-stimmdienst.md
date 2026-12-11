Auftrag: Stimmdienst "Homi-Stimme" (Wyoming-TTS mit geklonter Qwen3-Stimme DE 1)

Ziel
Home Assistant soll alle Antworten von Homi mit der Stimme "DE 1" sprechen. Dazu baust du einen Wyoming-TTS-Server, der die Stimme mit dem lokalen Qwen3-TTS-Base-Modell aus einer Referenzaufnahme klont. Spaeter laeuft er dauerhaft auf PC 2 (Windows 11, AMD RX 7900 XT, ROCm) und HA bindet ihn ueber die Wyoming-Integration ein. Du entwickelst und testest auf diesem Rechner (Windows, RX 7900 XTX, ROCm).

Arbeitsordner: F:\EZ Tech & Solutions\homi\stimme\dienst (alles Neue nur hier anlegen)

Vorhanden (nur lesen, nichts darin aendern):
- Python mit torch 2.9.1+rocm7.2.1, qwen-tts 0.1.1, transformers 4.57.3: F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv\Scripts\python.exe
- Modell: F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\models\Qwen3-TTS-12Hz-1.7B-Base
- Gepinnte Paketliste dieser Umgebung: F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\requirements-installed.txt
- Paket wyoming 1.12.0 liegt bereits in dienst\vendor (per sys.path bzw. PYTHONPATH einbinden, nicht neu installieren). Lies dort den Quelltext (wyoming/tts.py, wyoming/info.py, wyoming/server.py, wyoming/audio.py), um die Ereignisse korrekt zu verwenden, inklusive Streaming (SynthesizeStart/SynthesizeChunk/SynthesizeStop/SynthesizeStopped).
- Referenz: F:\EZ Tech & Solutions\homi\stimme\kandidaten\de-1.wav, Transkript: "Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. Soll ich gute Nacht sagen?"
- Funktionierendes Klon-Beispiel mit Laufzeitmessung: F:\EZ Tech & Solutions\homi\stimme\klon_test.py (create_voice_clone_prompt einmal, dann generate_voice_clone mit language="German"). Gemessen: erster Aufruf ~50 s (GPU-Kernel-Aufwaermen), danach ~5 s fuer 3 s Audio in float32.

Zu bauen
1. dienst\server.py – Wyoming-TTS-Server (asyncio, wyoming.server.AsyncServer):
   - Argumente: --uri (Standard tcp://0.0.0.0:10210), --model, --ref-audio, --ref-text, --dtype (float32|bfloat16|float16, Standard aus Messung waehlen), --device (cuda:0), --log-file, --seed (Standard 7).
   - Beim Start: Modell laden, Klon-Prompt einmal berechnen, dann 2 kurze Saetze zum Aufwaermen erzeugen, erst danach Port oeffnen und "bereit" loggen.
   - Describe -> Info mit TtsProgram name "homi-stimme", Stimme "homi-de1" (Sprache "de"), Attribution Qwen3-TTS (Apache-2.0), supports_synthesize_streaming=True.
   - Synthesize (ohne Streaming): Text normalisieren (Emojis, Markdown-Zeichen wie * _ # ` entfernen, Leerzeichen glaetten), in Saetze teilen, Satz fuer Satz erzeugen und sofort senden: AudioStart einmal (rate des Modells, width 2, channels 1), AudioChunk-Stuecke (~1 s), AudioStop.
   - Streaming: SynthesizeStart/Chunk sammeln Text, sobald ein vollstaendiger Satz vorliegt, wird er erzeugt und gestreamt; SynthesizeStop: Rest erzeugen, AudioStop, dann SynthesizeStopped. Waehrend eines Streaming-Vorgangs ein parallel gesendetes Synthesize ignorieren (wie wyoming-piper es macht; Protokoll im vendor-Code nachlesen).
   - GPU-Zugriff mit asyncio.Lock serialisieren, Erzeugung in einem Thread (run_in_executor), Event-Loop darf nicht blockieren.
   - Fester Seed je Satz fuer gleichbleibenden Klang; max_new_tokens passend zur Textlaenge begrenzen; leerer Text -> kurze Stille statt Fehler; Fehler loggen, Verbindung sauber beenden, Server laeuft weiter.
   - Sehr kurze Satzstuecke (unter ~12 Zeichen) mit dem naechsten Satz zusammenfassen.
2. dienst\test_client.py – verbindet sich mit dem Server, prueft Describe, sendet einmal Synthesize und einmal Streaming (Text in kleinen Stuecken), schreibt WAVs nach dienst\proben\, misst Zeit bis zum ersten AudioChunk und Gesamtzeit.
3. dienst\bench.py – misst ohne Server fuer float32, bfloat16 und float16: Zeit bis erstes Audio und Echtzeitfaktor fuer 4 typische Homi-Antworten (1 kurzer, 2 mittlere, 1 langer Satz), schreibt Proben-WAVs je dtype nach dienst\proben\ und eine Tabelle nach dienst\MESSUNG.md. Wenn ein dtype fehlschlaegt oder Stille/Rauschen liefert (RMS pruefen), das vermerken.
4. dienst\requirements-dienst.txt – minimale gepinnte Liste fuer den Dienst auf PC 2 (gleiche Versionen wie requirements-installed.txt, ohne gradio und andere Studio-Pakete, plus wyoming==1.12.0). Die ROCm-/torch-Wheels mit denselben Direkt-URLs wie in requirements-installed.txt.
5. dienst\setup-pc2.ps1 – wird SPAETER von Claude auf PC 2 ausgefuehrt (du fuehrst es NICHT aus). Parameter -Root (Standard C:\Homi\stimme). Erwartet, dass dienst\, model\ (Qwen3-TTS-12Hz-1.7B-Base) und ref\de-1.wav bereits nach -Root kopiert wurden. Schritte: venv mit uv und Python 3.12 unter -Root\.venv, Pakete aus requirements-dienst.txt installieren, Selbsttest (torch.cuda.is_available, Geraetename). Geplante Aufgabe "Homi Stimme": startet bei Anmeldung des aktuellen Benutzers, versteckt, ohne Zeitlimit, Neustart bei Fehler (3x, 1 min). Firewall-Regel "Homi Stimme": eingehend TCP 10210, nur RemoteAddress HA-ADRESSE und PC1-ADRESSE. Idempotent (mehrfach ausfuehrbar), Datei mit UTF-8-BOM speichern (Windows PowerShell 5.1), keine Passwoerter abfragen oder speichern.
6. dienst\start.ps1 – startet server.py mit den richtigen Pfaden relativ zu -Root (fuer die geplante Aufgabe), Log nach -Root\logs\.
7. dienst\LIESMICH.md – kurz: was der Dienst ist, Start, Ports, Log, wie man in HA die Wyoming-Integration hinzufuegt (Host PC2-ADRESSE, Port 10210).

Testen (auf diesem Rechner, Pflicht)
- bench.py laufen lassen und MESSUNG.md fuellen.
- server.py lokal auf tcp://127.0.0.1:10210 starten, test_client.py gegen ihn laufen lassen (Describe, Synthesize, Streaming muessen funktionieren), Server danach beenden.
- Python immer mit dem oben genannten stimmen-lokal-Python starten. Harmlose SoX/MIOpen-Warnungen ignorieren.

Regeln
- Nichts ausserhalb von dienst\ aendern, nichts in F:\Wuxia aendern, nichts installieren (wyoming liegt schon in vendor), keine Verbindung zu PC 2 oder Home Assistant, keine Firewall- oder Aufgabenplanungs-Aenderungen auf diesem Rechner.
- Keine Secrets ausgeben.

Fertig, wenn
- server.py, test_client.py, bench.py, requirements-dienst.txt, setup-pc2.ps1, start.ps1, LIESMICH.md existieren,
- MESSUNG.md die gemessenen Zahlen je dtype enthaelt und einen empfohlenen dtype nennt,
- test_client.py gegen den lokalen Server erfolgreich lief (Zeit bis erstes Audio fuer Synthesize und Streaming in MESSUNG.md eintragen),
- am Ende eine kurze Zusammenfassung auf Deutsch: was gebaut wurde, Messwerte, offene Punkte.
