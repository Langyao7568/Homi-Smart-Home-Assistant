# Echte Aufnahmen für "Hey Homi" v5

- `roh/`: hierhin kommen die Dateien vom Tablet, unverändert (m4a/mp3/wav, Namen siehe `../AUFNAHME-ANLEITUNG.md`).
- Alles andere erzeugen die Skripte in `../training/`. Bitte nicht von Hand ändern:
  - `positiv/`, `negativ/`, `test_negativ/`, `HELDOUT_echt.txt`, `BERICHT_schnitt.md`: von `echt_schneiden.py`.
  - `negativ_homi/`: von `piper_homi_negativ.py`.
- Zurückgehalten für die Abnahme, nie im Training: jeder 5. Ruf jeder Aufnahme und die letzten 20 % jeder Hintergrundaufnahme.

## Ablauf v5 (Claude)
1. **Homis Stimme als Negativmaterial:** `uv run --with piper-tts --with soundfile --with numpy python training/piper_homi_negativ.py` (Windows). Ca. 10–20 min CPU. Nicht starten, solange auf PC 1 die Whisper-Messung (`messe_fw.py`) läuft.
2. **Training:** Sobald `roh/` befüllt ist, `wsl -d Ubuntu-homi -u root -- bash "/mnt/f/EZ Tech & Solutions/homi/aktivierungswort/training/v5.sh"` starten, im Hintergrund.
   - Das Skript bricht ab, wenn `messe_fw` oder ein anderes Training läuft. Es bricht auch ab, wenn es unter 60 Rufe, unter 10 min Hintergrund oder keine Homi-Stimme findet.
   - Es schneidet die Aufnahmen und berechnet die Merkmale.
   - Danach trainiert es 40 000 Schritte nach dem v2-Rezept, mit echten Positiven (Gewicht 3) und echten Negativen (Gewicht 6).
   - Ergebnis: `export_v5/`, `ABNAHME_v5.md` (echte Daten) und `vergleich_bis_v5.md` (synthetische Testdaten).
3. **Live-Messung vorher/nachher:**
   - Ruf-Test: `uv run --with websockets python training/live_messung.py treffer <von> <bis>`
   - Fehlauslöser: `uv run --with websockets python training/live_messung.py fehl <von> <bis>`
   - Gleiche Tablet-Einstellungen wie beim Basiswert: Stand von 18:59 plus „Okay Nabu“ als Wort 2.
- **Rauchtest am 9.12.** mit synthetischen Ersatzdaten: Der Schnitt fand 18 von 18 Rufen je Datei, und die Abnahme lief für v1 und v2. Merkmale und Training mit echten Daten sind noch nicht gelaufen.
- **Basiswert 9.12. abends** (Geräuschfilter aus, ab 18:50): 5 Starts in 40 min. Davon waren 2 TV-Text („Demokratie …“, „Vielen Dank fürs Zuschauen“), die übrigen absichtliche Rufe oder Antworten.
