# Homi-Stimme: TTS-Vergleich, Stand Dezember 2026

Stand 18.12.2026, abends. **Ergebnis: Seit 18.12. spricht Homi auf PC 2 mit Qwen3-TTS 0.6B (Engine qwen06), mit Freigabe des Nutzers. Piper bleibt als Rückweg. An HA wurde nichts geändert.** Siehe den Abschnitt „Stufe 3“. **Für die Basis-Box ohne Grafikkarte reicht qwen06 nicht. Die Empfehlung dort ist Piper B, siehe „CPU allein“.**

- Ausführliche Recherche mit allen Quellen (46 Modelle): [vergleich-2026-12/recherche-codex.md](vergleich-2026-12/recherche-codex.md)
- Hörproben und Messprotokoll: [vergleich-2026-12/LIESMICH.md](vergleich-2026-12/LIESMICH.md), WAVs unter `vergleich-2026-12/proben/`

## Kurzfassung

1. **Es gibt keinen fertigen Ersatz, der ohne Hörtest klar besser ist.** Der Markt hat sich 2026 aber deutlich bewegt. Mehrere neue, kommerziell nutzbare Modelle können Deutsch, klonen aus einer Referenz und laufen auf der CPU mit Streaming. Das sind die Fähigkeiten, die uns bei Piper fehlen.
2. **Die heute lokal vorhandenen GPU-Modelle sind keine Lösung.** Qwen3 1.7B und CosyVoice3 brauchten auf PC 1 im Mittel 4,3 bis 5,4 s bis zum ersten Ton, bei einem RTF um 1. Der CosyVoice-Klon trifft außerdem Homis Tonlage nicht, er liegt etwa 4 Halbtöne zu tief.
3. **Empfehlung:** Als nächsten Schritt eine zweite Hörprobenrunde auf PC 1 mit **Pocket TTS (Deutsch)** und **ZONOS3-Mini**. Beide klonen Homi aus derselben G3-Referenz, beide laufen auf der CPU, beide sind kommerziell nutzbar. Dazu kommen drei Piper-Reglervarianten ohne Training. Für die Downloads (geschätzt unter 3 GB) braucht es dein OK.
4. **Piper bleibt Betrieb und Rückfallweg**, bis ein Kandidat den Blindtest gewinnt.

## Ist-Stand

| | Piper e441, Stimme B (Betrieb) | Qwen3 1.7B G3 (bis 9.12.) |
|---|---|---|
| Klang | gleichmäßig, Satzmelodie flach | lebendiger, gelegentlich schwankend |
| Erster Ton | 0,05–0,1 s, CPU | 1,4–4,5 s (PC 2), heute auf PC 1 im Mittel 5,4 s |
| Speicher | ca. 0,2 GB RAM | ca. 6,5 GB VRAM |
| Mini-PC-tauglich | ja | nein (CPU-RTF 2–3) |

**Wahrscheinliche Ursachen für die flache Melodie bei Piper** (eigene Einschätzung, gestützt auf die Korpusauszählung):
- VITS medium mit 1,7 h Training lernt eine Durchschnittsmelodie.
- Im Korpus fehlen kurze Rückfragen und Kontraste fast völlig. Von 1.866 Sätzen haben 40 höchstens drei Wörter, davon endet nur einer mit „?“.
- Stimme B (noise_scale 0,4, noise_w 0,5) dämpft die Variation zusätzlich, das ist gewollt für den gleichmäßigeren Klang.
- Nicht geprüft: In `dienst/server.py` auf PC 1 steht kein Override für noise_scale/noise_w. Wo Stimme B auf PC 2 gesetzt ist (Startparameter oder `.onnx.json`), habe ich nicht nachgesehen, weil auf PC 2 nicht zugegriffen werden sollte.

## Hörproben auf PC 1 (heute gemessen)

Fünf Testsätze: die vier aus `leicht/vergleich.txt` plus ein Satz mit ausgeschriebenen Zahlen. Warm gemessen, RX 7900 XTX, keine Last durch Ollama. Gleiche Referenz für C und D: Korpusclip `0966.wav` (G3-Stimme, 6,8 s).

| Variante | Gerät | Erster Ton Ø | RTF Ø | Tonhöhe Ø | Whisper Ø | VRAM |
|---|---|---:|---:|---:|---:|---:|
| A Piper e441 Stimme B (Betrieb) | CPU | **0,08 s** | 0,02 | 322 Hz | 0,89 | – |
| B Qwen3 1.7B G3 (alt) | GPU | 5,36 s | 1,05 | 356 Hz | 0,91 | 5,9 GB |
| C CosyVoice3 0.5B, Klon | GPU | 4,31 s | 0,93 | **255 Hz** | 0,92 | 4,0 GB |
| D Qwen3 1.7B, Klon aus Korpus | GPU | 4,98 s | 1,13 | 311 Hz | 0,93 | 5,6 GB |
| E CosyVoice3 mit Streaming | GPU | 2,07 s* | 1,37 | 256 Hz | 0,92 | 4,1 GB |
| CosyVoice3 nur CPU (2 Sätze) | CPU | 205 s | 49 | – | 1,00 | – |

\* Der erste Block enthält 1 s Audio, der nächste kommt erst 2 s später. Beim Abspielen gäbe es also eine Lücke.

**Befund**
- Whisper unterscheidet die Varianten kaum (0,89–0,93). Die Verständlichkeit ist überall gut, der Unterschied liegt im Klang. Das entscheidet nur das Ohr.
- Ohne echtes Token-Streaming sind Qwen und CosyVoice auf der Radeon um Größenordnungen zu langsam für einen Sprachassistenten. Heute war Qwen auf PC 1 sogar langsamer als im Dezember gemessen (RTF 1,05 statt 0,70). Ein Grund dürfte sein, dass ganze Zeilen ohne Satzteilung erzeugt wurden. Geprüft habe ich das nicht.
- CosyVoice3 scheidet für Homi praktisch aus: Der Klon ist zu tief, das Streaming zu langsam, und die CPU ist hoffnungslos.
- **Bitte anhören:** `proben/qwen17-korpusref-satzN.wav` (D) gegen `piper-e441-B-satzN.wav` (A). D zeigt, wie natürlich Homi mit einem großen Modell klingen *könnte*. Das ist der Maßstab für die Kandidaten unten.

## Runde 2 (17./18.12.2026, PC 1)

Details: [vergleich-2026-12/runde2/LIESMICH.md](vergleich-2026-12/runde2/LIESMICH.md). Es gab 15 Testsätze, davon 10 neue kurze Sätze mit Rückfrage, Kontrast und Negation. Gemessen wurde auf der CPU mit 8 Threads.

| Variante | Erster Ton Ø | RTF | Tonhöhe Ø | Whisper kurze Sätze (5–14) | Befund |
|---|---:|---:|---:|---:|---|
| Piper Paketvorgaben (0,667/0,8) | 0,04 s | 0,02 | 329 Hz | 0,98 | stabil |
| Piper Stimme B (Betrieb) | 0,04 s | 0,02 | 339 Hz | 0,98 | stabil |
| Piper 0,4/0,8 | 0,04 s | 0,02 | 340 Hz | 0,96 | stabil |
| Qwen3 1.7B, Klon (GPU, Maßstab) | 2,4 s | 1,24 | 309 Hz | 0,98 | stabil, langsam |
| ZONOS3-Mini, ohne Schutz | 0,09 s | 0,25 | 271 Hz | 0,63 | **halluziniert** („Wirklich?“ → 3,5 s Kauderwelsch) |
| ZONOS3-Mini mit LACI, Ref. 0966 | 0,37 s | 0,27 | 273 Hz | 0,78 | hängt bei 5 von 10 kurzen Sätzen Unsinn an |
| ZONOS3-Mini mit LACI, Ref. 1376 | 0,33 s | 0,25 | 279 Hz | 0,92 | „Die Tür ist zu“ kommt weiterhin mit Anhängsel |
| Pocket TTS `german`, Ref. 0966 | 0,05 s* | 0,20 | 345 Hz | 0,97 | stabil, „Homi“ → „Rumi“ |
| Pocket TTS `german_24l`, Ref. 0966 | 0,13 s* | 0,62 | 326 Hz | 0,87 | „Wirklich?“ unverständlich |
| **Pocket TTS `german`, Ref. 1376** | 0,05 s* | 0,20 | 360 Hz | 0,97 | **stabil, kein Unsinn, im Blindtest** |

\* Erster Streamblock (80 ms). Weil der Block mit Stille beginnt, setzt der hörbare Ton erst nach 0,39–0,48 s ein. Pocket wurde am 18.12. nach der Freischaltung nachgemessen. Gesamt über 15 Sätze: Pocket `german`/1376 0,960, Piper B 0,959.

**Befund Runde 2**
- **ZONOS3-Mini ist schnell, auf der CPU aber noch nicht betriebsreif für Homi.** Auch mit dem offiziellen Schutz (LACI und Kurztextmodus) hängt es bei kurzen Antworten Fantasiesilben an, etwa „Der Ofen ist noch nicht aus. Gift-Time.“. Bei einem Sprachassistenten ist das ein Ausschlussgrund. Dazu kommt, dass es Homis Tonlage nicht trifft: 270–280 Hz statt etwa 320–340 Hz, also etwa 3 Halbtöne zu tief. Das ist bei beiden Referenzen gleich. Der Schutz kostet außerdem etwa 0,25 s beim ersten Ton.
- **Die Piper-Regler ändern Verständlichkeit und Tempo kaum.** Ob die Paketvorgaben lebendiger klingen als Stimme B, entscheidet der Blindtest.
- **Pocket TTS ist der erste ernsthafte Herausforderer für Piper.** In den Messwerten ist es gleichauf: Whisper 0,96 wie Piper B, auf der CPU 5× schneller als Echtzeit, Streaming ohne Lücken, etwa 0,9 GB RAM. Fantasiesilben wie bei ZONOS3 gab es nicht. Der Unterschied zu Piper ist die Art der Stimme: Pocket klont Homi aus einem kurzen Clip, statt ein fest trainiertes Modell abzuspielen. Ob das natürlicher klingt, kann nur der Hörtest zeigen.
- **Schwächen von Pocket:** Mit Referenz 1376 liegt die Stimme bei 360 Hz und damit etwa 1,5 Halbtöne über Homi (320–340 Hz). Eine andere Referenz kann das ausgleichen. Vor dem ersten Ton steht etwa 0,35 s Stille, die sich wegschneiden ließe. Das größere Modell `german_24l` ist langsamer und schlechter.
- **Pocket-Lizenz:** Code unter MIT, Gewichte unter CC BY 4.0. Kommerziell nutzbar mit Namensnennung. Dazu kommen Kyutais Bedingungen gegen Täuschung und gegen Klone echter Personen ohne Einwilligung.
- **Blindtest bereit:** `vergleich-2026-12/runde2/blind/` enthält 60 Dateien: 15 Sätze, je einmal Piper B, ZONOS3-LACI, Qwen und Pocket (Ref. 1376), alle auf gleiche Lautheit gebracht. Die Bewertung trägst du in `blind/bewertung.csv` ein. Die Auflösung steht in `runde2/aufloesung.csv`, die bitte erst danach öffnen.

**Automatische Bewertung des Blindtests (18.12., Details in `runde2/LIESMICH.md`):** Alle 60 Dateien wurden mit drei MOS-Schätzern bewertet (UTMOSv2, NISQA-TTS, DNSMOS).
- **Die Schätzer widersprechen sich.** UTMOSv2 und NISQA-TTS zeigen keinerlei Zusammenhang (ρ ≈ 0). UTMOSv2 und DNSMOS sehen ZONOS3 vorn, selbst bei „Rot oder blau?“, wo ZONOS3 einen völlig anderen Satz spricht (Whisper 0,0). Für deutsche Assistenzsätze sind diese Werte als Urteil also nicht brauchbar.
- **Einigermaßen belastbar ist nur dreierlei.** Erstens ist Qwen 1.7B die lebendigste Stimme: Ihre Tonhöhe schwankt über 12,8 Halbtöne, bei Piper über 9,4, bei Pocket über 8,3. Zweitens liegt Qwen bei NISQA-TTS vorn, das eigens für synthetische Sprache gebaut ist, und bei UTMOSv2 auf Platz 2. Drittens ist Pocket **nicht** besser als Piper: Es liegt bei allen drei Schätzern gleichauf oder knapp dahinter, klingt melodisch etwas flacher und hat mehr Stille am Anfang (427 statt 167 ms).
- **Folgerung:** Die gesuchte Natürlichkeit steckt im großen Qwen-Modell. Pocket bringt gegenüber Piper keinen erkennbaren Gewinn. Ohne menschlichen Hörtest spricht deshalb nichts für einen Wechsel zu Pocket.

**Hörurteil des Nutzers (18.12.):** Im direkten Vergleich mit Piper B klingt Pocket TTS „sehr langweilig“. Das passt zur Messung (flachste Melodie, 8,3 Halbtöne). **Pocket TTS scheidet damit aus.**

**Empfehlung nach Runde 2:** ZONOS3-Mini wird zurückgestellt; erneut prüfen, wenn Zyphra die Kurztext-Probleme für Deutsch behebt. Die Entscheidung fällt jetzt im Blindtest zwischen Piper B und Pocket TTS. Gewinnt Pocket beim Natürlichkeitseindruck, folgt Stufe 2: Pocket mit passender Referenz als Engine im Homi-Dienst auf PC 1, mit Stilleschnitt. Gewinnt Piper, bleibt alles wie es ist, und Plan B (Qwen3 0.6B) wäre der nächste Versuch. Bis dahin bleibt Piper im Betrieb.

## Runde 3 (18.12.2026, PC 1): Qwen3-TTS 0.6B

Details stehen in [vergleich-2026-12/runde3/LIESMICH.md](vergleich-2026-12/runde3/LIESMICH.md). Gesprochen wurden dieselben 15 Sätze mit derselben Homi-Referenz wie bei Qwen 1.7B. Der CPU-Weg läuft über qwentts.cpp (MIT, GGML, Q8, fortlaufende Ausgabe). Codex hat 3,5 GB geladen.

| Variante | Erster hörbarer Ton | RTF | Tonhöhe | Melodiespanne | Whisper | NISQA-TTS |
|---|---:|---:|---:|---:|---:|---:|
| Piper B (Betrieb) | 0,21 s | 0,02 | 334 Hz | 9,4 HT | 0,959 | 3,79 |
| Qwen 1.7B GPU (Runde 1/2) | 3,6 s | 1,20 | 310 Hz | 12,7 HT | 0,966 | 3,90 |
| Qwen 0.6B GPU (offizielles Paket, ohne Streaming) | 3,2 s | 1,13 | 343 Hz | 11,5 HT | 0,971 | 4,03 |
| **Qwen 0.6B CPU (qwentts.cpp, 8 Threads, Streaming)** | **0,57 s** | **0,79** | 348 Hz | **12,0 HT** | 0,966 | 4,03 |
| Qwen 0.6B CPU, 4 Threads (nur Satz 3) | – | 0,97 | – | – | 1,000 | – |

**Befund Runde 3**
- **Qwen 0.6B behält den größten Teil der Lebendigkeit:** Die Melodie spannt 12,0 Halbtöne, bei 1.7B sind es 12,7, bei Piper 9,4. In der Verständlichkeit liegt es gleichauf mit Piper und 1.7B. Halluzinationen oder Abbrüche gab es keine.
- **Auf der CPU ist es überraschend schnell genug:** Der erste hörbare Ton kommt nach etwa 0,6 s. Mit 300 ms Puffer wären alle 15 Sätze lückenlos abspielbar gewesen, bei 13 von 15 käme der erste Ton unter 1 s. Auf der GPU ist es langsamer, weil das offizielle Python-Paket nicht streamt.
- **Grenzen:** Mit RTF 0,79 bei 8 Threads und 0,97 bei 4 Threads liegt die CPU-Variante knapp an der Echtzeitgrenze. Auf einem schwachen Mini-PC würde es eng. Ob PC 2 neben Ollama genügend CPU frei hat, ist ungeprüft. Die Stimme liegt mit etwa 348 Hz etwas höher als Piper (334 Hz) und 1.7B (310 Hz).
- **Hörurteil des Nutzers (18.12.):** „0,6B klingt gut.“ Damit ist **Qwen3-TTS 0.6B über qwentts.cpp auf der CPU der Kandidat für Homis neue Stimme**. Piper B bleibt im Betrieb, bis Stufe 2 abgeschlossen ist und du freigibst.
- **Ursprünglich geplanter Schritt:** Hörvergleich unter `runde3/vergleich/` mit 5 Sätzen, je Piper B, Qwen 1.7B und Qwen 0.6B CPU. Gefällt 0.6B, folgt eine Probe auf PC-2-ähnlicher Last und ein Wyoming-Prototyp auf PC 1.

## Stufe 2 (18.12.2026, PC 1): Engine `qwen06` im Homi-Dienst

Details stehen in [vergleich-2026-12/stufe2/LIESMICH.md](vergleich-2026-12/stufe2/LIESMICH.md).
- **Code:** `dienst/qwen06.py`, `dienst/server.py`, `dienst/start.ps1`, `dienst/LIESMICH.md`, Tests in `dienst/test_qwen06_engine.py`. Die neue Engine heißt `--engine qwen06`, Voreinstellung bleibt g3. Der Dienst streamt über Wyoming, schneidet die Stille am Anfang weg und berechnet den Stimmprompt nur einmal. Die Tonlage kommt über Referenz 1376 mit Seed 8 auf 331 Hz, ohne PSOLA. Alle 56 Dienst-Tests bestehen, von mir nachgeprüft. Nicht committet.
- **Messung über Wyoming, 18 Antworten, Erster Ton Ø:**

| Engine | Threads | Puffer | Ohne Last: Ton Ø / lückenlos | Mit CPU-Nebenlast: Ton Ø / lückenlos |
|---|---:|---|---|---|
| Piper B | 4 | – | 0,24 s / 18 von 18 | 0,24 s / 18 von 18 |
| Qwen06 | 4 | 400 ms | 1,03 s / 4 von 18 | 1,16 s / 4 von 18 |
| Qwen06 | 6 | 400 ms | 0,91 s / 13 von 18 | 0,98 s / 5 von 18 |
| **Qwen06** | **8** | **auto** | **0,90 s / 18 von 18** | **0,98 s / 17 von 18** |
| Qwen06 | 8 | 800 ms | – | 1,32 s / 18 von 18 |

- **Bewertung:** Mit 8 Threads ist Qwen06 einsatzfähig. Der erste Ton kommt nach etwa 0,9–1,0 s statt 0,24 s bei Piper, unter Last gibt es selten einen kurzen Aussetzer. Mit 4 Threads geht es nicht, für einen 4-Kern-Mini-PC bleibt also Piper. Die Melodiespanne der neuen Einstellung liegt bei 10,3 Halbtönen, in Runde 3 waren es 12,0. Die Absenkung der Tonlage kostet also etwas Lebendigkeit. Neuer Hörvergleich: `stufe2/vergleich/`.
- **Hörfreigabe des Nutzers (18.12.):** Die abgesenkte Qwen06-Stimme aus dem Dienst „passt so“.
- **PC 2, nur ausgelesen am 18.12.:** Verbaut ist ein AMD Ryzen 9 9900X3D mit 12 Kernen und 24 Threads (Zen 5), dazu 31 GB RAM. Die CPU-Last lag zum Zeitpunkt der Abfrage bei 0 %. Zen 5 unterstützt AVX-512, die gebaute Bibliothek sollte dort also laufen.
- **Ursprünglich offen vor Stufe 3:** Die gebaute Bibliothek nutzt AVX-512. Ob die CPU von PC 2 das kann und wie viel Rechenleistung neben Ollama frei bleibt, ist ungeprüft. Gleichzeitige Anfragen von mehreren Tablets wurden nicht getestet.

## Stufe 3 (18.12.2026, PC 2): qwen06 ist die Produktivstimme

Der Nutzer hat die Umstellung ausdrücklich freigegeben. Ausgeführt hat sie Codex direkt auf PC 2, geprüft habe ich sie anschließend selbst.
- **Seit 18.12., etwa 18 Uhr** läuft der Homi-Stimmdienst auf PC 2 mit `--engine qwen06` und 8 Threads. Port und Entität sind dieselben wie vorher (`homi-stimme`/`homi-de1`), an HA wurde nichts geändert. Die Startaufgabe „Homi Stimme“ ruft jetzt `qwen06\start-pc2.ps1` auf, die Umstellung übersteht also einen Neustart. Die Webhooks wurden übernommen.
- **Abnahme auf dem Produktivport:** 56 Tests bestanden. Bei 7 Anfragen kam der erste Audioblock im Mittel nach 0,93 s, ohne Lücken. Ollama antwortet weiter. Im Leerlauf belegt der Dienst etwa 4,3 GB RAM, gezählt über beide Python-Prozesse, und rechnet nicht.
- **Eigene Prüfung:** Die Startaufgabe und die laufenden Prozesse stehen auf qwen06. Wyoming Describe von PC 1 aus liefert `homi-stimme`/`homi-de1`, Qwen3-TTS und Streaming. Die Sicherungen sind vorhanden.
- **Rückweg auf Piper:** Auf PC 2 liegen `dienst\*.vor-qwen06` und `dienst\aufgabe-homi-stimme.vor-qwen06.xml`. Das Rückweg-Skript steht in `C:\Homi\stimme\UMSTELLUNG-QWEN06-PC2.md` und braucht Adminrechte.
- **Offen:**
  - Die Mund-Verzögerung in HA nachmessen, weil der Ton jetzt etwa 0,7 s später kommt als mit Piper.
  - Mehrere Tablets gleichzeitig sind ungetestet.
  - Gemessen ist bisher nur auf PC 1, unter echter Ollama-Last noch nicht.
- **Arbeitsweg Codex auf PC 2:** Über SSH startet die Windows-Sandbox von Codex nicht. In der angemeldeten Sitzung fehlen die Adminrechte. Die Umstellung lief deshalb einmalig mit `danger-full-access` per SSH, freigegeben vom Nutzer.

## CPU allein (18.12.2026, PC 1): qwen06 für die Basis-Box ohne Grafikkarte

**Ergebnis: qwen06 hält die Vorgabe von etwa 1 s bis zum ersten Ton nur mit 8 Threads und ohne Nebenlast.** Mit 4 Threads oder mit paralleler CPU-Last ist sie verfehlt, und es entstehen Lücken im Stream. Auf einem Mini-PC ohne Grafikkarte ist qwen06 damit nicht abnahmefähig, Piper B dagegen schon. Die Messung lief nur auf der CPU von PC 1, ohne GPU. Belegt ist das durch die Build-Flags und die Windows-GPU-Zähler während der Messung. An PC 2 wurde nichts geändert.

Gemessen wurden je Reihe die 18 Antworten aus Stufe 2 (45 kurze und 9 lange je Reihe) in 3 Wiederholungen, also 54 Anfragen je Reihe. Puffer ist auto, Referenz 1376, Seed 8. Die Nebenlast ist ein Lastprozess wie in Stufe 2, der etwa die Hälfte der CPU belegt. Für die Mini-PC-Näherung lief der Dienst per Affinität auf 4 logischen Kernen. Das waren entweder 4 verschiedene physische Kerne oder 2 Kerne mit SMT. Ich habe die Werte aus den Rohdaten selbst nachgerechnet, und sie stimmen.

| Stimme | Threads | Bedingung | Ton Ø kurz | Ton Ø lang | Ton max. | ≤ 1 s | Lücken | RTF | RAM privat |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| qwen06 | 8 | frei | 0,93 s | 0,87 s | 1,07 s | 51/54 | 0 | 0,86 | 3,6 GB |
| qwen06 | 8 | Nebenlast | 1,15 s | 1,09 s | 1,53 s | 1/54 | 137 | 1,28 | 3,6 GB |
| qwen06 | 4 | frei | 1,14 s | 1,04 s | 1,49 s | 1/54 | 99 | 1,20 | 3,6 GB |
| qwen06 | 4 | Nebenlast | 1,34 s | 1,21 s | 1,92 s | 0/54 | 239 | 1,51 | 3,6 GB |
| qwen06 | 4 | 4 physische Kerne | 1,07 s | 1,00 s | 1,29 s | 5/54 | 14 | 1,03 | 3,6 GB |
| qwen06 | 4 | 2 Kerne + SMT | 1,40 s | 1,26 s | 1,98 s | 0/54 | 243 | 1,58 | 3,6 GB |
| Piper B | 8 | frei | 0,20 s | 0,28 s | 0,32 s | 54/54 | 0 | 0,01 | 1,0 GB |
| Piper B | 4 | Nebenlast | 0,23 s | 0,31 s | 0,36 s | 54/54 | 0 | 0,02 | 1,0 GB |
| Piper B | 4 | 4 physische Kerne | 0,20 s | 0,28 s | 0,30 s | 54/54 | 0 | 0,01 | 1,0 GB |
| Piper B | 4 | 2 Kerne + SMT | 0,22 s | 0,31 s | 0,34 s | 54/54 | 0 | 0,02 | 1,2 GB |

So sind die Spalten zu lesen:
- **Ton** ist die Zeit von der Anfrage bis zum ersten hörbaren Ton.
- **Lücken** zählt die Unterläufe bei Wiedergabe in Echtzeit über alle 54 Anfragen.
- **RAM privat** ist der Spitzenwert der Private Bytes. Das Working Set liegt bei qwen06 bei 4,3 GB und bei Piper bei 0,3 GB.
- **Laden:** Das Modell zu laden dauert bei qwen06 mit 8 Threads 5 s, mit 4 Threads 6–9 s. Bei Piper sind es knapp 4 s.

Was das bedeutet:
- **RTF über 1:** Bei einem RTF über 1 rechnet qwen06 langsamer, als es spricht. Ein größerer Startpuffer verhindert dann keine Lücken mehr, sondern schiebt sie nur nach hinten. Mit 4 Threads und Nebenlast ist das bei allen Varianten der Fall.
- **Mini-PC:** Die Näherung ist eher günstig gerechnet, denn PC 1 hat einen hohen Takt, AVX-512 im Build und viel Speicherbandbreite. Ein echter Mini-PC liegt voraussichtlich bei oder unter der Zeile „2 Kerne + SMT“, die schon ohne Nebenlast bei 1,4 s und mit Lücken liegt.
- **Abweichung zu Stufe 2:** Unter Nebenlast liegt der RTF mit 8 Threads diesmal bei 1,28, in Stufe 2 waren es 0,99. Ohne Last sind die Werte gleich. Der Lastprozess ist derselbe. Die Streuung unter Last ist also größer, als eine einzelne Reihe zeigt.
- **PC 2:** Für den heutigen Betrieb auf PC 2 heißt das: Ohne Last trägt qwen06 mit 8 Threads. Rechnet Ollama gleichzeitig auf der CPU, drohen Lücken. PC 2 rechnet Ollama auf der Grafikkarte, deshalb ist das Risiko dort geringer. Gemessen ist es nicht.

**Empfehlung für die Basis-Box ohne Grafikkarte:** Piper B mit 4 Threads. Damit bleiben gut 2 s für Zuhören und Erkennen. qwen06 bleibt Wunschstimme für Geräte mit mindestens 8 schnellen Kernen und ohne parallele CPU-Last. Ein qwen06-Einsatz auf der Box ist erst zu prüfen, wenn konkrete Mini-PC-Hardware vorliegt.

Methode, alle Tabellen und Rohdaten: `vergleich-2026-12/cpu-allein/LIESMICH.md`.

## Vergleichstabelle der Kandidaten

Legende: ✔ belegt, ~ bedingt bzw. zu prüfen, ✘ nein. Die Zeiten sind Herstellerangaben und keine Messung auf unserer Hardware. Quellen je Modell in `recherche-codex.md`.

| Modell | Deutsch | Erster Ton / Tempo | CPU-Echtzeit | AMD-GPU | Lizenz (Code / Gewichte) | Kommerziell | Homi-Stimme übernehmen | HA / Wyoming |
|---|---|---|---|---|---|---|---|---|
| **Piper** (piper1-gpl 1.9.2) | ✔ | ~0,05 s | ✔✔ | nicht nötig | GPL-3.0 / je Stimme | ✔ (GPL-Pflichten beachten) | Feintuning (läuft) | ✔ nativ |
| **Pocket TTS** (Kyutai, 100M, DE seit 2026) | ✔ offiziell, 2 DE-Modelle | ~200 ms, Audiostreaming | ✔ (2 Kerne, ca. 6× Echtzeit auf M4) | nicht nötig | MIT / CC BY 4.0, Zugang per Freischaltung | ✔ mit Namensnennung | Klon aus Referenz | ✔ `wyoming_pocket_tts` |
| **ZONOS3-Mini** (Zyphra, Nov. 2026, 800M/100M aktiv) | ✔ (43 Sprachen, DE-Zahlennormalisierung) | <150 ms (M3, Browser) | ~ wahrscheinlich, ungeprüft | ~ Vulkan (ggml) | MIT / Apache-2.0 | ✔ | Klon ohne Transkript, 44,1 kHz | ~ llama.cpp-Server, OpenAI-API |
| **Kokoro-82M Deutsch** (Kikiri, Thorsten, Martin) | ✔ Community | satzweise, sehr schnell | ✔✔ | nicht nötig | Apache-2.0 / Apache-2.0 | ✔ | kein Klon, Feintuning mit unseren 1.866 Sätzen | ~ Kokoro-FastAPI, eigener Adapter |
| **Qwen3-TTS 0.6B Base** | ✔ offiziell (DE-WER 1,1 %) | 97 ms (vLLM/CUDA) | ✘ (Ryzen-CPU RTF ~2) | ~ qwentts.cpp mit Vulkan | Apache-2.0 / Apache-2.0 | ✔ | Klon, Feintuning offiziell | ~ Streaming-Wyoming-Projekt |
| Qwen3-TTS 1.7B (alt) | ✔ | 1,4–5 s bei uns | ✘ | ✔ ROCm (gemessen) | Apache-2.0 | ✔ | Klon (G3) | ✔ unser Dienst |
| Fun-CosyVoice3 0.5B | ✔ (WER 4,5–7,4 %) | heute 2,1 s (Stream) | ✘ (RTF 49) | ✔ ROCm (gemessen) | Apache-2.0 | ✔ | Klon trifft die Tonlage nicht | ~ eigener Adapter |
| Chatterbox Multilingual V3 | ✔ | GPU | ✘ | ~ | MIT / MIT, PerTh-Wasserzeichen | ✔, Projekt seit 08/2026 eingestellt | Klon | ~ Multi-TTS |
| VoxCPM2 (2B) | ✔ | RTF 0,3 auf RTX 4090 | ✘ | ~ | Apache-2.0 | ✔ | Klon, Feintuning | ~ |
| BlueTTS V3 / Articulino | ✔ (Articulino mit DE-Fokus) | CPU 15–48× Echtzeit | ✔ | nicht nötig | MIT bzw. Apache-2.0 | ✔ | Klon | ~ |
| F5-TTS (DE-Finetunes) | Community | GPU | ✘ | ~ | MIT / **CC-BY-NC** | ✘ | Klon | ✔ |
| Coqui XTTS-v2 | ✔ | <200 ms (GPU) | ✘ | ~ | MPL / **CPML** | ✘ | Klon | ✔ |
| Fish Speech / OpenAudio | ✔ | GPU | ✘ | ~ | **NC bzw. proprietär** | ✘ | Klon | ~ |
| Voxtral TTS, OmniVoice, MaskGCT, Spark, Llasa | teils | GPU | ✘ | ~ | **NC** | ✘ | Klon | – |
| StyleTTS2, Parler, Orpheus/Kartoffel, Kani | teils, nur Community | GPU | ✘ | ~ | gemischt (Llama-/LFM-Lizenz) | ~ | FT | – |
| IndexTTS2, Dia, Sesame CSM, Kyutai TTS 1.6B | ✘ kein bzw. kein brauchbares Deutsch | | | | | | | |

Wegen der Lizenz scheiden für ein Produkt aus: F5-TTS-Gewichte, XTTS-v2, Fish/OpenAudio, Voxtral, OmniVoice, MaskGCT, Spark-TTS, Llasa.

## Empfehlung

**Nächster Schritt: Hörprobenrunde 2 auf PC 1 mit Pocket TTS (Deutsch) und ZONOS3-Mini, beide als Klon aus derselben Homi-Referenz, dazu drei Piper-Reglervarianten.**

Begründung:
- **Das Problem ist die Melodie und nicht die Verständlichkeit.** Piper ist schnell und verlässlich, aber ein kleines VITS mit 1,7 h Daten bleibt flach. Mehr Daten oder „high“ helfen dabei nur begrenzt (siehe Plan C). Natürlichere Prosodie liefern heute die Codec-/LLM-artigen Modelle, also die Familie von Qwen. Die großen davon sind für uns aber zu langsam.
- **Pocket TTS und ZONOS3-Mini sind 2026 genau in diese Lücke gestoßen.** Sie sind klein, streamen und laufen ohne GPU. Sie können offiziell Deutsch, klonen aus einer Referenz und erlauben kommerzielle Nutzung (CC BY 4.0 bzw. Apache-2.0). Das passt zum Mini-PC-Ziel und belastet PC 2 nicht.
- **Pocket TTS** hat schon ein Wyoming-Projekt und ist am einfachsten einzubinden. **ZONOS3-Mini** ist neuer (Nov. 2026), hat 44,1 kHz und steuerbare Sprechmerkmale. Die CPU-Zeit auf Ryzen ist bei ZONOS3-Mini noch offen, deshalb beide zusammen testen.
- **Qwen3 0.6B** bringt vermutlich die beste Natürlichkeit, braucht aber eine GPU und einen neuen Streaming-Port (Vulkan). Er steht deshalb nur an zweiter Stelle. Das ist der Weg, falls die CPU-Kandidaten nicht nach Homi klingen.
- **Kokoro-Deutsch** als Feintuning ist der Plan C für eine feste Produktstimme. Es braucht Training (CUDA empfohlen, ROCm unsicher) und kann nicht klonen.

## Umstiegsplan

### Stufe 1: Hörprobenrunde 2 (PC 1, kein Eingriff in den Betrieb)

| | |
|---|---|
| Inhalt | Pocket TTS `german` und `german_24l`, ZONOS3-Mini (GGUF oder PyTorch auf der CPU, optional Vulkan), Piper e441 mit Paketvorgaben, Stimme B und 0,4/0,8 |
| Referenz | `leicht/korpus/wav/0966.wav` (wie Runde 1), zusätzlich ein zweiter Clip als Gegenprobe |
| Sätze | dieselben 5 plus etwa 10 Sätze für Rückfrage, Kontrast und Negation (aus `recherche-codex.md`, Abschnitt „Piper gezielt natürlicher machen“) |
| Downloads (brauchen dein OK) | Pocket TTS DE (≈0,5 GB, Freischaltung auf Hugging Face mit Annahme der Nutzungsbedingungen), ZONOS3-Mini (≈2 GB), Python-Pakete in eine neue venv |
| Aufwand | Codex etwa ½ Tag, Hören 30 min |
| Fertig, wenn | WAVs, Messtabelle (erster Ton, RTF auf der CPU mit 8 Threads, Tonhöhe, Whisper) und ein Blindtest-Ordner mit zufälligen Namen vorliegen |

### Stufe 2: Sieger in den Homi-Dienst (PC 1)
- Neue Engine in `dienst/server.py` neben `g3` und `piper`, wie bei der Piper-Umstellung (Weg B). Webhooks, `zahlen_de` und Satzteilung bleiben erhalten. Bei Streaming-Modellen wird jeder Audioblock sofort per Wyoming weitergereicht.
- Messung über Wyoming gegen den lokalen Server, mit Median und P95 für den ersten Ton.
- Abnahmeziele (Vorschlag): erster Ton kurzer Antworten Median ≤ 0,3 s, P95 ≤ 0,5 s, RTF ≤ 0,5 auf der CPU mit 8 Threads, keine Aussetzer und keine falsch gesprochenen Zahlen, Zustände oder Negationen in 60 Testsätzen. Im Blindtest gegen Piper e441 klar bevorzugt.
- Aufwand: 1 Tag Codex plus Prüfung.

### Stufe 3: Betrieb (nur nach deiner Freigabe)
- Paket nach PC 2 kopieren und den Dienst mit `-Engine <neu>` neu starten. HA bleibt unverändert (gleicher Port, gleiche Entität). Rückweg: `-Engine piper`.
- Danach die Mundverzögerung nachmessen, weil sich der erste Ton verschieben kann.

### Plan B und C, falls Stufe 1 nicht überzeugt
- **B: Qwen3 0.6B Base mit Streaming über Vulkan** (qwentts.cpp) auf PC 1. Ziel: erster Ton unter 0,5 s auf der Radeon neben Ollama. Risiko: VRAM auf PC 2 und kein Mini-PC-Weg.
- **C: Piper bzw. Kokoro besser trainieren.** 200–300 gezielt erzeugte G3-Sätze mit kurzen Rückfragen, Kontrasten und Negationen ergänzen. Warmstart von einer CC0-Basis (Thorsten-Voice/Piper-Base). Danach Kokoro-Deutsch-Feintuning auf denselben Daten als Vergleich. Aufwand 2–4 Tage inklusive Training auf PC 1.

### Risiken
- **Klon-Ähnlichkeit:** Ob die neuen Modelle „Homi“ treffen, ist offen. Bei CosyVoice ist es heute misslungen.
- **CPU-Zeiten** stammen vom Hersteller (Apple M3/M4). Auf Ryzen unter Windows kann es deutlich langsamer sein.
- **Neue Projekte:** ZONOS3-Mini ist erst einen Monat alt. Die Windows-Builds sind ungeprüft, Fehler sind wahrscheinlich.
- **Lizenzen für das Produkt:**
  - Pocket TTS verlangt Namensnennung und hat Nutzungsbedingungen zu Einwilligung und Täuschung.
  - piper1-gpl ist GPL-3.0.
  - Die Herkunft unseres heutigen Piper-Basis-Checkpoints (Thorsten-medium) ist nicht sauber dokumentiert. Für ein Produkt auf die ausdrücklich CC0-lizenzierte Thorsten-Basis neu trainieren.
  - Die Kette Qwen-VoiceDesign → de-1.wav → G3 → Korpus vor dem Verkauf dokumentieren.
  - EU-KI-Verordnung Art. 50 (Kennzeichnung synthetischer Sprache) prüfen.

### Wie wir messen
- Nur auf PC 1, eine Messung zur Zeit. Kaltstart getrennt vom warmen Betrieb.
- Gemessen werden der erste Audioblock am Server und am Wyoming-Client, RTF, RAM bzw. VRAM, Whisper-Treffer und Tonhöhen-Median gegen die G3-Referenz.
- Das Urteil fällt im Blindtest durch dich: zufällige Dateinamen und Reihenfolge, je Satz Natürlichkeit, „klingt nach Homi“ und Betonung getrennt bewerten.
