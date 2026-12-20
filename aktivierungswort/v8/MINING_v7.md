# Mining mit „Hey Homi“ v7

Exportiertes Streaming-TFLite auf CPU. Eine Vorhersage je drei Merkmalszeilen, ohne Glättung oder Sperrzeit. Nur Trainingsdaten.

| Quelle | Fenster | ≥ 0.5 | ≥ 0.9 | Entartet verworfen | Ausgewählt |
|---|---:|---:|---:|---:|---:|
| negative_datasets/speech | 58188810 | 90240 | 21858 | 2317 | 5243 |
| negative_datasets/dinner_party | 9678962 | 6460 | 1464 | 106 | 340 |
| negative_datasets/no_speech | 39581206 | 92247 | 17995 | 835 | 4417 |
| features/negative | 14577840 | 275933 | 97296 | 1050 | 2331 |
| v7s/features/negative | 6566760 | 111034 | 39818 | 2051 | 7669 |

Für hart_v7 ausgewählt: 20000 Clips mit je 204 × 40 Merkmalen. Absteigend nach Wert bis 20000, davon höchstens 10000 aus `features/negative` und `v7s/features/negative` zusammen.

Bei der Auswahl geprüfte Clips mit weniger als 102 echten oder weniger als 20 verschiedenen echten Zeilen wurden als entartet verworfen.
