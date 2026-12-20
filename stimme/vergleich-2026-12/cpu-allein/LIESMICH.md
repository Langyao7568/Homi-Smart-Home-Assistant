# Homi-Basis · Stimme auf der CPU von PC 1

**Qwen06 erreicht die Sekunde auf PC 1 mit acht CPU-Threads ohne Zusatzlast meist, aber nicht verlässlich.** Im Mittel kam der erste Ton nach 919 ms, 51 von 54 Antworten starteten innerhalb einer Sekunde und alle liefen lückenlos. Unter Zusatzlast schaffte nur eine von 54 die Sekunde, auch sie hatte Unterläufe. Mit vier Threads dauerte es im Mittel 1.121 ms ohne und 1.314 ms mit Last, bei fester Bindung an vier physische Kerne 1.059 ms und an zwei Kerne mit SMT 1.379 ms. **Für die Basis-Box empfehle ich Piper B mit vier Threads**, weil in beiden Mini-PC-Näherungen alle 108 Antworten innerhalb von 339 ms (gerundet) und ohne Unterlauf starteten.

## Ergebnisse

Je Konfiguration gibt es 54 Anfragen, davon 45 kurze und 9 lange. [ergebnisse.tsv](ergebnisse.tsv) enthält die 36 Gruppenwerte mit höherer Genauigkeit, die [Rohdaten](messdaten/) enthalten pro Durchlauf alle Paketzeiten und Samplezahlen.

- Ø, Median, P90 und Maximum messen die Zeit bis zum ersten Ton in ms. P90 ist der Wert auf Rang `aufrunden(0,90 × n)` der sortierten Einzelwerte. Bei neun langen Antworten ist das bereits das Maximum. Die Grenze von 1,0 s wird vor dem Runden einschließlich Gleichheit geprüft.
- **Beides** zählt Antworten mit erstem Ton innerhalb einer Sekunde und ohne Unterlauf. **Lücken** zählt einzelne Unterläufe, **Fehlzeit** summiert deren Dauer in ms über alle Anfragen der Gruppe. Die TSV enthält zusätzlich die Anzahl der betroffenen Antworten.
- **RTF** über 1 bedeutet, dass die Erzeugung insgesamt länger dauert als das Audio. **CPU** ist der Anteil des Dienstes am ganzen Rechner. **WS / Privat** zeigt die Spitzen von Working Set und Private Bytes in MiB während der Anfragen.
- Die letzte Tabelle zeigt Mittelwerte der drei Dienststarts sowie des Lastprozesses und des Gesamtsystems während der Serien. W1 bis W3 sind die mittleren Zeiten zum ersten Ton über je 18 Antworten. Die TSV schlüsselt diese Mittel auch nach Textlänge auf.

### Alle Antworten

| Stimme | Threads | Modus | Ø | Median | P90 | Maximum | ≤ 1 s | Beides | Lücken | Fehlzeit | RTF | CPU % | WS / Privat |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen06 | 8 | frei | 919 | 921 | 948 | 1069 | 51/54 | 51/54 | 0 | 0,0 | 0,864 | 24,3 | 4328,5 / 3702,6 |
| Qwen06 | 8 | Last | 1137 | 1103 | 1313 | 1533 | 1/54 | 0/54 | 137 | 25345,9 | 1,283 | 23,0 | 4328,4 / 3702,4 |
| Qwen06 | 4 | frei | 1121 | 1104 | 1174 | 1491 | 1/54 | 0/54 | 99 | 11272,6 | 1,199 | 12,3 | 4327,6 / 3701,8 |
| Qwen06 | 4 | Last | 1314 | 1260 | 1449 | 1915 | 0/54 | 0/54 | 239 | 51404,1 | 1,513 | 12,2 | 4328,1 / 3702,2 |
| Qwen06 | 4 | 4 Kerne | 1059 | 1052 | 1092 | 1293 | 5/54 | 2/54 | 14 | 1847,0 | 1,031 | 12,3 | 4328,4 / 3702,4 |
| Qwen06 | 4 | 2 + SMT | 1379 | 1318 | 1497 | 1975 | 0/54 | 0/54 | 243 | 58317,8 | 1,575 | 11,9 | 4328,4 / 3702,4 |
| Piper B | 8 | frei | 216 | 250 | 290 | 324 | 54/54 | 54/54 | 0 | 0,0 | 0,014 | 25,3 | 293,6 / 1025,0 |
| Piper B | 8 | Last | 225 | 254 | 310 | 333 | 54/54 | 54/54 | 0 | 0,0 | 0,020 | 24,0 | 295,5 / 1025,8 |
| Piper B | 4 | frei | 216 | 245 | 295 | 318 | 54/54 | 54/54 | 0 | 0,0 | 0,015 | 12,4 | 292,7 / 1024,0 |
| Piper B | 4 | Last | 240 | 267 | 322 | 355 | 54/54 | 54/54 | 0 | 0,0 | 0,024 | 12,5 | 294,2 / 1025,9 |
| Piper B | 4 | 4 Kerne | 213 | 247 | 289 | 297 | 54/54 | 54/54 | 0 | 0,0 | 0,013 | 12,4 | 295,7 / 1025,4 |
| Piper B | 4 | 2 + SMT | 232 | 260 | 311 | 339 | 54/54 | 54/54 | 0 | 0,0 | 0,022 | 11,8 | 327,7 / 1156,1 |

### Kurze Antworten

| Stimme | Threads | Modus | Ø | Median | P90 | Maximum | ≤ 1 s | Beides | Lücken | Fehlzeit | RTF | CPU % | WS / Privat |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen06 | 8 | frei | 929 | 923 | 949 | 1069 | 42/45 | 42/45 | 0 | 0,0 | 0,865 | 24,3 | 4328,4 / 3702,6 |
| Qwen06 | 8 | Last | 1147 | 1107 | 1370 | 1533 | 0/45 | 0/45 | 80 | 10440,5 | 1,242 | 23,3 | 4328,4 / 3702,4 |
| Qwen06 | 4 | frei | 1137 | 1111 | 1175 | 1491 | 0/45 | 0/45 | 56 | 4548,2 | 1,197 | 12,3 | 4327,5 / 3701,8 |
| Qwen06 | 4 | Last | 1336 | 1272 | 1459 | 1915 | 0/45 | 0/45 | 160 | 31019,4 | 1,512 | 12,2 | 4328,1 / 3702,2 |
| Qwen06 | 4 | 4 Kerne | 1071 | 1053 | 1095 | 1293 | 0/45 | 0/45 | 8 | 564,4 | 1,018 | 12,3 | 4328,4 / 3702,4 |
| Qwen06 | 4 | 2 + SMT | 1403 | 1323 | 1513 | 1975 | 0/45 | 0/45 | 162 | 36108,7 | 1,580 | 11,8 | 4328,4 / 3702,4 |
| Piper B | 8 | frei | 202 | 231 | 290 | 324 | 45/45 | 45/45 | 0 | 0,0 | 0,015 | 25,6 | 293,1 / 1025,0 |
| Piper B | 8 | Last | 209 | 225 | 304 | 333 | 45/45 | 45/45 | 0 | 0,0 | 0,020 | 23,8 | 294,9 / 1025,6 |
| Piper B | 4 | frei | 202 | 222 | 293 | 318 | 45/45 | 45/45 | 0 | 0,0 | 0,015 | 12,5 | 292,4 / 1024,0 |
| Piper B | 4 | Last | 226 | 255 | 315 | 355 | 45/45 | 45/45 | 0 | 0,0 | 0,024 | 12,4 | 293,9 / 1025,9 |
| Piper B | 4 | 4 Kerne | 200 | 238 | 288 | 297 | 45/45 | 45/45 | 0 | 0,0 | 0,013 | 12,4 | 295,6 / 1025,4 |
| Piper B | 4 | 2 + SMT | 217 | 250 | 308 | 339 | 45/45 | 45/45 | 0 | 0,0 | 0,022 | 11,7 | 324,9 / 1156,1 |

### Lange Antworten

| Stimme | Threads | Modus | Ø | Median | P90 | Maximum | ≤ 1 s | Beides | Lücken | Fehlzeit | RTF | CPU % | WS / Privat |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen06 | 8 | frei | 870 | 846 | 931 | 931 | 9/9 | 9/9 | 0 | 0,0 | 0,861 | 24,3 | 4328,5 / 3702,6 |
| Qwen06 | 8 | Last | 1088 | 1060 | 1225 | 1225 | 1/9 | 0/9 | 57 | 14905,4 | 1,386 | 22,3 | 4328,4 / 3702,3 |
| Qwen06 | 4 | frei | 1039 | 1009 | 1118 | 1118 | 1/9 | 0/9 | 43 | 6724,4 | 1,204 | 12,3 | 4327,6 / 3701,8 |
| Qwen06 | 4 | Last | 1205 | 1197 | 1283 | 1283 | 0/9 | 0/9 | 79 | 20384,7 | 1,516 | 12,2 | 4328,0 / 3702,1 |
| Qwen06 | 4 | 4 Kerne | 997 | 980 | 1079 | 1079 | 5/9 | 2/9 | 6 | 1282,6 | 1,062 | 12,2 | 4328,4 / 3702,4 |
| Qwen06 | 4 | 2 + SMT | 1257 | 1240 | 1324 | 1324 | 0/9 | 0/9 | 81 | 22209,1 | 1,562 | 12,2 | 4328,3 / 3702,3 |
| Piper B | 8 | frei | 281 | 285 | 294 | 294 | 9/9 | 9/9 | 0 | 0,0 | 0,014 | 24,8 | 293,6 / 1025,0 |
| Piper B | 8 | Last | 303 | 307 | 314 | 314 | 9/9 | 9/9 | 0 | 0,0 | 0,020 | 24,3 | 295,5 / 1025,8 |
| Piper B | 4 | frei | 285 | 285 | 301 | 301 | 9/9 | 9/9 | 0 | 0,0 | 0,015 | 12,2 | 292,7 / 1024,0 |
| Piper B | 4 | Last | 312 | 315 | 323 | 323 | 9/9 | 9/9 | 0 | 0,0 | 0,024 | 12,6 | 294,2 / 1025,9 |
| Piper B | 4 | 4 Kerne | 279 | 279 | 291 | 291 | 9/9 | 9/9 | 0 | 0,0 | 0,013 | 12,5 | 295,7 / 1025,4 |
| Piper B | 4 | 2 + SMT | 306 | 306 | 312 | 312 | 9/9 | 9/9 | 0 | 0,0 | 0,022 | 11,9 | 327,7 / 1156,1 |

### Dienststart und Streuung

| Stimme | Threads | Modus | Laden (s) | Ab Start (s) | Bereit WS / Privat (MiB) | Lastprozess (%) | System (%) | Ø Ton W1 (ms) | W2 | W3 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen06 | 8 | frei | 4,970 | 6,570 | 4328,0 / 3702,1 | 0,0 | 45,4 | 920 | 920 | 918 |
| Qwen06 | 8 | Last | 4,860 | 7,441 | 4327,9 / 3702,0 | 48,6 | 94,9 | 1140 | 1170 | 1101 |
| Qwen06 | 4 | frei | 6,522 | 9,032 | 4327,3 / 3701,5 | 0,0 | 30,6 | 1129 | 1122 | 1113 |
| Qwen06 | 4 | Last | 6,352 | 8,912 | 4327,8 / 3702,0 | 49,4 | 79,4 | 1311 | 1310 | 1321 |
| Qwen06 | 4 | 4 Kerne | 6,014 | 8,210 | 4327,8 / 3702,0 | 0,0 | 30,4 | 1053 | 1059 | 1063 |
| Qwen06 | 4 | 2 + SMT | 8,868 | 10,965 | 4328,0 / 3702,1 | 0,0 | 32,1 | 1394 | 1372 | 1370 |
| Piper B | 8 | frei | 4,171 | 6,343 | 214,1 / 956,7 | 0,0 | 43,4 | 213 | 212 | 221 |
| Piper B | 8 | Last | 3,811 | 5,305 | 214,9 / 956,2 | 49,1 | 91,1 | 224 | 225 | 224 |
| Piper B | 4 | frei | 3,908 | 6,079 | 213,3 / 954,6 | 0,0 | 30,4 | 207 | 214 | 227 |
| Piper B | 4 | Last | 3,870 | 6,039 | 213,1 / 955,2 | 49,6 | 81,0 | 244 | 235 | 241 |
| Piper B | 4 | 4 Kerne | 3,526 | 5,698 | 213,9 / 955,6 | 0,0 | 27,7 | 210 | 216 | 213 |
| Piper B | 4 | 2 + SMT | 3,769 | 5,409 | 212,7 / 954,3 | 0,0 | 27,1 | 225 | 241 | 230 |

### Einordnung

Bei Qwen06 mit acht Threads ohne Zusatzlast verfehlte nur Text 7, die Flurlicht-Frage, in allen drei Durchläufen die Sekunde (1.069, 1.003 und 1.029 ms). Unter Last hatten 41 von 54 Antworten mindestens einen Unterlauf. Auf vier getrennten Kernen blieben alle 45 kurzen Antworten über einer Sekunde. Die fünf rechtzeitigen Starts entfielen ausschließlich auf die langen Texte, nur zwei davon liefen durch. Auf zwei Kernen mit SMT hatten alle 54 Antworten Lücken. Piper B blieb in allen sechs Konfigurationen lückenlos, der späteste Einsatz lag bei rund 355 ms.

Die [frühere Messung in Stufe 2](../stufe2/LIESMICH.md) kam mit acht Threads und automatischem Puffer unter Last auf 978 ms im Mittel. In dieser Messung lag die mittlere Systemlast bei 94,9 % gegenüber damals 84,5 %. Auch ohne Lastprozess waren es 45,4 % gegenüber 30,0 %. Die höhere Hintergrundlast kann einen Teil der Abweichung erklären. Aus den Messungen lässt sich die Ursache nicht eindeutig bestimmen.

## Methode

[Messskript](messen.py) auf Basis von [Stufe 2](../stufe2/messen.py), ausschließlich auf PC 1 unter Windows. Zwölf Konfigurationen mit je drei aufeinanderfolgenden Durchläufen. Jeder Durchlauf hat einen neuen Dienst auf einem freien Port von `localhost`, einen Aufwärmsatz, eine erfolgreiche Wyoming-`Describe`-Abfrage und 18 serielle `Synthesize`-Anfragen auf einer bereits verbundenen Sitzung. Kein Webhook, keine weitere Messreihe gleichzeitig. Reihenfolge je Stimme wie in den Tabellen, zuerst Qwen06 und dann Piper B. Die [Kurztexte](../runde2/saetze.txt) haben die Indizes 0–14. Die drei längeren Texte 15–17 zu Heizung, Staubsauger und Beleuchtung stehen unverändert in `ANTWORTEN`. Reguläre Satzteilung und Zahlenumwandlung, keine zusätzliche Kommateilung.

- **Qwen06** verwendet Qwen3-TTS 12 Hz 0,6B Base über qwentts.cpp, ABI 6, Talker Q8_0 und Codec F32 aus [Runde 3](../runde3/LIESMICH.md). Ein Slot, Deutsch, Referenz 1376 mit Transkript, Seed 8 je Satz, keine Tonhöhenverschiebung. Der Dienst schneidet Anfangsstille bis auf höchstens 30 ms Vorlauf weg. Die Berechnung der Stille kostet weiterhin Zeit. Der automatische Startpuffer wartet einmal je Antwort `min(560, max(0, 640 − Länge des ersten nutzbaren Blocks in ms))`. In den JSON-Dateien steht dafür `null`.
- **Piper B** verwendet eine temporäre Kopie von E441 mit `noise_scale=0.4`, `noise_w=0.5` und `length_scale=1`. ONNX Runtime mit CPUExecutionProvider, 4 bzw. 8 Intra-Op-Threads und einem Inter-Op-Thread. Jeder Satz wird vollständig erzeugt und dann paketweise gesendet. Kein zusätzlicher Startpuffer, kein Stillenschnitt. Die Modellkopie wird nach jedem Durchlauf entfernt.
- **Last** beginnt wie in Stufe 2 nach dem Laden. Ein separater Prozess berechnet auf 16 ungebundenen Threads fortlaufend SHA-256, jeder Thread auf seinem eigenen 1-MiB-Block. Zwei Sekunden Vorlauf. Die Lastspalte zeigt den mittleren Anteil dieses Prozesses während der Serien. „Frei“ bedeutet ohne diesen Prozess. Die normale Hintergrundlast von Windows bleibt bestehen.

### Zeit und Wiedergabe

Zeitnull liegt unmittelbar vor dem Schreiben der Anfrage. Der erste Ton ist der Beginn des ersten 10-ms-Fensters mit mindestens −40 dBFS RMS im empfangenen PCM, auf die Wiedergabezeit umgerechnet. Das berücksichtigt Paketankunft, Vorlauf und eventuelle Wartezeit vor diesem Fenster. Ein Paket mit Stille allein erfüllt das Kriterium noch nicht.

Die simulierte Wiedergabe beginnt beim ersten Paket. Jedes Paket verlängert das verfügbare Audio um Samplezahl geteilt durch Abtastrate. Trifft das nächste Paket nach diesem Ende ein, zählt jede positive Differenz als Unterlauf und die Wiedergabe setzt bei dessen Ankunft wieder ein. Im Signal enthaltene Pausen bleiben Teil der Audiodauer. Die Gesamtzeit endet bei `AudioStop`. RTF ist die Summe der Gesamtzeiten geteilt durch die Summe der Audiodauern. Auch bei einem RTF unter 1 kann zwischendurch Audio fehlen.

### Ressourcen

- **Laden** reicht von der Dienstmeldung „Lade“ bis „bereit“, einschließlich Referenzverarbeitung bei Qwen06, Aufwärmsatz und Öffnen des Ports. **Ab Start** beginnt bereits vor dem Prozessstart. Beide Zeiten schließen das Kopieren des Piper-Modells aus. Bereitschaftsspeicher nach `Describe` vor der ersten Messanfrage. Alle drei Startkennzahlen gelten jeweils für den gesamten Durchlauf. Sie stehen als Mittel der drei Starts auch bei den Teilgruppen in der TSV. Der Dateicache des Betriebssystems wurde nicht geleert.
- **Working Set** ist der aktuell im RAM befindliche Speicher einschließlich gemeinsam nutzbarer Seiten. **Private Bytes** ist der privat zugesicherte virtuelle Speicher. Diese Werte dürfen nicht addiert werden. psutil liest `rss` und `private` vor, nach und mit 10 ms angeforderter Wartezeit während jeder Anfrage. Die Tabellen nennen das höchste beobachtete Ergebnis je Gruppe und Speicherart. Kurze Spitzen zwischen Stichproben und die Ladephase sind darin nicht enthalten.
- **CPU** ist die summierte User- und Kernelzeit des Dienstes während der Anfragen, geteilt durch die summierte Gesamtzeit und 32. Auch mit Kernbindung ist der Nenner der ganze Rechner. Vier voll ausgelastete logische Prozessoren entsprechen 12,5 %. Bei den sehr kurzen Piper-Anfragen wirkt sich die Auflösung der CPU-Zeit stärker aus.

### Kerne und GPU-Kontrolle

PC 1 hat einen Ryzen 9 9950X3D mit 16 physischen Kernen und 32 logischen Prozessoren. `GetLogicalProcessorInformationEx(RelationProcessorCore)` liefert in Prozessorgruppe 0 die 16 SMT-Paare (0, 1), (2, 3), …, (30, 31). psutil bestätigt die Anzahl und die erlaubten Prozessoren. Nur der Dienst wird vor dem Modellladen gebunden. **4 Kerne** nutzt 0, 2, 4, 6 und **2 + SMT** nutzt 0, 1, 2, 3. Beide Varianten haben vier Threads und keine künstliche Last. Das Skript kontrolliert die Affinität vor und nach den Anfragen und speichert die Topologie und die tatsächlich erlaubten Prozessoren in jedem Durchlauf.

[bau.py](../runde3/bau.py) setzt Release, `GGML_NATIVE=ON`, `GGML_OPENMP=OFF`, `GGML_CCACHE=OFF`, `BUILD_SHARED_LIBS=OFF` und `QWEN_SHARED=ON`. Der lokale CMake-Cache bestätigt `GGML_CPU=ON` und deaktivierte CUDA-, HIP-, Vulkan-, Metal-, OpenCL-, SYCL- und WebGPU-Backends sowie `GGML_BACKEND_DL=OFF`. Der native Build verwendet laut `build.ninja` tatsächlich `/arch:AVX512`, obwohl der separate Schalter `GGML_AVX512` im Cache auf OFF steht. Verlinkt sind ggml, ggml-base und ggml-cpu. [Die Dienstbindung](../../dienst/qwen06.py) verlangt explizit das Gerät `CPU` und setzt `HOMI_THREADS`.

Auf PC 1 war kein `nvidia-smi` im Suchpfad. [gpu.ps1](gpu.ps1) prüfte deshalb beim [ersten Durchlauf mit acht Threads ohne Zusatzlast](messdaten/qwen06-8-frei-1.json) die Windows-Leistungszähler `\GPU Engine(*)\Utilization Percentage`. Zehn Stichproben mit je 833 gültigen Zählern ergaben keine dem Dienst zugeordnete GPU-Engine. Für den Dienst steht deshalb beim Maximum `null`. Der jeweils höchste Einzelzähler des Gesamtsystems lag bei 41,4–42,2 %. Das ist Aktivität anderer Prozesse. Die Stichproben allein würden kurze Aktivitäten übersehen. Zusammen mit Gerätewahl, Build und Dienstprotokoll bestätigen sie die CPU-Ausführung. Die Zählerabfrage selbst kann den ersten Durchlauf etwas belasten.

## Übertragbarkeit

Die Affinität begrenzt nur die verfügbaren logischen Prozessoren des Dienstes. Windows und andere Prozesse können weiterhin auf die übrigen Kerne ausweichen. Takt, Cache, AVX-512, Speicherbandbreite, Leistungsaufnahme und Thermik entsprechen weiterhin PC 1. Ein Mini-PC ohne AVX-512 benötigt einen passenden Build. Wie sich ein kompakter Rechner bei Dauerlast verhält, muss auf der Zielhardware geprüft werden. SHA-256 bildet die wechselnde Last und Speicherzugriffe einer realen Sprachpipeline nur teilweise ab.

Die 54 Anfragen pro Konfiguration wiederholen dieselben 18 Texte in fester Reihenfolge. Gerade bei den langen Antworten beruhen neun Werte auf nur drei Texten. Gemessen ist der warme Sprachdienst mit simulierter Echtzeitwiedergabe. Zuhören, Erkennung, Netzwerk zum Endgerät, Audiohardware und Lautsprecher fehlen. Die gesamte 2,5-s-Grenze ist damit ungeprüft.

## Prüfung auf PC 1

Alle 36 Durchläufe und 648 PCM-Aufnahmen sind geprüft. Die 18 Qwen06-Dienststarts meldeten das CPU-Backend sechsmal mit acht und zwölfmal mit vier Threads. Pro Text waren die Qwen06-PCM-Prüfsummen in allen 18 Läufen identisch. Alle Dienst- und Lastprozesse wurden nach jedem Lauf beendet und geprüft. Die abschließende Kontrolle fand auf den 36 verwendeten Ports keinen Listener. Die temporären Piper-Kopien sind entfernt.

Beim ersten Testlauf fehlte in den synthetischen Testdaten das Feld für die Systemlast (`KeyError: 'system_prozent'`). Nach Ergänzung dieses Felds bestanden alle drei Tests. Die Messdaten blieben unverändert.

## Nachvollziehen

Aus `cpu-allein` in einem eigenen PowerShell-Fenster auf PC 1. Python 3.12.15 aus Runde 3, NumPy 2.5.4, psutil 7.2.2, Wyoming 1.12.0 aus dem Dienst, ONNX Runtime 1.31.0 und Piper 1.8.0. Das lokale Piper-Paket wird aus der in Runde 2 eingetragenen Umgebung an den Suchpfad des Dienstes angehängt. Die übrigen Abhängigkeiten kommen weiterhin aus dem Dienst-Interpreter. Keine Installation oder Downloads erforderlich.

```powershell
. ([scriptblock]::Create((Get-Content ..\runde3\lokal.ps1 -Raw)))
$start = Get-Content ..\runde2\skripte\start.py -Raw -Encoding UTF8
$ppy = [regex]::Match($start, '(?m)^PPY = Path\("([^"]+)"\)').Groups[1].Value
$env:HOMI_PIPER_SITE = Join-Path (Split-Path (Split-Path $ppy)) 'Lib\site-packages'
& $py -B -X utf8 -m unittest -v test_messung
& $py -B -X utf8 auswerten.py
```

[auswerten.py](auswerten.py) benötigt für die reine JSON-Auswertung nur die Python-Standardbibliothek. Es prüft alle Läufe, berechnet die Wiedergabe aus den Paketen nach, schreibt [ergebnisse.tsv](ergebnisse.tsv) neu und gibt die Tabellen als Markdown aus. Für eine neue Messung die bisherigen Messdaten separat aufbewahren und mit leerem Ordner `messdaten` starten. `--fortsetzen` überspringt vorhandene JSON-Dateien nach einer Unterbrechung.

```powershell
& $py -B -X utf8 -u messen.py
& $py -B -X utf8 auswerten.py --wav
```

Die optionale WAV-Prüfung benötigt die lokalen Aufnahmen unter `.laufzeit`. Sie vergleicht die PCM-Prüfsummen, bestimmt die Hörschwelle neu und kontrolliert die Ergebnisse gegen die Zeitreihen. Aufnahmen und Laufzeitdateien bleiben lokal.
