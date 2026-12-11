# Abnahme „Hey Homi“ v2 gegen v5 (synthetische Testmenge, zurückgehaltene Stimmen und Räume)

Testmenge: 390 Rufe × 18 Raum-/Pegel-/Hintergrund-Bedingungen, 112 ähnlich klingende Sätze, Spuren homi_piper 9 min, nachrichten_qwen 12 min, dinner_party 5.3 h.

Bezug: v2 bei Cutoff 0.98. Gewählter Cutoff: v5 0.99

| Modell @ Cutoff | Treffer Raster | trocken | ähnliche Sätze lösen aus | Fehl/h Nachrichten+Homi | Fehl/h dinner_party |
|---|---|---|---|---|---|
| v2 @ 0.98 | 74.9% | 96.2% | 17.9% | 2.97 | 0.19 |
| v2 @ 0.97 | 76.4% | 96.4% | 19.6% | 2.97 | 0.56 |
| v5 @ 0.99 | 93.2% | 98.7% | 13.4% | 0.00 | 0.75 |
| v5 @ 0.90 | 97.1% | 99.7% | 29.5% | 2.97 | 4.50 |
| v5 @ 0.95 | 96.2% | 99.7% | 21.4% | 2.97 | 2.81 |
| v5 @ 0.98 | 94.7% | 99.5% | 16.1% | 2.97 | 1.69 |

## Treffer je Bedingung

| Bedingung | v2 @ 0.98 | v5 @ 0.99 |
|---|---|---|
| Abstand 0.5m | 80.5% | 95.0% |
| Abstand 2m | 75.0% | 93.9% |
| Abstand 4m | 69.1% | 90.8% |
| Hintergrund spiel | 73.3% | 95.4% |
| Hintergrund still | 91.7% | 97.7% |
| Hintergrund tv | 59.6% | 86.6% |
| Pegel leise | 75.1% | 93.8% |
| Pegel normal | 74.6% | 92.7% |
| 0.5m_leise_spiel | 82.1% | 98.2% |
| 0.5m_leise_still | 95.4% | 99.2% |
| 0.5m_leise_tv | 62.3% | 89.5% |
| 0.5m_normal_spiel | 81.0% | 96.4% |
| 0.5m_normal_still | 93.8% | 98.5% |
| 0.5m_normal_tv | 68.2% | 88.2% |
| 2m_leise_spiel | 72.3% | 95.4% |
| 2m_leise_still | 91.3% | 98.2% |
| 2m_leise_tv | 64.1% | 88.7% |
| 2m_normal_spiel | 73.6% | 95.9% |
| 2m_normal_still | 89.7% | 96.7% |
| 2m_normal_tv | 59.2% | 88.7% |
| 4m_leise_spiel | 65.9% | 93.3% |
| 4m_leise_still | 90.8% | 96.7% |
| 4m_leise_tv | 51.8% | 84.6% |
| 4m_normal_spiel | 64.9% | 93.3% |
| 4m_normal_still | 89.2% | 96.9% |
| 4m_normal_tv | 52.1% | 80.0% |
