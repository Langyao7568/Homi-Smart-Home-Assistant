# Homi – Zuhören beschleunigen (Messung 9.12.2026, nur PC 1)

Nur gemessen, nichts umgestellt. PC 2 und HA wurden nicht angefasst; von PC 2 wurde einmal lesend die CPU/VM-Ausstattung abgefragt.

## Kurzfassung
- **Whisper turbo auf der Grafikkarte: 0,3 s statt ca. 4 s pro Befehl**, bei gleicher Erkennung. Das spart **etwa 3,5 s pro Befehl**. Es ist der mit Abstand größte Hebel der ganzen Kette.
- Der einzige Weg, der unter Windows mit AMD real läuft: **PyTorch-ROCm + transformers**. Das ist derselbe Unterbau, mit dem der G3-Stimmdienst auf PC 2 schon lief. whisper.cpp-Vulkan und CTranslate2-ROCm gehen unter Windows nicht ohne Weiteres (siehe unten).
- Grafikspeicher: ca. 2 GB. Mit gemma4:12b (ca. 9,5 GB) liegt das gut im Rahmen der 20 GB der 7900 XT.
- Ohne GPU gibt es nur kleine Gewinne. **turbo als int8 statt float32 auf der CPU** bringt ca. −0,5 s bei gleicher Erkennung. Kleinere Modelle (small/base) sind schnell, verhören sich aber deutlich mehr.

## Aufbau
- **Rechner:** PC 1 (Ryzen 9 9950X3D, RX 7900 XTX 24 GB).
  - PC 2 hat einen Ryzen 9 9900X3D (gleiche Zen-5-Generation); die HA-VM hat 8 vCPU. Deshalb liefen die CPU-Messungen mit 8 Threads.
  - Die 7900 XT in PC 2 ist etwa 15–20 % langsamer als die XTX. Auf PC 2 sind daher eher 0,35–0,4 s statt 0,3 s zu erwarten.
- **Testsätze:** 24 echte Homi-Befehle.
  - Inhalt: Raumnamen, Zahlen (21 Grad, 30 Prozent, 6:30 Uhr …), „Homi“, Saugi/Dyson/Sonos, dazu ein kurzes „Ja.“.
  - Länge 1–7,5 s, Median 3,2 s, je 0,3 s Stille davor und 0,5 s danach.
- **Stimmen:** Homi-Piper (e441), Thorsten, Kerstin, Karlsson (Piper) und Windows „Hedda“.
  - Die sechste Stimme (Piper „mls“ mit zufälligen Sprechern) war selbst unverständlich. Sie ist aus der Bewertung genommen, wurde aber für die Zeiten mitgemessen.
- **Lärm:** je Satz eine Stimme zusätzlich mit Stimmengewirr (10 dB) und mit Rauschen (5 dB). Zusammen 192 Dateien, bewertet 160.
- **Echte Mikrofonaufnahmen gab es keine.** Alle Proben sind synthetisch (siehe Grenzen).
- **Einstellungen wie im Add-on:** Sprache de, beam 5, `initial_prompt` „Homi, Saugi, Saros, Dyson, Sonos.“, kein VAD-Zuschnitt.
- **Zeit:** reine Erkennung je Befehl, Modell geladen und aufgewärmt, eine Messung zur Zeit.
- **Spalten:**
  - **„sinngleich“:** alle Pflichtbegriffe des Satzes erkannt (Raum, Zahl, Gerät, „Homi“).
  - **WER:** Wortfehlerrate nach Normalisierung (Zahlwörter werden zu Ziffern).

## Ergebnisse (bewertet ohne die unverständliche mls-Stimme)
| Variante | Gerät | Median s | 90 % s | max s¹ | WER sauber % | sinngleich sauber % | WER Lärm % | sinngleich Lärm % | „Homi“ | Zahlen | RAM GB | VRAM GB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **turbo float32 (= heute im Add-on)²** | CPU 8T | **3,32** | 3,69 | 5,6 | 5,8 | 86,7 | 15,2 | 72,5 | 40/42 | 43/43 | 3,47 | – |
| turbo int8 | CPU 8T | 2,86 | 3,08 | 4,3 | 6,8 | 85,0 | 11,6 | 72,5 | 40/42 | 43/43 | 1,84 | – |
| turbo int8 | CPU 12T | 2,74 | 2,83 | – | 6,8 | 85,0 | 11,6 | 72,5 | 40/42 | 43/43 | 1,82 | – |
| turbo int8, beam 1 | CPU 8T | 2,67 | 3,09 | – | 7,7 | 85,0 | 12,5 | 70,0 | 39/42 | 43/43 | 1,83 | – |
| medium int8 | CPU 8T | 2,18 | 2,40 | – | 7,9 | 82,5 | 13,4 | 67,5 | 41/42 | 42/43 | 2,37 | – |
| small int8 | CPU 8T | 0,84 | 0,93 | 1,0 | 12,4 | 80,0 | 25,0 | 57,5 | 42/42 | 41/43 | 0,96 | – |
| base int8 | CPU 8T | 0,28 | 0,31 | – | 16,1 | 70,0 | 35,3 | 40,0 | 39/42 | 40/43 | 0,39 | – |
| turbo-german (primeline, CT2) int8 | CPU 8T | 2,65 | 2,75 | – | 6,8 | 82,5 | 14,3 | 67,5 | **34/42** | 43/43 | 1,83 | – |
| distil-large-v3-german int8 | CPU 8T | 3,14 | 3,60 | – | 88 | 3 | 81 | 0 | 0/42 | 0/43 | 1,70 | – |
| **turbo fp16** | **GPU** | **0,30** | 0,70 | 1,2 | 6,7 | 85,8 | 35,3³ | 67,5 | 39/42 | 43/43 | 2,08 | **2,0** |
| turbo fp16, beam 1 | GPU | 0,17 | 0,20 | 0,2 | 7,3 | 85,0 | 15,6 | 67,5 | 39/42 | 43/43 | 2,04 | 1,8 |
| turbo-german fp16 | GPU | 0,21 | 0,27 | – | 7,7 | 80,8 | 16,5 | 57,5 | **33/42** | 43/43 | 2,80 | 2,0 |
| large-v3 fp16 | GPU | 0,53 | 1,16 | 4,2 | 10,8 | 62,5 | 20,1 | 42,5 | **3/42** („Homie“) | 42/43 | 3,43 | 4,7 |

¹ Höchstwert ohne mls-Stimme, wo nachgerechnet. Mit den unverständlichen mls-Proben steigt er auf der CPU auf 10–28 s: Whisper halluziniert dann Wiederholungsschleifen, oft den Vokabel-Hinweis „Homi, Saugi, Saros, Dyson, Sonos, Dyson, Sonos …“ (vgl. BUG-08/Ruhemodus). Auf der GPU lag dieser Wert bei höchstens 1,9 s.

² Das Add-on lädt „turbo“ (mobiuslabsgmbh/faster-whisper-large-v3-turbo, float16). Auf der CPU rechnet CTranslate2 das in float32. Gemessen in der VM: 3,9–4,3 s; hier auf PC 1 mit 8 Threads: 3,3 s. Die VM kostet also etwa 0,6–1 s zusätzlich.

³ Ein einzelner Ausreißer: Ein „Ja.“ in starkem Rauschen wurde zu „Homi, Saugi, Saugi, Saugi …“. faster-whisper verwirft solche Schleifen über die Kompressionsprüfung mit Temperatur-Rückfall; ein eigener GPU-Dienst bräuchte dieselbe Prüfung. Ohne diesen Ausreißer liegt die GPU auf dem Niveau der CPU-Variante.

Häufige Verhörer bei allen Modellen: „Köche“ statt „Küche“, „Time“ statt „Timer“, „Umi/Omi“ statt „Homi“ (Kerstin-Stimme). Sie kommen vor allem von den „low“-Piper-Stimmen. Zahlen erkennen alle brauchbaren Varianten fast immer.

## GPU-Wege unter Windows (AMD)
| Weg | Stand | Läuft? |
|---|---|---|
| **PyTorch-ROCm 7.2.1 + transformers** | Gleiche ROCm-Räder wie der G3-Dienst auf PC 2 | **Ja, gemessen** |
| whisper.cpp mit Vulkan | Kein fertiges Windows-Vulkan-Paket in den Releases (v1.9.6). Selbst bauen braucht das Vulkan-SDK, also eine Systeminstallation. | Nicht gemessen, nur mit Freigabe |
| CTranslate2 (faster-whisper) mit ROCm | ROCm-Builds nur für Linux | Nein (unter Windows) |
| faster-whisper im HA-Add-on (VM) | Hyper-V reicht die GPU nicht an die HAOS-VM durch | Nein |

## Empfehlung für PC 2
1. **Bester Weg: eigener Wyoming-STT-Dienst auf dem Host (PC 2) mit turbo auf der 7900 XT** (PyTorch-ROCm + transformers, fp16, beam 5).
   - **Ersparnis:** ca. 3,5 s pro Befehl (4 s → ca. 0,4 s). Ein Schaltbefehl über die KI wäre damit von ca. 7 s auf ca. 3,5 s.
   - **Aufwand:** ca. 0,5–1 Tag.
     - Wyoming-Server nach dem Muster des Stimmdienstes schreiben (Transcribe/AudioChunk statt Synthesize).
     - Schutz gegen Wiederholungsschleifen einbauen: Kompressionsprüfung, Temperatur-Rückfall, `no_repeat_ngram`.
     - Als Aufgabe „Homi Zuhören“ einrichten, Firewall-Port freigeben, in HA die Wyoming-Integration auf den Host zeigen lassen statt aufs Add-on.
     - Das Add-on bleibt als Rückfall bestehen.
   - **Risiko:**
     - ROCm unter Windows hatte beim Training einmal einen Hänger; der Dienst braucht deshalb eine Wache mit Neustart und das Add-on als Rückfall.
     - Ollama und Whisper teilen die GPU. Sie laufen aber nacheinander (erst Zuhören, dann KI), und es ist genug Grafikspeicher frei.
     - Etwa 2 GB mehr Grafikspeicher dauerhaft belegt.
     - Erster Aufruf nach dem Start dauert länger (Aufwärmen nötig).
   - **Modell:** turbo (OpenAI). Nicht turbo-german: Es verliert „Homi“ (33/42). Nicht large-v3: langsamer, doppelter Grafikspeicher, „Homie“.
2. **Ohne GPU-Dienst, kleiner Schritt:** turbo als **int8 statt float32** bringt ca. −0,5 s bei gleicher Erkennung und halbiert den RAM (3,5 → 1,8 GB). Ob das Add-on die Rechengenauigkeit einstellbar macht, muss die HA-Sitzung prüfen. Ein Wyoming-faster-whisper direkt auf dem Host-CPU (ohne VM) spart zusätzlich ca. 0,6–1 s, bleibt aber bei ca. 2,5–3 s.
3. **Nicht empfohlen:** small/base. Sie sind schnell (0,8 / 0,3 s), verhören sich aber bei Lärm deutlich mehr (sinngleich 57 / 40 % statt 72 %). Das war schon am 7.12. der Grund für den Wechsel weg von small.

## Grenzen der Messung
- **Nur synthetische Stimmen**, keine echten Tablet-Mikrofonaufnahmen. Für die Endentscheidung 10–20 echte Befehle vom Tablet aufnehmen (z. B. über HA-Pipeline-Debug) und mit `messe_fw.py`/`messe_hf.py` gegenprüfen.
- Gemessen auf PC 1 (XTX statt XT, Host statt VM); die Umrechnung auf PC 2 ist geschätzt.
- Gemessen wurde nur die reine Erkennung. Netz-Übertragung, Wyoming-Protokoll und die Stille-Erkennung am Tablet kommen bei allen Varianten gleich hinzu.

## Dateien (PC 1)
- Messordner `F:\whisper-mess\`:
  - `saetze.py`, `erzeuge.py` (Testaudio), `messe_fw.py` (faster-whisper CPU), `messe_hf.py` (transformers GPU), `bewertung.py`, `tabelle.py`
  - `ergebnisse\*.json` (jede Datei mit Erkennung und Zeit), `tabelle.md`, `fehler.json`, `audio\` (192 WAV)
- Venvs: `.venv` (faster-whisper) und `.venv-gpu` (PyTorch-ROCm 7.2.1 + transformers 5.27).
