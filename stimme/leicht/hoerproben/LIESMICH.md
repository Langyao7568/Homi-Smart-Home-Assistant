# Hörproben: G3 gegen leichte Piper-Stimme (Stand 9.12.2026)

Dieselben 4 Sätze, die nicht im Training waren. Je Satz gibt es drei Fassungen:

- **a = G3:** heutige Stimme, Qwen3-TTS 1.7B auf der GPU, live auf PC 2.
- **b = Piper Runde 551:** bester Validierungswert (val_mel 0.353).
- **c = Piper Runde 441:** beste Whisper-Verständlichkeit aller Zwischenstände.

Die Dateien `thorsten-medium-*` sind die unveränderte Thorsten-Vorlage. Sie dienen nur zur Einordnung.

Gemessen auf PC 1, nur CPU mit 8 Threads (Annäherung an einen Mini-PC):

| | G3 | Piper e551 | Piper e441 |
|---|---|---|---|
| Whisper Mittel / min | 0.97 / 0.89 | 0.92 / 0.86 | 0.97 / 0.89 |
| Tonhöhe Median | 331 Hz | 321 Hz (−1.3 HT) | 312 Hz (−1.8 HT) |
| erster Ton | 1,4–4,5 s (GPU) | 0,025–0,052 s | ≈0,05 s |
| RTF | 0,7 (GPU) | 0,011–0,014 | 0,013 |
| Speicher | ≈6,5 GB GPU | ≈206 MB RAM, Modell 63 MB | dto. |

Einschätzung:
- Piper ist um Größenordnungen schneller und braucht keine Grafikkarte. Es passt locker auf einen Mini-PC mit 32 GB.
- Satzmelodie und Ausdruck sind bei Piper flacher als bei G3. Satz 0 klingt bei G3 deutlich höher und lebendiger (512 Hz gegen 372–402 Hz).
- Whisper-Fehler bei Piper sind einzelne Wörter, zum Beispiel „Staubsauber“ und „zieht ihr“. Die Werte schwanken zwischen den Runden stark (0,75–0,97), weil nur 4 Sätze gemessen werden.
- Ob die Stimme noch „Homi“ ist, entscheidet nur das Ohr.
