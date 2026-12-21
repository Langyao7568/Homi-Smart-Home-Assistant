# Qwen06 auf vier CPU-Threads

## Box-Reihe: 8-Kern-Mini-PC ohne Grafikkarte (#77)

**Ziel:** Für die Stimme bleibt im 2,5-s-Budget nach einem Gerätebefehl etwa 1 s bis zum ersten Ton, und es darf nicht stocken. Der Klang darf hörbar nicht schlechter werden.

**Ergebnis:** Mit 8 Threads erfüllt basis das Ziel fast. Ohne Fremdlast kommt der erste Ton nach 0,87 s (P90), unter Last nach 1,01 s, beides ohne Stocken.

- Die Quantisierung des Talkers bringt keinen früheren ersten Ton. Sie spart rund 0,6–0,7 GiB RAM, verändert aber die Stimme.
- Der adaptive Startpuffer wartet auf 8 Kernen unter Last unnötig lange.

Messung am 21.12. auf PC 1, nur auf der CPU. 18 Antworten × 3 Wiederholungen je Fall. Die Rohdaten liegen in [ergebnisse-box.tsv](ergebnisse-box.tsv), der Klang in [klang-box.tsv](klang-box.tsv) und [klang-box-sprache.tsv](klang-box-sprache.tsv). Start mit [messen_box.ps1](messen_box.ps1).

**Betriebsfälle:**
- `8k`: 8 physische Kerne, ein Thread je Kern, ohne Last.
- `8k-last`: dieselben 8 Kerne samt SMT-Partnern, dazu 8 SHA-Threads auf denselben 16 logischen Prozessoren.

| Ansatz | Erster Ton P90, 8k / 8k-last | RTF, 8k / 8k-last | Stocken (Unterläufe), 8k / 8k-last | RAM (Working Set max.) | Klang |
|---|---:|---:|---:|---:|---|
| **basis, 8 Threads, Startmodus fest** | **0,87 / 1,01 s** | **0,65 / 0,90** | **0 / 0** | 4,2 GiB | Referenz: Whisper 7/7, F0 332 Hz, Spanne 11,1 HT |
| adaptiv, 8 Threads | 0,83 / 1,75 s | 0,65 / 0,93 | 0 / 0 | 4,2 GiB | bitgleich mit basis |
| q4-nativ (Talker Q4_K_M) | 0,91 / 1,08 s | 0,57 / 0,81 | 0 / 1 | 3,5 GiB | verändert: Whisper 4/7 („Humi“, „zieht ihr“, „geeinigt“), F0 320 Hz, Spanne 10,2 HT |
| q5-nativ (Talker Q5_K_M) | 0,91 / 1,12 s | 0,59 / 0,87 | 0 / 0 | 3,7 GiB | verändert: Whisper 6/7 („Homie“), F0 348 Hz, flachere Melodie (8,8 HT) |
| Zum Vergleich: basis mit 4 Threads unter Last | 1,20 s | 1,20 | 88 | 4,2 GiB | Referenz |
| q4-nativ / q5-nativ mit 4 Threads unter Last | 1,24 / 1,42 s | 1,13 / 1,28 | 36 / 227 | 3,5 / 3,7 GiB | wie oben |

**Bewertung der übrigen Ansätze:**

| Ansatz | Urteil |
|---|---|
| Threads und Kernbindung | Der größte Hebel. Mit 8 statt 4 Threads verschwinden die Unterläufe, und der RTF sinkt von 1,20 auf 0,65–0,90. |
| Kleinere erste Blöcke (`rampe-nativ`) | Verworfen, auf dem Basis-Rechenweg ohne Gewinn (siehe unten). |
| Vocoder/Codec separat (`pipeline`, `faltung`, Codec Q8_0) | Verworfen: mehr Unterläufe, oder der Klang ändert sich (Runde 2). |
| Satzweise vorausrechnen | Läuft bereits im Dienst: Streaming und ein Produzent rechnen die Folgesätze voraus. |
| Häufige Antworten zwischenspeichern | Das erledigt der vorhandene HA-TTS-Cache. Ein Treffer klingt bitgleich, und der erste Ton kommt praktisch ohne Synthesezeit. Das gilt nur für exakt wiederkehrenden Text. |
| ONNX Runtime / OpenVINO | Nicht gemessen. Aufwand mehrere Tage, kein belegter Vorteil gegenüber ggml (Abschnitt 6 unten). |
| torch.compile, Kernel-Fusion | Passt nicht, weil der Dienst ggml/C++ nutzt und kein PyTorch. |

**Empfehlung für die Box:**
- Talker Q8_0 und Codec F32 bleiben unverändert.
- `--qwen-threads 8` und `--qwen-start fest`.
- Der HA-TTS-Cache bleibt aktiv.

`adaptiv` ist für den Betrieb mit 4 Threads gedacht. Bei RTF unter 1 kostet es auf 8 Kernen unter Last 0,75 s. q4 oder q5 kommen nur infrage, wenn der Speicher knapp wird, und nur nach einem Hörtest durch den Auftraggeber.

**Hörproben:** Sie liegen nur lokal in `vergleich/box/`, nicht im Repo: 6 Sätze × basis/q4-nativ/q5-nativ, normalisiert auf −23 dBFS.

**Grenzen:**
- PC 1 hat mehr Takt, mehr Cache und mehr Speicherbandbreite als ein Mini-PC. Ein echtes 8-Kern-Gerät wird langsamer sein, das letzte Wort hat deshalb eine Messung auf der Box selbst.
- Der Wert für 8k-last liegt mit 1,01 s knapp über 1 s: 47 von 54 Antworten bleiben unter 1 s ohne Lücke.
- Die Zeiten stammen aus dem Wyoming-Loopback, ohne Netzwerk und Lautsprecher.

**Fremdlast-Grenze:** Der Hintergrund-Client eines Spiels und Systemdienste hielten die fremde CPU-Last dauerhaft über 5 %. Deshalb liefen `kontrolle`, `q4-nativ`, `q5-nativ` und eine adaptiv-Wiederholung mit der Grenze 8 % (`HOMI_FREMD_GRENZE=8`). Jede JSON-Datei vermerkt die Grenze sowie die Fremdlast vorab und während des Laufs. Gemessen wurden 2,2–7,8 % vorab und 2,5–7,3 % während des Laufs.

Die Kontrollreihe (`kontrolle`, basis, 8k) unter der 8-%-Regel liegt beim P90 um 2,2 % über basis bei 5 % (0,886 statt 0,867 s), beim RTF um 8,9 % (0,706 statt 0,648). Für die RTF-Werte von q4/q5 gilt deshalb ein Vorbehalt: Sie können bis etwa 9 % zu ungünstig sein. Der P90-Vergleich bleibt innerhalb von 5 %.

## rampe auf Basis-Rechenweg

### Gebaut und geprüft

**Beide nativen Varianten liefern für alle sieben Prüfantworten exakt das PCM von `basis`.** Das gilt auch für die Fragen 06 und 14. [18 Hördateien mit Anleitung](vergleich/rampe-nativ/LIESMICH.md) · [Klangübersicht](klang-rampe-nativ.tsv) · [Einzelwerte und Transkripte](klang-rampe-nativ-sprache.tsv)

| Variante | PCM gleich | Whisper exakt | Trefferwert | Mittlerer F0-Median in Hz | Mittlere Spanne in Halbtönen |
|---|---:|---:|---:|---:|---:|
| basis | 7/7 | 7/7 | 100 % | 332,06143 | 11,11347 |
| rampe-nativ | 7/7 | 7/7 | 100 % | 332,06143 | 11,11347 |
| rampe-nativ-adaptiv | 7/7 | 7/7 | 100 % | 332,06143 | 11,11347 |

**Aufbau.** Die vorhandene `bau-nativ/qwen.dll` enthält den Schalter für die Blockfolge aus [port_patch.py](port_patch.py). CMake-Cache und Ninja-Regeln stimmen bei den Rechenflags mit dem Basis-Build aus Runde 3 überein. Beide nutzen Release, `GGML_NATIVE=ON` und `/arch:AVX512`, ohne OpenMP, llamafile, AVX-VNNI oder AVX512-VNNI. Ein Neubau war nicht nötig. [prototyp.py](prototyp.py) aktiviert für `rampe-nativ` allein `HOMI_KURZ=1`. Der feste Pool, die KV-Wiederverwendung, die Pipeline und der Sonderpfad für Faltungen bleiben aus. Talker Q8_0, Codec F32, volle Referenz, Seed 8 und der bisherige Startpuffer bleiben gleich.

Alle zehn Einzelsätze begannen vor dem Stillenschnitt mit **1/1/1/2/2/4 Frames**, danach höchstens vier Frames und bei Bedarf kleinere Restblöcke. `rampe-nativ-adaptiv` ergänzt den unveränderten Startpuffer von `adaptiv` für die ganze Antwort. Seine vorsichtige Reserve von 640 ms bleibt erhalten, obwohl die neuen Blöcke höchstens 320 ms Audio enthalten.

**Ursache der alten Klangabweichung.** [blockprobe.py](blockprobe.py) liest für Satz 06 die 16 Sprachcodes je Frame vor der Dekodierung über `codes-full` und vergleicht das getrimmte 16-Bit-PCM danach. Jede Ausgabe stimmt mit ihrer Kontrollaufnahme ohne Diagnose überein. `nativ` bezeichnet hier nur die Kontrollrechnung mit der lokalen nativen DLL, normaler Blockfolge und ohne festen Pool. [Blockfolgen und Differenzen](klang-rampe-nativ-blockprobe.tsv)

| Vergleich | Geändert | Abweichende Codes | Abweichende PCM-Samples |
|---|---|---:|---:|
| basis → nativ | Lokale DLL, gleiche Rechenflags | 0 / 304 | 0 / 31.680 |
| nativ → rampe-nativ | Nur Blockfolge | 0 / 304 | 0 / 31.680 |
| nativ → pool | Nur fester Pool | 0 / 304 | 0 / 31.680 |
| pool → simd | llamafile und VNNI | 253 / 256 | 25.102 / 29.040 |
| simd → rampe | Nur Blockfolge | 0 / 256 | 6.251 / 29.040 |

Beim Wechsel zu SIMD entstanden 16 statt 19 Frames. Die Tabelle vergleicht dort nur die gemeinsame Länge. Schon die Sprachcodes unterscheiden sich. Der feste Pool allein zeigte diesen Effekt nicht. Bei gleicher SIMD-DLL änderte die kleinere Blockfolge trotz identischer Codes das PCM um bis zu 26 Stufen. Die Abweichung entsteht hier beim Dekodieren. Ein Einfluss der Blockfolge auf den Sampler war in keinem der beiden Builds zu sehen. Welche einzelne Codec-Operation die Differenz verursacht, ist offen.

**Auf dem Basis-Rechenweg genügen die echten kleinen Codec-Blöcke.** Eine nachträgliche Aufteilung der Ausgabe war für diese Proben entbehrlich. Die Gleichheit ist für die geprüften Texte und vier Threads belegt. Für andere Texte oder Threadzahlen steht der Nachweis aus.

**Klangprüfung ohne Zeitlauf.** [hoerprobe.py](hoerprobe.py) erzeugte die Antworten 00, 02, 03, 06, 07, 14 und 16 je Variante separat, seriell mit vier Threads und BelowNormal. [qualitaet.py](qualitaet.py) verglich sie mit den archivierten Basis-WAVs aus `4-last-1`. PCM und F0 stammen aus den 24-kHz-Originalen, die Spanne P10–P90 aus den auf −23 dBFS RMS abgeglichenen 44,1-kHz-Kopien. Bei identischem WAV-Hash wurden die vorhandenen lokalen Whisper-Transkripte übernommen. Die WAVs enthalten die Synthese ohne Wartezeit. Der adaptive Handler wurde separat mit Testpaketen für ganze Antworten und Textströme geprüft. Mit simulierter Uhr bündelte der Startpuffer außerdem die echten PCM-Pakete von Satz 06 ohne Änderung der Samples.

Für die Wiederholung der Klangprüfung im Arbeitsordner in einer eigenen PowerShell mit dem vorhandenen lokalen Bestand gelten diese Befehle.

~~~powershell
. ([scriptblock]::Create((Get-Content -LiteralPath ../runde3/lokal.ps1 -Raw -Encoding UTF8)))
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
$env:PYTHONUTF8 = '1'
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = '4'
& $py -B -u hoerprobe.py rampe-nativ rampe-nativ-adaptiv
& $py -B -u blockprobe.py
& $py -B qualitaet.py --rampe-nativ --python $whisper
& $py -B -m unittest test_messung test_prototyp test_runde2 test_rampe_nativ
~~~

### Noch zu messen

**Kein Zeitlauf gestartet.** Ton P90, RTF und Unterläufe beider nativer Varianten sind offen. Ob die nativen Varianten wie die SIMD-Rampe unter Last 54/54 Antworten lückenlos abspielen, muss der Zeitlauf zeigen. Das Ziel bleibt Ton P90 ≤ 2,5 s und null Unterläufe.

Nur für den später freigegebenen Lauf in einer neuen PowerShell mit normaler Priorität ist [messen_rampe_nativ.ps1](messen_rampe_nativ.ps1) vorgesehen.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\messen_rampe_nativ.ps1
~~~

Der Befehl wählt ausschließlich `basis`, `rampe-nativ` und `rampe-nativ-adaptiv`. Jeweils drei Durchgänge mit 18 Antworten in allen fünf Betriebsfällen (vier Threads mit Last, frei, vier Kerne, zwei Kerne mit SMT sowie acht Threads frei). [messen.py](messen.py) überspringt vorhandene Ergebnisse und prüft vor jeder fehlenden Reihe die Ruhe mit [ruhe.py](ruhe.py). [auswerten.py](auswerten.py) prüft danach Vollständigkeit und WAVs und schreibt getrennt `ergebnisse-rampe-nativ.tsv`, `profil-rampe-nativ.tsv` und `grundlast-rampe-nativ.tsv`.

**Planungswert etwa 45–55 Minuten bei freiem Rechner.** Die 15 Basisreihen samt WAVs liegen geprüft vor. Es bleiben 30 Starts und 540 Anfragen. Die archivierten Reihen für `basis` und `adaptiv` ergeben mit Dienststart, Ruheprüfung und Lastvorlauf zusammen rund 43 Minuten. Die Schätzung enthält Reserve für die geänderte Blockfolge und die Auswertung. Fremdlast und Wiederholungen können den Lauf verlängern.

## Nachtmessung und Klangprüfung

**Zur Hörfreigabe liegt [der Vergleich mit 18 WAVs](vergleich/rampe/LIESMICH.md) bereit.** `rampe` erreicht das Ziel auch auf zwei Kernen mit SMT. Die Stimme weicht von der Basis ab, besonders bei den kurzen Fragen 06 und 14. Wer den bisherigen Klang exakt behalten möchte, hat mit `adaptiv` eine Alternative für den Lastfall mit vier ungebundenen Threads. [Empfehlung für den Dienst](#empfehlung-für-den-dienst)

### Vier Threads unter Last

Auszug aus [ergebnisse.tsv](ergebnisse.tsv), jeweils `4 / last / gesamt`, 18 Antworten × 3 Wiederholungen. Das Ziel verlangt **Ton P90 ≤ 2,5 s und null Unterläufe**. Von den 21 Varianten bestehen genau `rampe`, `adaptiv` und `q4` bis `q6`. Der frühere Favorit `kombi2` scheitert wie `pipeline` und `faltung` an Unterläufen.

| Variante | Ton P90 | Lückenlos | Unterläufe | RTF |
|---|---:|---:|---:|---:|
| basis | 1,20 s | 17/54 | 88 | 1,20 |
| simd | 1,26 s | 45/54 | 9 | 1,07 |
| **rampe** | **1,23 s** | **54/54** | **0** | **1,03** |
| **adaptiv** | **2,29 s** | **54/54** | **0** | **1,15** |
| q4 | 0,92 s | 54/54 | 0 | 0,82 |
| q5 | 0,95 s | 54/54 | 0 | 0,89 |
| q6 | 1,10 s | 54/54 | 0 | 0,93 |
| kombi2 | 2,29 s | 33/54 | 104 | 1,58 |
| pipeline | 1,83 s | 0/54 | 246 | 1,64 |
| faltung | 1,24 s | 1/54 | 214 | 1,26 |

Der separate Fall **zwei Kerne mit SMT ohne künstliche Last** ergibt für `rampe` 54/54 lückenlos bei P90 1,22 s und RTF 1,04. `adaptiv` erreicht dort 36/54 bei P90 2,30 s und RTF 1,44. Alle Laufzeitwerte stammen aus der Nachtmessung. Für die Klangprüfung wurden nur vorhandene Aufnahmen und Profile ausgewertet.

### Klang von Rampe und adaptivem Start

[Qualitätstabelle](klang-rampe.tsv) · [Einzelwerte und Whisper-Transkripte](klang-rampe-sprache.tsv) · [Höranleitung](vergleich/rampe/LIESMICH.md)

| Variante | PCM gleich zur Basis | Whisper exakt | Trefferwert | F0-Median in Hz | Spanne in Halbtönen |
|---|---:|---:|---:|---:|---:|
| basis | 7/7 | 7/7 | 100 % | 332,06 | 11,11 |
| rampe | 0/7 | 6/7 | 98,98 % | 348,37 | 9,65 |
| adaptiv | 7/7 | 7/7 | 100 % | 332,06 | 11,11 |

Wie im [Kurztest](kurztest.tsv) zählen 0, 2, 3, 6, 7, 14 und 16. Je Variante war die WAV jeder Prüfantwort über alle drei Lastwiederholungen bytegleich. Ausgewertet wurde Wiederholung 1 mit [qualitaet.py](qualitaet.py). PCM-Vergleich und F0 vor Pegelabgleich bei 24 kHz, Spanne P10–P90 nach Pegelabgleich bei 44,1 kHz, jeweils Mittel der Antwortwerte. Whisper lief lokal für die sieben Rampen-WAVs. Bei gleichem WAV-Hash wurden vorhandene Transkripte verwendet.

Bei `rampe` schrieb Whisper in Antwort 2 „minus 2“ statt „minus zwei“. Die Wortwertung unterscheidet die Schreibweisen. Bei 06 und 14 liegt der F0-Median jeweils rund 108 Hz über der Basis, bei 00 dagegen rund 59 Hz darunter. **Adaptiv ist in allen 54 Lastaufnahmen bytegleich mit der Basis.** Der neue Startpuffer beeinflusst die Wiedergabe im Dienst. Die Wartezeit ist in der Datei nicht enthalten.

### Blockgrenzen und Knackser

**Die Abweichungen zur Basis ziehen sich durch die Sätze.** Bei 97,23 % der verglichenen Samples außerhalb der Grenzfenster unterscheidet sich das PCM. Dafür wurden die zehn Einzelsätze jeweils am getrimmten Anfang ausgerichtet, auf die gemeinsame Länge begrenzt und die 5-ms-Fenster beider Varianten ausgespart. Unterschiedliche Sprechdauern begrenzen den direkten Vergleich. Der Anteil ist kein Maß für die Hörbarkeit.

Für den Einfluss der Blockfolge dient `simd` als Kontrolle. Gleiche SIMD-DLL, gleicher Pool, Talker Q8_0, Codec F32, volle Referenz und Seed 8 wie bei `rampe`, aber normale Blockfolge. Satzlängen und Stillenschnitte stimmen hier samplegenau überein. Das Differenzsignal zur Rampe liegt **innerhalb** der Grenzfenster bei −94,33 dBFS RMS und **außerhalb** bei −93,50 dBFS RMS. Die andere Blockfolge allein erklärt die großen Klangunterschiede zur Basis in diesen Proben kaum.

| Übergang | Anzahl | Sprung Median / Maximum | 5-ms-Pegel Median in dBFS | Größter Sprung relativ zur Umgebung |
|---|---:|---:|---:|---:|
| basis, alle Blockgrenzen | 55 | 178 / 2.747 | −33,65 | 2,775× |
| rampe, alle Blockgrenzen | 87 | 202 / 2.456 | −28,94 | 2,275× |
| davon bis einschließlich Frame 3 | 13 | 247 / 1.305 | −36,44 | 1,756× |
| davon zusätzliche Grenzen gegenüber simd | 39 | 247 / 2.456 | −26,72 | 2,275× |
| basis, Satzwechsel | 3 | 21 / 79 | −55,39 | 1,885× |
| rampe, Satzwechsel | 3 | 0 / 0 | −102,65 | 0× |

[Alle Übergänge](klang-rampe-grenzen.tsv) ergeben sich aus den DLL-Blocklängen je Satz abzüglich Stillenschnitt, ohne Aufwärmsatz. So erfasst die Prüfung auch je zwei Grenzen pro Variante, die der 30-ms-Vorlauf im ersten Ausgabepaket einschließt. `sample` zählt ab null in der 24-kHz-Antwort. `frame` zählt die Codec-Frames vor dem Schnitt, null markiert Satzwechsel. Die beiden „davon“-Zeilen überschneiden sich.

Der Sprung ist die absolute Differenz der benachbarten 16-Bit-Samples. Der Pegel umfasst 60 Samples davor und 60 danach, `-inf` bedeutet digitale Stille. `lokal` teilt den Sprung durch den RMS der übrigen 118 Sample-Differenzen im Fenster, bei Stille steht null.

**Kein Hinweis auf zusätzliche Knackser durch die Rampe.** An allen 87 Grenzen weicht der Sprung um höchstens zwei PCM-Stufen von `simd` an derselben Stelle ab. An den 39 zusätzlichen Grenzen beträgt der Pegelunterschied höchstens 0,011 dB. Selbst der größte Sprung in Antwort 2 liegt ohne Blockwechsel dort schon bei 2.454 statt 2.456 Stufen. Die Hörfreigabe bleibt offen.

## Runde 2 · Versuchsaufbau und frühere Kurztests

[messen_alles.ps1](messen_alles.ps1) erfasst mit `--alle` alle registrierten Varianten mit Ruheprüfung, fünf Betriebsfällen, drei Wiederholungen und 18 Antworten. Die damalige Planung galt für 21 Varianten. Heute sind auch die beiden nativen Rampen registriert. Für ihren getrennten Vergleich gilt der [eigene Startbefehl](#noch-zu-messen).

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\messen_alles.ps1
~~~

**Planungswert rund 9–12 Stunden** bei freiem Rechner. Für 315 Dienststarts und 5.670 Anfragen ergeben die alten fünf Reihen hochgerechnet einschließlich Start, Ruheprüfung und Lastvorlauf rund acht Stunden. Dazu kommen Cachebefüllung, Variantenstreuung und Whisper. Wartezeiten bei Fremdlast und Wiederholungen können die Schätzung überschreiten. Der Befehl gilt nur für den neuen PowerShell-Prozess. Ein Neustart überspringt bereits erfolgreiche Reihen.

### Gebaut und geprüft

| Variante | Vergleich und Funktion |
|---|---|
| `adaptiv` | `basis` mit neuem Startpuffer, identische DLL |
| `pipeline` | `pool` mit getrennten CPU-Backends und direkter Übergabe des Decoderergebnisses |
| `faltung` | `pool` mit spezialisiertem im2col für Faltungen mit sieben Stützstellen |
| `kombi2` | `pipeline` mit `faltung` und adaptivem Start, ohne KV-Präfix, Prioritätsanhebung oder Satzcache |

**Startpuffer.** Der [Prototyp](prototyp.py) schätzt je normalisiertem Satz die PCM-Dauer nach Stillenschnitt als `0,448374 + 0,048868 × Zeichen` in Sekunden. [simulation.py](simulation.py) rekonstruiert aus den 26 Satzlängen in Frames und den Paketgrößen die getrimmten Satzdauern, prüft alle drei Wiederholungen und passt die Gerade einmal an die 26 Paare an. Kalibrierung und Simulation verwenden dieselben Texte.

Die letzten vier Intervalle vollständiger Frameblöcke liefern den gleitenden RTF. Das erste angeschnittene Paket je Satz zählt zum Vorrat. Für die Rate zählt es erst über die stabilisierende Schätzung aus der gesamten bisherigen Erzeugung. Sicherheitszuschläge sind 15 % auf den RTF, 12 % auf die geschätzte Dauer und 50 ms auf den Bedarf. Der Vorrat deckt den nächsten Block mit bis zu acht Frames, das Defizit bei RTF über eins und je Folgesatz zusätzlich 0,55 Audio-Sekunden mal RTF für Prefill und Stillenschnitt. Die Zuschläge sind Annahmen.

Die Ausgangsversion synthetisiert Folgesätze während des Abspielens, wartet aber vor dem nächsten Satz auf die bisherige Startpause und die Übertragung. Jetzt berechnet ein Produzent alle Sätze fortlaufend mit demselben Modell. Eine zweite Aufgabe sendet das PCM in Reihenfolge. Die Frist läuft einmal ab Anfrageeingang. Vollständig erzeugte Antworten gehen sofort raus. Bei stückweiser Texteingabe beginnt die Synthese mit den verfügbaren Sätzen. Die Ausgabe wartet auf das Textende oder die Frist.

**Grenze des Puffers.** Ein eigener Timer gibt vorhandenes PCM spätestens nach 2,25 s frei, auch zwischen Paketen. Für das interne Tonlimit von 2,3 s bleiben 30 ms PCM-Vorlauf und 20 ms Ausgabereserve. Fehlt hörbares PCM, geht das erste nutzbare Paket sofort nach Eintreffen raus. Späte Erzeugung, blockierte Ausgabe und die Laufzeit am Endgerät kann der Puffer nicht begrenzen.

### Simulation der alten Lastpakete

| Gesamt-RTF | Alle drei Wiederholungen bestanden | Einzelantworten bestanden |
|---:|---|---:|
| 1,5 | 1, 5–14 | 34/54 |
| 1,2 | 0–17 | 54/54 |
| 1,0 | 0–17 | 54/54 |
| 0,8 | 0–17 | 54/54 |

[Je Antwort und RTF](simulation.tsv) steht die Anzahl erfolgreicher Wiederholungen von null bis drei. Bei 1,5 gelingt Antwort 2 einmal. Die sechs mehrsätzigen Antworten 0, 3, 4, 15, 16 und 17 scheitern in allen Wiederholungen.

Die Simulation zieht nur beim ersten Paket die alte Sollwartezeit ab. Sie skaliert alle Ankunftszeiten und AudioStop mit demselben Verhältnis aus Ziel-RTF und archiviertem Gesamt-RTF. Audiolängen, Vorlauf und Unterschiede zwischen Antworten bleiben erhalten. Spätere Pakete können die alte Warteschlange enthalten. Der Puffer sieht immer nur die bis dahin gelieferten Pakete. Hinterher muss für jedes Paket die Ankunft vor oder am Ende des bis dahin abspielbaren PCM liegen, der erste Ton spätestens bei 2,5 s. Das Hundertstelraster ergibt lückenlosen Betrieb bis 1,20. Die rechnerische Obergrenze des knappsten Pakets liegt bei rund 1,204. Geänderte Paketabstände durch die Pipeline können diese Grenze verschieben.

### Port und Rechenschritte

In `pipeline-tts.cpp` dekodiert der bisherige Flush synchron nach Talker und Predictor. [port_patch.py](port_patch.py) ergänzt für einen CPU-Slot einen [Codec-Worker](codec_pipeline.h) mit eigenem ggml-Backend, Pool und Arbeitsspeicher. Der Talker füllt Block n+1, während der Codec Block n dekodiert. Bei vier Threads entfallen zwei auf jede Gruppe, im späteren Acht-Thread-Vergleich vier. Maximal ein Block ist in Arbeit. Der TTS-Worker ruft die Callbacks in Reihenfolge auf und wartet vor Wiederverwendung des Codepuffers und am Satzende. Eine Referenzextraktion wartet auf das Ende der laufenden Synthese. Die Stufenzeiten überlappen sich und dürfen später nicht addiert werden.

**Rechenaufwand aus den Tensorformen.** Pro Codec-Frame ergibt die Zählung der Matrixprodukte und Faltungen ungefähr folgende Anzahl von Multiplikationen mit Akkumulation. Elementweise Operationen, Speicherverkehr und Synchronisation sind ausgenommen. Die Zeitanteile innerhalb des Codecs sind offen.

| Teilgraph | Mio. MAC je Frame | Grundlage |
|---|---:|---|
| Quantizer-Projektionen und Vorfaltung | 1,8 | zweimal 256 × 512 und 3 × 512 × 1024 |
| Transformer samt Attention | 32,5 | acht Schichten, 16 Köpfe, Ringbreite 128, einschließlich Projektionen und MLP |
| ConvNeXt und zweistufiges Upsampling | 56,7 | 2× und 4×, 1024 Kanäle |
| DAC, Ein- und Ausgang | 45,3 | je eine Faltung der Breite 7 |
| DAC, transponierte Faltungen | 335,0 | Schritte 8, 5, 4 und 3 |
| DAC, Residualfaltungen der Breite 7 | 1.758,9 | je drei Faltungen bei 32, 160, 640 und 1920 Positionen mit 768, 384, 192 und 96 Kanälen |
| DAC, punktweise Residualfaltungen | 251,3 | dieselben Positionen und Kanäle, Breite 1 |

Die Breite-7-Residualfaltungen stellen rund 71 % der gezählten MAC. `gf_load_conv` lädt reguläre Faltungen bereits in F16. Der direkte CPU-Pfad packt Eingabefenster über im2col in F16, multipliziert und schreibt F32-Ergebnisse. Die transponierten Faltungen verwenden umsortierte F32-Gewichte und col2im. Eine weitere Präzisionsänderung ist offen. Die Streaming-Graphen werden bereits je Blockgröße und Spurzahl gespeichert, der ggml-Arbeitsspeicher wächst bei Bedarf.

`faltung` konvertiert je Kanal überlappende Eingaben einmal pro Teilstück und verwendet die F16-Werte mehrfach. Bei 256 Positionen sinkt die Zahl der Konvertierungen von 1.792 auf 262, 274 bzw. 310 bei Dilatation 1, 3 bzw. 9. Kurze Reste ohne Überlappung behalten die direkte Umwandlung. Die Matrixprodukte bleiben gleich. `pipeline` spart zusätzlich die native PCM-Kopie aus dem CPU-Graphen mit 7.680 Byte je Frame. Python kopiert wie bisher innerhalb des Callbacks.

### Klangprüfung ohne Zeitlauf

[Zusammenfassung](kurztest.tsv) · [Einzelwerte und Transkripte](kurztest-sprache.tsv) · [Hörproben](vergleich/)

| Variante | Whisper exakt | Trefferwert | F0 in Hz | Spanne in HT | PCM gleich zur Basis |
|---|---:|---:|---:|---:|---|
| Basis | 7/7 | 100 % | 332,06 | 11,11 | Referenz |
| q4 | 7/7 | 100 % | 351,15 | 9,04 | Nein, 0/7 |
| q5 | 7/7 | 100 % | 349,62 | 8,28 | Nein, 0/7 |
| q6 | 6/7 | 98,41 % | 343,70 | 9,21 | Nein, 0/7 |
| codec | 7/7 | 100 % | 354,81 | 10,33 | Nein, 0/7 |
| ref3 | 6/7 | 98,41 % | 355,30 | 12,22 | Nein, 0/7 |
| komma | 7/7 | 100 % | 350,92 | 9,78 | Nein, 0/7 |
| pipeline | 7/7 | 100 % | 332,06 | 11,11 | Ja, 7/7 |
| kombi2 | 7/7 | 100 % | 332,06 | 11,11 | Ja, 7/7 |

Antworten 0, 2, 3, 6, 7, 14 und 16. Nur Antwort 2 löst die Kommatrennung aus. Die sechs Varianten mit verändertem Klang verwenden auch den SIMD-Build. Unterschiede zur Basis lassen sich daher nicht allein dem jeweiligen Parameter zuschreiben. Whisper schrieb bei `q6` und `ref3` in Antwort 0 „Homie“ statt „Homi“. Trefferwert ist der mittlere Wortfolgenvergleich nach Normalisierung. F0 und Spanne sind die Mittel der Mediane bzw. P10–P90-Abstände in Halbtönen. Identische WAVs verwenden das vorhandene Transkript. Der PCM-Vergleich erfolgt vor Pegelabgleich bei 24 kHz. Die 36 offen benannten Hörkopien zu 0, 3, 6, 7, 14 und 16 liegen neben den sechs Basisdateien bei 44,1 kHz und −23 dBFS RMS.

**Prüfstand.** Nativ und SIMD gebaut, C-ABI geprüft. Die Kurzsynthesen liefen direkt über die DLL. Bei beiden finalen Pipeline-Varianten war der Folgeauftrag nach einem Callback-Abbruch wieder PCM-identisch. Ein erster Kombinationsversuch mit SIMD und KV-Präfix fiel beim Vergleich nach Abbruch mit `AssertionError` auf. Die genaue Ursache ist offen. Daher nutzt `kombi2` den nativen Pfad ohne Präfix. Der [C++-Test](test_pipeline.cpp) prüft Überlappung, Blockfolge, Rest, Fehler und Abbruch. Die [Python-Tests](test_runde2.py) prüfen auch den Wyoming-Handler mit künstlichem Audio, die Freigabefrist und alle Hörpegel. 23 Tests bestanden. Kein neuer Download.

**Behobene Prüfprobleme.** Der erste Build mit umgeleiteter Ausgabe brach an der Warnung „vswhere.exe … konnte nicht gefunden werden“ ab. Der direkte Aufruf von `bau.py` lief einschließlich ABI-Tests durch. Der Whisper-Interpreter meldete zunächst `ModuleNotFoundError: No module named 'psutil'`, danach `Unable to open file 'model.bin'`. Der aufrufende Prozess setzt jetzt die Priorität, und der Modellpfad kommt vollständig aus der Konfiguration von Runde 2. Beim Zuordnen der alten Pakete ließ die erste lokale Prüfung für Antwort 0 zwei mögliche Satzenden zu (`AssertionError`, Kandidaten 6 und 1). Die Prüfung verlangt jetzt genau eine passende Aufteilung der gesamten Antwort.

## Runde 1 · Was bereits belegt ist

Die folgenden Zahlen beziehen sich auf die [bestehende Messung](../cpu-allein/LIESMICH.md). Der Gewinn ist die Differenz zur dortigen Vier-Thread-Reihe mit Last, bei identischen Texten. Historische Grundlast vor dem Lauf unbekannt. Für die neu vorbereiteten Varianten gibt es noch keine belastbaren Zeitgewinne. „Offen“ bedeutet ungeprüft.

| Ansatz | Ton P90 und Gewinn | RTF und Gewinn | Unterläufe | Qualität |
|---|---:|---:|---:|---|
| 4 Threads, Last, Basis | 1.449 ms | 1,513 | 239 | Basis |
| 4 Threads, frei | 1.174 ms, 274 ms | 1,199, 0,314 | 99 | PCM identisch |
| 4 physische Kerne, frei | 1.092 ms, 357 ms | 1,031, 0,482 | 14 | PCM identisch |
| 2 Kerne mit SMT, frei | 1.497 ms, −49 ms | 1,575, −0,062 | 243 | PCM identisch |
| 8 Threads, frei | 948 ms, 501 ms | 0,864, 0,649 | 0 | PCM identisch |
| Nur automatisches Warten abziehen, Last, Modellrechnung | 1.138 ms, 311 ms | kein unterstellter Rechengewinn | offen | PCM unverändert |
| 6 ideale Cachetreffer aus 18, Last, Modellrechnung | 1.406 ms, 42 ms | 1,209, 0,304 | 203 | PCM unverändert |

Die ersten fünf Zeilen sind unterschiedliche Betriebsbedingungen. Den Effekt allein der Bindung schätzt der Vergleich der freien Vier-Thread-Zeilen. Vier physische Kerne bringen gegenüber vier ungebundenen Threads 83 ms beim P90 und 0,168 beim RTF. Für die neue Abnahme zählen vier Threads **mit** definiertem Lastprozess. PCM enthält keine beim Abspielen auftretenden Unterläufe.

### 1 · Profil vor der Optimierung

[profil.py](profil.py) liest das lokale Konsolenprotokoll von cpu-allein in der Reihenfolge des alten Messplans. Zu jedem der 18 Dienststarts gehören ein Aufwärmsatz und 26 Satzaufrufe für 18 Antworten. Alle 486 Einträge stehen in [profil-alt.tsv](profil-alt.tsv), Aufwärmen als Antwort −1. Die Auswertung gleicht jede Antwort mit der Summe ihrer nativen Laufzeiten ab. Aufwärmen bleibt außerhalb der Mittelwerte. [Alle sechs Konfigurationen](profil.tsv)

| Stufe | 4 frei, ms/Satz | 4 Last, ms/Satz | 4 Last, ms/Frame | Anteil unter Last |
|---|---:|---:|---:|---:|
| Promptaufbau | 2,6 | 3,6 | – | 0,1 % |
| Talker-Prefill | 262,1 | 369,9 | – | 10,8 % |
| Talker-Decoding | 471,5 | 580,1 | 18,88 | 16,9 % |
| Code-Predictor | 804,4 | 830,0 | 27,01 | 24,2 % |
| Codec mit Zustandsübernahme und Callback | 1.180,2 | 1.650,8 | 53,72 | 48,0 % |
| Gesamt | 2.722,2 | 3.435,8 | – | 100 % |

Je Zeile 78 Sätze mit zusammen 2.397 generierten Frames je Konfiguration. Ein Frame entspricht 80 ms vor Stillenschnitt. Framezeiten sind Summen geteilt durch ausgegebene Frames. Der erste Talker-Schritt nutzt Prefill-Logits, der Code-Predictor erzeugt 15 weitere Codebücher pro Frame. Mittel bis zum ersten Codesatz unter Last 401 ms. Vom Eingang bis zum ersten nutzbaren Block rechnerisch rund 820 ms, dazu im Mittel 464 ms Puffer und 30 ms Vorlauf bis zum Ton. Die Pufferzeit überlappt mit der Synthese.

Der Dienst erzeugt Referenzcodes und Sprechervektor einmal. Der Codec stellt seinen Zustand aus einem Snapshot wieder her. Der Talker berechnet bisher alle 80 Positionen je Satz neu. Der Stillenschnitt arbeitet im Python-Empfänger parallel zur nativen Synthese. In den alten Daten sind allein 1,32 ms pro Antwort außerhalb der Summe der nativen Aufrufe sichtbar. Das ist kein Einzelzeitwert für den Schnitt. Der Prototyp protokolliert separat die Zeit bis zur Erkennung, die entfernte Dauer und die Wiederherstellung des Codec-Zustands. Entferntes PCM hat bereits Rechenzeit gekostet.

**Rechenbeispiel aus Runde 1.** Für RTF 0,8 müssen bei fester Audiolänge 47,1 % der Zeit entfallen. Selbst ein kostenloser Prefill ergäbe rechnerisch noch RTF 1,35. Ein doppelt so schneller Codec allein ergäbe rund 1,15. Halbiert man Codec, Talker-Decoding und Predictor gemeinsam, verbleiben rund 0,84. Damit hat ein zusätzlicher Gewinn beim Prefill einen konkreten Nutzen. Diese Werte nehmen konstante übrige Zeiten an.

### 2–5 · Vorbereitete Versuche

[Prototyp und Varianten](prototyp.py) · [Port-Änderungen](port_patch.py) · [Build](bau.py) · [Konvertierung](modelle.py) · [Größen und Prüfsummen](gewichte.json)

| Ansatz | Gezielter Vergleich | Gewinn Ton / RTF | Qualitätsrisiko |
|---|---|---|---|
| Talker Q4_K_M, Q5_K_M, Q6_K | `q4`, `q5`, `q6` gegen `simd`, Codec F32 | offen | Sampling und Satzdauer können sich ändern |
| Codec Q8_0 | `codec` gegen `simd`, Talker Q8_0 | offen | Referenzcodes und Wellenform prüfen |
| Threadpool | `pool` gegen `basis`, beide nativ | offen | PCM-Gleichheit prüfen |
| OpenMP | `omp` gegen `basis`, ohne eigenen Pool | offen | Zeitstreuung und PCM prüfen |
| VNNI und llamafile | `simd` gegen `pool` | offen | andere Summenreihenfolge möglich |
| AVX2 ohne AVX-512 | `avx2` mit llamafile gegen `simd` | offen | geänderte Arithmetik möglich |
| Prozesspriorität | `prio` gegen `simd`, nur eigener Dienst über Normal | offen | mögliche Konkurrenz zur Spracherkennung |
| Kürzere Anfangsblöcke | `rampe` gegen `simd` | offen | mehr Decoderaufrufe und Blockgrenzen |
| Komma im ersten Satz | `komma` gegen `simd` | offen | zusätzliche Pause und anderer Satzbogen |
| Startbudget | `puffer` gegen `simd` | offen | weniger Reserve gegen Unterläufe |
| 3,1 s Referenz | `ref3` gegen `simd` | offen | Sprecherähnlichkeit und Tonlage |
| KV-Präfix | `prefix` gegen `simd` | offen | Eingabegleichheit und numerische Drift prüfen |
| Kombination | `kombi` gegen `basis`, ohne Satzcache | offen | Hören und Metriken erforderlich |

**Gewichte.** Das vorhandene HF-Original wird durch den Konverter aus Runde 3 mit lokalem F32-Schreiber geführt. 478 Tensoren, keine unbekannten Gewichte. Der Port-Quantisierer verarbeitet 303 davon. Q4_K_M, Q5_K_M und Q6_K belegen rund 629, 699 und 773 MB gegenüber 993 MB bei Q8_0. Der zur Kontrolle neu erzeugte Q8_0-Talker ist bytegleich mit Runde 3. Alle Varianten stammen direkt von F32. Der Q8_0-Codec belegt 291 MB und konvertiert 160 von 398 Tensoren. RVQ und empfindliche Aktivierungsparameter bleiben ausgenommen. Viele reguläre Faltungen lädt der Port ohnehin als F16. Ein reines F16-Zielformat bietet dieser Quantisierer nicht. Kleinere Dateien belegen keinen proportionalen Rechengewinn.

**Build.** Release mit MSVC, GGML_CPU, statischem ggml und gemeinsam genutzter qwen.dll. Vier erfolgreiche C-ABI-Tests. Der native Pfad hat laut Ninja /arch:AVX512, OpenMP ist separat mit MSVC OpenMP 2.0 gebaut. Der schnellere Rechenpfad als Versuch kombiniert GGML_LLAMAFILE mit explizitem AVX512_VNNI. Für AVX2 ist GGML_NATIVE aus, /arch:AVX2 aktiv, AVX-512 und AVX-VNNI aus. Die CPU wird im Dienst explizit gewählt. Der per HOMI_POOL aktivierte ggml-Pool lebt bis zur Freigabe des CPU-Backends bei fester Threadzahl. Ohne ihn erstellt ggml im bisherigen Build pro Graph einen temporären Pool.

**Streaming.** Die erste Decodergröße beträgt bereits ein Frame. `init.chunk` betrifft die gepufferte Komplettausgabe. `rampe` und die beiden nativen Rampen ändern die Streaming-Folge von 1/2/4/8 auf 1/1/1/2/2/4 und danach höchstens vier Frames. Das kann den ersten nutzbaren Block nach der Stille früher liefern. Das bisherige Budget von `puffer` und `kombi` wartet maximal bis 910 ms ab Start der ersten Satzsynthese, höchstens bis zur rechnerischen Blockbreite von 640 ms. Ein nach 910 ms vorliegender erster Block geht sofort raus. Das ist keine Garantie für den Tonzeitpunkt. Die Kommatrennung ab mehr als 35 Zeichen bei mindestens zwölf Zeichen pro Teil betrifft in den 18 Texten nur Antwort 2. Im Dienststandard ab mehr als 60 Zeichen mit mindestens 20/15 Zeichen pro Teil greift sie ebenfalls dort.

**Referenz.** Der kurze Ausschnitt endet nach 74.400 Samples in der Pause nach „zurück“, das Transkript endet an derselben Wortgrenze. Das volle ICL-Layout verbindet Text und Codec positionsweise. Von 80 Positionen entfallen neun auf den Vorspann und 71 auf Codec-BOS und 70 Referenzframes. Der Referenztext umfasst 18 Tokens. Danach beeinflusst bereits der neue Text die Eingabe. [Tokenvergleich](prefix.tsv) mit den 26 Satzlängen aus dem DLL-Protokoll ergibt meist 27, höchstens 31 gemeinsame Positionen. Bei linearem Aufwand entsprächen 27/80 ungefähr 125 ms je Satz unter alter Last. Der tatsächliche Gewinn hängt von den Matrixgrößen ab. Der Patch vergleicht die projizierten Float-Zeilen byteweise, nutzt nur das unveränderte führende Stück im selben Slot, berechnet mindestens die letzte Position neu und verwirft den Eintrag bei Fehler. Mehrere Slots und Debug-Dumps bleiben ausgenommen.

### 6 · ONNX Runtime und OpenVINO

Es gibt passende CPU-Exporte für die 0,6B-Base samt Sprachcodec. [NeuralCodecs](https://huggingface.co/NeuralCodecs/Qwen3-TTS-12Hz-0.6B-Base-ONNX) dokumentiert CPU FP32 und INT8 mit deutschsprachiger ICL-Stimme und [separatem Codec](https://huggingface.co/NeuralCodecs/Qwen3-TTS-12Hz-Codec-ONNX). Bei INT8 bleibt der Predictor FP32. [WaveKat](https://huggingface.co/wavekat/Qwen3-TTS-0.6B-Base-ONNX/blob/main/README.md) trennt Prefill, Decode, Predictor und Vocoder und bietet FP32 und INT4. [OpenVINO GenAI](https://github.com/openvinotoolkit/openvino.genai/blob/master/tools/llm_bench/README.md#speech-generation) zeigt den Base-Export und ICL mit Aufnahme und Text, der [Notebook-Helfer](https://github.com/openvinotoolkit/openvino_notebooks/blob/latest/notebooks/qwen3-tts/qwen_3_tts_helper.py) die Konvertierung des Sprach-Encoders und -Decoders.

Kein lokaler Kurztest. Die vorhandenen GGUFs sind keine ONNX- oder IR-Graphen. Im Dienst-Python ist ONNX Runtime vorhanden, OpenVINO, Optimum und ONNX-Exporter fehlen. Der externe Paketabruf war gesperrt. Die OpenVINO-Anleitung verwendet zusätzlich eine andere Torch-Version. Für eine belastbare Aussage braucht es identische ICL-Eingaben, fortlaufende KV-Zustände, frühe Codec-Ausgabe, dasselbe Vier-Thread-Budget und den Wyoming-Vergleich. Schätzung für einen separaten Versuch mit verfügbaren Gewichten etwa ein halber bis ein Arbeitstag für eine Offline-Probe und mehrere Tage für Streaming und Verifikation. Kein belegter Vorteil auf PC 1. Bei hypothetischer Halbierung von nur Prefill und Talker-Decoding bliebe RTF ungefähr 1,30. Vorrang hätte ein Export mit optimiertem Decoder und Predictor. Die Quellen liefern keinen vergleichbaren P90 mit unserer Last.

### 7 · Satzcache

Der Prototyp hält fertiges PCM im RAM für eine Positivliste vollständiger Antworten. Im Schlüssel stehen die Stimmkennung des Dienstes, der Hash von DLL und Variantenparametern und die normalisierte Satzfolge einschließlich Interpunktion. Frage und Aussage bleiben getrennt. Treffer senden über ein frisches AudioResponse ab Zeitstempel null und überspringen die Startwartezeit. Nur vollständig gesendete Ergebnisse werden gespeichert. Die Variante `cache` füllt den Speicher vor der Reihe, alle übrigen Läufe verzichten darauf. Die getrennte Wyoming-Texteingabe in Stücken wird durchgereicht.

**Abdeckung als Szenario.** Sechs von 18 Antworten treffen die Beispielauswahl, darunter die Begrüßung und kurze feste Auskünfte. Das sind 33 % der Anfragen und etwa 20 % der bisherigen Synthesezeit, rund 504 KiB PCM. Die Liste enthält zusätzlich „Erledigt.“ und „Licht ist an.“. Die Testsätze sind kein Nutzungsprotokoll. Wenn im Alltag etwa die Hälfte der Antworten standardisierbar ist und zwei von drei davon exakt wiederkehren, sind rund 33 % plausibel. Bei einem Viertel bzw. drei Vierteln standardisierbarer Antworten wären es 17–50 %. Diese Schätzung betrifft Anfragen, die den Dienst erreichen. Ein vorgeschalteter Cache kann die Quote deutlich verkleinern. Zur Kalibrierung genügen später Zähler für Treffer und Anfragen ohne Textspeicherung.

[Spielraum nach Konfiguration](spielraum.tsv) und [je Antwort](satzcache.tsv). Die Modellrechnung setzt die Kosten der Treffer optimistisch auf null und erhält den PCM-Vorlauf. Ein zweites Rechenbeispiel zieht die Sollwartezeit vom ersten Paket ab und lässt die Folgepakete an ihren beobachteten Zeiten. Die früheste lückenlose Startzeit ist das Maximum aus Paketzeit minus bereits verfügbare Audiodauer, zuzüglich PCM-Vorlauf für den Ton. Das ergibt unter Last P90 3.475 ms. Diese Rechnung ist an die alten Paketzeiten gebunden. Die Warteschlange kann spätere Pakete ebenfalls verzögert haben.

## Messung und Reproduktion

[Grundlast je Versuch](grundlast.tsv) · [Zehn Einzelproben und größte Prozessgruppen](grundlast.jsonl) · [Dienststand](dienststand.json)

[ruhe.py](ruhe.py) erfasst Windows-CPU-Zeit aus dem Leerlaufzähler und Prozesszeiten aus zwei System-Snapshots über mindestens zehn Sekunden. Prozessnamen sind nach Name summiert, ohne PIDs oder Gerätekennungen. Fremdlast vorab ist die Gesamtauslastung abzüglich der Abfrage selbst. Die GPU-Spalte mittelt den höchsten einzelnen gültigen Windows-GPU-Engine-Zähler über zehn Sekundentakte. Das ist ein Aktivitätsindikator wie in cpu-allein. Während eines Laufs zieht die Auswertung Client-, Dienst- und definierte SHA-Last ab. Bei mindestens 5 % fremder CPU vorab wird nach 120 s erneut geprüft, höchstens 90 Minuten. Kontaminierte Läufe werden getrennt abgelegt und zur Wiederholung vorgesehen.

[messen.py](messen.py) und [auswerten.py](auswerten.py) basieren auf cpu-allein. Je vollständiger Variante drei frische Dienststarts in jedem der fünf Betriebsfälle und 18 serielle Wyoming-Anfragen je Start. 4 Threads ungebunden mit und ohne SHA-256 auf 16 Threads, 4 physische Kerne (0/2/4/6), 2 Kerne mit SMT (0/1/2/3) und 8 Threads ungebunden ohne Last. Jeweils lokal mit Describe nach Aufwärmen, ohne Webhook. Zeit bis zum Beginn des ersten 10-ms-Fensters ab −40 dBFS RMS inklusive Playout und Vorlauf. P90 ist Rang 49 von 54. Unterlauf bei jeder positiven Differenz zu verfügbarem Audioende. RTF aus der Summe aller Zeiten bis AudioStop geteilt durch die Summe der Audiolängen. Eine Sichtung umfasst einen Durchlauf unter Last und bleibt getrennt.

Nur lokale Bestände aus [Runde 3 einschließlich Versionen und Lizenzen](../runde3/LIESMICH.md#quellen-versionen-und-lizenzen), keine neuen Downloads. Qwen-Gewichte und GGUFs Apache-2.0, qwentts.cpp und ggml samt eingebettetem llamafile-GEMM MIT. Der lokale PyPI-Metadatenabruf von gguf scheiterte mit WinError 10013, die Freigabeanfrage mit „approval request failed“. Der kleine F32-Schreiber ersetzt diese Abhängigkeit. Das erste Build-Protokoll brach bei der bekannten vswhere-Warnung ab. Der erste ABI-Aufruf mit relativem Programmnamen meldete WinError 2. Die Prüfung per aufgelöstem Pfad gelang bei allen vier Builds.

Im Arbeitsordner mit lokaler Python-Konfiguration wie in Runde 3. Die Momentaufnahme unter `.laufzeit` nur einmal erstellen. Die Hörproben setzen die lokalen Gewichte und Builds voraus. Der vollständige Startbefehl steht oben. Für eine neue unabhängige Messung einen getrennten Datenbestand verwenden.

~~~powershell
. ([scriptblock]::Create((Get-Content ../runde3/lokal.ps1 -Raw)))
[System.Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal'
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
# Nur bei der Ersteinrichtung
# & $py -B stand.py
# & $py -B bau.py nativ simd avx2 omp
# & $py -B modelle.py
& $py -B simulation.py
# Nur zum erneuten Erzeugen der Kurzproben
# & $py -B -u hoerprobe.py q4 q5 q6 codec ref3 komma pipeline kombi2
# & $py -B qualitaet.py --proben --python $whisper
& $py -B -m unittest -v test_messung test_prototyp test_runde2
~~~

## Empfehlung für den Dienst

**Erst nach Hörfreigabe durch den Nutzer.** Der Dienst ist unverändert. Die folgenden Optionen beziehen sich auf die einzeln geprüften Varianten aus [prototyp.py](prototyp.py).

1. **`rampe` bei akzeptiertem Klang.** Geringer Eingriff in die Dienstlogik, mittleres Risiko durch DLL-Wechsel und veränderte Satzmelodie. Die gepatchte SIMD-DLL über `--qwen-lib` wählen, CPU-Unterstützung für den Build prüfen und vor dem Laden `HOMI_POOL=1` sowie `HOMI_KURZ=1` setzen. Vier Threads, Q8_0/F32, Referenz, Seed 8 und bisherigen Startpuffer beibehalten. Gegenüber `adaptiv` spricht für die Rampe der frühere Ton unter Last und der lückenlose Lauf auch bei zwei Kernen mit SMT.
2. **`adaptiv` für unverändertes PCM.** Geringstes Klangrisiko, mittlerer Aufwand im Python-Handler. Basis-DLL behalten. Für ganze Antworten und Textströme die Satzsynthese von der Ausgabe trennen, den Vorrat einmal für die gesamte Antwort berechnen und vorhandenes PCM spätestens 2,25 s nach Anfrageeingang freigeben. Reihenfolge und Abbruch der Erzeugung absichern. Weniger Reserve bis zum Tonlimit und Lücken bei zwei Kernen mit SMT.
3. **`q4` bis `q6` als Reserve bei knapper Rechenleistung.** Zusätzlich zur SIMD-DLL mit Pool die Talker-Gewichte wechseln, normale Blockfolge behalten. Mehr RTF-Reserve, aber eigener Hörvergleich nötig, da alle drei im früheren Kurztest anderes PCM und eine andere Melodiespanne lieferten.

`kombi2`, `pipeline` und `faltung` wegen der Unterläufe zurückstellen. Auch der Satzcache allein verfehlt das Ziel mit 38/54 lückenlosen Antworten.

## Offene Punkte und Grenzen

PC 1 bleibt auch mit Affinitätsmaske ein 16-Kern-Rechner mit 32 logischen Prozessoren. Andere Arbeit kann auf freie Kerne ausweichen. Takt, Cache, Bandbreite, Strombudget und thermische Drosselung eines Mini-PCs werden nicht nachgebildet. Der AVX2-Build ändert nur den Befehlssatz. SHA-256 ersetzt weder speicherintensive Modellausführung noch echte wechselnde Sprachlast. Die drei Wiederholungen enthalten dieselben Texte. Die Simulation endet beim Loopback-Client ohne Endgerät, Netzwerk und Lautsprecher. PC 2, HA und Produktivstimme bleiben unberührt.
