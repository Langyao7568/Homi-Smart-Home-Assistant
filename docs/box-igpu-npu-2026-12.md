# Homi-Box mit iGPU oder NPU: Wird die KI schnell genug? (Recherche 20.12.2026)

Refs #81. Reine Recherche. Es wurde nichts gekauft und nichts auf PC 1 oder PC 2 gemessen. **[Q]** steht für eine Fremdquelle, **[M]** für eine eigene Messung (#78, `ha-llm-test/ERGEBNIS_CPU_2026-12.md`) und **[S]** für eine eigene Schätzung oder Rechnung.

## Kurzfassung

- **[S] Die geplante Box hat die iGPU schon.** Ryzen 7 8845HS/8945HS (Radeon 780M) und HX 370 (Radeon 890M) bringen die Grafik mit. Wird die KI über Vulkan auf die iGPU gelegt, sinkt die erste Antwort der KI bei Gerätebefehlen von geschätzt 6–9 s auf **etwa 2,7–3,7 s**. Das kostet nichts extra und ist der wichtigste Schritt. **2,5 s bis zum ersten Ton** schafft das aber nicht, denn Spracherkennung und Stimme kommen noch dazu.
- **[S] Der Grund ist die Speicherbandbreite.** Die iGPU liest Prompts 3–5-mal so schnell ein wie die CPU. Die Antwort selbst wird dagegen kaum schneller. Wie auf der CPU bleibt es bei etwa 9–11 Tokens/s, weil beide am selben DDR5 hängen.
- **[S] Nur Strix Halo hält die 2,5 s auch für Befehle über die KI:** etwa 1,0–1,4 s KI-Anteil. Ryzen AI Max 385 hat 32 GB, Max 395 hat 64 GB, beide mit 256-bit-LPDDR5X. Nach einem Cache-Bruch dauert es dort etwa 9–13 s statt 35–50 s (780M/890M) oder 2–4 min (CPU). **[Q]** qwen06 lief auf Strix Halo nachweislich schneller als Echtzeit (RTF 0,53–0,57). Für 780M, 890M und Intel-iGPUs gibt es dazu keine Messung. **[S]** Dort ist Echtzeit unwahrscheinlich.
- **[S] NPUs scheiden aus.** XDNA2 schafft mit FastFlowLM gemma4 12B nur mit etwa 6 Tok/s Antwort. Ollama und llama.cpp unterstützen die NPU nicht, und ein Prompt-Cache ist nicht belegt. Die Intel-NPU ist für 12B mit 7.500 Tokens nicht belegt und hat Kompilier- und Längengrenzen.
- **[S] Intel Arc 140V/140T/B390** läge etwa auf dem Niveau der 890M. Die Treiber- und Backend-Lage unter llama.cpp und Ollama ist aber wackliger als bei AMD-Vulkan.
- **Empfehlung [S]:** (1) Die KI auf der geplanten AMD-Box ohnehin auf die iGPU legen (Vulkan). (2) Wenn die 2,5 s auch für KI-Befehle verbindlich sind und qwen06 beschleunigt laufen soll, kommt als Box **nur Strix Halo** infrage, vorzugsweise **Max 385 mit 32 GB** (≈1.270 $ als Framework-Bausatz, Euro-Preis offen). Gekauft wird erst nach einer Messung (Abschnitt 6) und der 48-h-Generalprobe.

## 1. Rechenweg

**[M] Grundlage PC 1, nur CPU, gemma4:12b, 8 Threads:** erste Antwort im Median 4,0 s. Davon entfallen nach der Messung grob 1,9 s auf das Einlesen neuer Tokens (Nutzersatz und Werkzeugrunde, etwa 130–140 Tokens bei rund 72 Tok/s warm). Die übrigen ≈2,1 s entfallen auf das Erzeugen von etwa 21 Tokens bei rund 10 Tok/s. Bei einem Cache-Bruch kommen 7.500 Tokens dazu.

**[S] Übertragung auf eine Plattform:** KI-Antwort = 137 Tokens ÷ P_warm + 21 Tokens ÷ D.
- P_warm ist das Einlesen kurzer Stücke. Angesetzt sind 60–100 % des Wertes für pp bei 8k Tiefe, weil kurze Stücke eine GPU schlechter auslasten.
- D ist die Antwortgeschwindigkeit bei 8k Tiefe.
- Kalt: 7.500 ÷ pp bei langem Prompt, plus D-Anteil.
- Bis zum ersten Ton kommen Spracherkennung, HA und der Start der Stimme hinzu. Mit beschleunigter Erkennung und Stimme sind das etwa 0,8 s. Auf der CPU sind es deutlich mehr: Whisper brauchte auf der CPU 3,3 s (`KOMPAKT_MIT_GPU_2026-12-15.md`), qwen06 brauchte bis zum ersten Ton 1,1–1,9 s.

Diese Rechnung ist grob. Sie trifft PC 1 per Konstruktion, für die anderen Plattformen beruht sie auf Fremdmessungen mit anderen Builds und Einstellungen. Verbindlich ist erst eine eigene Messung.

## 2. Vergleichstabelle

Modell: gemma4:12b, Q4 (Q4_K_M, wo nicht anders genannt). Preise für 32 GB RAM und 1 TB SSD, Stand Dezember 2026. Seit 2026 sind die Preise wegen der RAM-Knappheit deutlich gestiegen.

| Plattform | Preis [Q] | pp / tg gemma 12B [Q] | KI-Antwort mit Cache-Treffer [S] | Nach Cache-Bruch (7.500 Tok.) [S] | Erster Ton gesamt mit Cache [S] | Ollama / llama.cpp [Q] | qwen06 beschleunigt? | Strom / Lautstärke [Q] |
|---|---|---|---|---|---|---|---|---|
| **Mini-PC nur CPU** (8845HS/HX 370) | wie Zeile darunter | P warm ≈20–35, D ≈9–10 [S aus M] | **6–9 s** [M→S] | **2–4 min** | 8–12 s (Erkennung und Stimme auf CPU) | stabil | nein, zu langsam [M] | 7–9 W Leerlauf, 80–90 W Last, 32–38 dB(A) |
| **Radeon 780M** (8845HS/8945HS, DDR5-5600) | UM890 Pro 1.139 € [^um890], SER8 (8745HS) 1.320 € [^ser8] | Ableitung aus 890M und 9B-Messungen: pp512 ≈200–280, tg ≈9–11 [^780]; eine Gemma-12B-Messung mit 39/4,7 ist ein Ausreißer [^780g] | **2,9–3,7 s** | 35–50 s | ≈3,7–4,5 s, wenn Erkennung und Stimme beschleunigt sind | Vulkan nutzbar, ROCm auf gfx1103 heikel (Override nötig, GPU-Resets, Drosselung nach 8 min) [^780] | ROCm 7.14 listet gfx1103 offiziell [^rocm]; keine TTS-Messung, Echtzeit unwahrscheinlich [S] | wie CPU-Zeile [^sth890] [^cb] |
| **Radeon 890M** (HX 370 / HX 470) | SER10 Max (HX 470) 1.060 € [^ser10]; SER9 Pro ≈1.150 $ [^ser9] | **Gemessen: pp512 276, tg 11,0; bei 8k: pp 212, tg 10,2** (Vulkan, FA, HX 370) [^890] | **2,7–3,1 s** | ≈37 s | ≈3,5–3,9 s | Vulkan gut; ROCm über Lemonade, dort tg nur halb so schnell [^890b]; Ollama: iGPU per Variable einschalten, Speicher wird teils doppelt gezählt [^olwin] | ROCm 7.14 listet gfx1150 [^rocm]; keine TTS-Messung [S: RTF eher >1] | 7–9 W Leerlauf, ≈78 W Last [^ser9sth] |
| **Intel Arc 140V / 140T / B390** (258V, 255H, Panther Lake) | NUC 15 Pro (255H) ≈1.360 $ [^nuc15] | 7B Q4_0: 140V pp 536–667, tg 24; B390 pp 652, tg 19 [^arc]; Ableitung für 12B: pp ≈250–350, tg ≈11–13 [S] | **2,2–3,4 s** (140T mit DDR5-SODIMM eher am oberen Ende) | 30–50 s | ≈3–4,2 s | SYCL und Vulkan; Lunar-Lake-Vulkan mit Gerätefehlern, FA bremst bei 8k stark (−78 %) [^arc]; Ollama nur über Vulkan | PyTorch-XPU offiziell für Lunar/Arrow/Panther Lake [^xpu]; keine TTS-Messung | NUC 15 Pro bis 66 W, ≈45 dB unter Last [^nuc15t] |
| **Strix Halo** Max 385 (8050S) / 395 (8060S) | Framework Desktop 385 / 32 GB ab 1.269 $ als Bausatz [^fw]; EVO-X2 395 / 64 GB ≈2.000 $ [^evo]; erster EU-Vorverkauf ≈1.900 € [^pcgh] | **Gemessen 8060S: pp512 741–1.121, tg 25,6–27,4; pp8192 968** [^sh1] [^sh2] | **1,0–1,4 s** | 9–13 s | **≈1,8–2,2 s** | Vulkan stabil; frühe HIP-Builds rechneten auf gfx1151 falsch [^sh2] | **ja, gemessen: qwen06 RTF 0,53–0,57, erster Ton ≈0,3 s** (mit torch.compile) [^tts] | ≈100 W beim TTS-Lauf [^tinyc]; Leerlauf nicht belegt |
| **NPU AMD XDNA2** (FastFlowLM, Ryzen AI 7 350) | in jedem HX 370/Strix-Box enthalten | Gemessen: gemma4 12B Prefill 298 bei 8k, Antwort 6,1 Tok/s [^flm] | 3,9–4,2 s | ≈28 s | > 4,5 s | **kein** Ollama/llama.cpp; FLM bzw. Lemonade unter Linux ab Kernel 7.0; Prompt-Cache nicht belegt [^flmgit] | nein | sparsam, aber nicht belegt |
| **NPU Intel** (Lunar/Arrow/Panther Lake) | wie Intel-Zeile | keine 12B-Messung; Standard-Promptgrenze 1.024 Tokens, über 7B kann der Speicher fehlen [^ovnpu] | nicht belastbar | nicht belastbar | – | llama.cpp-OpenVINO-Backend nur als Vorschau [^ovcpp]; kein Ollama | nein | – |
| Vergleich: **eGPU** über OCuLink, RTX 5060 Ti 16 GB | 769–949 € gebraucht (Mini-PC + Dock + Karte, siehe `KOMPAKT_MIT_GPU_2026-12-15.md`) | Gemma 12B pp 1.786, tg 38–46 [^kompakt] | ≈0,6–0,8 s | ≈5 s | ≈1,5–1,8 s | CUDA, stabil | ja | 22–30 W Leerlauf gesamt [S], offene Karte |
| Vergleich: Arc B580 (eGPU) | Karte ≈250–300 € [S] | Gemma 4 12B Q4_K_M: pp 1.320, tg 41 (SYCL) [^arc] | ≈0,7–0,9 s | ≈7 s | ≈1,6–1,9 s | SYCL; **OCuLink von Intel nicht unterstützt**, Erkennungsprobleme gemeldet [^b580] | XPU, ungemessen | – |

## 3. Geteilter Speicher bei 32 GB

- **[Q] Linux:** Den festen BIOS-Anteil klein halten (etwa 0,5 GB). Die iGPU holt sich ihren Speicher dynamisch über GTT. Standard sind etwa 50 % des RAM, bei 32 GB also rund 16 GB. Mit `amd-ttm --set <GB>` bzw. `ttm.pages_limit` lässt sich das anheben [^ttm] [^fwgtt].
- **[S] Für Homi reicht das:** gemma4:12b mit 2-GB-Prompt-Cache belegt etwa 11,5 GB, qwen06 etwa 4,3 GB, zusammen ≈16 GB. Das liegt genau an der Standardgrenze, deshalb die GTT-Grenze auf etwa 20 GB setzen. Der Gesamtbedarf aus #72 bleibt gleich (≈19 GB Homi, 22–23 GB mit HA). Der Speicher wird nur anders gezählt, nicht doppelt belegt.
- **[Q] Windows** (Variable Graphics Memory, ab Ryzen AI 300): Der Speicher wird fest zugeteilt, bei 32 GB in der Stufe „mittel“ 8 GB. Danach ist ein Neustart nötig. Das ist für Homi zu starr [^vgm].
- **[Q] Ollama** erkennt freien GTT-Speicher auf APUs teils falsch und kann dann Schichten auf die CPU legen [^olgpu] [^gtt]. **[S]** Darum bei der Messung prüfen, dass `/api/ps` 100 % GPU zeigt.
- **[S] Strix Halo mit 32 GB:** Es gilt dasselbe, nur die Bandbreite ist dreimal so hoch. Mit 64 GB (Max 395) bleibt Reserve für HA auf derselben Box.

## 4. Stabilität

- **AMD Vulkan (RADV)** ist auf 780M, 890M und 8060S in llama.cpp der übliche und schnellste Weg [^890b]. Ollama bringt Vulkan standardmäßig mit, warnt aber selbst, dass iGPUs instabil sein können [^olgpu].
- **AMD ROCm auf 780M:** In Berichten sind `HSA_OVERRIDE_GFX_VERSION=11.0.0` und `HSA_ENABLE_SDMA=0` nötig, es gibt GPU-Resets und Ring-Timeouts. Gemeldet sind außerdem ein Vulkan-Rückschritt bei pp (969 → 810) und Drosselung nach etwa 8 Minuten Dauerlast [^780]. ROCm 7.14 führt gfx1103, gfx1150 und gfx1151 inzwischen offiziell [^rocm]. Ob damit alle Probleme behoben sind, ist nicht belegt.
- **Intel:** Unter Windows gab es auf Lunar Lake `ErrorDeviceLost` und falsche Speicheranzeigen. Neuere Mesa-Versionen machen tg langsamer. Sind `i915` und `xe` gleichzeitig geladen, halbiert sich tg [^arc].
- **NPU:** Es gibt eigene Laufzeiten ohne Ollama-API. Für Homi müsste man den ganzen Weg von HA zur KI umbauen.

## 5. Stimme qwen06

- **[M]** Auf der CPU kommt der erste Ton nach 1,1–1,9 s, und die Wiedergabe stockt (#77, Prototypbericht). Ohne Beschleunigung ist qwen06 auf keiner der Boxen tragfähig.
- **[Q]** Strix Halo (8060S, ROCm) mit 0.6B, torch.compile, CUDA-Graphs und Stimmcache: RTF 0,53–0,57, erster Ton nach etwa 0,3 s [^tts]. Ohne diese Optimierungen lag das 1.7B-Modell bei RTF 2,25–3,0 [^tinyc].
- **[S]** Die 890M hat 16 statt 40 Recheneinheiten, die 780M 12. qwen06 dürfte dort langsamer als Echtzeit laufen. Außerdem teilen sich KI und Stimme dann dieselbe kleine iGPU. Das ist ungemessen und das größte Risiko der günstigen Box.
- **[Q]** PyTorch läuft offiziell auf AMD-iGPUs (ROCm 7.14, TheRock) [^rocm] [^therock] und auf Intel-iGPUs (XPU) [^xpu].

## 6. Messen vor dem Kauf

1. **Sofort und kostenlos: Community-Werte gezielt einholen.** Gesucht ist für jede Plattform derselbe Lauf:
   `llama-bench -m gemma-4-12b-it-Q4_K_M.gguf -p 512 -n 128 -d 0,8192 -fa 1` mit Vulkan. In den llama.cpp-Diskussionen [^vk] gibt es für 890M und 8060S schon solche Zeilen. Für die 780M fehlt eine saubere Gemma-12B-Messung, die lässt sich dort erfragen. Für qwen06 nach RTF auf 780M/890M fragen, z. B. beim Projekt aus [^tts].
2. **Kauf mit Rückgaberecht als Messgerät (Entscheidung des Nutzers).** Der Fernabsatz erlaubt 14 Tage Widerruf. Eine 780M- oder 890M-Box ist ohnehin die geplante Basis-Box. Damit lassen sich innerhalb der Frist messen:
   - `run_bench.py` mit 92 Befehlen und langem Prompt, Vulkan-Ollama,
   - kalter Prompt,
   - qwen06-RTF auf der iGPU (das Messskript `stimme/.../messen_box.ps1` ist in Arbeit, #77),
   - Leistungsaufnahme und Lärm.
   Fällt die iGPU-Stimme durch, Strix Halo genauso prüfen.
3. **Cloud oder Leihe:** Mietbare Strix-Halo- oder 780M-Instanzen gibt es bisher kaum. Ich habe keinen seriösen Anbieter gefunden, der kurzfristig verfügbar wäre. AMD bietet in seiner Entwickler-Cloud nur Instinct-Karten an. Das ist als Ersatz nicht geeignet.
4. **Abnahme wie gehabt:**
   - vom Sprechende bis zum ersten Ton Median, P90 und Anteil ≤ 2,5 s ausweisen,
   - dabei laufen Erkennung, KI und Stimme gleichzeitig, weil sie sich die Bandbreite teilen,
   - prüfen, dass `/api/ps` 100 % GPU zeigt,
   - einen Cache-Bruch absichtlich auslösen,
   - 48 h Dauerlauf auf Drosselung und Resets prüfen.

## 7. Empfehlung [S]

1. **Basis-Box (780M/890M), sofort und ohne Aufpreis:** Die KI läuft über Vulkan auf der iGPU. Zusammen mit dem Prompt-Cache von 2 GB und dem stabilen Prompt-Anfang (#78, Wächter-Änderung) liegen KI-Befehle bei etwa 3,5–4,5 s bis zum ersten Ton statt 8–12 s. Kalte Fälle dauern 35–50 s statt Minuten. Weiter gilt: Gerätebefehle zuerst lokal in HA erkennen und für KI-Befehle sofort eine kurze Bestätigung ausgeben. Die HX-370/470-Variante (890M, LPDDR5X) ist vorzuziehen, weil sie gemessen und etwas schneller ist.
2. **Wenn 2,5 s auch für KI-Befehle verbindlich sind oder qwen06 auf der iGPU durchfällt:** Strix Halo ist die einzige integrierte Lösung, die beides belegt schafft. Max 385 mit 32 GB liegt preislich nur wenig über den heute teuren 8845HS-Boxen. Max 395 mit 64 GB liegt bei etwa 2.000 $ und hält die Kaufgrenze für den RAM ein, ist aber deutlich teurer. Die Entscheidung über den Preis trifft der Nutzer.
3. **NPU nicht weiter verfolgen.** Intel-Arc-Boxen nur als Notlösung, wenn AMD ausfällt.
4. **eGPU** bleibt die schnellste und günstigste Tempolösung. Sie ist aber keine geschlossene Box und wurde bereits in `KOMPAKT_MIT_GPU_2026-12-15.md` bewertet.

## Grenzen

- Für die 780M, Intel-Arc mit 12B und alle Werte mit Cache-Treffer gibt es keine Fremdmessung mit gemma4:12b unter Ollama. Die Zahlen sind aus llama-bench übertragen. Ollama ist erfahrungsgemäß etwas langsamer.
- Prompt-Einlesen in kurzen Stücken (Cache-Treffer) wurde nirgends gemessen. Die angesetzten 60–100 % des pp-Werts sind geschätzt.
- Die Preise schwanken stark, viele stammen von einem Händler oder sind in US-Dollar angegeben.
- Phoronix-Seiten lieferten HTTP 403. Deren Angaben (Linux 7.4 mit 18–23 % mehr Tempo auf AMD-iGPUs) stammen nur aus Suchtreffern und sind nicht eingerechnet.

## Quellen

[^um890]: https://preisvergleich.heise.de/minisforum-um890-pro-a3808414.html
[^ser8]: https://geizhals.de/beelink-ser8-a3920822.html
[^ser10]: https://www.notebookcheck.com/Beelink-SER10-Mini-PC-huellt-Ryzen-AI-9-HX-470-in-buntes-Metallgehaeuse.1207721.0.html
[^ser9]: https://eu.bee-link.com/products/beelink-ser9-pro-amd-pro-ryzen-ai-9-hx-370-openclaw
[^ser9sth]: https://www.servethehome.com/beelink-ser9-amd-ryzen-ai-9-hx-370-mini-pc-review/4/
[^sth890]: https://www.servethehome.com/minisforum-um890-pro-review-re-architected-amd-ryzen-8945hs-mini-pc/4/
[^cb]: https://www.computerbase.de/artikel/pc-systeme/beelink-ser8-amd-ryzen-7-8845hs-test.88562/seite-2
[^nuc15]: https://www.starryhope.com/minipcs/models/asus-nuc-15-pro/
[^nuc15t]: https://basic-tutorials.com/reviews/pc-laptop-review/asus-nuc-15-pro-review/
[^fw]: https://frame.work/products/desktop-diy-amd-aimax300/comparison
[^evo]: https://spawningpoint.com/article/gmktec-evo-x2-review-2026
[^pcgh]: https://www.pcgameshardware.de/Gaming-PC-Hardware-217554/News/Ryzen-AI-Max-395-GMKtec-Evo-X2-1470060/
[^780]: https://github.com/ggml-org/llama.cpp/discussions/24222 und https://github.com/ggml-org/llama.cpp/discussions/32165
[^780g]: https://github.com/ggml-org/llama.cpp/discussions/27519
[^890]: https://raw.githubusercontent.com/aclater/rag/HEAD/docs/models.md
[^890b]: https://msf.github.io/blogpost/local-llm-performance-framework13.html und https://github.com/ggml-org/llama.cpp/discussions/15021
[^olwin]: https://administrator.de/tutorial/ollama-amd-radeon-890m-gpu-beschleunigung-ryzen-ai-678152.html
[^olgpu]: https://docs.ollama.com/gpu
[^arc]: https://github.com/ggml-org/llama.cpp/discussions/23313, https://github.com/ggml-org/llama.cpp/discussions/10879, https://github.com/ggml-org/llama.cpp/issues/18946, https://community.frame.work/t/sampling-of-token-speed-stock-ubuntu-26-10-7-3-kernel/85772
[^xpu]: https://docs.pytorch.org/docs/2.15/notes/get_start_xpu.html
[^sh1]: https://community.frame.work/t/amd-strix-halo-ryzen-ai-max-395-gpu-llm-performance-tests/72521 (Gemma 4 12B Q4_0, Vulkan)
[^sh2]: https://github.com/huppiflupp/strix-halo-llm-speeds
[^tts]: https://github.com/dingausmwald/Qwen3-TTS-Openai-Fastapi
[^tinyc]: https://tinycomputers.io/posts/the-real-cost-of-running-qwen-tts-locally-three-machines-compared.html
[^flm]: https://fastflowlm.com/docs/benchmarks/gemma4_results/
[^flmgit]: https://raw.githubusercontent.com/FastFlowLM/FastFlowLM/main/README.md und https://ryzenai.docs.amd.com/en/latest/llm/overview.html
[^ovnpu]: https://docs.openvino.ai/2026/openvino-workflow-generative/inference-with-genai/inference-with-genai-on-npu.html
[^ovcpp]: https://raw.githubusercontent.com/ggml-org/llama.cpp/HEAD/docs/backend/OPENVINO.md
[^kompakt]: `ha-llm-test/KOMPAKT_MIT_GPU_2026-12-15.md` (dort mit Quellen)
[^b580]: https://community.frame.work/t/7840hs-intel-arc-b580-compatibility/79911/12
[^rocm]: https://rocm.docs.amd.com/en/docs-7.14.0/about/release-notes.html
[^therock]: https://github.com/ROCm/TheRock/blob/main/SUPPORTED_GPUS.md
[^ttm]: https://rocm.docs.amd.com/en/develop/reference/system-optimization/rdna3-5.html
[^fwgtt]: https://community.frame.work/t/igpu-vram-how-much-can-be-assigned/73081/7
[^vgm]: https://www.amd.com/en/blogs/2025/faqs-amd-variable-graphics-memory-vram-ai-model-sizes-quantization-mcp-more.html
[^gtt]: https://github.com/ggml-org/llama.cpp/issues/18159
[^vk]: https://github.com/ggml-org/llama.cpp/discussions/10879
