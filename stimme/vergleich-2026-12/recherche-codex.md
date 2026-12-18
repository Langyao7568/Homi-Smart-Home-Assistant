# Deutsche Sprachausgabe für Homi

**Recherche vom 17. Dezember 2026 · Lokaler Betrieb unter Windows, später möglichst ohne dedizierte GPU**

**Ergebnis in Kürze.** Für einen ersten Hörvergleich würde ich Pocket TTS mit dem aktuellen deutschen Modell und Qwen3-TTS 0,6B Base mit echtem Audiostreaming neben das vorhandene Piper stellen. Für eine dauerhaft feste Produktstimme kommt ein deutsches Kokoro-Feintuning hinzu. Die wichtigste offene Frage ist die Betonung kurzer Antworten. Von 1.866 Sätzen in den lokalen Trainingsmetadaten sind nur 40 höchstens drei Wörter lang. **Nur einer dieser 40 endet mit einem Fragezeichen.** Damit gibt es einen konkreten Ansatz für die nächste Datenauswahl.

**Ausgangslage laut Auftrag.** Piper medium, 22,05 kHz, rund 63 MB, ausgehend von Thorsten-medium mit ca. 1.866 synthetischen Sätzen eines Qwen-Klons trainiert. Erster Ton auf CPU nach ca. 50 ms, flache Satzmelodie. Qwen3-TTS 12Hz 1,7B Base klang natürlicher, benötigte aber 1,4–4,5 s bis zum ersten Ton, RTF ca. 0,75 und rund 6,5 GB VRAM. Die RX 7900 XT hat 20 GB, Ollama belegt ca. 9,5 GB. Rechnerisch bleiben mit beiden Anwendungen ca. 4 GB vor weiteren Lasten und Spitzen. Der mögliche Ryzen 8845HS mit 32 GB muss ohne dGPU auskommen.

**Direkt zu** [Vergleich](#vergleich) · [Hardware und HA](#hardware) · [Piper-Training](#pipertraining) · [Testplan](#testplan) · [Empfehlung](#top3)

## Was im lokalen Vergleich bereits auffällt

**Lokaler Befund, getrennt von den Herstellerwerten.** Das [Messprotokoll](LIESMICH.md) und die [Einzelwerte](ergebnisse.tsv) vom 17.12.2026 ergänzen die Werte aus dem Auftrag. Die folgenden Mittelwerte habe ich aus der Tabelle nachgerechnet. Das Protokoll nennt den Entwicklungsrechner mit RX 7900 **XTX**, Windows und ROCm. Der Auftrag beschreibt eine RX 7900 **XT** im Betrieb. Die Ergebnisse sind deshalb getrennt aufgeführt.

| Variante | Sätze | Erstes Audio, Mittel | RTF, Mittel |
|---|---:|---:|---:|
| Piper e441 B, CPU | 5 | 0,078 s | 0,018 |
| Qwen 1,7B G3 | 5 | 5,360 s | 1,050 |
| Qwen 1,7B mit Korpusreferenz | 5 | 4,977 s | 1,129 |
| CosyVoice3 mit derselben Korpusreferenz | 5 | 4,310 s | 0,930 |
| CosyVoice3 mit Streaming | 5 | 2,070 s | 1,366 |
| CosyVoice3, CPU | 2 | 204,847 s | 48,983 |

Gemessen wurde warm, ohne Modellstart und Referenzvorbereitung. Außer beim Stream wurde die komplette Ausgabe abgewartet. Die Zeiten messen daher weder den vollständigen HA-Pfad noch bei allen Varianten dasselbe Ereignis. Laut Protokoll lieferte der erste CosyVoice-Block 1,04 s Audio, der nächste kam erst nach weiteren 2,07–2,29 s. Bei sofortigem Start wäre in jedem Test eine Lücke entstanden. Die zusammengefügten WAV-Dateien zeigen diese Wartezeit nicht. Die lokale Whisper-Spalte ist eine Wortlistenähnlichkeit, keine WER.

**Einschätzung.** CosyVoice3 hat in dieser Konfiguration keine Priorität für den Assistenten. Bei Qwen steht ein Vergleich mit inkrementeller Audiodecodierung aus. Im [vorliegenden Dienst](../dienst/server.py) wird die Klonreferenz bereits vorab aufbereitet. Der Aufruf `generate_voice_clone` liefert dann die Wellenform für den eingereichten Textabschnitt. Auch der Piper-Pfad sammelt zunächst die Blöcke von `synthesize`. Wenn der Server erst das fertige Audio in Wyoming-Nachrichten aufteilt, muss der Client weiter auf die vollständige Synthese des Abschnitts warten. Das beschreibt den gelesenen Quellstand, keine Inspektion eines laufenden Dienstes.

<a id="vergleich"></a>
## Schnellvergleich

Die Nummern führen zu den Einzelprofilen mit Quellen. **DE** bezieht sich auf die genannte Ausgabe. **Klon** bezeichnet eine neue Stimme aus einer Referenz ohne Training. **FT** steht für Feintuning. **W** markiert ein gefundenes Wyoming-Projekt, **API** einen dokumentierten Weg über einen kompatiblen Sprachserver, **Eigen** einen einzuplanenden Adapter. Das ist jeweils der aussichtsreichste gefundene Weg. Versions- und Sprachgrenzen stehen im Profil.

**Lizenzspalten** betreffen den genannten Code und die genutzten Gewichte getrennt. A2 = Apache-2.0, BY = CC BY 4.0, NC = keine kommerzielle Nutzung unter der angegebenen freien Lizenz. „Bedingt“ und „offen“ sind Prüfhinweise. Keine Zeile ist eine Produktfreigabe. **Tempo** nennt Veröffentlichungen, kein Versprechen für Homi. „GPU“ gibt den nachgewiesenen oder vom Projekt vorgesehenen Betrieb wieder. Ein Strich bedeutet fehlenden belastbaren Nachweis.

### Deutsch auf CPU und kleinen Geräten

| Profil | Deutsch | Größe | Tempo oder erster Block | Stimme | Code | Gewichte | HA |
|---|---|---:|---|---|---|---|---|
| [01 Piper](#m01) | ja | 15–20 M medium | ca. 50 ms bei Homi | FT | GPL-3.0 | je Stimme, auch CC0 | W |
| [02 Pocket TTS](#m02) | ja | 100 M | ca. 200 ms, CPU | Klon, FT | MIT | BY + Zugang | W |
| [03 Kokoro / Kikiri](#m03) | Community | 82 M | CPU, satzweise | FT | A2 | A2 bei genannten Stimmen | W¹ |
| [04 Blue V3](#m04) | ja | — | ca. 15× auf Ryzen 9 | Klon | MIT | MIT, Lexikon separat | API |
| [05 Articulino](#m05) | Schwerpunkt | ca. 110 M | 33–48× auf 12 E-Kernen | Klon | A2 | A2 | Eigen |
| [06 Supertonic 3](#m06) | ja | 99 M | ONNX, CPU | Profile | MIT | OpenRAIL-M | W |
| [07 Kitten-TTS 2](#m07) | Mini, Ternary | 82 M / 1,7 Mrd. | CPU | fest / Klon | A2 | A2 / Stellon | W¹ |
| [08 Libra](#m08) | ja | 307 M + Codec | 2,4× Mac-CPU | fest | A2 | A2 | Eigen |
| [09 MOSS-TTS Nano](#m09) | ja | 100 M | CPU, Stream | Klon, FT | A2 | A2 | Eigen |
| [10 NeuTTS](#m10) | Nano DE | 229 M inkl. Embeddings | CPU, GGUF-Stream | Klon, FT | NeuTTS | Air A2 / Nano bedingt | Eigen |
| [11 Scylla’s Band](#m11) | ja | — | über 30×, LiteRT | fest, steuerbar | A2 | A2 | Eigen |
| [12 apptor tiny](#m12) | ja | 4,5 M Kern | ca. 40× CPU | fest | A2 | A2 + MIT | Eigen |
| [13 Phonon](#m13) | ja | 40 M | 88 ms TTFB, Pi 5 | Katalog | MIT oder A2 | NC | API |
| [14 Reverb](#m14) | ja | 297 M Kern | schnelle Apple-Inferenz | Klon | A2 | NC | API |
| [15 Tontaube Turbo](#m15) | Schwerpunkt | 1,7-Mrd.-Basis | 0,8–2,2 s, Ryzen 5800X | Klon, FT | A2 | bedingt | API |

### Mehrsprachige und größere Modelle

| Profil | Deutsch | Größe | Tempo oder erster Block | Stimme | Code | Gewichte | HA |
|---|---|---:|---|---|---|---|---|
| [16 Qwen3-TTS](#m16) | ja | 0,6 / 1,7 Mrd. | 97 / 101 ms im Labor | Klon, FT | A2 | A2 | W, API |
| [17 Zonos bis ZONOS3-Mini](#m17) | ja | Mini 800 M, 100 M aktiv | Mini <150 ms im Browser auf M3 | Klon | A2 / MIT | A2 | API |
| [18 CosyVoice 2 / 3](#m18) | ab 3 | 500 M | ab 150 ms für 3 | Klon, FT | A2 | A2 | API |
| [19 Chatterbox](#m19) | Multilingual | 110–500 M | GPU, GGUF | Klon | MIT | MIT bei geprüften Varianten | W¹, API |
| [20 VoxCPM2](#m20) | ja | 2 Mrd. | RTF ca. 0,30, RTX 4090 | Klon, FT | A2 | A2 | API |
| [21 MOSS-TTS](#m21) | ja | 1,7–8 Mrd. | Realtime 180 ms TTFB | Klon | A2 | A2 bei geprüften Varianten | API |
| [22 Orpheus / Kartoffel](#m22) | ja | 3 Mrd. | ab ca. 100–200 ms, Orpheus | FT, Klon je Variante | A2 | A2-Tag / Llama 3.2 | API¹ |
| [23 Parler-TTS](#m23) | Mini Multilingual | ca. 900 M | Streaming | Beschreibung, FT | A2 | A2 | Eigen |
| [24 Kani-TTS](#m24) | 370 M / 400 M DE | 370–400 M | RTF ca. 0,2, GPU | je Generation | A2 | LFM bei DE | API¹ |
| [25 Magpie](#m25) | ja | 364 M laut Karte | GPU | fest | A2 | NVIDIA Open | Eigen |
| [26 Audio8 Realistic Air](#m26) | ja | 600 M Kern | GGUF-Stream | Klon | A2 | A2 | API¹ |
| [27 LFM3-Audio](#m27) | ja | 2 Mrd. | GGUF | Vorgaben | MIT-Port | LFM | API |
| [28 F5-TTS](#m28) | Community | 336 M | GPU | Klon, FT | MIT | NC | W |
| [29 XTTS-v2](#m29) | ja | 443 M GPT + Decoder | <200 ms Projektangabe | Klon, FT | MPL-2.0 | CPML | W |
| [30 Fish / OpenAudio](#m30) | ja, je Version | 0,5–35 Mrd. | S2 Pro ca. 100 ms, H200 | Klon, FT je Version | Fish Community aktuell | NC / proprietär / bedingt | W¹, API |
| [31 Voxtral TTS](#m31) | ja | 4B-Klasse | 70 ms, H200 | Klon | A2-Server | NC | API |
| [32 Higgs Audio](#m32) | abgedeckt in 3 | ca. 4 Mrd. bei 3 | GPU | Klon | A2-Repo | v2 bedingt / v3 Produktlizenz | API¹ |
| [33 OmniVoice](#m33) | ja | ca. 600 M | Offline-Synthese | Klon, FT | A2 | NC | W |

### Weitere geprüfte Verfahren und Laufzeiten

| Profil | Deutsch | Größe | Laufzeit | Stimme | Code | Gewichte | HA |
|---|---|---:|---|---|---|---|---|
| [34 StyleTTS2](#m34) | EN-Basen | — | Offline | Klon, FT | MIT | Bedingungen prüfen | Eigen |
| [35 VibeVoice](#m35) | experimentell | 0,5 / 1,5 Mrd. | Realtime ca. 300 ms | Presets | MIT | MIT + Nutzungshinweise | Eigen |
| [36 IndexTTS2 / 2.5](#m36) | nein | — | GPU | Klon | Bilibili | Bilibili | Eigen |
| [37 Dia / Dia2](#m37) | nein | 1–2 Mrd. | Stream ab Dia2 | Referenz | A2 | A2 | Eigen |
| [38 Sesame CSM](#m38) | unzureichend | 1-Mrd.-Klasse | GPU | Referenz | A2 | A2 + Abhängigkeiten | Eigen |
| [39 MaskGCT](#m39) | unbestätigt | ca. 1,05 Mrd. | Offline | Klon | MIT | NC | Eigen |
| [40 Spark-TTS](#m40) | nein | 500 M | GPU | Klon | A2 | NC-SA | Eigen |
| [41 Llasa](#m41) | Community | 1 Mrd. | LLM + Codec | Referenz | NC | NC | Eigen |
| [42 Kyutai TTS](#m42) | EN/FR | 1,6 Mrd. | Text- und Audiostream | Referenz | MIT / A2 | BY | Eigen |
| [43 Matcha-TTS](#m43) | kein geprüftes DE-Paket | 18,2 M + Vocoder | Offline | Training | MIT | je Paket | W¹ |
| [44 sherpa-onnx](#m44) | modellabhängig | Laufzeit | CPU | je Modell | A2 | je Paket | W |
| [45 Soprano](#m45) | EN | 80 M | CPU-Stream | FT | A2 | A2 | API |
| [46 OpenVoice / MeloTTS](#m46) | keine native DE-Basis | — | mehrstufig | Klon | MIT | MIT bei geprüften Modellen | API¹ |

¹ Die Anbindung ist für die Modellfamilie belegt. Ob sie genau das deutsche Modell oder die gewünschte Revision lädt, bleibt zu prüfen.

## Wie die Befunde zu lesen sind

- **Quellenlage.** Öffentliche Modellkarten, Lizenztexte, technische Berichte, Releases und Integrationsprojekte, eingesehen am 17.12.2026. „Stand“ meint die angegebene Version oder den gesichteten Entwicklungsstand. Wo ein Datum fehlt, konnte ich den Erstrelease nicht zuverlässig datieren. Links auf Hauptzweige können sich ändern. Die Auswahl der zusätzlichen Modelle priorisiert Deutsch, lokale Verfügbarkeit und Relevanz für Homi. Eine vollständige Erfassung sämtlicher Community-Uploads ist nicht möglich.
- **Nachweisgrenze.** Keine Downloads von Modellen, Installation, Hörprobe, lokale Messung oder Änderung am System. Zahlen stammen aus den verlinkten Quellen, dem Auftrag oder den bezeichneten lokalen Textdateien. Die eigene Auswertung beschränkt sich auf bereits vorliegende Daten. „Einschätzung“ und der Testplan sind eigene Schlussfolgerungen. Fehlt bei einem Profil ein DE-Wert, eine konkrete AMD-Messung, CPU-Echtzeit, Startzeit, ein FT-Rezept oder eine Integration, habe ich dafür keinen belastbaren Nachweis gefunden. Das bedeutet keine technische Unmöglichkeit.
- **Zeitmessung.** RTF = Rechenzeit / Audiodauer. 0,25 entspricht vierfacher Echtzeit. TTFB misst das erste Byte, TTFA den ersten Audioblock. Der erste hörbare Laut folgt nach eventueller Stille, Transport, Puffer und Wiedergabe. Ein Server kann fertige WAV-Dateien in Blöcken senden, obwohl der Synthesizer erst den ganzen Satz berechnet. Textstreaming beginnt schon vor Satzende. Diese drei Fähigkeiten sind getrennt zu prüfen.
- **Qualität.** WER und CER messen Wort- bzw. Zeichenfehler im wiedererkannten Text. Sie hängen auch von Normalisierung und Spracherkennung ab. Sprecherähnlichkeit und der geschätzte Natürlichkeitswert UTMOS sind weitere, getrennte Größen. Der übliche [Seed-TTS-Test im F5-Paper, Tabelle 2](https://arxiv.org/html/2410.06885v1) enthält EN und ZH. Für Deutsch sind [CV3-Eval, Tabelle 5](https://arxiv.org/html/2505.17589v1), [Qwens mehrsprachiger Test, Tabelle 6](https://arxiv.org/html/2601.15621v1) und die nach Sprache getrennten Tests des [Open TTS Leaderboard](https://huggingface.co/spaces/hf-audio/open_tts_leaderboard) hilfreicher. Unterschiedliche Korpora ergeben keine gemeinsame Rangliste.

<a id="hardware"></a>
## Betrieb, Schnittstellen und Produktlizenz

**Windows und AMD.** In der [Windows-Matrix für ROCm 7.2](https://rocm.docs.amd.com/projects/radeon-ryzen/en/docs-7.2/docs/compatibility/compatibilityrad/windows/windows_compatibility.html) steht die 7900 **XTX**. Die 7900 **XT** konnte ich dort nicht finden. Der vom Auftraggeber beschriebene funktionierende Qwen-Lauf ist für dieses konkrete System aussagekräftig. Der Windows-PyTorch-Stack deckt laut [AMD](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html) nur einen Teil von ROCm ab. Keine der unten genannten Fremdmessungen belegt die Zeit bis zur Wiedergabe auf der XT unter Windows mit gleichzeitig laufendem Ollama. Ein [Wyoming-Projekt für ROCm](https://github.com/ndom91/ha-voice-rocm) zielt auf Docker und Strix Halo. Auch das ist keine Bestätigung für die XT.

**Drei praktikable Wege zu HA**

1. [Wyoming in Home Assistant](https://www.home-assistant.io/integrations/wyoming/) und [Protokoll](https://github.com/OHF-Voice/wyoming). Den vorhandenen Server als gemeinsamen Messpunkt behalten. Ein erster PCM-Block kann über Audio-Ereignisse sofort weitergegeben werden. Für laufende Texteingabe müssen beide Seiten die Synthese in Textblöcken unterstützen. [Polyglot dokumentiert die HA-Ereignisse und mögliche Abbrüche](https://github.com/Nosdave/polyglot-tts/blob/main/docs/INTEGRATIONS/HOME_ASSISTANT.md).
2. [llama.cpp mit libmtmd](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) dokumentiert mittlerweile TTS einschließlich Qwen3, Pocket, ZONOS3, Chatterbox, Fish, VoxCPM2 und weiterer Modelle. [Build-Optionen](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md) umfassen Vulkan. Die konkrete Aufteilung zwischen CPU, GPU und Decoder hängt vom Modell und Build ab. Für die [Server-API](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) gibt es `/tts` und `/v1/audio/speech`. Am OpenAI-Endpunkt fordert `stream_format: "audio"` die gestreamte Antwort an. Ein GGUF allein genügt häufig nicht. Es fehlen dann etwa Codec, Projektor oder Stimmdaten.
3. [wyoming_openai](https://github.com/roryeckel/wyoming_openai) kann lokale OpenAI-kompatible Server vermitteln. Alternativ bietet [ha-openai-compatible](https://github.com/adamjs83/ha-openai-compatible) eine konfigurierbare Basis-URL und eine TTS-Entität. Vor Einsatz Modellauflistung, Stimme, Sprache, Audioformat, Stream-Parameter und Abbruch testen. Die Clients reichen herstellerspezifische Klonparameter nicht zwingend durch. Eine vorab auf dem Server benannte Homi-Stimme vereinfacht das. Native ONNX-Modelle lassen sich auch direkt in Homis Dienst einbetten. [DirectML](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html) ist ein möglicher Windows-Ausführungsanbieter. Ein vorhandener ONNX-Export belegt weder vollständige GPU-Ausführung noch einen Zeitgewinn gegenüber CPU.

**Lizenzprüfung vor Vertrieb.** [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0), [MIT](https://opensource.org/license/mit) und [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) erlauben grundsätzlich kommerzielle Nutzung unter ihren Bedingungen. Lizenztexte, erforderliche Hinweise, Namensnennung und Änderungen je Artefakt dokumentieren. Auch [GPL-3.0](https://choosealicense.com/licenses/gpl-3.0/) erlaubt Verkauf. Bei Auslieferung die Quellcodepflichten und die Abgrenzung des kombinierten Werks prüfen. Ein eigener Prozess ist eine sinnvolle technische Grenze und keine pauschale lizenzrechtliche Freistellung. Für Homi zusätzlich die konkrete Version von Sprachfrontend, Daten, Basis-Checkpoint, Codec und Stimmprofil dokumentieren.

Ein synthetischer Trainingssatz behält seine Herkunft. Für Homis vorhandene Stimme müssen die Berechtigung zur Referenzstimme einschließlich kommerziellem Klonen, die Erzeugerkette und der verwendete Thorsten-Checkpoint nachvollziehbar sein. Bei NC-Gewichten insbesondere den Einsatz als Lehrer gesondert klären. Aus der Lizenz der Trainingsdaten allein folgt keine allgemeine Aussage über die Lizenz sämtlicher abgeleiteter Modelle.

**Kennzeichnung.** Ein eingebautes Wasserzeichen, eine Lizenzklausel und eine gesetzliche Transparenzpflicht sind drei getrennte Fragen. Für ein EU-Produkt den konkreten Anwendungsbereich von [Art. 50 der KI-Verordnung](https://eur-lex.europa.eu/eli/reg/2024/1689/oj?eliuri=eli%3Areg%3A2024%3A1689%3Aoj&locale=de) und die [Hinweise der EU-Kommission](https://digital-strategy.ec.europa.eu/en/faqs/transparency-obligations-under-article-50-ai-act) prüfen, einschließlich maschinenlesbarer Erkennbarkeit synthetischer Audioausgaben, Ausnahmen und Rollen. Keine pauschale Pflicht zu einem bestimmten Hersteller-Wasserzeichen abgeleitet. Technisch vorhandene Markierungen bei Konvertierung, Resampling und Wiedergabe mitprüfen. Die folgenden Lizenzangaben sind eine technische Vorauswahl.

## Einzelprofile · CPU und kleine Geräte

<a id="m01"></a>
### 01 · Piper, piper1-gpl und deutsche Basismodelle

**Belegt.** Das frühere [rhasspy/piper](https://github.com/rhasspy/piper) mit [MIT-Code](https://github.com/rhasspy/piper/blob/master/LICENSE.md) verweist auf [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl) mit GPL-3.0 und integriertem eSpeak NG. [Version 1.9.2 vom 15.12.2026](https://github.com/OHF-Voice/piper1-gpl/releases) ist auch als [Windows-x64-Paket](https://pypi.org/project/piper-tts/) aufgeführt. Ein eigenständiger offizieller OHF-Nachfolger von piper1-gpl ließ sich nicht belegen. Deutsch ist verfügbar. Der [historische Größenvergleich](https://github.com/rhasspy/piper-samples/blob/master/index.html) nennt 15–20 M Parameter für medium und 28–32 M für high, beide 22,05 kHz. Die 63 MB und 50 ms gehören zur Homi-Stimme.

**Betrieb und Stimme.** CPU/ONNX, [Wyoming-Piper](https://github.com/OHF-Voice/wyoming-piper) oder eigener Server. Stand der [HA-App 2.5.7](https://github.com/home-assistant/apps/blob/master/piper/CHANGELOG.md) ist wyoming-piper 2.5.7 mit piper-tts 1.9.2. Die [App](https://github.com/home-assistant/apps/blob/master/piper/DOCS.md) kann außerdem experimentell OmniVoice auswählen. Dieses Backend nutzt andere Gewichte, siehe [Profil 33](#m33). Der C-Pfad in 1.9.0 kann mit getrenntem Encoder und Decoder auch **innerhalb** eines Satzes Audio liefern. Die [Release Notes](https://github.com/OHF-Voice/piper1-gpl/releases) nennen im dortigen Kontext rund 0,2 s bis zum ersten Ton. Das erfordert ein gesplittetes Modell und den passenden Aufrufer. Eine Aktualisierung des Python-Pakets allein aktiviert diesen C-Pfad nicht. Die [Python-API](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md) liefert regulär einen Block pro Satz. Piper trainiert die Stimme, ein nativer Klon aus wenigen Sekunden ist nicht belegt.

**Gewichte.** Die aktuelle [Thorsten-medium-Karte](https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/thorsten/medium/MODEL_CARD) führt CC0-Daten und einen CC0-Ausgangspunkt namens rdh mit MRD und SDP an. Die [High-Karte](https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/thorsten/high/MODEL_CARD) nennt CC0 für die Aufnahmen und einen englischen Lessac-Vorläufer. Der Lizenzhinweis eines Sammelrepos reicht zur Bestimmung der einzelnen historischen Gewichte nicht aus. [Piper-Base](https://huggingface.co/Thorsten-Voice/Piper-Base) und [Piper-Thorsten-CC0](https://huggingface.co/Thorsten-Voice/Piper-Thorsten-CC0) erklären ausdrücklich die Gewichte selbst zu CC0 und dokumentieren eine Trainingskette aus eigenen Aufnahmen. Das betrifft nicht rückwirkend Homis bereits benutzte Datei. Konkrete Versuche stehen unten im [Trainingsabschnitt](#pipertraining).

<a id="m02"></a>
### 02 · Kyutai Pocket TTS

**Belegt.** [Start Januar 2026, weitere Sprachen im April](https://kyutai.org/tts/). Die [Releases](https://github.com/kyutai-labs/pocket-tts/releases) dokumentieren erneut trainierte deutsche Modelle im September und in v4.0.0 vom 20.10., gefolgt von v4.0.1 am 21.10. Die sehr kleinen Oktober-Varianten sind Englischmodelle. [Pocket TTS](https://github.com/kyutai-labs/pocket-tts) nennt 100 M, Audiostreaming, ca. 200 ms bis zum ersten Block, zwei CPU-Kerne und ca. 6× Echtzeit auf dem MacBook Air M4. Die Zahlen sind keine Ryzen- oder DE-Messung.

**Stimme und Rechte.** MIT-Code, [Gewichte CC BY 4.0 mit Zugangsvoraussetzungen](https://huggingface.co/kyutai/pocket-tts), kommerziell grundsätzlich möglich. Bedingungen zur Zustimmung und Vermeidung von Täuschung berücksichtigen. Klonen aus einem Clip, vorab exportierbare Stimme. [Training und FT](https://github.com/kyutai-labs/pocket-tts/tree/main/training) sind veröffentlicht, die gezeigten Fortsetzungsrezepte beziehen sich auf den englischen Lehrer. Kein ebenso klar belegtes FT-Rezept für den aktuellen deutschen Checkpoint. [Wyoming Pocket TTS](https://github.com/araa47/wyoming_pocket_tts) listet Deutsch mit freigeschaltetem Zugriff. [Polyglot](https://github.com/Nosdave/polyglot-tts/blob/main/docs/INTEGRATIONS/HOME_ASSISTANT.md) berichtet bei englischer Referenz von englisch gefärbten Vokalen im Deutschen. Daher eine deutsche Referenz und die genaue Modellrevision festhalten. Die [deutsche Modellkonfiguration](https://github.com/kyutai-labs/pocket-tts/blob/main/pocket_tts/config/german.yaml) und der [GGUF-Port](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) unterscheiden Gewichte mit und ohne Klonfähigkeit.

**Einschätzung.** Erste Wahl für einen CPU-Versuch mit eigener Stimme. Auf kurze Satzanfänge, ausgelassene Endungen und die Tonhöhe von Rückfragen achten. Die belegte Wyoming-Anbindung senkt den Aufwand.

<a id="m03"></a>
### 03 · Kokoro-82M und Kikiri für Deutsch

**Belegt.** [Kokoro v1.0 vom 27.01.2025](https://huggingface.co/hexgrad/Kokoro-82M) hat 82 M Parameter und [acht Sprachen, keine deutsche Standardstimme](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md). [Code](https://github.com/hexgrad/kokoro) und Basisgewichte Apache-2.0. Die Lage für Deutsch hat sich durch [Kikiri](https://github.com/semidark/kikiri-tts) geändert. Das ebenfalls Apache-lizenzierte Rezept bietet eine deutsche Mehrsprecherbasis aus ca. 51 Stunden, gefolgt von Einzelstimmen mit 627 bzw. 455 Beispielen. Das sind Beispiele für die zweite Stufe, keine allgemeine Mindestdatenmenge.

**Deutsche Stimmen.** [Thorsten-Voice/Kokoro](https://huggingface.co/Thorsten-Voice/Kokoro) mit [Historie im Juli 2026](https://huggingface.co/Thorsten-Voice/Kokoro/commits/main), [Kerstin](https://huggingface.co/cryptomilk/kokoro-german-kerstin) und die bei Kikiri genannten Stimmen tragen Apache-2.0. Der [Kikiri-Trainingsleitfaden](https://github.com/semidark/kikiri-tts/blob/main/docs/TRAINING_GUIDE.md) empfiehlt CUDA ab 10 GB VRAM. Die [ROCm-Notizen](https://github.com/semidark/kikiri-tts/blob/main/docs/TROUBLESHOOTING.md) berichten Erfolg auf einer Radeon 8060S. Das belegt keine Windows-Unterstützung der 7900 XT. Die Thorsten-Karte dokumentiert zehn Epochen je Stufe, die subjektive Präferenz für Epoche fünf der zweiten Stufe und Fehler bei Bindestrichen und kurzem ü. Gepatchtes Misaki, Kokoro und das passende deutsche Phoneminventar gehören zusammen. [Deutscher ONNX-Export eines Dritten](https://huggingface.co/crane-local-ai/Kokoro-82M-v1.0-German-ONNX/blob/main/README.md?code=true) verfügbar. CPU-Echtzeit laut Modellkarte, überwiegend Satzsynthese. Kein nativer Referenzklon belegt.

**HA und Einschätzung.** [Kokoro-FastAPI mit Wyoming-Adapter und ROCm](https://github.com/ndom91/ha-voice-rocm) und [ONNX Speech](https://github.com/xJylin/onnx-speech) existieren. Die deutsche Erweiterung ist für diese Standardpakete nicht bestätigt. Für Homi den eigenen Server mit der deutschen Verarbeitung nutzen. Mit den vorhandenen 1.866 Sätzen erscheint ein FT-Versuch sinnvoll. Einen Vorteil in der Satzmelodie muss der Hörtest zeigen.

<a id="m04"></a>
### 04 · BlueTTS / Blue V3 ONNX

**Belegt.** [V3.0.1, Stand November 2026](https://huggingface.co/notmax123/BlueV3-onnx), 44,1 kHz, sieben Sprachen einschließlich Deutsch. Die [Software](https://github.com/maxmelichov/BlueTTS) klont aus rund 8–10 Sekunden Referenz und liefert Audio abschnittsweise, auch per OpenAI-kompatiblem Server. Das Projekt nennt warm ca. 15× Echtzeit auf einem Ryzen-9-Desktop. Keine gesicherte Parameterzahl oder TTFA. Für Deutsch meldet die Karte UTMOS 3,95 bei 13 Stimmen mit je vier Sätzen. Der Pausenanteil stieg von 8,9 auf 10,0 % gegenüber 13,4 % bei vorgelesenen Aufnahmen. Das ist konkret für Homis Problem interessant, aber kein menschliches Natürlichkeitsurteil.

**Rechte und HA.** Code und Gewichte MIT. Das deutsche Wörterbuch enthält Wiktionary-Daten unter CC BY-SA. Ein Schalter erlaubt die regelbasierte Verarbeitung mit abweichender Aussprache. Kommerziell grundsätzlich möglich. HA über den API-Adapter. Kein verifiziertes FT-Rezept. **Einschätzung.** Interessante zusätzliche CPU-Gegenprobe zur Frage, ob Pausen oder Melodieverlauf stärker stören.

<a id="m05"></a>
### 05 · Articulino DE/EN

**Belegt.** [Modellkarte](https://huggingface.co/eigenhand/Articulino-DE-EN-Realtime-Stream-TTS), [ONNX-Fassung](https://huggingface.co/eigenhand/Articulino-DE-EN-Realtime-Stream-TTS-ONNX), [Stand Oktober 2026](https://huggingface.co/eigenhand/Articulino-DE-EN-Realtime-Stream-TTS-ONNX/commits/main). Deutsch ist Hauptsprache. Etwa 110 M insgesamt, davon 25,1 M im viermal ausgeführten Diffusionsmodell, 24 kHz. Klon aus 3–8 s, deutscher Textnormalisierer, Streaming an Satzgrenzen. Auf zwölf Effizienzkernen nennt das Projekt 33× Echtzeit in FP32 und 48× in INT8. Für 320 deutsche Äußerungen von 160 zuvor ungesehenen Sprechern meldet es mit Whisper large-v3 4,73 % WER in ONNX FP32 und 4,92 % in INT8. Eigener Aussprachetest mit 129 Sätzen, Schwierigkeiten besonders bei Symbolen. Laut Autor verschluckt oder verwischt rund jede fünfzehnte Ausgabe etwas, oft am Anfang.

**Rechte und HA.** [Code](https://github.com/eigenhand/articulino-onnx) und Gewichte Apache-2.0, Datenherkunft dokumentiert. Kein eingebautes Wasserzeichen. Kein belegter Wyoming-Server oder einfacher FT-Ablauf. **Einschätzung.** Über den bestehenden Server günstig zu testen. Das mögliche Verschlucken von „nicht“ oder Zahlen wiegt für Statusmeldungen schwer. Vor einer Empfehlung genau diese Fälle prüfen.

<a id="m06"></a>
### 06 · Supertonic 2 und 3

**Belegt.** [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) erweitert die fünf Sprachen von v2 auf 31 einschließlich Deutsch. [Release 29.04.2026, Code-Archiv seit 09.09.2026](https://github.com/supertone-oss-archive/supertonic). Rund 99 M über die ONNX-Komponenten, CPU-Betrieb, 44,1 kHz, feste Stimmprofile und Ausdrucksmarken. Der externe Voice Builder erzeugt zusätzliche Profile. Kein belastbarer Nachweis eines frei mitgelieferten lokalen Referenzencoders, deutschen FT-Rezepts oder einer typischen Zeit bis zum ersten Laut. Die Angaben zu weniger Auslassungen gegenüber v2 erlauben keine direkte DE-Prognose.

**Rechte und HA.** MIT-Beispielcode, [OpenRAIL-M für Gewichte](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE). Kommerzielle Verwendung unter Auflagen, einschließlich Weitergabe der Nutzungsbeschränkungen und Verbot unbefugter Imitation. [Wyoming Supertonic V3](https://github.com/mitrokun/wyoming_supertonic) sowie `supertonic serve` mit OpenAI-Endpunkt. **Einschätzung.** Praktische feste Vergleichsstimme, sofern Homi ohne externen Voice Builder auskommt. Archivierung bei Wartungsplanung berücksichtigen.

<a id="m07"></a>
### 07 · Kitten-TTS 2

**Belegt.** In der [aktuellen Familie](https://github.com/KittenML/KittenTTS) sind die kleinen alten EN-Modelle kein Maßstab für die neueren Varianten. [Mini](https://huggingface.co/KittenML/kitten-tts-2-mini) bietet 82 M, 24 kHz, 16 Sprachen und 118 Stimmen, mit deutschen Einträgen. Die Stimmen für Deutsch teilen sich die Basis mit englischen Stimmen. ONNX INT8 82,7 MB oder INT4 47,5 MB, CPU. [Ternary](https://huggingface.co/KittenML/kitten-tts-2) hat 1,7 Mrd. Parameter, laut Projekt 492 MB, eine deutsche Vorgabe, Referenzklonen und Ausdruckssteuerung. CPU-Echtzeit ist eine Projektangabe. Keine vergleichbaren DE-Messungen oder bestätigte Startzeit.

**Rechte und HA.** Bibliothek und Mini Apache-2.0. Ternary unter Stellon Labs Community License, mit Namensnennung und Grenzen von 1 Mio. USD Jahresumsatz oder kumulierter Finanzierung einschließlich verbundener Unternehmen. Eigenständige Lizenz des Sprecherencoders beachten. [ONNX Speech](https://github.com/xJylin/onnx-speech) kennt KittenTTS, die Kompatibilität mit Mini v2 und Ternary ist offen. Kein gesichertes Homi-FT-Rezept.

<a id="m08"></a>
### 08 · Libra-TTS

**Belegt.** [Modell und Messungen](https://huggingface.co/Ekam/Libra-TTS), [Code](https://github.com/ekambrar100/Libra-TTS), Stand Ende 2026. Destillation aus einem feinabgestimmten Qwen3-TTS 1,7B. 307 M für Sprachmodell und Prädiktor plus 114 M Codec-Decoder. 16 Sprachen inklusive Deutsch, acht Stimmen. Deutsche Fehlerrate 0,50 % auf 100 MiniMax-Sätzen im eigenen Vergleich, gegenüber 0,90 % für Qwen 0,6B und 2,39 % für 1,7B in diesem Versuchsaufbau. Diese Stichprobe trägt keine Aussage zur Ausdrucksstärke. 2,4× Echtzeit auf Mac-CPU mit ONNX, 8,7× auf RTX 3090 bei Einzelsätzen.

**Rechte und HA.** Code und Gewichte Apache-2.0. Kein belegter Sofortklon, einfaches Sprecher-FT oder durchgehendes Audiostreaming für die geprüfte Fassung. Eigener Adapter. **Einschätzung.** Gutes Beispiel dafür, dass ein kleineres Modell die Worttreue des Lehrers erreichen kann. Für Homis Identität sind die festen Stimmen eine Einschränkung.

<a id="m09"></a>
### 09 · MOSS-TTS-Nano

**Belegt.** [Release 10.04., FT-Code 16.04., ONNX 17.04.2026](https://github.com/OpenMOSS/MOSS-TTS-Nano). [100 M, 20 Sprachen einschließlich Deutsch](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-Nano-100M), 48 kHz Stereo, Referenzklon, echtes Streaming auf laut Projekt vier CPU-Kernen. Die [ONNX-Gewichte](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-Nano-100M-ONNX) benötigen zusätzlich einen [Audio-Tokenizer](https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX). Die Größe des Sprachmodells allein beschreibt den Speicherbedarf unvollständig. Keine verlässliche deutsche Startzeit. Der mehrsprachige Mittelwert bei [Libra](https://huggingface.co/Ekam/Libra-TTS) spricht für eine sorgfältige Texttreueprüfung, der deutsche Einzelwert ist dort offen.

**Rechte und HA.** Code, ONNX-Modell und Tokenizer sind mit Apache-2.0 ausgewiesen. Die PyTorch-Karte enthält einen älteren Vorbehalt zum Fehlen einer Lizenzdatei. Ein Projektmitarbeiter hat die Lizenz der Gewichte am [28.07.2026 bestätigt](https://github.com/OpenMOSS/MOSS-TTS-Nano/issues/91). Für Homi eigenen ONNX-Adapter vorsehen. **Einschätzung.** Interessant, wenn Referenzstimme und späteres FT in einer CPU-Laufzeit zusammenkommen sollen.

<a id="m10"></a>
### 10 · NeuTTS Air, Nano German und 2E

**Belegt.** [Air](https://huggingface.co/neuphonic/neutts-air) ist die englische Ausgangsvariante. Für Deutsch gibt es [Nano German](https://huggingface.co/neuphonic/neutts-nano-german) mit [Q4-GGUF](https://huggingface.co/neuphonic/neutts-nano-german-q4-gguf). Laut [Familienvergleich](https://github.com/neuphonic/neutts) hat Air ca. 552 M einschließlich Embeddings, Nano ca. 229 M und 2E 236 M. Bei Nano sind ca. 120 M aktiv. Deutsch ist für den eigenen Nano-Checkpoint dokumentiert. CPU-Echtzeit laut Hersteller, Referenzklon, Streaming im GGUF-Pfad über llama-cpp-python, FT-Skript. Für 2E habe ich keinen ebenso eindeutigen deutschen Nachweis. [Gradiums deutscher Vergleich](https://huggingface.co/gradium/phonon-40m-de) nennt für „NeuTTS“ 9,3 % auf schwierigen Texten und 2,6 % auf dem dortigen Seed-Test, ohne eindeutige Revision.

**Rechte und HA.** Die Air-Gewichte sind Apache-2.0. Für den heutigen gemeinsamen Code und die Nano-/2E-Gewichte die [NeuTTS Open License 1.0](https://github.com/neuphonic/neutts/blob/main/LICENSE) beachten. Kommerzielle Nutzung ist umsatzabhängig, Schwelle 5 Mio. USD jährlich. Die Einschränkung umfasst auch Ausgaben. Das Projekt beschreibt markierte Audios. Eine zusätzliche spezielle Pflicht zum aktiven Einbau eines bestimmten Markierers konnte ich im Lizenztext nicht bestätigen. Kein gesicherter deutscher Wyoming-Pfad.

<a id="m11"></a>
### 11 · Scylla’s Band v4

**Belegt.** [Release v4-20261106](https://huggingface.co/spybyscript/scyllasband), 14 Stimmen mit Deutsch, Regler für Intensität, Tempo und Tonhöhe. Die [Apache-2.0-Laufzeitumgebung](https://github.com/lowkeytea/scyllasband) erreicht laut Projekt mehr als 30× Echtzeit mit LiteRT auf einer Desktop-CPU mit acht Threads. Windows sowie ONNX/WebGPU verfügbar. Modellkarte ebenfalls Apache-2.0. Die 303 MB der Browser-Demo sind keine Parameterzahl. Keine ausreichend dokumentierten deutschen Hörwerte, Intra-Satz-Latenzen, freien Klon- oder FT-Wege gefunden. HA über eigenen Adapter. **Einschätzung.** Für vergleichbare Durchsagen mit verschiedenen Betonungsstufen nützlich.

<a id="m12"></a>
### 12 · apptor-tiny-tts Deutsch

**Belegt.** [Modellkarte mit Komponentenlizenzen](https://huggingface.co/apptor/apptor-tiny-tts), Änderung vom 19.11.2026. Deutsch aus eigener Neuschulung auf tiny-voca-Basis, zwei Stimmen, 24 kHz, 4,5 M und 21 MB für das Kernmodell. Dazu kommen G2P und optional Vocos. Ohne eSpeak NG betreibbar. Rund 40× Echtzeit auf vier CPU-Threads. WER 5,0 % mit Whisper large-v3-turbo auf lediglich 16 unbekannten Sätzen. Code, Kerngewichte und G2P Apache-2.0, Vocos MIT. HTTP-Dienst in flash-voice genannt, Wyoming und OpenAI-Kompatibilität nicht gesichert. Kein fertiger Kloner oder belegtes inkrementelles Streaming. **Einschätzung.** Platzsparende Reserve, kein belegtes Prosodie-Upgrade.

<a id="m13"></a>
### 13 · Gradium Phonon

**Belegt.** [Deutsches 40-M-Modell](https://huggingface.co/gradium/phonon-40m-de) und [mehrsprachige Fassung](https://huggingface.co/gradium/phonon-40m-multilingual), Stand Herbst 2026. 24 kHz, schrittweise Audioausgabe. Die [Runtime](https://github.com/gradium-ai/xn-ptts) nennt für 40 M auf einem Pi-5-Kern 2,2× Echtzeit und 88 ms TTFB, auf einem M5-Kern 20× und 7 ms. Im Herstellervergleich für Deutsch mit 168 Beurteilenden und 2.220 Stimmen erreicht das DE-Modell 2.097 Elo. Die LLM-gestützte WER liegt bei 2,2 % für schwierige Texte und 0,83 % im vom Anbieter als Seed-TTS bezeichneten DE-Test. Diesen Test getrennt vom ursprünglichen EN/ZH-Test behandeln.

**Rechte und HA.** Code MIT oder Apache-2.0. Gewichte, Tokenizer und Stimmen CC BY-NC 4.0, damit keine freie Produktnutzung. Lokale Stimmenbibliothek, Instant-Klon über Studio genannt, kein entsprechender freier lokaler FT-Pfad belegt. [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) ermöglicht einen API-Weg. **Einschätzung.** Technisch überzeugender Vergleichsmaßstab, für Homi erst nach gesonderter Lizenzklärung.

<a id="m14"></a>
### 14 · Reverb-TTS

**Belegt.** [Modellkarte mit Stand des Leaderboards vom 21.11.2026](https://huggingface.co/software-mansion/Reverb-TTS). Aus OmniVoice abgeleitet, 297 M im Kern, 319 M in der Vergleichstabelle. Sieben Sprachen, Klon aus Audio plus Transkript. Deutsche Fehlerraten im dortigen Leaderboard-Ausschnitt 1,31 % mit fester Stimme und 1,72 % mit Klon. 21,6× Echtzeit auf M4 Pro laut englischem Benchmark. Satzteilung und Normalisierung dokumentiert. [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) als lokaler API-Weg. Code Apache-2.0, Gewichte CC BY-NC 4.0. Kein fertiger deutscher Sprecher-FT-Pfad gefunden. **Einschätzung.** Guter Forschungsmaßstab, für Vertrieb ausgeschlossen, solange keine andere Lizenz vorliegt.

<a id="m15"></a>
### 15 · Tontaube V1.1 Turbo

**Belegt.** [Turbo-Karte](https://huggingface.co/TontaubeAI/TontaubeV1.1-Turbo) und [Laufzeiten, Stand Dezember 2026](https://github.com/craitech/tontaube). Deutsch und Englisch sind Schwerpunkte. Klon und fünf Stilregler. Qwen3-1,7B als Ursprung der CB0-Komponente, zusätzliche Adapter und Decoder. Die Gesamtzahl ist offen. Auf RTX 5090 erster Block in 25 ms im schnellen Modus bzw. 40 ms im Standardmodus. Auf Ryzen 7 5800X unter Linux dagegen **0,8–2,2 s** bei RTF 0,80–0,96. Eigener Stream- und OpenAI-kompatibler Sprachendpunkt. Die schnellere Flash-Variante ist englisch.

**Rechte.** Code Apache-2.0. [Tontaube Community Model License 1.0](https://huggingface.co/TontaubeAI/TontaubeV1/blob/main/LICENSE) erlaubt unter Bedingungen FT und kommerzielle Nutzung im eigenen Produkt unter 200.000 EUR Gruppenumsatz. Attribution erforderlich. Als angebotener Sprachgenerierungsdienst gesondert lizenzpflichtig. **Einschätzung.** Der direkt veröffentlichte Ryzen-Wert ist für Homi relevanter als der beworbene Bestwert.

## Einzelprofile · Mehrsprachige und größere Modelle

<a id="m16"></a>
### 16 · Qwen3-TTS 12Hz 0,6B und 1,7B

**Belegt.** [Veröffentlicht am 22.01.2026](https://github.com/QwenLM/Qwen3-TTS). Code, [0,6B Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base) und [1,7B Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) Apache-2.0. Beide unterstützen offiziell Deutsch und Referenzklonen ab ca. drei Sekunden. Das Transkript ermöglicht die vollständigere Konditionierung. CustomVoice bietet feste Sprecher, bei 1,7B zusätzliche Anweisungen. VoiceDesign gibt es in der 1,7B-Reihe. Diese Steuerung darf man beim Base-Klon nicht einfach voraussetzen. [Offizielles Single-Speaker-FT beider Basen](https://github.com/QwenLM/Qwen3-TTS/tree/main/finetuning) erfordert Audio-Text-Paare, Referenzen, Codec-Extraktion und GPU-Training. Ein gespeicherter Referenzzustand ist zunächst weniger aufwendig.

| 12Hz Base | DE-WER | DE-Sprecherähnlichkeit | Erstes Paket | RTF |
|---|---:|---:|---:|---:|
| 0,6B | 1,089 % | 0,769 | 97 ms | 0,288 |
| 1,7B | 1,235 % | 0,775 | 101 ms | 0,313 |

Quelle sind [Qwens technischer Bericht, Tabellen 6 und 2](https://arxiv.org/html/2601.15621v1). Deutschwerte aus dem mehrsprachigen Klontest. Zeitwerte aus einem separaten Versuch mit einer Anfrage auf intern optimiertem vLLM mit CUDA Graphs. Hardwaretyp dort nicht genauer benannt. Die 12Hz-Variante erzeugt 12,5 Codec-Zeitschritte pro Sekunde. Die Messung bündelt vier Schritte zu 320 ms Audio. Weder der kleine WER-Abstand noch die geringe Differenz der Sprecherähnlichkeit beweisen einen hörbaren Vorteil.

**Was heute lokal möglich ist**

| Weg | Dokumentiert | Grenze für Homi |
|---|---|---|
| [llama.cpp / libmtmd](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) | GGUF, explizit Deutsch, 1,7B-Base-Beispiel, Klon per WAV, optional Transkript und Encoder im Projektor, Sprach-API | Passende Projektion und Klonmodus kontrollieren. Für den vollständigeren Modus nennt das Beispiel höchstens 30 s Referenz. |
| [qwentts.cpp](https://github.com/ServeurpersoCom/qwentts.cpp) | Separater MIT-Port mit GGML, CPU und Vulkan, 0,6B und 1,7B, Q8 und Q4 für den Talker, Codec in FP32, fortlaufende Decodierung und OpenAI-Server mit Stimmregister | Konkreter AMD-Versuchskandidat. Keine geprüfte Windows-XT-Zahl. Das GGUF-Paar ist implementierungsspezifisch. |
| [ElBruno.QwenTTS](https://github.com/elbruno/ElBruno.QwenTTS) | MIT, ONNX/.NET, DirectML optional, beide Größen als CustomVoice, 0,6B Base für Klonen | Der Anbieter belegt damit keine schnelle fortlaufende Ausgabe auf der XT. |
| [vLLM-Omni](https://github.com/vllm-project/vllm-omni/blob/main/recipes/Qwen/Qwen3-TTS.md) | Asynchrone Audioblöcke, ROCm-Pfad, OpenAI-Schnittstelle. Linux-Test auf MI300X | Im dortigen konkreten 1,7B-Base-Versuch RTF 3,09 im Eager-Modus, erheblich langsamer als CustomVoice. Keine Übertragung auf Windows. |
| [C++-Streaming-Port](https://github.com/maxhorizons/qwen3-tts-cpp-streaming/blob/main/readme.md) | Messung vom 27.07.2026 mit geladener Stimme, 0,6B nach 283–302 ms und 1,7B nach 319–342 ms für 350 ms Audio | CUDA-Pfad, synthetischer Wiedergabepuffer. Veranschaulicht den Unterschied zwischen geladenem und kaltem Modell. |
| [C-Port, MIT](https://github.com/gabriele-mastrapasqua/qwen3-tts) | [CPU-Vergleich vom 04.08.2026](https://github.com/gabriele-mastrapasqua/qwen3-tts/blob/main/docs/performance.md) für 0,6B, INT4, vier Threads. Bester RTF auf Ryzen 7 6800H unter WSL2 2,02, auf Apple M1 0,52. | Der Ryzen blieb in diesem Test langsamer als Echtzeit. Der M1-Wert lässt sich nicht auf den 8845HS übertragen. |

**Konkreter AMD-Bericht.** In der [Diskussion zu CrispASR #337](https://github.com/CrispStrobe/CrispASR/issues/337) dokumentiert ein Beitrag vom September 2026 für eine RX 7900 XT mit Vulkan unter Arch Linux einen korrigierten Testlauf mit 5,4 s Audio und RTF 0,190. Das Beispiel verwendet 1,7B CustomVoice Q8 und eine feste Stimme. Zuvor produzierte der erzwungene GPU-Pfad überlange Ausgaben. Es handelt sich um einen einzelnen Fehleranalysefall ohne deutsche TTFA, kein Nachweis für Base-Klonen unter Windows. Der ursprüngliche Bericht im selben Issue betrifft eine XTX.

**HA.** [Qwen3-TTS Streaming Wyoming](https://github.com/MvRens/Qwen3-TTS-streaming-wyoming/blob/main/README.md) und [HA Voice ROCm](https://github.com/ndom91/ha-voice-rocm) existieren. Der zweite Weg nennt insbesondere CustomVoice und VoiceDesign. Für einen konkreten Base-Klon würde ich das vorab gespeicherte Stimmprofil über den vorhandenen Wyoming-Dienst oder einen API-Adapter auswählen.

**Einschätzung.** Dass 1,7B bei Homi bereits RTF 0,75 erreicht, macht die Wartezeit bis zur ersten Freigabe des Audios besonders wichtig. Zuerst 0,6B Base und das bekannte 1,7B mit gleicher Referenz, geladenem Modell und gleichem Ausgabepuffer vergleichen. Es ist offen, wie viel der bisherigen 1,4–4,5 s auf Referenzberechnung, vollständige Satzgenerierung oder den Transport entfällt.

<a id="m17"></a>
### 17 · Zonos 0.1, ZONOS2 und ZONOS3-Mini

- **[0.1, Februar 2025](https://github.com/Zyphra/Zonos).** Transformer/Hybrid, ca. 1,6 Mrd. laut [Rückblick](https://www.zyphra.com/our-work/zonos2). Deutsch offiziell, Referenzklon und Emotionssteuerung. Rund doppelte Echtzeit auf RTX 4090. Code und [Transformer-Gewichte](https://huggingface.co/Zyphra/Zonos-v0.1-transformer) Apache-2.0.
- **[ZONOS2, 12.06.2026](https://www.zyphra.com/our-work/zonos2).** 8 Mrd. insgesamt, 900 M aktiv, Referenzklon und eigener Inferenzserver. [Deutsch in der zweiten Sprachgruppe, Gewichte Apache-2.0](https://huggingface.co/Zyphra/ZONOS2), [Code MIT](https://github.com/Zyphra/ZONOS2). Der gesamte Expertenbestand bleibt für den Speicher wichtig.
- **[ZONOS3-Mini, 12.11.2026](https://huggingface.co/blog/Zyphra/zonos3-mini).** 43 Sprachen einschließlich Deutsch. 800 M im Backbone, etwa 100 M aktiv pro Token, 44,1 kHz, Klon ohne Transkript und steuerbare Sprechmerkmale. Herstellerangaben bis zum ersten Audioblock im Browser unter 150 ms auf MacBook Air M3, unter 570 ms auf Pixel 9 sowie Median 80 ms auf H100. Die publizierte Gesamtwertung über mehrere Sprachen ist kein isolierter deutscher Hörtest. [Code MIT](https://github.com/zyphra/zonos3-mini), [Gewichte Apache-2.0](https://huggingface.co/Zyphra/ZONOS3-Mini). Kommerziell grundsätzlich möglich.

**HA und Einschätzung.** Für Mini gibt es SGLang-Omni mit Streaming-API und den [llama.cpp-Pfad](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md). Dessen Beschreibung nennt vordefinierte Stimmen und deutsche Zahlennormalisierung. Den vollen Referenzklon dort gesondert prüfen. Zyphras eigenes [zonos3.cpp](https://github.com/Zyphra/ZONOS3-Mini/blob/main/servers/ggml/README.md) dokumentiert zwei Klonwege über Sprecher-Embedding oder Rohreferenz, native GGUF-Inferenz mit CLI und Server sowie CPU und Vulkan einschließlich AMD-APUs. Windows-Build und Laufzeit am 8845HS sind ungeprüft. Kein gesicherter Fertigweg für deutsches FT oder die RX 7900 XT. Vielversprechender nächster Versuch bei Bedarf an mehr Kontrolle über die Melodie.

<a id="m18"></a>
### 18 · CosyVoice 2 und Fun-CosyVoice3

**Belegt.** [CosyVoice2-0.5B](https://huggingface.co/FunAudioLLM/CosyVoice2-0.5B) und [Fun-CosyVoice3-0.5B-2512](https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512) tragen Apache-2.0, ebenso der [Projektcode](https://github.com/QwenAudio/CosyVoice). Die v2-Karte enthält heute auch Text zur v3. Die [Primärstudie, Tabelle 5](https://arxiv.org/html/2505.17589v1) markiert **Deutsch bei v2 als nicht unterstützt**. Der [v2-Bericht](https://arxiv.org/html/2412.10117v1) beschreibt Streaming bereits 2024. Für Deutsch ist die 3er-Reihe ab dem Modellstand 2512 einschlägig.

**Qualität und Stimme.** Für das 0,5B-Forschungsmodell meldet CV3-Eval auf 500 deutschen Beispielen 7,41 % WER und mit DiffRO 4,51 %. Das ist kein Messwert für jeden späteren Download. Offiziell neun Sprachen, Referenzklon, fortlaufende Texteingabe und Audioausgabe, ab 150 ms laut Projekt. [Deutsches Thorsten-FT](https://huggingface.co/Thorsten-Voice/CosyVoice3) unter Apache-2.0 aus 12.283 Äußerungen mit angepasstem LLM und Flow-Decoder, unverändertem Vocoder. GPU-Training aufwendiger als ein reiner Referenzklon. Neben dem lokalen HTTP-Dienst ermöglicht [vLLM-Omni](https://github.com/vllm-project/vllm-omni/blob/main/docs/user_guide/examples/online_serving/text_to_speech.md) Klonen und einen PCM-Stream über die Sprach-API. Ein [Vorschlag für GGUF mit llama-cpp-python](https://github.com/QwenAudio/CosyVoice/pull/1872) belegt Entwicklungsarbeit. Den Merge-Status, einen nativen Wyoming-Server und CPU-Echtzeit auf dem Mini-PC konnte ich nicht absichern.

<a id="m19"></a>
### 19 · Chatterbox, Multilingual V3, Turbo und Nano

**Belegt.** [Chatterbox](https://github.com/resemble-ai/chatterbox) wurde laut Projekt im August 2026 als Forschungsprojekt eingestellt. Der bis dahin aktuelle mehrsprachige Stand ist V3. [Original 500 M, Multilingual 500 M](https://huggingface.co/ResembleAI/chatterbox), [Turbo 350 M](https://huggingface.co/ResembleAI/chatterbox-turbo), Nano 110 M. Der mehrsprachige Zweig unterstützt Deutsch und Klonen über Sprachgrenzen. Original und Turbo sind englisch. Auch Nanos beworbene CPU-Leistung liefert keinen deutschen Nachweis. Laut Hersteller verbessert V3 die Sprecherähnlichkeit und verringert unerwünschte Fortsetzungen. Keine isolierte DE-WER in den Karten gefunden.

**Rechte und HA.** MIT für Projekt, Hauptgewichte und Turbo. Die Referenzpipeline versieht Audio mit PerTh. Eine eigenständige Wasserzeichenpflicht aus dem MIT-Text ist nicht ersichtlich. Bei Portierungen den tatsächlichen Signalweg prüfen. [Wyoming Multi-TTS](https://github.com/Anas-Eha/wyoming-multi-tts-home-assistant) listet Chatterbox, [HA Voice ROCm](https://github.com/ndom91/ha-voice-rocm) explizit Turbo. [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) nennt Multilingual V3 und Turbo mit Referenzdatei. Bei V3 unterstützt `llama-tts` die zweite Sequenz für Classifier-Free Guidance, `llama-server` laut Dokumentation noch nicht. Der separate [Chatterbox-TTS-Server](https://github.com/devnen/Chatterbox-TTS-Server) (MIT) nennt ROCm und CPU. Seine [Dokumentation](https://github.com/devnen/Chatterbox-TTS-Server/blob/main/documentation.md) führt Multilingual mit Deutsch und den OpenAI-kompatiblen Endpunkt `/v1/audio/speech` auf. Ob dieser Server genau V3 lädt, ist offen. Für V3 fehlen mir deutsche TTFA, ein Nachweis auf der XT unter Windows und ein gepflegtes FT-Rezept. **Einschätzung.** V3 ist prüfenswert, die fehlende Herstellerwartung erhöht den Aufwand.

<a id="m20"></a>
### 20 · VoxCPM2

**Belegt.** [April 2026, Code Apache-2.0](https://github.com/OpenBMB/VoxCPM), [Gewichte Apache-2.0](https://huggingface.co/openbmb/VoxCPM2). 2-Mrd.-Klasse, 30 Sprachen einschließlich Deutsch, 48 kHz, beschreibbare Stimmen und steuerbarer Referenzklon. Laut Projekt RTF ca. 0,30 auf RTX 4090 bzw. 0,13 mit Nano-vLLM. Audiostreaming, keine bestätigte TTFA auf Homi. FT-Dokumentation im Projekt, SFT/LoRA explizit auch für Vorgänger 1.5. Für 2 die konkrete Rezeptversion prüfen. HA über vLLM-Omni oder [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md). **Einschätzung.** Attraktive Alternative für die GPU. CPU-Echtzeit und eine belastbare Verbesserung deutscher Satzmelodie sind offen.

<a id="m21"></a>
### 21 · MOSS-TTS, Local Transformer und Realtime

**Belegt.** [Familie und FT-Code](https://github.com/OpenMOSS/MOSS-TTS), [8B-Modell](https://huggingface.co/OpenMOSS-Team/MOSS-TTS), [Local Transformer v1.5 vom 18.06.2026](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5) mit 4 Mrd. gegenüber 1,7 Mrd. in der älteren Local-Variante. [Realtime](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-Realtime) hat 1,7 Mrd., unterstützt Deutsch, inkrementelle Eingaben und Dialogkontext. Die Projektangabe von 180 ms ist **TTFB für Realtime**. Sie gilt weder für die 8B- noch für die Nano-Ausgabe. Klonen, Sprachmarken und explizite Pausen je Fassung. Der FT-Aufwand hängt vom Zweig ab.

**Rechte und HA.** Code und genannte Karten Apache-2.0. [GGUF-Paket](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-GGUF) vorhanden. Es belegt keine vollständige Unterstützung durch die unveränderte llama.cpp-Version. SGLang-Omni bietet für Local v1.5 eine API. Eigene Ryzen-/Radeon-Werte oder ein belastbarer DE-Einzelwert für genau diese Varianten fehlen. **Einschätzung.** Mit parallel geladenem Ollama zuerst Nano oder Realtime prüfen.

<a id="m22"></a>
### 22 · Orpheus, Kartoffel-Orpheus und SNAC

**Belegt.** [Canopy-Code](https://github.com/canopyai/Orpheus-TTS) und [offizieller deutscher 3B-Finetune vom April 2025](https://huggingface.co/canopylabs/3b-de-ft-research_release) sind als Apache-2.0 ausgewiesen. Die Familie nennt etwa 200 ms Streaming-Latenz und etwa 100 ms mit Textstreaming. Kein spezifischer deutscher AMD-Wert. Das Projekt beschreibt Zero-Shot-Klonen und FT. Beim Sprach-Finetune die tatsächlich stabilen Sprecher separat testen. Die Sprachmodell-Tokens benötigen einen Audiodecoder, hier [SNAC 24 kHz, MIT](https://huggingface.co/hubertsiuzdak/snac_24khz).

**Variante.** [Kartoffel Natural und Synthetic](https://huggingface.co/SebastianBodza/Kartoffel_Orpheus-3B_german_natural-v0.1) basieren auf Orpheus. Natural nutzt überwiegend reale deutsche Aufnahmen. Der Autor warnt vor instabilen Sprechern und eingeschränkter Ausdruckssteuerung. Der [GGUF-Port](https://huggingface.co/cstr/kartoffel-orpheus-3b-german-natural-GGUF) nutzt CrispASR plus SNAC. Für diesen Port ist ein geeigneter Audiodecoder erforderlich. Die Natural-Gewichte tragen **Llama 3.2**, deren [Community-Lizenz](https://huggingface.co/meta-llama/Llama-3.2-3B/blob/main/LICENSE.txt) hat eigene Weitergabe-, Namens- und Nutzungsvorgaben. Die Basiskette auch beim Apache-Tag der Originalvariante prüfen. [Wyoming OpenAI](https://github.com/roryeckel/wyoming_openai) nennt Orpheus. Der konkrete deutsche Backend-Pfad und seine CPU-Echtzeit sind offen.

<a id="m23"></a>
### 23 · Parler-TTS

**Belegt.** [Mini Multilingual v1.1](https://huggingface.co/parler-tts/parler-tts-mini-multilingual-v1.1), ca. 0,9 Mrd., acht europäische Sprachen einschließlich Deutsch. Eine deutsche Sprecherin ist mit 53.964 Beispielen ausgewiesen. Die Stimme wird über eine Beschreibung oder einen bekannten Sprecher geführt. Das ist kein frei belegter Referenzklon. [Projekt](https://github.com/huggingface/parler-tts) dokumentiert FT, Streaming und Inferenzoptimierungen. [Code](https://github.com/huggingface/parler-tts/blob/main/LICENSE) und Gewichte Apache-2.0, kommerziell grundsätzlich möglich. Kein verifizierter Wyoming-Server, keine deutsche Ersttonmessung oder sichere Mini-PC-Echtzeit. **Einschätzung.** Für einen beschriebenen Sprechstil interessant, für die exakte vorhandene Stimme voraussichtlich Trainingsaufwand.

<a id="m24"></a>
### 24 · Kani-TTS und KaniTTS-2

**Belegt.** [Kani-TTS](https://github.com/nineninesix-ai/kani-tts) nennt eine mehrsprachige 370-M-Fassung, [400 M speziell für Deutsch](https://huggingface.co/nineninesix/kani-tts-400m-de) und eine FT-Pipeline. Die Karte nennt RTF ca. 0,2 in GPU-Tests. Der erste Zweig ist laut Projekt vor allem für Englisch optimiert. [KaniTTS-2](https://github.com/nineninesix-ai/kani-tts-2) ergänzt Referenzklonen über Sprecher-Embeddings. Die [geprüfte 400-M-Karte der zweiten Generation](https://huggingface.co/nineninesix/kani-tts-2-en) ist auf Englisch optimiert. Kein gleichwertig bestätigtes deutsches v2-Modell. [OpenAI-Server für v2](https://github.com/nineninesix-ai/kani-tts-2-openai-server), nicht als Nachweis für das ältere DE-Modell zu verstehen.

**Rechte.** [Erster Code](https://github.com/nineninesix-ai/kani-tts/blob/main/LICENSE) und [Paketdefinition für v2](https://github.com/nineninesix-ai/kani-tts-2/blob/main/pyproject.toml) Apache-2.0. Auch der [mehrsprachige 370-M-Checkpoint](https://huggingface.co/nineninesix/kani-tts-370m/tree/main) nennt im Metadatenfeld LFM 1.0. Die geprüften 400-M-Gewichte tragen LFM 1.0 mit [Umsatzgrenze von 10 Mio. USD](https://www.liquid.ai/lfm-license). Bei Erreichen der Schwelle gesondert prüfen. Der NVIDIA-Codec hat eigene Bedingungen. Kein bestätigter deutscher Wyoming-/AMD-Stream.

<a id="m25"></a>
### 25 · NVIDIA MagpieTTS Multilingual

**Belegt.** [Karte v2607](https://huggingface.co/nvidia/magpie_tts_multilingual_357m). Der Produktname nennt 357 M, im technischen Datenblatt stehen 364 M. Zwölf Sprachen, darunter Deutsch mit fünf zugrunde liegenden englischen Stimmen. Für Deutsch 0,80 % CER gegenüber 0,66 % bei v2602, dafür stieg die Sprecherähnlichkeit von 0,626 auf 0,742. [Gradium](https://huggingface.co/gradium/phonon-40m-de) nennt für „Magpie“ in einem anderen Versuch 29 % LLM-WER auf schwierigen deutschen Texten. Version und Metrik sind dort anders bzw. nicht eindeutig. Gerade Angaben mit Zahlen separat testen.

**Rechte und Betrieb.** [NeMo-Code](https://github.com/NVIDIA-NeMo/Speech) Apache-2.0. [NVIDIA Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/) erlaubt kommerzielle Nutzung unter Bedingungen. Zero-Shot-Klonen wurde für diese Ausgabe entfernt. Vollständige Äußerungen und gleitendes Fenster für Langtext, benutzerdefinierbare Aussprache. Keine gesicherte kurze Streaming-Latenz, kein einfacher deutscher FT-/HA-Pfad auf AMD.

<a id="m26"></a>
### 26 · Edge0 Audio8-TTS Realistic Air

**Belegt.** [Modellkarte](https://huggingface.co/Edge0/Audio8-TTS-Realistic-Air) mit lokalem GGUF-Pfad vom 16.11.2026. 600 M für DualAR zuzüglich Codec. 23 Sprachen, darunter Deutsch. [Einzelauswertung](https://github.com/Edge0-AI/Audio8_TTS/blob/master/guides/models/realistic-0.6b.md) meldet 3,200 % deutsche WER bei CV3 und 0,898 % bei MiniMax. Klonen mit Referenz und inkrementelle Ausgabe. [Code und Modell](https://github.com/Edge0-AI/Audio8_TTS) Apache-2.0. CUDA-Referenz und eigener llama.cpp-Integrationsstand mit HTTP. Für Realistic Air ist laut Projekt kein ONNX-Export freigegeben. Der 0,1B-Pfad anderer Varianten ist nicht austauschbar. [OpenAI-kompatibler SGLang-Omni-Adapter](https://github.com/Edge0-AI/Audio8_TTS/blob/master/guides/deployment.md) als HA-Weg, keine geprüfte Direktintegration. CPU-Tempo, AMD-TTFA und FT-Aufwand offen.

<a id="m27"></a>
### 27 · Liquid LFM3-Audio-2B

**Belegt.** [Modellkarte, Stand Dezember 2026](https://huggingface.co/LiquidAI/LFM3-Audio-2B). Allgemeines Audio-Sprachmodell mit 2 Mrd. Parametern, deutscher Sprache und 24-kHz-Streaming. Der [TTS-Modus in llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) unterstützt Deutsch, weibliche und männliche Vorgaben, ausdrücklich keinen Klon per Audiodatei. Der [Port](https://github.com/ggml-org/llama.cpp) ist MIT, die Gewichte fallen unter die [LFM Open License 1.0](https://www.liquid.ai/lfm-license) mit umsatzabhängiger kommerzieller Nutzung. Domänentraining vorgesehen, kein gesichertes deutsches Stimmen-FT. Sprach-API über llama-server. **Einschätzung.** Besonders interessant, falls später mehr Aufgaben als reine Sprachausgabe übernommen werden sollen.

<a id="m28"></a>
### 28 · F5-TTS und deutsche Finetunes

**Belegt.** [Originalpaper](https://arxiv.org/html/2410.06885v1) mit 336 M für das Basismodell, [v1 Base vom 12.03.2025](https://github.com/SWivid/F5-TTS). Für das ursprüngliche Modell sind EN/ZH belegt. [CV3-Eval](https://arxiv.org/html/2505.17589v1) führt Deutsch als nicht unterstützt. Sehr wohl verfügbar sind deutsche Anpassungen. [HPI](https://huggingface.co/aihpi/F5-TTS-German/blob/main/README.md) nennt Common Voice und Emilia_DE sowie acht H100 im eigenen Trainingslauf. [Ein weiterer deutscher Checkpoint](https://huggingface.co/hvoss-techfak/F5-TTS-German) nennt Common Voice 19 und internes Material. Kurzer Referenzclip mit Transkript, FT-Werkzeuge und Gradio vorhanden. Für beide DE-Modelle fehlt mir ein belastbarer direkter Vergleich der Satzmelodie.

**Rechte und Betrieb.** Code MIT, **vortrainierte Gewichte CC BY-NC wegen Emilia**, beide genannten DE-Ableger CC BY-NC 4.0. Das [Amphion-Projekt](https://github.com/open-mmlab/Amphion) nennt die NC-Lizenz des ursprünglichen Emilia-Korpus. Kein freier Produktpfad durch bloßes Weitertrainieren. Das [F5-Projekt](https://github.com/SWivid/F5-TTS) beschreibt ROCm für Linux und nennt für F5-TTS Base mit Vocos auf einer NVIDIA L20 bei zwei parallelen Anfragen 253 ms mittlere Latenz und RTF 0,0394. Das ist keine deutsche TTFA. [Fremdport für CPU/ONNX](https://github.com/nibor1896/Horus.F5Tts.Onnx) und [Wyoming F5-TTS Bridge](https://github.com/kaibae19/homeassistant-wyoming-addons) über HTTP vorhanden. Abschnittsweise Synthese möglich, kein nachgewiesener kurzer erster Audioblock für dieses DE-Modell auf Homi.

<a id="m29"></a>
### 29 · Coqui XTTS-v2 und Idiap-Fork

**Belegt.** [XTTS-v2](https://huggingface.co/coqui/XTTS-v2), 17 Sprachen einschließlich Deutsch und Klonen aus laut Karte sechs Sekunden. Im [Paper von 2024](https://arxiv.org/html/2406.04904v1) sind 443 M für den GPT-Teil, 26 M für den Decoder und 13 M für den VQ-VAE separat ausgewiesen. [Streaming unter 200 ms und GPT-Training](https://docs.coqui.ai/en/stable/models/xtts.html) dokumentiert. Das ist keine gesicherte Windows-CPU-Latenz. Der [Idiap-Fork](https://github.com/idiap/coqui-ai-TTS) pflegt die Software weiter, [coqui-tts 0.28.0 vom 19.10.2026](https://pypi.org/project/coqui-tts/0.28.0/). Seit 0.27.0 können Klonstimmen zwischengespeichert werden. Keinen offiziell freier lizenzierten XTTS-Nachfolgecheckpoint verifiziert.

**Rechte und HA.** Code MPL-2.0, **Gewichte und Ausgaben unter CPML**. Der [genaue Text](https://huggingface.co/coqui/XTTS-v2/blob/main/LICENSE.txt) erlaubt bestimmten Firmengebrauch zur Evaluation, schließt das Training anderer Modelle für kommerzielle Nutzung ausdrücklich aus. Ein später kommerzielles Piper mit XTTS als Lehrer wäre damit problematisch. [wyoming-xtts](https://github.com/lmoe/wyoming-xtts/blob/main/README.md) und [Multi-TTS](https://github.com/Anas-Eha/wyoming-multi-tts-home-assistant) vorhanden. Keine gesicherte isolierte DE-Prosodiebewertung.

<a id="m30"></a>
### 30 · Fish Speech, OpenAudio S1, S2 Pro und Drama 3

**Belegt.** Die [aktuelle Codebasis](https://github.com/fishaudio/fish-speech) hat eine eigene [Fish Audio Community License](https://github.com/fishaudio/fish-speech/blob/main/LICENSE). Ältere Tutorials mit anderen Code-Lizenzen sind für den aktuellen Hauptzweig kein Nachweis. Für die Tags [v1.5.0](https://github.com/fishaudio/fish-speech/blob/v1.5.0/LICENSE) und [v1.5.1](https://github.com/fishaudio/fish-speech/blob/v1.5.1/LICENSE) gilt Apache-2.0 im Code. Der [S2-Beta-Code](https://github.com/fishaudio/fish-speech/blob/v2.0.0-beta/LICENSE) trägt die Research License. Die [Releases](https://github.com/fishaudio/fish-speech/releases) dokumentieren S2 Beta vom 10.03.2026 mit FT-Pipeline für S1/S2 einschließlich LoRA sowie Drama 3 als Vorabversion vom 13.10.2026.

| Ausgabe | Deutsch, Größe und Betrieb | Gewichte und Vertrieb |
|---|---|---|
| [Fish Speech 1.5](https://huggingface.co/fishaudio/fish-speech-1.5) | Deutsch in den Trainingsangaben, Klonsynthese. Exakte Parameter und Homi-Latenz offen. | CC BY-NC-SA 4.0 |
| [OpenAudio S1 und S1-mini](https://huggingface.co/fishaudio/s1-mini) | Deutsch gelistet, 4 Mrd. bzw. destillierte 0,5 Mrd., Ausdrucksmarken. | S1 proprietär, öffentliches Mini CC BY-NC-SA 4.0 |
| [S2 Pro](https://huggingface.co/fishaudio/s2-pro) | Deutsch in Stufe 2. Langsames Teilmodell 4 Mrd. plus schnelles 400 M. Klon, Ausdruckssteuerung und Streaming. Auf H200 laut Projekt ca. 100 ms und RTF 0,195. | Fish Audio Research License. Für kommerzielle Nutzung separate Lizenz erforderlich. |
| [Drama 3](https://huggingface.co/fishaudio/drama-3), [Oktober 2026](https://huggingface.co/fishaudio/drama-3/commits/main) | Deutsch in den [Metadaten](https://huggingface.co/fishaudio/drama-3/blob/main/README.md). 35 Mrd. gesamt, 3 Mrd. aktiv. Mehrere Stimmen, Regieanweisungen, Referenzklon. H200-Test mit englischen Texten und vorbereiteter Referenz, 88,9 ms Median bei einem Stream. | Kartenkopf nennt Research, der Kartentext und die [beigefügte Lizenz](https://huggingface.co/fishaudio/drama-3/blob/main/LICENSE) nennen Community 1.0. Vor Vertrieb den konkreten Stand fixieren und Widerspruch klären. |

**Wichtig.** Die Community-Lizenz nennt unter 500.000 USD Gesamtumsatz in zwölf Monaten einschließlich verbundener Unternehmen, Sonderregeln für Dritte, Weitergabe und eine separate Lizenz für definierte Hosted Services. Diesen Schwellenwert keinesfalls auf S2 Pro übertragen. Für einen kommerziellen deutschen Sprecher-FT habe ich keinen über alle Generationen gültigen Weg verifiziert.

**HA.** [Wyoming S2.cpp](https://github.com/Sorilo/wyoming-s2cpp-tts) belegt HA-Wiedergabe mit GGUF auf einer RTX 3080. [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) führt S2 Pro und Drama 3, [vLLM-Omni](https://github.com/vllm-project/vllm-omni/blob/main/docs/user_guide/examples/online_serving/text_to_speech.md) S2 Pro. Die Resultate liefern keine XT- oder Mini-PC-Zusage. **Einschätzung.** Technisch ausdrucksstark, mit den Lizenzbedingungen und dem Speicherbedarf keine erste Produktwahl.

<a id="m31"></a>
### 31 · Mistral Voxtral TTS

**Belegt.** [Voxtral-4B-TTS-2603](https://huggingface.co/mistralai/Voxtral-4B-TTS-2603), März 2026, neun Sprachen einschließlich Deutsch. [Mistral](https://mistral.ai/news/voxtral-tts/) nennt 3,4 Mrd. im Transformer-Backbone, Stimmreferenz von 5–25 s und Streaming. Bei einer Anfrage auf H200, 500 Zeichen und zehn Sekunden Referenz 70 ms Modelllatenz, RTF 0,103. Diese Konfiguration ist nicht mit der Wiedergabe einer kurzen HA-Antwort gleichzusetzen.

**Rechte und HA.** [vLLM-Omni-Code Apache-2.0](https://github.com/vllm-project/vllm-omni), [OpenAI-Sprach-API mit Klon und Stream](https://github.com/vllm-project/vllm-omni/blob/main/docs/user_guide/examples/online_serving/text_to_speech.md). Die veröffentlichten Gewichte sind **CC BY-NC 4.0**. Die kommerzielle API ist ein anderes Angebot. Kein verifiziertes DE-FT-Rezept, keine Homi-Startzeit. STT-Integrationen mit dem Namen Voxtral sind kein TTS-Nachweis.

<a id="m32"></a>
### 32 · Higgs Audio 2 / Higgs TTS 3

**Belegt.** [V2](https://huggingface.co/bosonai/higgs-tts-2-3b-base) trägt „3B“ im Modellnamen, dokumentiert aber 3,6 Mrd. LLM- und 2,2 Mrd. zusätzliche Audio-Parameter. Referenzklonen, Dialog und [Streaming im vLLM-Omni-Server](https://github.com/vllm-project/vllm-omni/blob/main/docs/user_guide/examples/online_serving/text_to_speech.md). Eine belastbare offizielle deutsche v2-Freigabe habe ich nicht gefunden. [V3 mit rund 4 Mrd.](https://huggingface.co/bosonai/higgs-tts-3-4b) führt Deutsch ausdrücklich in der vom Anbieter mit unter 5 % WER/CER eingestuften Gruppe. Klon, betonbare Pausen, Emotionen und Geschwindigkeit. Stand Ende 2026, siehe auch [Veröffentlichung zum mehrsprachigen Benchmark vom 02.12.](https://www.boson.ai/blog/higgs-multilingual).

**Rechte.** [Öffentliches Repo Apache-2.0](https://github.com/boson-ai/higgs-audio). [V2-Lizenz](https://huggingface.co/bosonai/higgs-tts-2-3b-base/blob/main/LICENSE) mit Meta-Bedingungen, Attribution, zusätzlicher Lizenz oberhalb von 100.000 jährlich aktiven Nutzern im Vorjahr sowie Verbot zur Verbesserung fremder LLMs. [V3-Lizenz](https://huggingface.co/bosonai/higgs-tts-3-4b/blob/main/LICENSE) für Forschung und nichtkommerzielle Nutzung. Eine Ausnahme für veröffentlichte Kreativinhalte erlaubt keinen Homi-Produktbetrieb. Kein verifizierter deutscher CPU-/Wyoming-Weg oder reproduzierbares v3-FT gefunden.

<a id="m33"></a>
### 33 · OmniVoice

**Belegt.** [Modellkarte](https://huggingface.co/k2-fsa/OmniVoice) mit ca. 0,6 Mrd. Parametern, Deutsch in der [offiziellen Sprachliste](https://github.com/k2-fsa/OmniVoice/blob/master/docs/languages.md). Klon und Stimmdesign, Bestwert RTF 0,025 als Herstellerangabe. Dieser Wert belegt keine deutsche CPU-Latenz. [Training einschließlich LoRA](https://github.com/k2-fsa/OmniVoice/blob/master/docs/training.md) dokumentiert. [Code Apache-2.0](https://github.com/k2-fsa/OmniVoice), vortrainiertes Modell ausdrücklich **CC BY-NC** aufgrund der Datenquellen einschließlich Emilia. [vLLM-Omni](https://github.com/vllm-project/vllm-omni/blob/main/docs/user_guide/examples/online_serving/text_to_speech.md) nennt nur Offline-Betrieb für diesen Pfad. Die [offizielle HA-Piper-App](https://github.com/home-assistant/apps/blob/master/piper/DOCS.md) und [wyoming-piper](https://github.com/OHF-Voice/wyoming-piper) unterstützen jedoch experimentell das OmniVoice-Backend mit INT4-ONNX und eigenen Referenzstimmen. Dafür empfiehlt das Projekt eine kräftige Desktop-CPU. Das bleibt ein separates Modell mit NC-Gewichten. Das davon abgeleitete Reverb behält die kommerzielle Einschränkung.

## Einzelprofile · Weitere geprüfte Verfahren und Laufzeiten

<a id="m34"></a>
### 34 · StyleTTS2

**Belegt.** [Originalprojekt und FT-Anleitung](https://github.com/yl4579/StyleTTS2) mit [LibriTTS-Gewichten](https://huggingface.co/yl4579/StyleTTS2-LibriTTS). Die oft zitierte menschliche Qualitätsbewertung betrifft englische Daten. In den geprüften deutschen Treffern fand ich vor allem [Kikiri](https://github.com/semidark/kikiri-tts) mit angepasstem StyleTTS2-Unterbau. Einen ebenso klar dokumentierten eigenständigen deutschen Original-Checkpoint konnte ich nicht bestätigen. Zero-Shot über LibriTTS. Beispiel-FT mit einer Stunde Sprachmaterial, 50 Epochen und ca. vier Stunden auf vier A100. Offline-Inferenz, CPU technisch möglich, keine verlässliche deutsche Startzeit oder einheitliche Parameterzahl.

**Rechte.** Code MIT, laut Projekt GPL-Abhängigkeit in einem Inferenzweg. Für vortrainierte Stimmen nennt der Autor Einwilligungs- bzw. Offenlegungsbedingungen und erläutert Ausnahmen für Trainingsstimmen. Pauschale kommerzielle Freigabe der Gewichte nicht verifiziert. Kein gesicherter nativer Wyoming-Weg.

<a id="m35"></a>
### 35 · Microsoft VibeVoice

**Belegt.** [1,5B](https://huggingface.co/microsoft/VibeVoice-1.5B) aus 2025 ist primär EN/ZH. Das [Projekt](https://github.com/microsoft/VibeVoice) führt die ursprüngliche Demo als deaktiviert. Für [Realtime 0,5B](https://huggingface.co/microsoft/VibeVoice-Realtime-0.5B) nennt Microsoft ca. 300 ms bis zum ersten hörbaren Ton, gestreamte Texteingabe und eine einzelne Stimme. Am 16.12.2025 wurden experimentelle deutsche Sprecher ergänzt. Die Karte nennt Englisch weiterhin als vorgesehenen Betrieb und warnt vor unvorhersagbaren anderen Sprachen. Die 2026er ASR-Releases ändern daran nichts.

**Rechte und Betrieb.** Code und beide Karten MIT. Die Karten verlangen unter anderem die Beachtung vorhandener Schutzmechanismen und nennen die Nachahmung ohne ausdrückliche dokumentierte Einwilligung als ausgeschlossen. Der [Echtzeitweg](https://github.com/microsoft/VibeVoice/blob/main/docs/vibevoice-realtime-0.5b.md) nutzt vorgefertigte eingebettete Stimmen. Einen frei benutzbaren deutschen Referenzklon konnte ich hier nicht bestätigen. Kein verifizierter FT-/HA-Pfad. **Einschätzung.** Deutsch für Produktbetrieb zu unsicher.

<a id="m36"></a>
### 36 · IndexTTS2 und IndexTTS-2.5

**Belegt.** [IndexTTS-2](https://huggingface.co/IndexTeam/IndexTTS-2) ist auf Chinesisch und Englisch ausgelegt. Laut [Projekt](https://github.com/index-tts/index-tts) kam am 10.08.2026 [Version 2.5](https://huggingface.co/IndexTeam/IndexTTS-2.5) mit zusätzlich Japanisch, Spanisch und Arabisch. Deutsch fehlt. Klon aus einem Clip, separate Emotionssteuerung. Schnellere Inferenz bei 2.5 laut Projekt, keine belastbare Gesamtgröße, Windows-AMD-TTFA oder deutsche FT-/HA-Integration.

**Rechte.** Die [Bilibili-Lizenz, Ziffer 1.4](https://github.com/index-tts/index-tts/blob/main/LICENSE) bezieht Gewichte und veröffentlichten finalen Code ein. [Bei 2.5 mitgelieferter Text](https://huggingface.co/IndexTeam/IndexTTS-2.5/blob/main/LICENSE) ebenfalls prüfen. Zusätzliche Lizenz u. a. bei über 100 Mio. monatlich aktiven Nutzern oder mehr als 1 Mrd. RMB Jahresumsatz einschließlich der beschriebenen verbundenen Unternehmen. Beschränkungen für die Verbesserung anderer Modelle. Keine einfache Freigabe als Lehrer für ein fremdes kommerzielles TTS.

<a id="m37"></a>
### 37 · Nari Dia und Dia2

**Belegt.** [Dia-Code](https://github.com/nari-labs/dia) und [Dia 1,6B](https://huggingface.co/nari-labs/Dia-1.6B) für Englisch. [Dia2](https://github.com/nari-labs/dia2) mit 1 bzw. 2 Mrd. unterstützt Synthese ab den ersten Wörtern, Audio-Präfixe und englische Dialoge bis zwei Minuten. Das Projekt nennt FT oder ein Präfix zur Stabilisierung der Stimme. Code Apache-2.0, geprüfte [Dia2-1B-Gewichte](https://huggingface.co/nari-labs/Dia2-1B) ebenfalls Apache-2.0. Kommerziell grundsätzlich möglich. Kein offizieller DE-Weg, kein deutscher Echtzeit-/HA-Nachweis. Ein Audiopräfix ist kein Beleg für einen stabilen deutschsprachigen Produktklon.

<a id="m38"></a>
### 38 · Sesame CSM-1B

**Belegt.** [Veröffentlichung 13.03.2025](https://github.com/SesameAILabs/csm), Transformers-Unterstützung ab 20.05.2025. [CSM-1B](https://huggingface.co/sesame/csm-1b) erzeugt auf Basis von Text und Audiokontext weitere Sprache. Die Karte beschreibt FT und warnt ausdrücklich vor schwacher Leistung außerhalb von Englisch. Code und Gewichte Apache-2.0. Llama- und Codec-Abhängigkeiten sowie das mitgelieferte Watermarking vor Vertrieb getrennt prüfen. Kein bestätigtes deutsches Modell, keine verlässliche CPU-Startzeit, kein nativer HA-Pfad.

<a id="m39"></a>
### 39 · MaskGCT

**Belegt.** [Paper 2024](https://arxiv.org/html/2409.00750v1), rund 1.048 M laut [F5-Vergleichstabelle](https://arxiv.org/html/2410.06885v1). Mehrstufige, nicht autoregressive Klonsynthese. Die [Modellkarte](https://huggingface.co/Amphion/MaskGCT) zeigt mehrere Sprach-Tags, beschreibt im Trainingsabschnitt aber 50.000 Stunden Englisch und 50.000 Stunden Chinesisch. Dass das gesamte Emilia-Korpus Deutsch enthält, bestätigt keine belastbare deutsche Stimme in diesem Checkpoint. [Amphion-Code MIT](https://github.com/open-mmlab/Amphion), [Implementierung](https://github.com/open-mmlab/Amphion/tree/main/models/tts/maskgct), Gewichte CC BY-NC 4.0. Kein belegtes produktgeeignetes DE-FT, keine bestätigte inkrementelle CPU-/Wyoming-Ausgabe.

<a id="m40"></a>
### 40 · Spark-TTS

**Belegt.** [Spark-TTS 0,5B](https://huggingface.co/SparkAudio/Spark-TTS-0.5B), Projektstand 2025, EN/ZH. [CV3-Eval](https://arxiv.org/html/2505.17589v1) weist für Deutsch keine Unterstützung aus. Klon und steuerbare Stimmerzeugung. [Inferenzcode](https://github.com/SparkAudio/Spark-TTS) Apache-2.0, Gewichte CC BY-NC-SA 4.0. Kein freier Vertrieb. Kein belastbarer Nachweis für eine deutsche Anpassung, CPU-Echtzeit oder eine passende HA-Integration. Ähnlich benannte Wyoming-Server für andere Sprachmodelle sind kein Nachweis.

<a id="m41"></a>
### 41 · Llasa und MultiLlasa Deutsch

**Belegt.** [Llasa-1B](https://huggingface.co/HKUSTAudio/Llasa-1B), Februar 2025, [FT-Anleitung](https://github.com/zhenye234/LLaSA_training/tree/main/finetune) mit Online- oder vorab extrahierten Codec-Daten. [MultiLlasa-1B-Multilingual-German](https://huggingface.co/MultiLlasa/Llasa-1B-Multilingual-German) beschreibt eine Community-Anpassung mit 7.000 Stunden deutscher Audiodaten. Sprecherkonditionierung möglich. Keine belastbare deutsche WER, gesicherte CPU-/AMD-Startzeit oder direkte Wyoming-Integration. Das Sprachmodell benötigt zusätzlich den Audiocodec.

**Rechte.** Die beiden geprüften Karten nennen CC BY-NC 4.0. Auch die [Lizenz des Trainingscodes](https://github.com/zhenye234/LLaSA_training/blob/main/LICENSE) ist CC BY-NC 4.0. Das permissive Ausgangsmaterial des deutschen Ablegers hebt die NC-Kennzeichnung nicht auf.

<a id="m42"></a>
### 42 · Kyutai TTS 1.6B EN/FR

**Belegt.** [Klassisches Streaming-Modell](https://huggingface.co/kyutai/tts-1.6b-en_fr), [veröffentlicht im Juli 2025](https://kyutai.org/tts/), 1 Mrd. Backbone plus 600 M Tiefentransformer. Englisch und Französisch, Textstreaming ab den ersten Wörtern. Die Verschiebung von 16 Schritten bzw. 1,28 s ist ein Architekturdatenpunkt, keine Messung der Wiedergabelatenz. [Python MIT, Rust Apache](https://github.com/kyutai-labs/delayed-streams-modeling), Gewichte CC BY 4.0. Stimmkonditionierung, jedoch kein geprüfter deutscher Klon- oder FT-Weg. Für die HA-Projekte mit Deutsch ist [Pocket TTS](#m02) die einschlägige Kyutai-Familie.

<a id="m43"></a>
### 43 · Matcha-TTS

**Belegt.** [Matcha-TTS](https://github.com/shivammehta25/Matcha-TTS), ICASSP 2024, Conditional Flow Matching. [Papertabelle](https://arxiv.org/html/2309.03199v2) nennt 18,2 M für das akustische Modell und separat 13,9 M für den verglichenen Vocoder. Leichter Offline-Ansatz, eigenes Sprechertraining möglich. Keine fertige Referenzklonlösung in den Standardpaketen. Die [sherpa-Auswahl](https://k2-fsa.github.io/sherpa/onnx/tts/index.html) nennt englische und chinesische Modelle. Keinen ausreichend dokumentierten deutschen Checkpoint mit geklärter Lizenz und Messwert gefunden. Code MIT, Gewichte und Vocoder je Herkunft prüfen. [ONNX Speech](https://github.com/xJylin/onnx-speech) unterstützt Matcha über Wyoming.

<a id="m44"></a>
### 44 · sherpa-onnx als Laufzeit

**Belegt.** [Code Apache-2.0](https://github.com/k2-fsa/sherpa-onnx), [2.x-Releases](https://github.com/k2-fsa/sherpa-onnx/releases). Die [TTS-Dokumentation](https://k2-fsa.github.io/sherpa/onnx/tts/index.html) umfasst VITS/Piper, Matcha, Kokoro, KittenTTS, PocketTTS, SupertonicTTS und ZipVoice. Es gibt eine [deutsche WebAssembly-Demo](https://k2-fsa.github.io/sherpa/onnx/tts/wasm/hf-spaces.html). Die Laufzeit bringt keine allgemeine Gewichts- oder Stimmenlizenz mit. Parameter, Klonen und Worttreue hängen vom Export ab. Eine ONNX-Datei braucht außerdem das passende Frontend, die richtige Tokenliste und gegebenenfalls eSpeak-Daten oder einen Vocoder.

**HA.** Das [ONNX-Speech-Add-on](https://github.com/xJylin/onnx-speech) mit GPL-3.0 nennt explizit Piper, Kokoro, Matcha und KittenTTS sowie Wiedergabe nach dem ersten Satz. Weitere Engines im sherpa-Katalog sind damit nicht automatisch im Add-on verfügbar. **Einschätzung.** Attraktive CPU-Laufzeit für mehrere Vergleichsstimmen. Ein Wechsel der Laufzeit allein verspricht keine neue deutsche Satzmelodie.

<a id="m45"></a>
### 45 · Soprano 80M und 1.1

**Belegt.** [80M vom 22.12.2025](https://huggingface.co/ekwek/Soprano-80M), [1.1 vom 14.01.2026](https://huggingface.co/ekwek/Soprano-1.1-80M). 32 kHz, Streaming laut Projekt bis zu 20× Echtzeit auf CPU und unter 250 ms CPU-Latenz. Englisch, kein Klonen in der veröffentlichten Variante. Eigenes Training mit Soprano-Factory. [Code](https://github.com/ekwek1/soprano) und Gewichte Apache-2.0. OpenAI-Schnittstelle und [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) verfügbar. **Einschätzung.** Interessant als Geschwindigkeitsreferenz. Kein belastbarer produktreifer deutscher Checkpoint gefunden.

<a id="m46"></a>
### 46 · OpenVoice V2 und MeloTTS

**Belegt.** [OpenVoice V2](https://github.com/myshell-ai/OpenVoice) mit [MIT-Gewichten](https://huggingface.co/myshell-ai/OpenVoiceV2) und MIT-Code seit April 2024 trennt Stimmfarbe und zugrunde liegende Spracherzeugung. Deutsch fehlt in der Liste der sechs nativ unterstützten Sprachen. Dasselbe gilt für [MeloTTS](https://github.com/myshell-ai/MeloTTS) mit MIT-Code und z. B. [englischen MIT-Gewichten](https://huggingface.co/myshell-ai/MeloTTS-English). Sprachübergreifende Umfärbung aus einer Referenz ist möglich. Der im [Piper-Repo](https://github.com/OHF-Voice/piper1-gpl) verlinkte Tsubaki-Server kombiniert Piper mit OpenVoice V2 und einer Sprach-API. Gesamtgröße, deutsche Latenz, Klonqualität und einfacher DE-FT-Weg sind offen. **Einschätzung.** Für eine andere Stimmfarbe plausibel. Das Problem der flachen Intonation kann schon im vorgelagerten deutschen Sprachsignal entstehen.

<a id="pipertraining"></a>
## Piper gezielt natürlicher machen

### Was sich über den aktuellen Korpus belegen lässt

**Lokale Auszählung.** Grundlage sind die 1.866 Zeilen in [metadata.csv](../leicht/piper-daten/metadata.csv). Ich habe die WAV-Kennung mit den Dauern in [erzeugt.tsv](../leicht/korpus/erzeugt.tsv) verknüpft. Alle 1.866 Kennungen ließen sich zuordnen. Summe der auf Hundertstelsekunden gerundeten Quelldauern 6.110,56 s, also **ca. 1,70 Stunden vor etwaigem weiterem Trimmen**. Mittel 3,27 s, Spannweite 1,04–7,60 s. Die Wortzahl ist eine einfache Trennung an Leerraum. Die Satzfunktion wurde nicht manuell etikettiert.

| Textende | Alle | Höchstens 5 Wörter | Höchstens 3 Wörter |
|---|---:|---:|---:|
| Punkt | 1.497 | 210 | 28 |
| Fragezeichen | 249 | 53 | 1 |
| Ausrufezeichen | 120 | 49 | 11 |
| **Summe** | **1.866** | **312** | **40** |

Die [Datenaufbereitung](../leicht/piper_daten.py) filtert nach Textübereinstimmung und einem Bereich des satzweisen F0-Medians. [Die Tonhöhenmessung](../leicht/filter_tonhoehe.py) erfasst damit die mittlere Lage eines Satzes. Eine Prüfung des Anstiegs vor dem Satzende oder der richtigen Betonung ist das nicht. Die [Erzeugung](../leicht/erzeuge_korpus.py) normalisiert vor dem Sprechen und protokolliert den Ausgangstext. In der übernommenen Textspalte stehen keine arabischen Ziffern. Der [Dienst](../dienst/server.py) enthält bereits eine Zahlennormalisierung. Diese gezielt anhand der resultierenden Wortfolgen prüfen.

**Einschätzung.** Fragen insgesamt sind vorhanden. Extrem kurze Rückfragen wie „Wirklich ausschalten?“ sind nach diesem einfachen Kriterium kaum repräsentiert. Das macht eine gezielte Ergänzung plausibel. Aus Satzzeichen folgt keine gemessene Tonhöhenkurve. Außerdem ist die Metadatenliste kein lückenloser Herkunftsnachweis für jeden historischen Lauf.

### Konkreter Unterschied zwischen Paket und Vergleichslauf

Die [e441-Konfiguration](../leicht/paket-e441/de_DE-homi-medium.onnx.json) enthält `noise_scale=0.667`, `noise_w=0.8` und `length_scale=1.0`. Das [Vergleichsskript](skripte/vergleich.py) überschreibt für die Variante B die ersten beiden Größen mit **0,4 und 0,5**. Der gelesene Dienst ruft Piper ohne vergleichbare Parameterüberschreibung auf. Ob die am Betriebsrechner tatsächlich geladene Datei identisch ist, wurde nicht geprüft.

**Erster Versuch.** Dasselbe e441-Modell einmal mit Paketvorgaben, einmal mit B und einmal mit 0,4 für die Klangvariation und 0,8 für die Dauervariation hören. Der dritte Lauf trennt den Rhythmuseffekt vom Klangeffekt. Mehrere Wiederholungen je Satz einplanen. Der Vergleich kann zeigen, ob Variante B die Gleichförmigkeit verstärkt. Er erklärt nicht automatisch den Ausgangsbefund im Betrieb.

### Was die Quellen für die Trainingsentscheidung hergeben

| Frage | Befund | Konsequenz für Homi, eigene Einschätzung |
|---|---|---|
| Ist „high“ 44,1 kHz? | [Ältere Trainingsanleitung](https://github.com/rhasspy/piper/blob/master/TRAINING.md) und [Thorsten-high](https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/thorsten/high/MODEL_CARD) nennen 22.050 Hz. Die [Modellkonfiguration](https://github.com/rhasspy/piper/blob/9b1c6397698b1da11ad6cca2b318026b628328ec/src/python/piper_train/vits/config.py) ändert unter anderem Residualblöcke und Upsampling. | High ist ein größerer Decoder-Versuch mit zusätzlicher CPU-Last. Er könnte Klangdetails verbessern. Für die Akzentsetzung ist kein automatischer Gewinn belegt. |
| Kann die bisherige medium-Basis für high dienen? | Im [aktuellen Training](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/TRAINING.md) ist nur medium ohne weitere Anpassung als Warmstart dokumentiert. Die alte Anleitung verlangt passende Qualitätsstufe und Abtastrate. | Einen passend konfigurierten High-Checkpoint mit geklärter Herkunft wählen oder diese Variante separat trainieren. Nicht blind die alte Option `--quality high` in den aktuellen Trainer übernehmen. |
| Helfen echte 44,1 kHz? | Die neue [deutsche CC0-Stimme](https://huggingface.co/Thorsten-Voice/Piper-Thorsten-CC0) resampelt 44,1-kHz-Aufnahmen bewusst auf 22,05 kHz. Kein geprüftes OHF-Standardrezept für ein 44,1-kHz-High-FT gefunden. | Nur mit geeignetem Quellmaterial und abgestimmter Signalverarbeitung erproben. Abtastrate, Mel-Bereich, Fenster, Hop und Decoder gemeinsam auslegen. Hochrechnen erzeugt keine fehlenden Betonungen. |
| Was verbessern MRD und SDP? | Der [Trainer](https://github.com/OHF-Voice/piper1-gpl/blob/main/src/piper_tts/train/vits/lightning.py) verwendet standardmäßig den stochastischen Dauerprädiktor SDP. Der zusätzliche Mehrfachauflösungs-Diskriminator MRD ist im geprüften Code optional. Er bewertet Spektraldetails nur im Training. [Aktuelles Thorsten-medium](https://huggingface.co/datasets/rhasspy/piper-checkpoints/blob/main/de/de_DE/thorsten/medium/MODEL_CARD) nennt beide. | SDP kann Rhythmusvariation unterstützen. MRD zielt in erster Linie auf Klangdetails. Beide getrennt vom Einfluss der Daten beurteilen. Keiner bietet direkt steuerbare Satztonhöhen. |
| Gibt es bessere VITS-Verfahren? | [VITS](https://arxiv.org/abs/2106.06103) modelliert unter anderem unterschiedliche Lautdauern. [VITS2](https://arxiv.org/abs/2307.16430) beschreibt ein überarbeitetes Training. [Piper-Plus](https://github.com/ayutaz/piper-plus/blob/dev/docs/guides/training/training-guide.md) nutzt u. a. Akzentinformationen aus OpenJTalk. [Dessen Sprachübersicht](https://github.com/ayutaz/piper-plus/blob/dev/huggingface-space/README.md) belegt kein Deutsch. | VITS2 ist ein Forschungsansatz für einen eigenen Trainingszweig. Das japanische Akzentmerkmal ist kein direkt übertragbares deutsches Piper-Rezept. |
| Gibt es Destillation aus Qwen? | [piper-distillation](https://github.com/kasima/piper-distillation) beschreibt genau den Weg vom Qwen-Klon über erzeugte Text-Audio-Paare zu Piper. [Libra](https://huggingface.co/Ekam/Libra-TTS) beschreibt dagegen verkleinerte Gewichte und weiteres Training, [Articulino](https://huggingface.co/eigenhand/Articulino-DE-EN-Realtime-Stream-TTS) eine Destillation der Generationsschritte. | Homis Vorgehen entspricht dem ersten Verfahren. Die vorhandenen Aufnahmen übermitteln nur tatsächlich gesprochene Varianten. Ein Lehrer kann Nuancen beherrschen, die in diesen 1.866 Sätzen kaum vorkommen. |

### In welcher Reihenfolge ich vorgehen würde

**1. Erst feststellen, wo die Melodie verloren geht.** Für je einige Aussagen, Entscheidungsfragen, W-Fragen und Korrekturen die gespeicherte Lehreraufnahme, die dazugehörige Piper-Ausgabe und eine neue, bisher unbekannte Formulierung vergleichen. Sind bereits die alten Qwen-Aufnahmen gleichförmig, zuerst die Erzeugung und Auswahl verbessern. Klingt nur der Schüler flach, als Nächstes Textverarbeitung, Checkpoint und Trainingsstand untersuchen. Die Metadaten allein reichen für eine akustische Diagnose nicht aus.

**2. Den vorhandenen Stand ohne Training prüfen.** Die [Python-API](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md) nennt typische Werte von 1,0 für `length_scale`, 0,667 für `noise_scale` und 0,8 für `noise_w_scale`. Verbindlich ist die eigene ONNX-Konfiguration. Immer nur einen Faktor ändern. Als vorgeschlagenen Versuch Tempo knapp ober- und unterhalb des Istwerts und anschließend geringe Änderungen der Lautdauervariation testen. Mehr Rauschen kann auch zu Instabilität führen. Bei einem älteren Modell kontrollieren, ob SDP tatsächlich verwendet wurde. Keiner dieser Regler bestimmt gezielt, welches Wort den Satzakzent trägt.

**3. Deutschen Text vor der Synthese vereinheitlichen.** Zahlwörter, Temperaturen, Uhrzeiten, Abkürzungen und fremdsprachige Gerätenamen konsistent behandeln. Fragezeichen, Kommas und Satzgrenzen erhalten. Keine abweichende Normalisierung zwischen Trainings-CSV und Laufzeit. Den Phonemstrom mit dem tatsächlich eingesetzten eSpeak-NG-Stand kontrollieren. Ein [historischer Fehlerbericht](https://github.com/espeak-ng/espeak-ng/issues/643) betrifft u. a. die Betonung von „Rakete“ und „Polarmeer“. Das ist ein Testhinweis, kein Nachweis eines aktuellen Fehlers. Für Ausnahmen gibt es [rohe Phonemblöcke](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md) und im [Training](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/TRAINING.md) die Möglichkeit, exakte Phonem-IDs zu übergeben. Neue Phoneme müssen in der Zuordnung des Modells vorkommen. Bei geänderten Regeln den Vorverarbeitungs-Cache separat neu aufbauen.

**4. Daten gezielt ergänzen.** Die Stundenanzahl nach dem Trimmen, die Verteilung der Satzarten und die Zahl verschiedener Schlusskonturen erheben. Bei gleicher Sprecheridentität gezielt fehlende Muster ergänzen. Ein gleichmäßig vorgelesener Datensatz kann mit mehr ähnlichen Zeilen gleichmäßig bleiben. Für die erste kontrollierte Ergänzung schlage ich 200–300 ausgewählte Aufnahmen vor. Das ist ein Versuchsbudget, keine empirische Mindestmenge.

| Sprachfunktion | Neutrale Prüfsätze | Worauf hören? |
|---|---|---|
| Aussage und Rückfrage | „Die Tür ist zu.“ / „Die Tür ist zu?“ | Unterschied in Verlauf und Schlussakzent, keine erzwungene Einheitsmelodie |
| Kontrast | „Das Licht ist an.“ / „Nur das kleine Licht ist an.“ | Akzent auf der neuen Information |
| Negation | „Der Ofen ist aus.“ / „Der Ofen ist noch nicht aus.“ | Vollständiges „nicht“, verständliches Satzende |
| Wahl und Liste | „Rot oder blau?“ / „Rot, Grün und Blau sind verfügbar.“ | Pausen und Fortsetzung im Unterschied zum Abschluss |
| Zahlen und Einheiten | „Es sind 21,5 Grad.“ / „Der Timer läuft noch 15 Minuten.“ | Richtige Zahlen, passende Akzente, kein verschluckter Anfang |
| Fremdwort und Kompositum | „Der Bluetooth-Lautsprecher ist verbunden.“ / „Der Bewegungsmelder ist bereit.“ | Vokal, Wortakzent und Bindestrich |

Bei der Erzeugung mehrere natürliche Takes zur Auswahl erstellen. Falsche Zahlen, wechselnde Stimmidentität, gekappte Anlaute und Audiostörungen aussortieren. Gegensätzliche Betonungen identischer Schreibweisen sind für ein Einzelsprechermodell ohne zusätzliche Steuerung schwer gezielt abzurufen. Wenn die Betonung zwingend wählbar sein muss, ein eigenes Stilmerkmal als gesonderten Modellversuch behandeln. Ein Mehrsprecher-Modell mit Stil-IDs wäre ein Experiment. Ein etabliertes deutsches Piper-Rezept dafür habe ich nicht gefunden.

**5. Warmstart und Trainingsdauer anpassen.** [OHF empfiehlt](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/TRAINING.md) `--model.warmstart_ckpt` für einen neuen FT-Lauf mit frischem Optimierer und Zeitplan. `--ckpt_path` ist für die Fortsetzung eines vorhandenen Laufs vorgesehen. OHF nennt für weniger als ca. fünf Audiostunden als Erfahrungswert 2.000 Epochen, für ca. 10–15 Stunden 650–850. Die [CC0-Thorsten-Anpassung](https://huggingface.co/Thorsten-Voice/Piper-Thorsten-CC0) demonstriert bei einer sehr nahen Ausgangsstimme auch 200 Epochen und wählte Epoche 133. Aus 1.866 Sätzen allein lässt sich keine richtige Epochenzahl ableiten. Lernratenverlauf, echte Audiodauer und Abdeckung der Vocoder-Ausschnitte berücksichtigen. Frühere Zwischenstände auf zurückgehaltenen Beispielen mithören.

**6. Die Ursache mit wenigen getrennten Läufen eingrenzen.** A = heutiges Modell. B = gleiche Gewichte mit verbesserter Eingabe. C = medium mit kuratierten Daten, identischer Basis und dokumentiertem Training. D = gleiche Daten auf nachvollziehbarer CC0-Basis, falls der alte Ausgangspunkt ungeklärt ist. Danach MRD bzw. high jeweils einzeln testen. Für die Auswertung `val_vocoder_mel` und `val_mos` aus dem [OHF-Trainer](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/TRAINING.md) neben der Hörprobe nutzen. Die Grundfrequenz in stimmhaften Abschnitten, Pausen und Silbendauern mit der Referenz vergleichen. Ein größerer Tonhöhenumfang allein kann unnatürlich wirken.

<a id="testplan"></a>
## Abnahmevorschlag für Homi

**Eigener Testentwurf.** Nur auf dem Entwicklungsrechner, ein Lauf zur Zeit. Für den späteren Gerätevergleich einen passenden Entwicklungs- oder Testrechner verwenden. Auf dem Betriebsrechner keine Messung. Keine dieser Messungen wurde bei dieser Recherche durchgeführt.

- Mindestens 60 unveröffentlichte deutsche Testtexte, gleichmäßig auf die sechs genannten Funktionen verteilt. Kurze und längere Antworten mischen. Identische Bedeutung und vergleichbare Lautheit, pro Klon dieselbe freigegebene deutsche Referenz. Zusätzlich Fälle mit rohem HA-Text und ausgeschriebenen Zahlen trennen. Keine privaten Geräte- oder Anwesenheitsdaten.
- Für jeden Kandidaten Kaltstart mit Laden und Referenzberechnung getrennt vom warmen Dauerbetrieb messen. Anschließend den normalen VRAM-Druck durch Ollama auf vergleichbarer Testhardware berücksichtigen. Zeitpunkt der ersten Texteingabe, Ende der Texteingabe, erster PCM-Block am Server, erste hörbare Ausgabe hinter dem Wyoming-Client, Ende, RTF sowie RAM- und VRAM-Spitze protokollieren. Median und 95. Perzentil angeben. Stream-Abbruch und wiederholte Aufrufe prüfen.
- Als vorläufiges Ziel für kurze warme Antworten würde ich einen Median bis 300 ms und ein 95. Perzentil bis 500 ms am Wiedergabepunkt setzen, bei RTF deutlich unter 1 und ohne Aussetzer. Das sind vorgeschlagene Akzeptanzwerte. Die 50 ms des bisherigen Piper bleiben der Vergleichswert, sobald sie am selben Messpunkt bestätigt sind.
- Blind und in wechselnder Reihenfolge gegen das heutige Piper und die bisherige Qwen-Stimme hören. Natürlichkeit, Worttreue, Sprecherähnlichkeit und passende Betonung separat bewerten. Falsch gesprochene Zustände, Negationen oder Mengen einzeln protokollieren und vor Freigabe aufklären. Im Testset für solche Bedeutungsfehler keine Toleranz einplanen.

<a id="top3"></a>
## Meine Empfehlung · drei Kandidaten für Homi

1. **[Pocket TTS mit aktuellem deutschen Checkpoint](#m02)** zuerst. Referenzklonen, echte Audioausgabe in Blöcken und ein bereits vorhandener deutscher Wyoming-Pfad passen am besten zum Mini-PC-Ziel. Entscheidend sind der Hörvergleich mit deutscher Referenz und die Nutzungsbedingungen des freigeschalteten Modells.
2. **[Qwen3-TTS 0,6B Base](#m16)** als Qualitätsversuch auf der Radeon. Homi hat bereits mit der größeren Variante natürliche Ergebnisse erzielt. Das kleinere Modell zeigt im Herstellervergleich gute deutsche Worttreue. Den gleichen Klon über einen geladenen Streaming-Server testen und 1,7B als Kontrolle behalten.
3. **[Kokoro-82M mit Kikiri-FT](#m03)** für eine feste eigene Produktstimme. Die deutschsprachige Trainingsbasis, das dokumentierte Zweistufenverfahren und die CPU-Eignung sind attraktiv. Vor dem Training die Ausspracheverarbeitung und die Vielfalt der synthetischen Aufnahmen prüfen.

**Piper bleibt die Referenz und der Rückfallweg.** Als Erstes würde ich die e441-Paketvorgaben mit Variante B und den vorhandenen Lehreraufnahmen vergleichen. Anschließend gezielt sehr kurze Rückfragen und Kontraste ergänzen. Erst danach lohnt sich die Entscheidung über neue Trainingsdaten oder ein größeres Modell.
