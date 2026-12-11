Testdaten: 1179 Positive (erste_proben 375, libritts_r 724, thorsten_emotional 80), 942 harte Negative, 5.3 h Umgebungsgeraeusch

## v2  (export_v2/hey_homi.tflite)
| Cutoff | Erkennung gesamt | erste_proben | libritts_r | thorsten_emotional | harte Negative ausgeloest | Fehlalarme/h |
|---|---|---|---|---|---|---|
| 0.80 | 96.4% | 95.7% | 97.1% | 92.5% | 12.6% | 1.12 |
| 0.85 | 95.8% | 94.4% | 96.8% | 92.5% | 11.8% | 0.75 |
| 0.90 | 94.9% | 94.1% | 95.7% | 91.2% | 10.4% | 0.75 |
| 0.93 | 93.9% | 93.6% | 94.5% | 90.0% | 9.7% | 0.75 |
| 0.95 | 93.4% | 93.1% | 93.9% | 90.0% | 8.7% | 0.75 |
| 0.97 | 92.3% | 91.7% | 93.0% | 88.8% | 6.8% | 0.56 |
| 0.98 | 90.5% | 90.1% | 91.6% | 82.5% | 6.2% | 0.19 |
Kleinster Cutoff mit <= 0.5 Fehlalarm/h: 0.98 -> Erkennung 90.5%, harte Negative 6.2%
Kleinster Cutoff mit <= 1.0 Fehlalarm/h: 0.83 -> Erkennung 95.9%, harte Negative 12.1%

## v5  (export_v5/hey_homi.tflite)
| Cutoff | Erkennung gesamt | erste_proben | libritts_r | thorsten_emotional | harte Negative ausgeloest | Fehlalarme/h |
|---|---|---|---|---|---|---|
| 0.80 | 95.8% | 94.7% | 97.7% | 83.8% | 17.6% | 8.06 |
| 0.85 | 94.9% | 94.4% | 96.7% | 81.2% | 16.0% | 6.00 |
| 0.90 | 93.7% | 94.4% | 94.9% | 80.0% | 13.9% | 4.50 |
| 0.93 | 92.0% | 92.8% | 93.8% | 72.5% | 11.5% | 3.00 |
| 0.95 | 91.0% | 90.9% | 93.2% | 71.2% | 10.0% | 2.81 |
| 0.97 | 89.1% | 88.0% | 91.9% | 68.8% | 7.9% | 2.06 |
| 0.98 | 86.7% | 85.9% | 89.2% | 67.5% | 7.2% | 1.69 |
Kleinster Cutoff mit <= 1.0 Fehlalarm/h: 0.99 -> Erkennung 82.2%, harte Negative 5.2%

