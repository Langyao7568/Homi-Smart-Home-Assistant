# Umstellung von Homis Stimme auf Piper e551: Plan

**Stand 15.12.2026: umgestellt (Weg B).** Seit 9.12. läuft der Homi-Stimmdienst auf PC 2 mit `--engine piper` und dem Paket aus `leicht\paket-e441\` (SHA256 571c84c1…). Der Nutzer hat am 15.12. entschieden, diese Fassung zu behalten (ursprünglich war Hörprobe b, e551, gewählt). Die Mundsteuerung läuft über den Helfer `input_number.homi_mund_nachlauf`. Rückweg zu G3 wie unten.

Ursprünglicher Plan vom 9.12.:

## Modellpaket (fertig, geprüft auf PC 1)

Ordner `leicht\paket\`:
- `de_DE-homi-medium.onnx` (63 MB, SHA256 in `SHA256SUMS`)
- `de_DE-homi-medium.onnx.json` (22050 Hz, espeak `de`, Felder `language` und `dataset` ergänzt)

Prüfung mit `python -m piper -m de_DE-homi-medium.onnx -f testsatz.wav`, nur CPU:
- Testsatz „Guten Morgen! Im Bad sind es einundzwanzig Grad, und die Kaffeemaschine ist schon an.“
- 5,1 s Audio, insgesamt 1,8 s inklusive Programmstart und Modellladen.
- Whisper erkennt den Satz fehlerfrei.
- Ohne Programmstart: erster Ton 0,03–0,05 s, etwa 206 MB RAM.

## Zwei Wege in den Betrieb

### Weg A: eigene Stimme im Piper-Add-on von Home Assistant
Das Paket wird nach `/share/piper/` auf HA kopiert, dann wird `de_DE-homi-medium` im Add-on und in der Sprachpipeline gewählt.
- **Vorteile:**
  - Kein eigener Code.
  - Läuft direkt auf dem HA-Rechner und braucht weder GPU noch PC 2.
  - Entspricht dem Mini-PC-Ziel.
- **Nachteile:**
  - Das Add-on sendet keine Webhooks `synthese_start` und `ton_start`, damit fehlen BUG-41 und der Mundstart. Die Mundbewegung bräuchte einen anderen Auslöser in HA, etwa den Wiedergabestatus des Lautsprechers. Das ist ungenauer.
  - Die eigene Zahlenaufbereitung (`zahlen_de`) entfällt, espeak liest Zahlen selbst. Das klappt meist, ist aber ungeprüft für Uhrzeiten und Einheiten.
  - Die Pipeline muss in HA umgestellt werden, und der Rückweg ebenfalls.

### Weg B: Piper im vorhandenen Homi-Wyoming-Dienst auf PC 2 (empfohlen)
`server.py` bekommt eine zweite Engine, `--engine piper --piper-modell …`, neben G3. Beide nutzen dieselbe Schnittstelle `generate(satz) -> (audio, rate)`.
- **Vorteile:**
  - Gleicher Dienst, gleicher Port, gleiche Entität `tts.homi_stimme`, also keine Änderung in HA.
  - Webhooks, Satzteilung und `zahlen_de` bleiben erhalten.
  - Piper läuft nur auf der CPU (etwa 0,2 GB), PC 2 wird also nicht belastet. Ohne geladenes G3 werden etwa 6,5 GB auf der Grafikkarte frei.
  - Der Dienst lässt sich später unverändert auf einen Mini-PC umziehen.
- **Nachteile:**
  - Etwas Code: eine Engine-Klasse, eine Startoption und Tests. Der Aufwand ist klein.
  - Ein Neustart des Dienstes auf PC 2 ist nötig, und dafür braucht es die Freigabe.
- **Tonhöhe:** Die Absenkung um 2,5 Halbtöne wird für Piper ausgeschaltet, weil sie schon im Trainingsmaterial steckt.

## Rückweg zu G3
- **Weg B:**
  - `start.ps1 -Engine g3` und Dienst neu starten. G3 bleibt installiert, Modell und Code bleiben unverändert.
  - Dauer: so lange, wie G3 zum Laden des Modells braucht. HA merkt davon nichts.
  - Vorher die Sicherungen `server.py.vor-piper` und `start.ps1.vor-piper` anlegen.
- **Weg A:** In der HA-Pipeline die TTS wieder auf `tts.homi_stimme` stellen. Der G3-Dienst muss dafür weiterlaufen.

## Mundbewegung
- `synthese_start` kommt weiter sofort bei der Anfrage.
- `ton_start` kommt mit Piper viel früher: 0,03–0,05 s nach der Anfrage statt 1,4–4,5 s.
- Die Pause zwischen „Nachdenken“ und „Reden“ wird damit fast null. Der Cache-Weg (0,4 s) und neue Sätze verhalten sich dann ähnlich.
- Die Mund-Verzögerung von 400 ms war auf G3 abgestimmt. Ob sie bleibt, hängt davon ab, was sie abdeckt:
  - Deckt sie den Weg vom Dienst zum Lautsprecher (Puffer, Netz) ab, bleibt sie in etwa gleich.
  - Deckt sie Syntheseanteile ab, muss sie kürzer werden.
  - Das wird nach dem Umschalten an zwei, drei echten Antworten nachgemessen, auf der HA-Seite.
- Die Satzteilung bringt bei Piper nichts mehr, schadet aber auch nicht. Sie kann aus bleiben.

## Was der Nutzer freigeben muss (Weg B)
1. Code für die Piper-Engine in `server.py` und `start.ps1`, mit Tests, zuerst nur auf PC 1.
2. Kopieren des Pakets nach PC 2 und Neustart des Dienstes mit `-Engine piper`. Das ist die eigentliche Umschaltung; Rückweg wie oben.
3. Danach auf der HA-Seite die Mund-Verzögerung nachmessen und gegebenenfalls anpassen.
