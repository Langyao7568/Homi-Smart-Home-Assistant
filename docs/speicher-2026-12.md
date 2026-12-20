# Speicherbedarf der Homi-Dienste (Stand 20.12.2026)

Abnahmegrenzwert der Homi-Box: **Alle Homi-Dienste zusammen brauchen höchstens 24 GB RAM.** Die Basis-Box hat keine Grafikkarte. KI, Zuhören und Stimme laufen dort also vollständig im Arbeitsspeicher.

Dieser Bericht misst den heutigen Betrieb auf PC 2. Gemessen wurde nur lesend, mit Prozesslisten, Leistungszählern und den Logs der Dienste. Es gab keine Gespräche mit der KI, keine Neustarts und keine Änderungen. Daraus wird der Bedarf auf der Box abgeleitet, und es folgen Sparvorschläge mit Rückweg. Die Entscheidung trifft der Nutzer.

## Kurzfassung

- **Der größte Posten ist nicht das Modell, sondern der Prompt-Cache der KI.** Der llama-server unter Ollama hält frühere Prompts samt Kontext-Checkpoints im Arbeitsspeicher. Gemessen waren 3 Prompts mit zusammen **6,1 GB**, die Grenze liegt bei 8 GB. Diesen Posten kannte die bisherige Planung (`ha-llm-test/HARDWARE_EMPFEHLUNG.md`, N1: „KI ~9–9,5 GB“) nicht.
- **Box-Schätzung mit der heutigen Einstellung:** ohne Home Assistant etwa 14 GB in Ruhe, etwa 21 GB im eingeschwungenen Betrieb und **bis etwa 26 GB in der Spitze**. Mit Home Assistant auf der Box kommen 3–6 GB dazu. **Der Grenzwert von 24 GB wird so nicht sicher eingehalten.**
- Mit den drei besten Maßnahmen (Prompt-Cache begrenzen, KV-Cache `q8_0` mit weniger Checkpoints, Piper-Stimme) liegt die Spitze ohne Home Assistant bei etwa **14 GB**, mit Home Assistant bei etwa **18 GB**. Ohne den Stimmwechsel sind es etwa 18 GB bzw. 21–22 GB.
- **Der Prompt ist inzwischen 6.200–7.950 Tokens lang** (am 8.12. waren es 4.100–4.800). Damit ist der Kontext von 8.192 Tokens fast voll. Bei weiterem Wachstum wird der Prompt abgeschnitten. `num_ctx` lässt sich deshalb nicht senken, solange der Prompt nicht kürzer wird.

## 1. Messung auf PC 2

Zeitpunkt: 20.12.2026 vormittags, Rechner seit 8 Tagen und 17 Stunden in Betrieb. Die KI ist seit dem 18.12. geladen und hat seitdem 31 Anfragen bearbeitet.

**Wichtig zum Lesen:** PC 2 ist zugleich ein Arbeitsplatzrechner mit Browser, Spielestartern und Musik. Windows hatte zum Messzeitpunkt nur noch 4,6 von 31,1 GB frei und hat die Homi-Prozesse weitgehend ausgelagert, ihr Working Set liegt bei wenigen MB. Das aktuelle Working Set sagt deshalb nichts über den Bedarf aus. Aussagekräftig sind die Private Bytes (zugesagter Speicher), das Spitzen-Working-Set seit Prozessstart und die Puffergrößen aus dem KI-Log.

| Dienst | Prozess | Working Set jetzt | Private Bytes | Spitze Working Set | Grafikspeicher |
|---|---|---:|---:|---:|---:|
| KI | Ollama (App und Server) | 0,12 GB | 0,13 GB | – | – |
| KI | llama-server (gemma4:12b-it-q4_K_M, Entwurfsmodell, Bild-Projektor) | 0,01 GB | **15,1 GB** | 9,2 GB | 9,7 GB |
| Zuhören (Port 10300) | Hauptprozess mit CPU-Rückfall | 0,02 GB | 0,8 GB | 0,07 GB | – |
| Zuhören | GPU-Prozess (whisper-large-v3-turbo fp16, ROCm) | 0,03 GB | 5,2 GB | 2,0 GB | 7,7 GB |
| Stimme qwen06 (Port 10210) | Dienstprozess (Talker Q8_0 + Codec F32, CPU) | 0,01 GB | **3,7 GB** | 4,3 GB | – |
| Wächter | Dienstprozess | 0,01 GB | 0,02 GB | 0,03 GB | – |
| Starter | 3 PowerShell-Starter und 2 venv-Starter | 0,05 GB | 0,2 GB | 0,25 GB | – |
| **Summe Homi auf PC 2** | | **0,25 GB** | **25,2 GB** | – | **17,4 GB** |
| Home Assistant (getrennt) | Hyper-V-VM | – | 6,0 GB fest zugewiesen | – | – |

Anmerkungen:

- Die Spitzenwerte der einzelnen Prozesse fielen nicht gleichzeitig an und lassen sich nicht einfach addieren.
- Die Private Bytes der beiden GPU-Prozesse (llama-server, Zuhören-GPU) enthalten auch Zusagen des ROCm-Treibers, die nie mit Daten gefüllt werden. Auf der Box ohne Grafikkarte entfällt der GPU-Prozess des Zuhörens ganz.
- Für die Home-Assistant-VM meldet Hyper-V einen Bedarf von 8,4 GB bei 6 GB fester Zuweisung. Die VM ist also eher knapp bemessen. Gemessen wurde nur von außen; was in der VM tatsächlich belegt ist, zeigt erst die Systemanzeige in Home Assistant.
- Ollama meldet über seine Schnittstelle für das geladene Modell nur 1,45 GB. Dieser Wert ist falsch. Die echten Größen stehen im Log, siehe Abschnitt 2.

**Nebenbefund für den 48-Stunden-Test:** Auf PC 2 sind 69,6 von 71,1 GB zugesagt (RAM plus Auslagerungsdatei, 98 %). Bei weiterer Last können neue Speicheranforderungen scheitern, und jede Anfrage muss ausgelagerte Seiten erst zurückholen. Beides kann Fehlstarts und einen späten ersten Ton auf PC 2 erklären, ohne dass ein Homi-Dienst schuld ist. Das betrifft PC 2, nicht die Box.

## 2. Woraus sich der KI-Speicher zusammensetzt

Die Werte stammen aus dem Ollama-Log beim Laden am 18.12. und aus dem laufenden Betrieb. Auf der GPU liegen sie im Grafikspeicher, auf der Box im RAM.

| Baustein | Größe | Herkunft |
|---|---:|---|
| Modellgewichte gemma4:12b Q4_K_M | 6,86 GB | Log „file size“ |
| Entwurfsmodell (MTP) | 0,43 GB | Log |
| Bild-Projektor (mmproj), nur für Bilder | 0,17 GB, bis 0,33 GB Rechenpuffer bei Bildern | Log |
| KV-Cache Hauptmodell (8 globale Schichten × 8.192 + 40 Fenster-Schichten × 2.048 Zellen, f16) | 0,77 GB | Log |
| KV-Cache Entwurfsmodell | 0,06 GB | Log |
| Rechenpuffer (Batch 1.024) | ca. 0,6 GB | Log, auf der CPU ähnlich geschätzt |
| **Grundbedarf nach dem Laden** | **ca. 8,9 GB** | |
| Kontext-Checkpoints der Fenster-Schichten | **je 0,31 GB**, bisher höchstens 8 gleichzeitig = 2,5 GB, Obergrenze 32 = 10 GB | Log „checkpoint N of 32“ |
| Prompt-Cache (`cache-ram`) | **gemessen 6,1 GB** (3 Prompts mit 7, 5 und 3 Checkpoints), Obergrenze 8 GB | Log „cache state“ |

Der Prompt-Cache bringt Tempo: Kommt ein früherer Prompt wieder, muss die KI ihn nicht neu einlesen. Auf der CPU ist das viel wert, weil das Einlesen von rund 7.500 Tokens dort viele Sekunden dauert. Er wächst aber mit jedem abweichenden Prompt bis zur Grenze. Die drei gespeicherten Prompts sind 6.939, 7.599 und 7.962 Tokens lang. Sie unterscheiden sich vermutlich durch Gerät oder Zeitstempel.

## 3. Hochrechnung für die Basis-Box (nur CPU)

Annahmen: Gleiche Modelle und Einstellungen wie heute. Zuhören läuft nur mit dem CPU-Erkenner (faster-whisper turbo `int8`), dessen Werte am 8.12. auf PC 1 gemessen wurden: 0,96 GB, Spitze 2,0 GB. Die Stimme läuft schon heute auf der CPU, ihre Werte gelten direkt. Starter-Prozesse entfallen unter Home Assistant OS weitgehend, sie sind trotzdem mitgezählt.

| Dienst | Ruhe nach Start | Betrieb (heutiger Cache-Stand) | Spitze während einer Antwort |
|---|---:|---:|---:|
| KI (Ollama + llama-server) | 9,0 GB | 15,8 GB (Grundbedarf + 6,1 GB Cache + 2 Checkpoints) | 19,5 GB (Cache voll 8 GB + 8 Checkpoints) |
| Zuhören (Whisper turbo `int8`, CPU) | 1,0 GB | 1,0 GB | 2,0 GB |
| Stimme qwen06 | 3,7 GB | 3,7 GB | 4,3 GB |
| Wächter und Starter | 0,3 GB | 0,3 GB | 0,3 GB |
| **Summe Homi ohne Home Assistant** | **ca. 14 GB** | **ca. 21 GB** | **ca. 26 GB** |
| Home Assistant auf der Box | 3–6 GB | 3–6 GB | 3–6 GB |
| **Summe mit Home Assistant** | **ca. 17–20 GB** | **ca. 24–27 GB** | **ca. 29–32 GB** |

Zur Spitze: Der KV-Cache ist fest vorbelegt und wächst während einer Antwort nicht. Was in einer Antwort zunimmt, sind neue Checkpoints (je 0,31 GB) und ein neuer Eintrag im Prompt-Cache (bis 0,44 GB). Dazu kommen der Rechenpuffer des Zuhörens (bis +1 GB) und der Stimme (bis +0,6 GB). Zuhören und Stimme arbeiten nacheinander, die Spitze ist deshalb eher vorsichtig gerechnet. Eigene Gesprächstests gab es nicht, die Spitzen stammen aus Logs, Prozess-Spitzenwerten und den Messungen auf PC 1.

Ob Home Assistant zu den 24 GB zählt, hängt von der Box ab. Laut ADR 0003 läuft Home Assistant OS direkt auf der Box, dann zählt es mit. Für HA-Kern und Add-ons ohne Homi sind auf einem schlanken System 2–4 GB üblich. Heute hat die VM 6 GB.

## 4. Sparmöglichkeiten

Geschätzte Ersparnis bezogen auf die Spitze der Box. Keine dieser Umstellungen ist auf PC 2 umgesetzt.

| # | Maßnahme | Ersparnis | Qualität | Tempo | Rückweg |
|---|---|---:|---|---|---|
| 1 | **Prompt-Cache der KI begrenzen** (`cache-ram` 8.192 → 2.048 MiB) | **ca. 4–6 GB** | Keine Änderung | Kommt ein Prompt wieder, der nicht mehr im Cache liegt, muss er neu eingelesen werden. Auf der CPU kostet das bei 7.500 Tokens viele Sekunden. 2 GB halten etwa einen Prompt samt Checkpoints. | Einstellung entfernen, Ollama neu starten |
| 2 | KV-Cache `q8_0` mit Flash-Attention | 0,3–0,4 GB fest; mit Cache-Grenze zusätzlich nur rund 1 GB | Ohne Verlust (96,7–97,8 % Treffer) | **Auf der CPU langsamer:** Einlesen langer Prompts 150 → 79 Tok/s, erste Antwort im Median 1,2 s später (Nachmessung PC 1, `ha-llm-test/ERGEBNIS_CPU_2026-12.md`). Auf der GPU war es leicht schneller. **Nicht empfohlen.** | Umgebungsvariablen entfernen, Ollama neu starten |
| 3 | **Weniger Kontext-Checkpoints** (32 → 4) | bis ca. 1,2 GB (f16) bzw. 0,6 GB (mit `q8_0`) | Keine Änderung | Selten Neueinlesen, wenn eine Antwort weit hinter den Fensteranfang zurückspringt | Einstellung entfernen |
| 4 | **HA-Prompt kürzen** (weniger freigegebene Geräte, kürzere Anweisung), danach `num_ctx` 8.192 → 4.096 | Direkt nur ca. 0,1 GB (die Fenster-Schichten hängen nicht am Kontext), aber Cache-Einträge und Checkpoints werden kleiner: **ca. 1–2 GB** in der Spitze | Je nach gekürztem Inhalt; die KI kennt weniger Geräte | **Deutlich schneller auf der CPU**, weil weniger Tokens eingelesen werden. Beseitigt auch das Risiko, dass der Prompt abgeschnitten wird. | Freigaben und Anweisung aus Sicherung zurückspielen |
| 5 | Bild-Projektor nicht laden (eigenes Modell ohne mmproj) | 0,2–0,5 GB | Keine, Homi nutzt keine Bilder | Etwas schneller beim Laden | Altes Modell-Tag wieder eintragen |
| 6 | Entwurfsmodell (MTP) weglassen | ca. 0,5 GB | Keine | **Langsamer:** im Log werden im Mittel 2,7 Entwurfs-Tokens angenommen | Nicht empfohlen |
| 7 | Kleineres oder stärker quantisiertes KI-Modell | gemma4:e4b ca. 1,5 GB, Q3 für 12b nicht verfügbar | **−12 Punkte** Treffer (84,8 statt 96,7 %) | Doppelt so schnell | Nicht empfohlen |
| 8 | **Stimme Piper B statt qwen06** | **ca. 3 GB** (4,3 → 1,0–1,2 GB) | Anderer Klang: fest trainierte Stimme statt Klon. Whisper-Prüfung bei Piper B 0,96. | Erster Ton 0,2–0,3 statt ca. 1 s. Laut TTS-Vergleich ist qwen06 auf einem Mini-PC ohnehin nicht abnahmefähig (Lücken mit 4 Threads). | Engine-Parameter zurück auf `qwen06` |
| 9 | Stimme qwen06 schlanker: Codec F16 statt F32, Talker Q6 | ca. 0,3 GB (Codec) + 0,2 GB (Q6) | Codec F16 ungeprüft; Q6 hebt die Tonhöhe um etwa 12 Hz | Q6 etwas schneller (RTF 0,93 statt 1,20) | Alte GGUF-Dateien wieder eintragen |
| 10 | Stimme ohne doppelte Modellkopie | offen, bis ca. 1,5 GB | Keine | Keine | – |
| 11 | Whisper `small` `int8` statt turbo | ca. 0,5–1 GB | Mehr Verhörer bei deutschen Befehlen erwartet | ca. 10× schneller | Modellpfad zurück |
| 12 | Python-Prozesse zusammenlegen | ca. 0,1 GB | Keine | Keine | Nicht empfohlen: ein Absturz träfe alle Dienste, das widerspricht dem Wiederanlauf binnen 2 min |
| 13 | Home Assistant schlank halten (VM bzw. Add-ons) | 2–3 GB gegenüber 6 GB | Keine, solange Add-ons wenig brauchen | Keine | VM-Größe zurück |

Hinweise zu einzelnen Punkten:

- **Zu 1 und 3:** Ollama startet den llama-server mit festen Argumenten. Ob die llama.cpp-Umgebungsvariablen (`LLAMA_ARG_CACHE_RAM`, `LLAMA_ARG_CTX_CHECKPOINTS`) durchgereicht werden, ist nicht geprüft. Andernfalls bleibt der llama-server direkt, der in `HARDWARE_EMPFEHLUNG.md` schon gegen Ollama verglichen wurde. Vor der Umstellung lohnt eine Messung, wie oft der Cache tatsächlich trifft.
- **Zu 10:** Die Gewichte der Stimme haben 1,56 GB, der Prozess belegt 3,7 GB privat. Ob qwentts.cpp die Gewichte zusätzlich zur Dateiabbildung in eigene Puffer kopiert oder ob der Rest Rechenpuffer und Stimmreferenz sind, ist nicht geprüft. Dafür müsste man den Lade-Code der Bibliothek ansehen. Eine Messung wäre auf PC 1 ohne Betriebseingriff möglich.
- **Zu 4:** Ohne kürzeren Prompt lässt sich `num_ctx` nicht senken. Der längste Prompt hatte 7.962 Tokens bei einem Kontext von 8.192.

## 5. Wirkung der besten Kombination

| Variante (Spitze, ohne Home Assistant) | KI | Zuhören | Stimme | Rest | Summe | mit HA 3–4 GB |
|---|---:|---:|---:|---:|---:|---:|
| Heute | 19,5 | 2,0 | 4,3 | 0,3 | **ca. 26 GB** | 29–30 GB |
| Maßnahmen 1 + 2 + 3 | 11,1 | 2,0 | 4,3 | 0,3 | **ca. 18 GB** | 21–22 GB |
| Maßnahmen 1 + 2 + 3 + 8 | 11,1 | 2,0 | 1,2 | 0,3 | **ca. 14,5 GB** | 17,5–18,5 GB |

Für die KI mit 1 + 2 + 3: Grundbedarf 8,5 GB, 4 Checkpoints mit je 0,16 GB = 0,6 GB, Prompt-Cache 2 GB.

## 6. Empfehlung: drei beste Maßnahmen

1. **Prompt-Cache der KI auf etwa 2 GB begrenzen.** Er spart 4–6 GB, ohne die Qualität zu ändern. Vorher messen, wie oft der Cache trifft, weil verworfene Prompts auf der CPU teuer neu eingelesen werden.
2. **4 statt 32 Kontext-Checkpoints** (zusammen mit 1 umgesetzt). Ursprünglich stand hier auch KV-Cache `q8_0`. Die CPU-Nachmessung auf PC 1 zeigt aber, dass `q8_0` dort deutlich bremst und mit Cache-Grenze nur rund 1 GB spart. Er entfällt deshalb.
3. **Piper B statt qwen06 als Stimme der Basis-Box.** Das spart etwa 3 GB und löst zugleich das Tempoproblem von qwen06 auf Mini-PC-CPUs. Es ist eine Klangentscheidung und braucht einen Hörtest.

Mit 1 und 2 allein hält die Box den Grenzwert ohne Home Assistant (PC-1-Messung: KI-Spitze 11,3 statt 14,4 GB), mit HA wird es knapp. Mit allen drei bleibt sie auch mit Home Assistant klar darunter. Unabhängig davon sollte der HA-Prompt kürzer werden (Maßnahme 4), weil er fast an den Kontext stößt.

## 7. Umsetzung auf PC 2 am 20.12.2026: Prompt-Cache-Grenze

Der Nutzer hat die Maßnahmen 1 und 3 für PC 2 freigegeben. KV-Cache `q8_0` wurde bewusst nicht gesetzt.

**Was geändert wurde:** Zwei Benutzer-Umgebungsvariablen auf PC 2, die Ollama an den llama-server weitergibt:

```
LLAMA_ARG_CACHE_RAM=2048
LLAMA_ARG_CTX_CHECKPOINTS=4
```

Danach wurde Ollama über die Aufgabe „Ollama Start“ neu gestartet und gemma4:12b mit `keep_alive -1` und `num_ctx 8192` vorgeladen. Homi war 36 s ohne KI. Die Heilung war währenddessen mit `PAUSE.txt` angehalten. Die Sperrdateien `OLLAMA_BELEGT.txt` lagen nicht an.

**Gesichert vorher** (im Ordner `sicherung-ollama-20261220` neben der Heilung): die Aufgabe „Ollama Start“ als XML, die Ollama-Umgebungsvariablen, die Startzeile des llama-servers und der Modellstatus.

**Prüfung:**

- Der llama-server meldet im Log `prompt cache is enabled, size limit: 2048 MiB` und `checkpoint 1 of 4`. Die Werte sind also übernommen. Die Startzeile ist sonst unverändert (`-c 8192`, Entwurfsmodell, `-b 1024`).
- Eine Testfrage direkt an Ollama („Wie spät ist es?“, ohne Werkzeuge, ohne Home Assistant) wurde beantwortet. Sie dauerte 24 s, weil das Modell ohne HA-Prompt 2.523 Tokens erzeugt hat. Das Tempo von 105 Tokens/s entspricht dem Normalbetrieb.
- Wächter, Ollama, Zuhören und Stimme sind erreichbar. Der Wächter leitet zu Ollama weiter, alle Homi-Aufgaben laufen.

| PC 2 | vorher | nachher (direkt nach Neustart) |
|---|---:|---:|
| llama-server Private Bytes | 14,5 GB | 8,0 GB |
| Prompt-Cache | 5,5 GB (3 Prompts), Grenze 8 GB | 0 GB, Grenze 2 GB |
| Zugesagter Speicher gesamt | 70,8 GB | 64,7 GB |
| Grafikspeicher llama-server | 9,7 GB | 9,5 GB |

Der Cache füllt sich im Betrieb wieder, jetzt aber höchstens bis 2 GB. Ob das Tempo im Alltag gleich bleibt, zeigt erst der Betrieb über mehrere Tage. Auf PC 1 war es gleich.

**Rückweg (ca. 1 Minute ohne KI):** Auf PC 2 in PowerShell:

```
[Environment]::SetEnvironmentVariable('LLAMA_ARG_CACHE_RAM', $null, 'User')
[Environment]::SetEnvironmentVariable('LLAMA_ARG_CTX_CHECKPOINTS', $null, 'User')
```

Danach die Heilung mit `PAUSE.txt` anhalten, die Prozesse `ollama app`, `ollama` und `llama-server` beenden und `Start-ScheduledTask 'Ollama Start'` ausführen. Anschließend das Modell mit `keep_alive -1` und `num_ctx 8192` vorladen und `PAUSE.txt` wieder entfernen.

Nebenwirkung: Die Variablen gelten für alle llama.cpp-Programme dieses Benutzers auf PC 2, nicht nur für Ollama.

## Was nicht gemessen wurde

- Keine Gesprächstests, also keine eigenen Spitzenmessungen während einer Antwort.
- Kein Blick in die Home-Assistant-VM, nur die Hyper-V-Werte von außen.
- Die KI auf der CPU (Rechenpuffer, Tempo) misst eine eigene Sitzung auf PC 1. Ihre Ergebnisse können die Zeile „KI“ in Abschnitt 3 präzisieren.
