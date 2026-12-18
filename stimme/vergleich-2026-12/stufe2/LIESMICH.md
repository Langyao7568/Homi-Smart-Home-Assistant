# Homi-Stimme · Stufe 2 auf PC 1

**Unter CPU-Nebenlast erfüllt Qwen06 beide Ziele bei 13 von 18 Antworten.** Mit 8 Threads und automatischem Startpuffer trifft der erste hörbare Chunk im Mittel nach 948 ms ein, die Sprache beginnt nach 978 ms. 17 Antworten bleiben lückenlos. Die Begrüßung (0) hat einen Unterlauf von 132 ms. Bei 0, 1, 2, 7 und 10 liegt der erste Ton über einer Sekunde. Alle drei längeren Antworten (15–17) starten unter einer Sekunde und laufen durch. Ohne Nebenlast bleiben alle 18 lückenlos, bei Frage 7 beginnt der Ton nach 1.004 ms.

## Empfehlung

- **PC 2 als nächster Testkandidat** mit 8 Threads und automatischem Puffer, Referenz 1376, Seed 8, keine Tonhöhenverschiebung. Das sind die Vorgaben von [`--engine qwen06`](../../dienst/LIESMICH.md#qwen06-auf-der-cpu). Wer unter Dauerlast Lücken unbedingt vermeiden möchte, kann 800 ms fest wählen. Das reichte auf PC 1 in allen 18 Fällen, kostete aber im Mittel 1,322 s bis zum Ton. Für eine verbindliche Sekundengrenze mit Last ist Piper B die belastbarere Wahl.
- **Mini-PC mit vier Kernen** zunächst mit Piper B, 4 Threads, kein zusätzlicher Startpuffer. Auf PC 1 lag der Ton damit unter Last bei durchschnittlich 238 ms und höchstens 339 ms. Für Qwen06 mit 4 Threads gibt es aus diesen Daten keine Pufferempfehlung, die beide Ziele erreicht. Selbst ohne Nebenlast ist die Berechnung im Mittel langsamer als die Wiedergabe. Unter Last hätten die gemessenen Ankünfte bei der schwierigsten Antwort rund 2,15 s feste Wartezeit erfordert (400 + 1.754 ms).
- **Grenzen der Übertragung.** Vier Threads auf einem 16-Kern-Prozessor emulieren keinen Vierkerner. Auch CPU-Befehlssatz, Speicherbandbreite, thermische Grenzen und Reserven neben Ollama müssen auf der Zielhardware geprüft werden. Der konkrete DLL-Build nutzt AVX-512. PC 2, Mini-PC, HA, Tablet, echte Ollama-Last und gleichzeitige Clients wurden nicht getestet. Keine Umstellung der Produktivstimme.

## Zeit bis zum Ton und Unterläufe

Je Reihe 18 Antworten. Puffer, Ankunft und Ton in ms. Die beiden Spalten mit Ø sind Mittelwerte. „Beides“ zählt Antworten mit Ton vor 1 s und durchgängiger Wiedergabe. Die letzten beiden Spalten zeigen die Summe aller fehlenden Millisekunden und die größte Summe in einer einzelnen Antwort.

| Engine | Threads | Puffer | Last | Chunk Ø | Ton Ø | Ton max. | < 1 s | Lückenlos | Beides | Fehlzeit gesamt | Max. je Antwort |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Piper B | 4 | – | nein | 51 | 237 | 334 | 18 | 18 | 18 | 0 | 0 |
| Piper B | 4 | – | ja | 54 | 238 | 339 | 18 | 18 | 18 | 0 | 0 |
| Piper B | 6 | – | nein | 43 | 221 | 323 | 18 | 18 | 18 | 0 | 0 |
| Piper B | 6 | – | ja | 47 | 234 | 311 | 18 | 18 | 18 | 0 | 0 |
| Piper B | 8 | – | nein | 41 | 233 | 328 | 18 | 18 | 18 | 0 | 0 |
| Piper B | 8 | – | ja | 44 | 228 | 320 | 18 | 18 | 18 | 0 | 0 |
| Qwen06 | 4 | 400 | nein | 996 | 1026 | 1817 | 13 | 4 | 0 | 3035 | 616 |
| Qwen06 | 4 | 400 | ja | 1127 | 1157 | 2154 | 2 | 4 | 0 | 10294 | 1754 |
| Qwen06 | 6 | 400 | nein | 880 | 910 | 1619 | 13 | 13 | 8 | 106 | 75 |
| Qwen06 | 6 | 400 | ja | 947 | 977 | 1690 | 13 | 5 | 0 | 2945 | 885 |
| Qwen06 | 8 | 400 | nein | 805 | 835 | 1415 | 17 | 18 | 17 | 0 | 0 |
| Qwen06 | 8 | 400 | ja | 888 | 918 | 1590 | 13 | 11 | 6 | 251 | 164 |
| Qwen06 | 8 | 800 | ja | 1292 | 1322 | 2080 | 0 | 18 | 0 | 0 | 0 |
| Qwen06 | 8 | auto | nein | 865 | 895 | 1004 | 17 | 18 | 17 | 0 | 0 |
| Qwen06 | 8 | auto | ja | 948 | 978 | 1210 | 13 | 17 | 13 | 132 | 132 |

**Pufferwahl.** Mit 8 Threads reichten im Vorversuch bis zu 348 ms. Deshalb starten die sechs Grundreihen mit 400 ms Wartezeit nach dem ersten hörbaren Block. Unter Nebenlast ist das zu knapp. Der nächste Lauf nutzt die volle Codec-Blockbreite von 640 ms als Orientierung. Der Dienst wartet einmal pro Antwort `min(560, max(0, 640 − Dauer des ersten nutzbaren Blocks in ms))`. Währenddessen läuft die Synthese weiter. Bei Frage 7 liegen schon 660 ms Audio vor, sobald die Anfangsstille entfernt ist. Der Dienst sendet hier sofort. Die Stille zu berechnen kostet weiterhin Zeit. In den Rohdaten steht `null` für die automatische Einstellung.

Mit der Automatik steigt unter Nebenlast die Zahl der Antworten, die beide Ziele erfüllen, von 6 auf 13. Die Reihen wurden unabhängig gemessen. Neben der Pufferwahl variiert auch die Rechenzeit. Die zusätzliche 800-ms-Reihe untersucht ausschließlich den Betrieb mit Nebenlast. Ein einziger Durchlauf je Text und Konfiguration ergibt keine Garantie für weitere Antworten.

## Gesamtzeit und Ressourcen

Durchschnittliche Zeit bis AudioStop und durchschnittliche Audiodauer in Sekunden. CPU-Angaben in Prozent der gesamten logischen Rechenkapazität. „Nebenlast“ ist der Lastprozess allein. RAM ist die Dienstspitze in MiB. Die letzte Spalte zählt die einzelnen Unterläufe.

| Engine | Threads | Puffer ms | Last | Gesamt | Audio | RTF | Dienst | Nebenlast | System | RAM | Lücken |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Piper B | 4 | – | nein | 0,075 | 3,390 | 0,022 | 12,6 | 0,0 | 17,9 | 293 | 0 |
| Piper B | 4 | – | ja | 0,079 | 3,373 | 0,024 | 12,7 | 49,9 | 69,7 | 294 | 0 |
| Piper B | 6 | – | nein | 0,063 | 3,380 | 0,019 | 18,5 | 0,0 | 25,2 | 293 | 0 |
| Piper B | 6 | – | ja | 0,069 | 3,367 | 0,021 | 18,7 | 49,3 | 76,0 | 291 | 0 |
| Piper B | 8 | – | nein | 0,060 | 3,409 | 0,018 | 25,4 | 0,0 | 27,9 | 292 | 0 |
| Piper B | 8 | – | ja | 0,064 | 3,381 | 0,019 | 24,8 | 49,8 | 80,9 | 293 | 0 |
| Qwen06 | 4 | 400 | nein | 3,689 | 3,281 | 1,124 | 12,3 | 0,0 | 20,1 | 4325 | 21 |
| Qwen06 | 4 | 400 | ja | 4,352 | 3,281 | 1,326 | 12,3 | 49,7 | 68,5 | 4325 | 60 |
| Qwen06 | 6 | 400 | nein | 3,119 | 3,281 | 0,951 | 18,4 | 0,0 | 27,0 | 4325 | 5 |
| Qwen06 | 6 | 400 | ja | 3,562 | 3,281 | 1,086 | 18,3 | 49,4 | 78,4 | 4325 | 23 |
| Qwen06 | 8 | 400 | nein | 2,744 | 3,281 | 0,836 | 24,4 | 0,0 | 31,5 | 4325 | 0 |
| Qwen06 | 8 | 400 | ja | 3,178 | 3,281 | 0,969 | 24,3 | 49,4 | 82,1 | 4325 | 7 |
| Qwen06 | 8 | 800 | ja | 3,201 | 3,281 | 0,976 | 24,2 | 49,5 | 82,6 | 4325 | 0 |
| Qwen06 | 8 | auto | nein | 2,654 | 3,281 | 0,809 | 24,4 | 0,0 | 30,0 | 4325 | 0 |
| Qwen06 | 8 | auto | ja | 3,233 | 3,281 | 0,985 | 24,3 | 49,4 | 84,5 | 4325 | 1 |

Auch ein RTF unter 1 garantiert keinen unterbrechungsfreien Start. Beim Wechsel zum nächsten Satz braucht das Modell erneut Zeit bis zum ersten hörbaren Block. Wer einzelne Fälle nachrechnen möchte, findet in [ergebnisse.tsv](ergebnisse.tsv) alle 270 Antworten und in [messdaten](messdaten/) die Zeitreihe jeder Antwort.

## Hörvergleich

| Variante | Antworten | Mittlerer F0-Median, Hz | Melodiespanne, HT | Whisper-Treffer |
|---|---|---:|---:|---:|
| Qwen06 | 0–14 | 330,9 | 10,31 | 0,971 |
| Piper B | 0–14 | 332,7 | 9,31 | 0,959 |
| Qwen06 | 15–17 | 323,6 | 9,89 | 0,949 |
| Piper B | 15–17 | 298,9 | 9,10 | 0,929 |

Qwen06 erreicht die gewünschte Tonlage. Die Spanne liegt bei den 15 Vergleichstexten rund einen Halbton über Piper B und unter den 11,96 Halbtönen der CPU-Fassung aus Runde 3. Referenz, Seed und Satzteilung haben sich geändert. Die persönliche Bewertung der neuen Stimmfassung steht noch aus.

Bei Qwen06 betreffen die Wortabweichungen ausschließlich Zahlen in den Antworten 4, 12 und 15. Whisper gibt bei 6 die Frage und bei 9 die Verneinung wieder. Bei Piper B steht unter anderem „Homie“ in 0 und „Staubsauber“ in 16. Ob das an der Aussprache oder an der Erkennung liegt, bleibt offen. Der automatische Abgleich kann leise angeschnittene Konsonanten übersehen.

[15 Dienstproben](proben/) mit Qwen06 und 8 Threads, automatischem Startpuffer, Referenz 1376 und Seed 8. Die Mono-WAVs enthalten genau das empfangene PCM mit 24 kHz. Die fünf Paare stammen aus den jeweiligen Acht-Thread-Reihen ohne Nebenlast.

| Satz | Piper B | Qwen06 |
|---|---|---|
| 0 · Begrüßung | [Piper B](vergleich/satz00-piper-B.wav) | [Qwen06](vergleich/satz00-qwen06-empfohlen.wav) |
| 3 · Staubsauger | [Piper B](vergleich/satz03-piper-B.wav) | [Qwen06](vergleich/satz03-qwen06-empfohlen.wav) |
| 6 · Die Tür ist zu? | [Piper B](vergleich/satz06-piper-B.wav) | [Qwen06](vergleich/satz06-qwen06-empfohlen.wav) |
| 7 · Licht im Flur | [Piper B](vergleich/satz07-piper-B.wav) | [Qwen06](vergleich/satz07-qwen06-empfohlen.wav) |
| 14 · Wirklich? | [Piper B](vergleich/satz14-piper-B.wav) | [Qwen06](vergleich/satz14-qwen06-empfohlen.wav) |

Wie in Runde 3 werden die Hörkopien mit soxr HQ auf 44,1 kHz umgerechnet und über die gesamte Datei inklusive Pausen auf −23 dBFS RMS gebracht. Ein konstanter Faktor pro Datei, keine Kompression. Gleicher RMS-Pegel garantiert keine identische empfundene Lautstärke. Keine WAV-Datei wird versioniert.

**Auswertung.** [sprache.tsv](sprache.tsv) enthält Solltext, Ergebnis und SHA-256 der Originale. Whisper Large-v3-Turbo läuft lokal auf der CPU mit int8, 16 Threads, Deutsch, Beam 1 und linearer Interpolation auf 16 kHz. Der Trefferwert ist der SequenceMatcher-Wert für kleingeschriebene Wortlisten ohne Satzzeichen. Die Sprechform von Zahlen zählt, Ziffernschreibweise kann den Wert senken. Für die Tonhöhe verwendet Praat alle 10 ms Autokorrelation mit 120–1.200 Hz. Pro Antwort zählt der Median der positiven Grundfrequenzen im Original. Die Melodiespanne ist 12 × log₂(P90/P10) auf der Pegelkopie. Die Gruppenwerte sind die arithmetischen Mittel dieser Einzelwerte. Oktavfehler sind möglich.

## Tonlage und Referenz

Die Vorauswahl verwendet die 15 Texte mit der Satzteilung des Dienstes, acht Threads und pro Referenz einen warmen Kontext. [referenzen.py](referenzen.py) hält die einzelnen Codec-Blöcke vor dem Stillenschnitt fest. [tonlage.py](tonlage.py) spielt diese Grenzen für den Schnitt und für `tonhoehe.lower_pitch` nach. Der Pufferbedarf ist das größte Defizit zwischen den relativen Ankunftszeiten und dem jeweils schon verfügbaren Audio nach dem Schnitt. Das ist eine Abschätzung ohne Wyoming. Die Dienstmessungen stehen separat. [Einzelwerte](tonlage.tsv)

| Clip | Seed | Ohne PSOLA, Hz | −0,5 HT, Hz | −1 HT, Hz | Erster nutzbarer Block Ø, ms | Pufferbedarf max., ms |
|---|---:|---:|---:|---:|---:|---:|
| 0966 | 7 | 347,2 | 338,0 | 328,4 | 278 | 594 |
| 1376 | 7 | 340,8 | 329,7 | 320,6 | 372 | 263 |
| 0069 | 7 | 276,4 | 268,1 | 259,6 | 521 | 295 |
| 0352 | 7 | 281,7 | 273,5 | 266,0 | 654 | 451 |
| **1376** | **8** | **330,9** | – | – | 412 | 348 |
| 1376 | 9 | 337,0 | – | – | 286 | 305 |

0069 und 0352 sind zwei tiefere, vollständig von Whisper erkannte Korpusclips. Die Referenztonhöhe allein sagt die Ziellage nicht voraus. Bei 1376 kamen deshalb zwei weitere Seeds hinzu. Seed 8 trifft den Zielbereich ohne Signalbearbeitung. Der Preis ist ein besonders später Einsatz bei Frage 7. Die Auswahl und die Bewertung nutzen dieselben 15 Texte. Andere Formulierungen können sich anders verhalten.

**Warum kein PSOLA im Stream?** Für 1376 bei Seed 7 kostet −0,5 HT im Mittel rund 13 ms Rechenzeit pro Antwort. Der größte Betrag des Sample-Sprungs an Blockgrenzen innerhalb eines Satzes steigt im Mittel von 0,027 auf 0,047 relativ zur Vollaussteuerung. Bei 0966 und −1 HT steigt er von 0,025 auf 0,043. Blöcke unter 150 ms bleiben außerdem unverändert. Damit besteht ein Risiko hörbarer Übergänge. Das ist ein Signaltest, kein Nachweis hörbarer Klicks. Eine subjektive Freigabe für diese Bearbeitung liegt nicht vor. Die Verschiebung ganzer Sätze würde das frühe Streaming verhindern.

## Messaufbau

- PC 1, Windows, Ryzen 9 9950X3D mit 16 physischen und 32 logischen Kernen. [messen.py](messen.py) startet je Reihe einen eigenen Dienst auf einem freien lokalen TCP-Port. Nur `localhost`, kein Webhook. Nach dem Aufwärmsatz prüft der Client `Describe`. Eine bereits verbundene Wyoming-Sitzung sendet danach 18 einzelne `Synthesize`-Anfragen seriell. Keine künstliche Pause zwischen den Anfragen. Die Wiedergabe wird aus den Empfangszeiten berechnet. Kein Audiogerät und kein Netzwerkweg zur Wohnung in der Messung.
- Die [15 Texte aus Runde 2](../runde2/saetze.txt) haben die Indizes 0–14. Hinzu kommen 15 (Temperatur und Heizung, drei Sätze), 16 (Staubsauger, zwei Sätze) und 17 (Beleuchtung und Gute Nacht, drei Sätze). Volltext in [ergebnisse.tsv](ergebnisse.tsv). Ein Durchlauf je Konfiguration. Die reguläre Satzteilung und Zahlenumwandlung sind aktiv, die zusätzliche Kommateilung ist aus. Dadurch entstehen z. B. bei 0, 3 und 4 zwei getrennte Syntheseaufrufe.
- Qwen3-TTS 12 Hz 0,6B Base, [DLL und GGUFs aus Runde 3](../runde3/LIESMICH.md#quellen-versionen-und-lizenzen), CPU, ABI 6, Talker Q8_0 und Codec F32, ein Slot. Deutsch, Seed 8 je Satz, Referenz 1376 mit 5,6 s und Transkript aus dem Korpus. Einmalig berechnete Sprecherwerte und Referenzcodes. Vor dem ersten aktiven 10-ms-Fenster ab −40 dBFS RMS bleiben je Satz bis zu 30 ms Vorlauf. Die Rechenzeit für entfernte Stille zählt mit.
- Piper B verwendet die bestehende Piper-Engine und eine lokale Kopie von E441 mit `noise_scale=0.4`, `noise_w=0.5`, `length_scale=1` wie in Runde 2. Das Messskript erstellt die Kopie unter `.laufzeit`. Nach Abschluss wurde diese Kopie entfernt. Kein nachträglicher Schnitt und keine Tonhöhenkorrektur bei Piper. Piper liefert jeden Satz vollständig. Die anschließende Aufteilung in Wyoming-Pakete beschleunigt den Start innerhalb des Satzes nicht.
- Ein separater Lastprozess startet 16 Threads. Jeder berechnet fortlaufend SHA-256 über seinen eigenen 1-MiB-Block. Python gibt während dieser Arbeit die GIL frei. Zwei Sekunden Vorlauf, normale Priorität, keine Kernbindung. Die tatsächliche Prozesslast steht in der Tabelle. Diese Dauerlast simuliert konkurrierende CPU-Arbeit. Ollamas Speicherzugriffe, GPU-Nutzung und wechselnde Lastphasen bildet sie nicht nach.
- Zeitnull liegt direkt vor dem Schreiben der Anfrage. **Chunk** ist die Ankunft des Pakets mit dem ersten aktiven 10-ms-Fenster ab −40 dBFS RMS im empfangenen PCM. **Ton** ist der Beginn dieses Fensters bei sofortigem Abspielen ab Paket 1, einschließlich Vorlauf und etwaiger Wartezeiten. **Gesamt** endet beim Empfang von `AudioStop`. Modellstart, Dateischreiben und Auswertung sind ausgenommen. RTF ist die Summe der Gesamtzeiten geteilt durch die Summe der Audiolängen.
- Pro Paket wird das Ende des verfügbaren Playouts um dessen Samplezahl geteilt durch die Rate verlängert. Trifft es später als dieses Ende ein, zählt die Differenz als Unterlauf und das Abspielen beginnt mit dem Paket erneut. Jede positive Lücke zählt, auch unter einer Millisekunde. Sprechpausen im Audiosignal sind keine Datenlücken. Die WAVs enthalten das empfangene PCM ohne künstlich eingesetzte Unterläufe. [Rohdaten mit allen Blockzeiten und Samplezahlen](messdaten/)
- CPU des Dienstes ist die Summe aus User- und Kernelzeit je Anfrage geteilt durch die summierte Messdauer und 32. Lastprozess und gesamte Maschine beziehen sich auf das Zeitfenster der Serie. RAM ist das größte mit psutil gemessene Working Set des Dienstes vor, nach und ungefähr alle 10 ms während der Anfragen. Kurze Spitzen können fehlen.

## Abnahme auf PC 1

Alle 56 [Diensttests](../../dienst/LIESMICH.md#diensttests-auf-pc-1) liefen ohne Überspringen durch. Der zusätzliche Wyoming-Test mit `test_client.py` erhielt in beiden Modi 24 kHz. Bei Streaming kam der erste Block nach 857 ms, vor der zweiten Textlieferung. Die erste Satzsynthese dauerte laut Dienstlog 2,06 s. Das belegt die Audioausgabe vor Satzende.

[auswerten.py](auswerten.py) hat Paketzeiten, Längen und Unterläufe gegen alle 270 Aufnahmen geprüft. Die Qwen06-PCM-Daten waren pro Text über alle neun Reihen bytegleich. Die 15 Originalproben stimmen mit den Prüfsummen in der Sprachtabelle überein. Alle zehn Vergleichsdateien liegen innerhalb von 0,001 dB um den Zielpegel. Die 16 lokalen Dienstports einschließlich des Clienttests waren anschließend geschlossen. Alle für den Versuch gestarteten Prozesse sind beendet.

Der erste Aufruf der abschließenden Auswertung ohne Argument brach mit `IndexError: list index out of range` ab. Die Argumentprüfung wurde korrigiert und die Auswertung mit den unveränderten Aufnahmen und Transkripten wiederholt.

## Nachvollziehen

Aus `stufe2` mit einem Python für den Dienst samt Piper, NumPy, psutil, soxr und praat-parselmouth ausführen. Für Whisper den vorhandenen separaten Interpreter mit faster-whisper und dem lokalen Snapshot aus Runde 3 verwenden. Für die Dateien der früheren Runden genügt Lesezugriff. Die Skripte ersetzen die Messdaten der jeweils ausgewählten Reihe in Stufe 2.

```powershell
python -B referenzen.py
python -B referenzen.py --seeds
python -B tonlage.py
python -B messen.py qwen06 --puffer 400
python -B messen.py qwen06 --threads 8
python -B messen.py qwen06 --threads 8 --puffer 800 --last last
python -B messen.py piper
python -B messen.py qwen06 --client-test
& $whisperPython -B auswerten.py whisper $whisperModell
python -B auswerten.py
```
