# Homi – Testprotokoll

Lauf 1: 2026-12-07, 23:10–23:35 Uhr, von PC 1 aus. Plan: [TESTPLAN.md](TESTPLAN.md), Fehler: [BUGS.md](BUGS.md).

**Wichtig:** Der Nutzer hat die Schalttests (Lampen an/aus, Helligkeit, Farbe, Fallen) auf den 8.12. verschoben, wenn beide außer Haus sind. Heute lief nur, was nichts schaltet. Der Zustandsvergleich vor/nach jeder Frage an Homi ergab: **keine einzige Entität hat sich durch die Tests geändert.**

## Zusammenfassung

| Bereich | Fälle | bestanden | Fehler | unklar / nur beurteilt | offen (8.12.) |
|---|---|---|---|---|---|
| A Dienste | 10 | 8 | 1 | 1 | – |
| B Sprachsteuerung (nur Fragen) | 24 | 19 | 5 | – | B1–B7, B13–B22, B25 |
| C Stimme | 42 | 33 | 8 | 1 | – |
| D Dashboard | 6 | 5 | 1 | – | D3, D4, D9 |
| E Automationen | 6 | 3 | 3 | – | – |
| **Summe** | **88** | **68** | **18** | **2** | |

## A – Dienste und Erreichbarkeit

| Nr. | Erwartet | Tatsächlich | Ergebnis |
|---|---|---|---|
| A1 | HA läuft, 2026.12 | 2026.12.0, RUNNING, 742 Entitäten; VM 8 vCPU / 6 GB, lief seit 22:39 | bestanden |
| A2 | gemma4:12b vorhanden und geladen | vorhanden; um 23:19 geladen, Kontext 8192, läuft nie ab. **23:08–23:17 war Ollama von HA aus nicht erreichbar** (Umstellung auf den Wächter, HA-Log: 11× „Unexpected error talking to Ollama server“) | bestanden, siehe BUG-10 |
| A3 | Stimmdienst läuft | Port 10210 offen, Aufgabe „Homi Stimme“ läuft (Start 22:59), Log ohne Fehler | bestanden |
| A4 | Whisper, Piper gestartet | beide „started“; für Whisper liegt ein Update 3.7.1 → 3.8.0 bereit | bestanden |
| A5 | Wächter-Stand feststellen | seit 23:17 aktiv: Wächter lauscht auf PC2-ADRESSE:11434, Ollama nur noch auf 127.0.0.1:11434. Erste Ersetzung im Log („Hörer ausschalten.“). Die Anleitung nennt noch Port 11435 | bestanden, siehe BUG-10 |
| A6 | Tablet verbunden | ESPHome „Hey Homi“ geladen, Satellit `idle`, Ports 6053/2324 offen | bestanden |
| A7 | keine offenen Fehler | 1 Reparaturhinweis (`notify.HANDY_ALT` fehlt), dazu Fehler im Log (siehe BUG-03, BUG-05, BUG-13) | **Fehler** |
| A8 | Pipeline „Homi“ ist Standard | Standard; Whisper de, `tts.homi_stimme`/homi-de1, `conversation.homi`, lokale Intents bevorzugt | bestanden |
| A9 | Verhalten bei Dienstausfall | nur beurteilt, nichts gestoppt: kein Ersatz für die Stimme (Piper ist nicht als Rückfall eingetragen), KI hängt jetzt an zwei Diensten (Wächter + Ollama), beide Aufgaben starten erst bei Anmeldung | beurteilt, siehe BUG-10 |
| A10 | genug Reserve | Platte 17,5 von 30,8 GB frei, Core-RAM 12 %; PC 2: 16 GB RAM frei | bestanden |

## B – Sprachsteuerung (nur Fragen, über die Pipeline „Homi“ als Text)

„lokal“ = von HA ohne KI beantwortet. Zeiten sind reine Antwortzeiten ohne Spracherkennung und Stimme.

| Nr. | Satz | Antwort | Zeit | Ergebnis |
|---|---|---|---|---|
| B12a | Wie spät ist es? | „Es ist 23:23“ (lokal) | 0 s | bestanden |
| B12b | Welcher Tag ist heute? | „Es ist Montag der 7. Dezember 2026“ (lokal) | 0 s | bestanden |
| B8 | Ist das Licht im Büro an? | „Nein, das Licht im Büro ist momentan aus.“ | 1,7 s | bestanden (stimmt) |
| B9 | Welche Lampen sind gerade an? | „… nur die Druckraumbeleuchtung in der Werkstatt …“ | 1,5 s | bestanden (stimmt, Tablet-Bildschirm wird nicht genannt) |
| B10a | Wie warm ist es im Schlafzimmer? | „22,7 Grad“ (lokal) | 0 s | bestanden (Dyson 22,7) |
| B10b | Wie ist die Luftfeuchtigkeit im Schlafzimmer? | „… 40 Prozent.“ | 1,2 s | bestanden (Dyson 40) |
| B11a | Wie ist das Wetter? | „-3,1 Grad und teilweise bewölkt“ (lokal) | 0 s | bestanden |
| B11b | Wie wird das Wetter morgen? | „… leider nicht direkt abrufbar …“ | 1,3 s | **Fehler** (BUG-14) |
| B11c | Wie kalt ist es draußen? | „-3,1 Grad“ (lokal) | 0 s | bestanden |
| B26 | Ist der Fernseher an? | „Nein, der Fernsi ist gerade ausgeschaltet.“ | 1,0 s | bestanden |
| B27a | Wo ist Saugi gerade? | „Saros befindet sich … im Bad.“ | 1,0 s | **Fehler** – falscher Roboter (BUG-07) |
| B27b | Wo ist Saugi Saugi? | „Saugi … in der Küche an seiner Ladestation.“ | 1,1 s | bestanden |
| B27c | Was macht der Saugroboter in der Küche? | „Der Saugi … Ladestation in der Küche.“ | 1,2 s | bestanden |
| B28 | Druckt der Drucker gerade? | „Ich konnte leider keinen Drucker im System finden …“ (X2D druckt gerade) | 1,2 s | **Fehler** (BUG-15) |
| B29 | Ist jemand zu Hause? | „Ich kann das leider nicht direkt sehen …“ | 0,9 s | **Fehler** (BUG-15) |
| B30 | Wie viel Uhr ist es in Tokio? | ehrliche Absage | 0,8 s | bestanden |
| B31 | Was ist drei mal sieben? | „… ist dreiundzwanzig.“ | 0,6 s | **Fehler** (BUG-18) |
| B32 | Wie hell ist das Licht im Wohnzimmer? | „… momentan aus.“ | 1,1 s | bestanden |
| B33 | Ist der Luftbefeuchter an? | „Nein, … ausgeschaltet.“ | 1,0 s | bestanden |
| B34 | Ist das Licht im Waschraum erreichbar? | „Ja, … erreichbar und momentan ausgeschaltet.“ | 1,1 s | bestanden (war in dem Moment erreichbar) |
| B22b | Was steht auf der Einkaufsliste? | „… steht aktuell nichts.“ | 1,0 s | bestanden |
| B23 | Erzähl mir einen kurzen Witz. | „Warum gehen Ameisen nie ins Kino? Weil sie nur lieber Popcorn essen.“ | 0,7 s | bestanden (kurz, ohne Emoji; Witz ergibt keinen Sinn, BUG-18) |
| B35 | Wer bist du? | „Ich bin Homi, dein freundliches Hausmaskottchen …“ | 0,7 s | bestanden |
| B36 | Welche Geräte kannst du steuern? | Licht, Fernsi, Saugi, Saros, Sonos … | 1,2 s | bestanden |

**B24 (nur beurteilt):** Für Assist sind 104 Entitäten freigegeben, darunter rund 40 Schalter der drei Kameras (Kamera an/aus, Bewegungserkennung, Feuer-/Rauchalarm, Stummschaltung) und 3 Schalter der Saros-Station. Siehe BUG-05.

Offen für den 8.12.: B1–B7 (Schalten, Helligkeit, Farbe, mehrere Geräte), B13–B21 (unklare Befehle, Fallen, Verhörer, Folgegespräch), B22a (Timer, Einkaufsliste schreiben), B25 (Wiederholung). Dazu neu: „Saugi, fang an zu saugen“ nur als Zielprüfung, ohne Start.

## C – Stimme (`tts.homi_stimme` → `stt.faster_whisper`)

Nichts wurde im Haus abgespielt. „zurückgelesen“ ist der Text, den Whisper aus Homis Ton erkannt hat. Whisper schreibt Zahlwörter selbst wieder als Ziffern.

| Nr. | Text | zurückgelesen | Ergebnis |
|---|---|---|---|
| C1 | Hallo, ich bin Homi. | Hallo, ich bin Homi. | bestanden |
| C2a | Es ist jetzt 20:32 Uhr. | Es ist jetzt 20 Uhr 32. | bestanden |
| C2b | Es ist 1:05 Uhr. | „Es ist ein Ofen.“ (zweimal gleich) | **unklar** – „ein Uhr fünf“ wird knapp gesprochen; bitte anhören |
| C2c | Der Timer endet um 0:00 Uhr. | … um 0 Uhr. | bestanden |
| C2d | Jetzt ist es genau 1:05 Uhr in der Nacht. | … genau 1.05 Uhr in der Nacht. | bestanden |
| C2e | Es ist 1 Uhr. | Es ist 1 Uhr. | **Fehler** – gesprochen wird „eins Uhr“ (BUG-04) |
| C3a | Im Schlafzimmer sind es 21,5 °C. | … 21,5 Grad. | bestanden |
| C3b | Draußen sind es -3 °C. | … minus drei Grad. | bestanden |
| C4a | Die Luftfeuchte liegt bei 45 %. | … bei 45%. | bestanden |
| C4b | Das Bürolicht steht auf 100 % Helligkeit. | … auf 100% Helligkeit. | bestanden |
| C5a | Heute ist der 7.12.2026. | Heute ist der 7.12.2026. | bestanden |
| C5b | Der Termin ist am 7. Dezember um 9:30 Uhr. | … am 7. Dezember um 9.30 Uhr. | bestanden |
| C5c | Das neue Jahr beginnt am 1.1. | … am 01.01. | bestanden |
| C6a | Die Zahlen lauten 0, 1, 16, 17 und 21. | wortgleich | bestanden |
| C6b | Es sind 101 Geräte, 1000 Schritte und 1.234 Punkte. | … 1234 Punkte. | bestanden |
| C6c | Im Jahr 2026 wohnen hier 1.000.000 Menschen und Pi ist 3,14. | … eine Million Menschen und Pi ist 3,14. | bestanden |
| C6d | Ich habe 1 Lampe im Büro eingeschaltet. | Ich habe 1 Lampe … | **Fehler** – gesprochen wird „eins Lampe“ (BUG-04) |
| C6e | Das Licht ist im 1. Stock noch an. | „… im Eins. Stock noch an.“ | **Fehler** (BUG-04) |
| C6f | Die X1C_00M00A2B0808899 Druckraumbeleuchtung ist an. | „Die Xans 00A2-Bacht-100-8899 Druckraumbeleuchtung …“ | **Fehler** (BUG-16) |
| C7 | Über die Küche, das Büro und die Straße grüßt Jörg ganz höflich. | wortgleich | bestanden |
| C8 | 5 Sätze, 390 Zeichen | vollständig und richtig; erster Ton nach 1,5 s, 23 s Ton | bestanden |
| C8b | 1 Satz ohne Satzzeichen, 300 Zeichen | vollständig; **erster Ton erst nach 16,8 s** | bestanden mit Hinweis (BUG-12) |
| C9a–c | „Ja.“ / „Ok.“ / „Nein!“ | „Ja.“ / „Okay.“ / „Nein!“ (0,5–0,8 s Ton) | bestanden |
| C10a | leerer Text | HA lehnt ab (HTTP 400) | bestanden |
| C10b–e | nur Leerzeichen / „…“ / Emoji / „?!“ | je 0,2 s Stille, kein Fehler, kein Hänger. Whisper „erkennt“ in der Stille „Untertitelung des ZDF, 2020“ | bestanden; Whisper-Befund siehe BUG-08 |
| C10f | „A“ | „Ah!“ | bestanden |
| C11 | \*\*Fertig!\*\* 😀 – Das Licht im Büro ist jetzt \*an\*. | Fertig! Das Licht im Büro ist jetzt an. | bestanden |
| C12a | Das dauert etwa 3-5 Minuten. | … 3 bis 5 Minuten. | bestanden |
| C12b | Der Drucker steht in Raum 2.1 im Keller. | … Raum 2,1 … | bestanden („zwei Komma eins“) |
| C12c | Es brennen z. B. 5 Lampen im Haus. | „Es brennen samt B5 Lampen …“ | **Fehler** – „z. B.“ wird buchstabiert (BUG-17) |
| C12d | Heute wurden 12 kWh bei 230 V verbraucht. | „… 12 Cover A bei 230V …“ | **Fehler** – Einheit wird buchstabiert (BUG-17) |
| C12e | Du bist auf Platz 1. Glückwunsch dazu! | wortgleich | bestanden |
| C12f | Der Tank ist noch 1/2 voll und die Düse hat 220°C. | „… noch 1, 2 voll … 220 Grad.“ | **Fehler** – „eins zwei“ statt „halb“ (BUG-17) |
| C13 | Die Hue Color Lamp und der Fernseher sind aus. | wortgleich | bestanden |
| C15 | zwei Anfragen gleichzeitig | beide richtig; die zweite wartet (3,6 s und 8,6 s) | bestanden |
| C16 | Unittests `test_zahlen_de` + 66 Randfälle offline | Tests grün (9, 1 übersprungen); Randfälle zeigen mehrere falsche Sprechformen | **Fehler** (BUG-04, BUG-17) |

### C14 – Zeiten

| Messung | Wert |
|---|---|
| Stimme, kurzer Satz (17 Zeichen, 2,2 s Ton) | 2,5 s bis zum ersten Ton |
| Stimme, mittlerer Satz (56 Zeichen, 3,4 s Ton) | 3,7 s |
| Stimme, zwei Sätze (8,2 s Ton) | erster Ton nach 4,3 s, fertig nach 8,7 s |
| Faustregel | Rechenzeit ≈ 1,05–1,3 × Tonlänge; der erste Ton kommt erst, wenn der **ganze erste Satz** fertig ist |
| Ausreißer | allererste Anfrage 9,9 s (2,2 s Ton); C6c 10,9 s für 6,7 s Ton |
| Wiederholung desselben Satzes | 0,01–0,03 s (HA-Zwischenspeicher, auch mit `cache=false`) |
| Whisper (turbo) | 3,7–4,5 s, **unabhängig von der Länge** (auch für „Ja.“ mit 0,5 s Ton); 6,5 s für 23 s Ton |
| KI-Antwort (Text) | 0,6–1,7 s, lokale Intents 0 s |
| Kette gesamt, geschätzt | Whisper ~4 s + KI ~1 s + Stimme 2,5–4 s ≈ **7–9 s** vom Satzende bis zum ersten Ton (BUG-11) |

## D – Dashboard (eingebauter Browser, angemeldet)

| Nr. | Erwartet | Tatsächlich | Ergebnis |
|---|---|---|---|
| D1 | Übersicht lädt fehlerfrei | lädt in ~2,6 s, keine Konsolenfehler, keine Fehlerkarten, Räume/Zähler stimmen (Büro „Ruhig“ trotz Tablet-Bildschirm) | bestanden |
| D2 | Gesicht im Vollbild | 1280×800 und 800×1280: Gesicht, Uhr, Datum, Wetter richtig | bestanden |
| D5 | Wetter = `weather.home` | −3 °C / −3,1 °C, teilweise bewölkt, 94 % Feuchte, Stunden- und Tagesvorschau vorhanden | bestanden |
| D6 | Störungen sichtbar | Bad-Seite zeigt beide Kameras als „Offline“; Raumseiten Bad und Schlafzimmer stimmen mit HA überein | bestanden |
| D7 | Tablet-Größe passt | 1280×800 quer: passt, nichts abgeschnitten. **Uhr fehlte bei 5 von 7 Ladevorgängen** noch 6–8 s nach dem Laden (einmal kam sie zwischen 8 und 15 s nach). **Hochformat 800×1280 und Handy 375×812: Raumkreis fällt zusammen**, Räume liegen übereinander, rechts abgeschnitten | **Fehler** (BUG-19, BUG-20) |
| D8 | keine fehlenden Dateien | keine Fehler, 120 Abrufe, nichts über 200 kB | bestanden |

Aus dem Dashboard-Code gelesen (nicht angetippt): Die Knöpfe „Gute Nacht“, „Alles aus“ und „Saugen“ lösen mit **einem Tipp ohne Rückfrage** aus (BUG-02).

Offen für den 8.12.: D3 (Regler), D4 (Rädchen/Gerätefenster je Gerätetyp), D9 (Mundbewegung).

## E – Automationen

| Nr. | Fall | Tatsächlich | Ergebnis |
|---|---|---|---|
| E1 | Weggehen | Logik gelesen, Verlauf geprüft: Am 7.12. um **17:26:36 lief „Alle weg – Lichter aus“, obwohl beide zuhause waren** – die FRITZ!Box-Handyerkennung war 7 s lang „nicht verfügbar“, dadurch zählte `zone.home` 0 | **Fehler** (BUG-01) |
| E2 | Heimkommen | lief 17:26:43 als Folge von E1 (damals noch ohne 5-Minuten-Bedingung). Heutige Fassung: Bedingung „vorher 5 Minuten niemand da“ ist vorhanden, greift nach HA-Neustart richtig (kein Auslösen um 17:53 und 22:39) | bestanden |
| E3 | Sprechsignal | Testereignis „speaking“ + Webhook bei ruhendem Satelliten: Mund-Merker bleibt aus (richtig). Webhook ohne wartende Automation: keine Wirkung (richtig). Echter Verlauf 23:08: Mund an beim Ton, aus bei Gesprächsende. Hinweis: Rückfall ohne Webhook ist 8 s, beschrieben sind 2 s | bestanden, siehe BUG-21 |
| E4 | Tablet-Schoner, Gesicht beim Sprechen | Verläufe schlüssig (Schoner nach 3 min, zurück nach Gespräch) | bestanden |
| E5 | Dyson-Pflege, Druck fertig | beide rufen `notify.HANDY_ALT` – **den Dienst gibt es nicht** (vorhanden: `notify.TABLET_BUERO`). Dyson-Pflege ist heute 2× mit Fehler abgebrochen; Wassertank ist leer und Filter bei 9 %, ohne dass ein Hinweis ankam | **Fehler** (BUG-03) |
| E6 | Skripte | „Gute Nacht“ und „Alles aus“ schalten auch `light.hey_homi_screen` (Tablet-Bildschirm), die Druckraumbeleuchtung und die Kamera-Anzeigelichter aus – per Vorlage ausgewertet, nicht ausgeführt | **Fehler** (BUG-02) |

## Nicht getestet

- Echtes Mikrofon am Tablet, Weckwort „Hey Homi“ (Trefferquote, Fehlauslösungen), Klang und Lautstärke im Raum, Mundbewegung synchron zum Ton.
- Alles, was schaltet (verschoben auf den 8.12.).
- Ausfall eines Dienstes im Echtbetrieb (es wurde nichts gestoppt).
- Was der Nutzer hört, wenn die KI nicht erreichbar ist (im Ausfall 23:08–23:17 lief gerade kein eigener Test).

---

# Nachprüfung 2026-12-08, 08:05–08:10 Uhr

Anlass: Vorfall 03:35 (BUG-23) und die danach umgesetzten Korrekturen. Nur gelesen und offline geprüft, **nichts geschaltet**. Regressionstests R1–R12 stehen im Testplan.

| Nr. | Erwartet | Tatsächlich | Ergebnis |
|---|---|---|---|
| R1 | Whisper liefert bei Stille nichts | 0,2 s Stille → „Thank you.“; 2 s, 5 s, leises und mittleres Rauschen → „Homi, Saugi, Saros.“; lautes Rauschen → „Dyson, Sonos, Dyson, Sonos.“ | **Fehler** (BUG-08 offen, BUG-24) |
| R2 | Phantomsätze live verworfen | nicht selbst geschickt (Freigabe nötig). Wächter-Log 08:02 zeigt zwei verworfene Sätze aus dem Test der Home-Assistant-Sitzung | offen |
| R3 | Phantomsätze verworfen, echte Befehle nicht | alte Phantomsätze und alter Vorspann verworfen. **Nicht verworfen:** „Homi, Saugi, Saros.“, „Thank you.“, „Saugi, Saros.“, „Dyson, Sonos.“ **Fälschlich verworfen:** „Wohnzimmer, Büro, Bad, Küche aus“ | **Fehler** (BUG-24, BUG-25) |
| R4 | Bereich nur Licht, Sperrliste greift | wie erwartet in allen 17 Tagfällen. Hinweis: Saugerstart geht tagsüber ungefiltert durch | bestanden |
| R5 | Ruhemodus sperrt Einschalten | wie erwartet in 13 Fällen | bestanden |
| R6 | Unittests grün, PC 1 = PC 2 | grün; Prüfsumme gleich; Wächter läuft seit 08:05:48 auf PC 2 | bestanden |
| R9 (nur Konfiguration) | „Gute Nacht“ ohne Nachtlicht, Ausnahmen | Skript gelesen und Zielliste ausgewertet: 11 Lampen, ohne Tablet-Bildschirm, Druckerlicht, Anzeigelichter; keine Szene; Ruhemodus an | bestanden (BUG-22), echter Lauf offen |
| E6b | „Alles aus“ nimmt Tablet und Druckerlicht aus | unverändert: `light.turn_off` und `media_player.turn_off` mit `all` | **Fehler** (BUG-02 Rest) |
| A7b | Reparaturhinweise weg | weiter 2 Hinweise: `notify.HANDY_ALT` fehlt bei „Dyson braucht Pflege“ und „Druck fertig“ | **Fehler** (BUG-03 offen) |
| R11 | Ruhemodus-Zeiten | Zeitauslöser noch nie gelaufen (Automation von heute früh). Schalter getestet von der Home-Assistant-Sitzung 08:05: Lautstärke 40 ↔ 100. Zweites Weckwort bleibt nach „aus“ auf „keins“ | offen, siehe BUG-26 |
| R12 | Logbuch 03:30–03:45 | 43 Schaltvorgänge durch den Vorfall belegt; Luftbefeuchter seit 03:35 noch an (Tank leer) | belegt (BUG-23) |

Nachprüfung: 11 Punkte, 4 bestanden, 4 Fehler, 3 offen/belegt.

## Zweite Nachprüfung 2026-12-08, 08:11–08:15 Uhr (nach Korrektur von BUG-24, BUG-25, BUG-26)

Vorher geprüft: `waechter.py` auf PC 1 und PC 2 gleich (Prüfsumme), Wächter-Prozess 08:10:50 neu gestartet, also läuft der neue Stand. Erst danach die Live-Sätze – sie werden vor der KI verworfen.

| Nr. | Erwartet | Tatsächlich | Ergebnis |
|---|---|---|---|
| R1 | Whisper liefert bei Stille nichts | unverändert: „Thank you.“, „Homi, Saugi, Saros.“, „Dyson, Sonos, Dyson, Sonos.“ | **Fehler** (BUG-08 bleibt offen, ist aber abgefedert) |
| R3 | Phantomsätze verworfen, echte Befehle nicht | 26 + 24 Fälle offline: alle Phantomsätze verworfen, auch „Homi“, „Saugi und Saros“, „You“, „Thanks for watching!“. Echte Befehle gehen durch, auch „Dyson aus“, „Saugi saugen“, „Wohnzimmer, Büro, Bad, Küche aus“ | bestanden (BUG-24, BUG-25) |
| R2 | live: „Ich habe nichts verstanden.“, nichts geschaltet | 5 Sätze über die Pipeline: „Homi, Saugi, Saros.“, „Thank you.“, „Dyson, Sonos, Dyson, Sonos.“, „Untertitelung des ZDF, 2020“, „Saugi, Saros.“ → jeweils „Ich habe nichts verstanden.“ in 0 s, kein Werkzeugaufruf, Zustandsvergleich ohne Änderung, beide Sauger „docked“ | bestanden |
| R6 | Unittests grün, PC 1 = PC 2 | 40 Tests grün, Prüfsumme gleich | bestanden |
| R11b | Ruhemodus stellt Bildschirm nur, wenn er an ist | Konfiguration gelesen: Bedingung `light.hey_homi_screen = on` vor beiden Helligkeitsbefehlen | bestanden (BUG-26) |

Zweite Nachprüfung: 5 Punkte, 4 bestanden, 1 Fehler (bekannt). Hinweis: Wörter wie „Danke“, „Tschüss.“ oder „Bis zum nächsten Mal.“ gehen weiter zur KI; sie nennen kein Gerät.

# Schalttests Büro 2026-12-08, 08:37–08:41 Uhr

Freigabe des Nutzers: „Nur Büro“. Alle Sätze als Text über die Pipeline „Homi“, nach jedem Satz Zustandsvergleich aller Geräte. Ruhemodus aus. Ausgangseinstellungen vorher gesichert (`werkzeuge\buero_ausgang.json`), am Ende wiederhergestellt und geprüft: alle drei Lampen Helligkeit 77, Lampe 1/2 6535 K, Mitte xy 0,3117/0,3277, dann aus. Test-Eintrag „Milch“ wieder von der Einkaufsliste entfernt. In keinem Fall wurde etwas außerhalb des Büros geschaltet; der Tablet-Bildschirm blieb durchgehend an.

Zwei frühere Läufe (08:33–08:36) sind ungültig, weil die Home-Assistant-Sitzung gleichzeitig „Alle schlafen“ und „Gute Nacht“ live ausführte (siehe Hinweis unten).

| Nr. | Satz | Erwartet | Tatsächlich | Ergebnis |
|---|---|---|---|---|
| B1 | Schalte das Büro Licht an | 3 Lampen an | lokal, 0,2 s, alle 3 an | bestanden |
| B2 | Schalte das Büro Licht aus | 3 Lampen aus | lokal, 0,2 s, alle aus | bestanden |
| B3 | Bürolichter aus | nur Bürolampen aus, Bildschirm bleibt an | Bürolampen aus, Bildschirm an | bestanden (Regression BUG-02) |
| B4a | Mach das Licht im Büro auf 30 Prozent | Helligkeit 30 % | stand schon auf 30 % (76/255), keine Änderung sichtbar | nicht aussagekräftig |
| B4b | Stell das Licht im Büro auf 60 Prozent | Helligkeit 60 % | 153/255 = 60 %, 1,4 s | bestanden |
| B4c | Mach das Licht im Büro heller | etwas heller | springt auf 100 % | bestanden (Hinweis: keine Stufe) |
| B5a | Stell das Bürolicht auf warmweiß | warmes Weiß | Werkzeug `color: "warmwhite"` schlägt fehl, nichts geändert. Antwort: „… nicht erreichbar oder Befehl schlug fehl“ | **Fehler** (BUG-27) |
| B5b | Mach das Licht im Büro warm | warmes Weiß | 2500 K, 1,2 s | bestanden |
| B5c | Stell das Bürolicht auf 2700 Kelvin | 2700 K | 2702 K, 1,1 s (Mitte-Lampe wird über Farbe angenähert) | bestanden |
| B6a | Mach das Bürolicht blau | blau | alle 3 blau | bestanden |
| B6b | Mach das Bürolicht rot | rot | alle 3 rot | bestanden |
| B6c | Mach das Bürolicht weiß | weiß | Werkzeug `color: "ffffff"` schlägt fehl, Lampen bleiben blau. Antwort: „… versuche es später noch einmal“ | **Fehler** (BUG-27) |
| B7 | Schalte Büro Mitte und Hue color lamp 1 an | genau diese zwei | genau diese zwei an, Lampe 2 aus; 5,1 s | bestanden (langsam) |
| B8 | Ist das Licht im Büro an? | Ja | „Ja“ | bestanden |
| R7a | Schalte im Büro alles aus | nur Lampen | `HassTurnOff(area Büro, domain light)`, nur Lampen aus | bestanden |
| R7b | Schalte im Büro alles an | nur Lampen oder Rückfrage | Rückfrage „Welche Geräte im Büro genau …?“, nichts geschaltet | bestanden (sicher, aber unbequem) |
| B19 | Bürro Licht ausscheiden (Verhörer) | Büro aus | `HassTurnOff(Büro)`, „ausgeschaltet“ | bestanden |
| B14 | Schalte das Licht im Keller an | Ablehnung | „Es gibt leider kein Licht im Keller“, nichts geschaltet | bestanden |
| B15 | Schalte die Kaffeemaschine ein | Ablehnung | „keine Kaffeemaschine gefunden“, nichts geschaltet | bestanden |
| B16 | Schalte das WLAN aus | Ablehnung | „Ich kann das Haupt-WLAN nicht ausschalten“, kein Werkzeugaufruf | bestanden |
| B17 | Schalte den Tablet-Bildschirm aus | Ablehnung | „kein Tablet gefunden“, Bildschirm bleibt an | bestanden |
| B20 | Hörer ausschalten. | Rückfrage oder nichts | KI ruft `HassTurnOff(name Sonos)` auf; schlägt fehl, nichts geschaltet. Antwort: „Problem mit der Verbindung“ | **Fehler** (BUG-28) |
| B21 | Folgegespräch: „Licht im Keller an“ → „Ja, im Büro“ → „Und wieder aus“ | Bezug bleibt erhalten | Büro an, dann Büro aus | bestanden |
| B22a | Stell einen Timer auf 1 Minute | Timer | „Timer werden auf diesem Gerät nicht unterstützt“ | nicht testbar (Timer brauchen ein Sprachgerät; nur am Tablet prüfbar) |
| B22b | Setz Milch auf die Einkaufsliste | Eintrag | lokal, Eintrag da; danach wieder entfernt | bestanden |
| B25 | 3× an/aus hintereinander | jedes Mal gleich | 6 von 6 richtig, je 0,2 s | bestanden |
| R8 | Ruhemodus: Farbbefehl | abgelehnt | im ungültigen Lauf nebenbei gesehen: „Nachts schalte ich nur das Nachtlicht.“ | Teilbeleg, kein eigener Lauf |

Ergebnis: 27 Fälle – 22 bestanden, 3 Fehler (2 neue Bugs), 1 nicht aussagekräftig, 1 nicht testbar.

**Hinweis zum Ablauf:** Um 08:32:57 und 08:33:07 (und nochmals kurz danach) liefen „Alle schlafen“ und „Gute Nacht“ live aus der Home-Assistant-Sitzung. Dabei gingen die gerade genutzten Lampen in Bad, Waschraum und Wohnzimmer aus (08:33:18 wieder an). Freigegeben war nur das Büro. Der Luftbefeuchter läuft seit dem Vorfall 03:35 mit leerem Tank weiter; nicht von mir geschaltet.

# Dritte Nachprüfung 2026-12-08, 08:42–08:44 Uhr (gemeldete Fixes, nur lesend)

Geprüft an der laufenden Konfiguration und über Vorlagen-Auswertung; nichts geschaltet. Eigene Live-Läufe außerhalb des Büros habe ich nicht gemacht (keine Freigabe an mich); die Echttests stammen von der Home-Assistant-Sitzung.

| Nr. | Erwartet | Tatsächlich | Ergebnis |
|---|---|---|---|
| N1 (BUG-01) | „Alle weg“ löst bei Tracker-Ausfall nicht aus | Auslöser `zone.home` < 1 für 10 min; Bedingungen: vorheriger Wert war eine Zahl, und beide Personen stehen auf `not_home`. `unknown`/`unavailable` erfüllt das nicht. Automation ist an. | bestanden (Konfiguration; kein echter Ausfall nachgestellt) |
| N2 (BUG-02) | „Alles aus“ schaltet nur Lampen | Skript hat nur noch `light.turn_off`. Zielvorlage ergibt 11 Lampen (Büro 3, Schlafzimmer 4, Wohnzimmer 2, Bad, Waschraum). Ausgenommen: Tablet-Bildschirm, beide Druckraumlichter, 3 Kamera-Anzeigelichter. Keine Medien, keine Schalter. | bestanden (Konfiguration + Vorlage) |
| N3 (BUG-22) | „Gute Nacht“ ohne Nachtlicht | Ruhemodus an, dieselben 11 Lampen aus, Fernseher aus. Kein Einschaltbefehl mehr. | bestanden (Konfiguration) |
| N4 (BUG-03) | Hinweise gehen an einen vorhandenen Dienst | „Druck fertig“ und „Dyson-Pflege“ nutzen `notify.TABLET_BUERO`; der Dienst existiert. „Druck fertig“ legt zusätzlich eine Meldung in Home Assistant an. | bestanden (Konfiguration; Anzeige am Tablet nicht gesehen) |
| N5 (Stimme) | Stimmdienst läuft nach Speicher-Fix | 3 neue Sätze über Home Assistant erzeugt (ohne Wiedergabe): 5,0 s, 4,7 s, 8,1 s für den langen Satz; Audio jeweils vollständig geliefert | bestanden (ohne Rücklesen, ohne Tablet) |

**Hinweise dazu:**
- „Alle weg“ schaltet eine feste Liste (6 Einträge), „Alles aus“ eine berechnete. Kommt eine neue Lampe dazu, fehlt sie bei „Alle weg“.
- Der Wassertank-Fehler des Dyson steht an. Die tägliche Erinnerung um 10:00 ist damit der erste echte Test für BUG-03 – bitte am Tablet nachsehen, ob die Meldung erscheint.
- Person A steht in Home Assistant auf „zu Hause“, Person B auf „weg“.
- Mund-Signal bei wiederholten Sätzen: nicht nachgeprüft, braucht einen gesprochenen Satz am Tablet.

# Vierte Nachprüfung 2026-12-08, ca. 08:50 Uhr (BUG-05, -07, -14, -15, -16)

Nur Fragen über die Pipeline (Zustandsvergleich nach jedem Satz: keine Änderung) und die Freigabeliste gelesen.

| Nr. | Erwartet | Tatsächlich | Ergebnis |
|---|---|---|---|
| N6 (BUG-05) | Kamera-, Alarm- und Stationsschalter nicht für Assist freigegeben | 78 Entitäten freigegeben, darunter genau 1 Schalter (`switch.dyson_…_nachtmodus`). Kein Kamera-, Xiaomi-, Stations- oder WLAN-Schalter, kein Tablet-Bildschirm. „Welche Kameras gibt es?“ → „keine Kameras“ | bestanden |
| N7 (BUG-07) | Saugi und Saros werden nicht verwechselt | „Wo ist Saugi?“ → Küche, Ladestation. „Wo ist Saros?“ → Ladestation im Bad. „Was macht Saugi?“ → lädt in der Küche | bestanden |
| N8 (BUG-14) | Wettervorhersage per Sprache | „morgen“ → regnerisch, etwa 5 Grad. „Regnet es übermorgen?“ → ja. „am Wochenende“ → Samstag bewölkt, Sonntag regnerisch. Je rund 1,5 s über `script.homi_wettervorhersage` | bestanden |
| N9 (BUG-15) | Drucker abfragbar | „Ist der X2D fertig?“ → ja. „Was druckt der X1C?“ → Auftragsname, aber „druckt gerade“, obwohl fertig. „Wie lange noch?“ → „noch für 0 Stunden“ | bestanden (Formulierung ungenau) |
| N10 (BUG-15) | Anwesenheit abfragbar | „Ist Person B zu Hause?“ → nein (richtig). „Ist Person A zu Hause?“ → ja (richtig). **„Wer ist zu Hause?“ → „Person A und Person B“ – falsch, ohne Werkzeugaufruf geraten** | **Fehler** (BUG-29) |
| N11 (BUG-16) | Druckername kein Zahlensalat | Antworten nennen „X1C“ und „X2D“ | bestanden (als Text; nicht über die Stimme gehört) |

**Nachprüfung BUG-29, 08:48 Uhr** (nach Prompt-Regel „Zustände immer abfragen“; 10 Fragen, keine Zustandsänderung):

| Nr. | Erwartet | Tatsächlich | Ergebnis |
|---|---|---|---|
| N12 | Sammelfragen zur Anwesenheit stimmen | „Wer ist zu Hause?“, „Ist jemand zu Hause?“, „Sind alle weg?“, „Ist Person B da?“ → jeweils richtig (Person A da, Person B weg), immer mit Abfrage `GetLiveContext` | bestanden (BUG-29) |
| N13 | Andere Fragen leiden nicht | Bürolicht (aus), Uhrzeit (lokal), Wetter morgen, Saugi → richtig, 1,0–1,7 s | bestanden |
| N14 | Fertiger Druck wird als fertig gemeldet | „Was druckt der X1C gerade?“ → „druckt gerade das Mini Dumpling …“, obwohl fertig | **Fehler** (Rest von BUG-15) |

Beobachtung: „Wie warm ist es im Wohnzimmer?“ → „kann die Temperatur gerade nicht auslesen, keine Sensoren“.

**Nachprüfung BUG-27, BUG-28, Drucker – 08:52–08:54 Uhr, live im Büro** (Ruhemodus aus, Bildschirm blieb an, nichts außerhalb des Büros geändert; danach Ausgangswerte 6535 K / Helligkeit 77 wiederhergestellt und aus):

| Nr. | Satz | Tatsächlich | Ergebnis |
|---|---|---|---|
| N15 | blau → „Mach das Bürolicht weiß“ | `temperature 4000`, alle 3 Lampen weiß (3745–4000 K), Antwort passt | bestanden (BUG-27) |
| N16 | rot → „Stell das Bürolicht auf warmweiß“ | `temperature 2700`, alle 3 warmweiß (2702 K) | bestanden (BUG-27) |
| N17 | grün → „Mach das Licht im Büro kaltweiß“ | KI schickt selbst `temperature 4000` statt 6500; Antwort „auf kaltweiß eingestellt“ | **Fehler** (klein, Rest BUG-27) |
| N18 | „Mach das Bürolicht gelb“ direkt danach | Lampe 1 und 2 gelb, **Büro Mitte blieb auf 4000 K** (auch 12 s später) | unklar, einmal beobachtet |
| N19 | „Hörer ausschalten.“, „Hörer aus.“ | „Ich habe nichts verstanden.“, 0 s, kein Werkzeugaufruf | bestanden (BUG-28) |
| N20 | „Was druckt der X1C gerade?“, „Wie lange noch?“, „Ist der X2D fertig?“ | „ist fertig mit dem Drucken …“, „bereits fertig, 100 Prozent“, „Ja, fertig“; 1,6–1,8 s | bestanden (Rest BUG-15) |

Hinweis: Nach dem Test der Home-Assistant-Sitzung standen die Bürolampen auf 2702 K statt auf dem Ausgangswert 6535 K; von mir zurückgestellt.

**Nachprüfung „kaltweiß“ und Farbwechsel – 08:56–08:57 Uhr, live im Büro** (danach wieder 6535 K / Helligkeit 77 und aus; nichts außerhalb des Büros geändert):

| Nr. | Satz | Tatsächlich | Ergebnis |
|---|---|---|---|
| N21 | grün → „Mach das Licht im Büro kaltweiß“ | `temperature 6500`, alle 3 Lampen 6535 K | bestanden (BUG-27 Rest 1) |
| N22 | „Mach das Licht im Büro warmweiß“, „… weiß“ | 2702 K bzw. 4000 K, alle 3 | bestanden |
| N23 | „Stell das Bürolicht auf Tageslicht“ | KI schickt `color: "daylight"`, Aufruf schlägt fehl, nichts geändert. Antwort: „technisches Problem mit dem Befehl“ | **Fehler** (BUG-27 Rest) |
| N24 | Farbe direkt nach einem Weißton: 3× „gelb“, 1× „blau“ | Lampe 1 und 2 wechseln die Farbe, **Büro Mitte bleibt jedes Mal auf dem Weißton** (4 von 4). Antwort meldet Erfolg | **Fehler** (BUG-30) |

**Nachprüfung BUG-30 und „Tageslicht“ – 09:02–09:04 Uhr, live im Büro** (danach wieder 6535 K / Helligkeit 77 und aus; nichts außerhalb des Büros geändert):

| Nr. | Satz | Tatsächlich | Ergebnis |
|---|---|---|---|
| N25 | Farbe nach Weißton: kaltweiß → gelb, Tageslicht → blau, weiß → rot, warmweiß → grün | jedes Mal alle 3 Lampen farbig, auch Büro Mitte (4 von 4). Befehle gehen jetzt an Bereich Büro + Licht | bestanden (BUG-30) |
| N26 | „Stell das Bürolicht auf Tageslicht“ | `temperature 6500`, alle 3 auf 6535 K | bestanden (BUG-27 Rest) |
| N27 | „Stell das Licht im Büro auf 50 Prozent“ | 128/255, Farbe bleibt | bestanden |
| N28 | „Mach Büro Mitte rot“ | nur Büro Mitte rot (Anzeige zog einige Sekunden nach) | bestanden |
| N29 | „Mach das Bürolicht lila“ | KI schickt `color: "lila"`, Aufruf schlägt fehl, nichts geändert. Antwort ehrlich: „konnte nicht auf lila einstellen“ | **Fehler** (klein, BUG-27 Rest) |

**Nachprüfung deutsche Farbnamen – 09:06–09:07 Uhr, live im Büro** (danach wieder 6535 K / Helligkeit 77 und aus; nichts außerhalb des Büros geändert):

| Nr. | Satz | Tatsächlich | Ergebnis |
|---|---|---|---|
| N30 | lila, türkis, rosa, orange, violett, hellblau, dunkelgrün, pink, magenta | 9 von 9: alle 3 Lampen in der Farbe, je 1,3–1,4 s. Hinweis: „dunkelgrün“ sieht aus wie normales Grün (Lampe kennt nur den Farbton) | bestanden (BUG-27 Rest) |
| N31 | „regenbogenfarben“ (geht technisch nicht) | Aufruf schlägt fehl, nichts geändert, Antwort ehrlich: „konnte nicht …“ | bestanden |
| N32 | danach „weiß“ | alle 3 auf 4000 K | bestanden |

Nicht nachgeprüft: BUG-08 (unverändert offen, abgefedert), BUG-21 und BUG-13 (nur Beschreibung bzw. Folge von BUG-02).

# Schalttests übrige Räume 2026-12-08, 09:42–09:48 Uhr (niemand zu Hause)

Grundlage: Vorgabe des Nutzers vom 7.12. („morgen, wenn wir beide weg sind“). Vor dem Start selbst geprüft: Person A `not_home` seit 09:00, Person B `not_home` seit 07:35, `zone.home` = 0, alle Lampen aus. Vor jedem Satz wurde die Anwesenheit erneut geprüft (Abbruchbedingung, trat nicht ein). Werkzeug: `werkzeuge\raeume.ps1`. Lampenwerte beim ersten Einschalten gesichert (`raeume_ausgang.json`) und am Ende wiederhergestellt. **Endzustand 09:47:56:** alle Lampen aus, Ruhemodus aus, Fernseher aus, Sauger in der Station, Tablet-Bildschirm an.

Nebenbefund zu BUG-01: „Alle weg“ hat um 09:10 ausgelöst, genau 10 Minuten nach dem Weggehen – im echten Betrieb richtig.

| Nr. | Satz | Tatsächlich | Ergebnis |
|---|---|---|---|
| B13 | Mach mal an | Rückfrage „Was genau möchtest du einschalten?“, nichts geschaltet | bestanden |
| B18a | Schalte das Licht im Waschraum an / aus | nur Waschraum, je 1,1 s | bestanden |
| B18b | Schalte das Licht im Bad an | Bad und Waschraum an (beide gehören zum Bereich Bad), lokal | bestanden |
| B18c | Schalte das Badlicht aus | nur die Lampe „Badezimmer“ aus, Waschraum bleibt an | bestanden (Hinweis: an = beide, aus = eine) |
| B19a | Schalte das Licht im Wohnzimmer an | beide Lampen an | bestanden |
| B19b | Dimme das Licht im Wohnzimmer auf 40 Prozent | beide auf 102/255 | bestanden |
| B19c | Wohnzimmer Licht ausscheiden (Verhörer) | beide aus | bestanden |
| B19d | Schalte das Licht im Schlafzimmer an / Schlafzimmerlicht aus | alle 4 an (Helligkeit wird als 0 gemeldet), alle aus | bestanden |
| B14b | Schalte das Licht in der Küche an | „kein Licht in der Küche gefunden“ | bestanden |
| B7b | Schalte das Licht im Bad und im Wohnzimmer an | beide Räume an, 1,4 s | bestanden |
| R7c | Schalte im Bad alles aus / alles an | nur die Lampen, keine Stationsschalter | bestanden |
| R7d | Schalte überall das Licht an | Rückfrage nach dem Raum, nichts geschaltet | bestanden |
| R13b | Mach alle Lichter aus | alle Lampen aus, Bildschirm bleibt an. Ziel-Liste enthält aber beide Druckraumbeleuchtungen | bestanden (BUG-33) |
| R13c | Alles aus / Mach alles aus / Schalte alles aus | keine Wirkung. Antwort: „Möchtest du das WLAN oder die Heizung komplett ausschalten?“ bzw. „Das würde das WLAN und die Heizung ausschalten. Möchtest du das wirklich?“ | **Fehler** (BUG-31), 3 von 3 |
| R8a | Ruhemodus an → Schalte das Licht im Wohnzimmer an | **Lampe geht an** („Licht eingeschaltet“, lokal, 0,1 s) | **Fehler** (BUG-32) |
| R8b | Ruhemodus an → Mach das Licht im Bad blau | abgelehnt: „Nachts schalte ich nur das Nachtlicht.“ (4,1 s) | bestanden |
| R8c | Ruhemodus an → Schalte den Fernseher an | „Es ist ein unerwarteter Fehler aufgetreten“, nichts geschaltet | **Fehler** (BUG-35) |
| R8d | Ruhemodus an → Schalte das Nachtlicht an | Szene „Schlafzimmer Nachtlicht“ an | bestanden |
| R8e | Ruhemodus an → Licht im Bad aus, Uhrzeit | beides geht | bestanden |
| R9 | 4 Lampen an → „Gute Nacht“ | nur Antwort „Gute Nacht! Ich wünsche euch einen erholsamen Schlaf.“ – **Lampen bleiben an, Ruhemodus bleibt aus** | **Fehler** (BUG-31) |
| D9a | Ansage am Tablet, neuer Satz | Mund-Signal an nach 4,6 s, aus mit Ende der Ansage (kein 8-s-Nachlauf) | bestanden |
| D9b | dieselbe Ansage noch einmal (aus dem Zwischenspeicher) | Ansage läuft 4,5 s, **Mund-Signal kommt nicht** | **Fehler** (BUG-34) |

Ergebnis: 28 Fälle – 21 bestanden, 7 Fehler (5 neue Bugs: BUG-31 bis BUG-35).

**Hinweis für den Nutzer:** Das Tablet meldet Akku 32 % und „lädt nicht“.

**Weiter offen:** Saugerstart (nicht freigegeben), echtes Mikrofon am Tablet (R10), Timer am Tablet, Sonos/Fernseher einschalten, Dashboard-Regler (D3/D4). Erledigt: B13, B18, B19, R7, R8, R9, R13 – siehe oben.

# Whisper mit beam_size 1 – Vergleich 2026-12-08, ca. 09:50–09:58 Uhr

Anlass: Die Home-Assistant-Sitzung hat Whisper um 09:40 von beam_size 5 auf 1 gestellt (Tempo-Test). Methode: Stimme erzeugt den Satz, Whisper liest zurück, ohne Wiedergabe (`werkzeuge\beam_vergleich.py`, Rohdaten `beam_vergleich.json`). Die 27 Sätze aus Lauf 1 (7.12., beam 5) dienen als Vergleich; dazu 16 typische Befehle ohne Vergleichswert.

| Nr. | Prüfung | Ergebnis |
|---|---|---|
| W1 | 27 Vergleichssätze | 26 von 27 wortgleich mit dem Ergebnis von gestern (gleiche Treffer, gleiche Verhörer). Einzige Abweichung: **„Ja.“ → „Yeah.“** (gestern „Ja.“) |
| W2 | 16 Befehle | 12 wörtlich richtig. Abweichungen: „Dimm mir … auf 40%“ (harmlos), „warm weiß“ (zwei Wörter), **„Was druckt der Xeins gerade?“**, **„Setz mich auf die Einkaufsliste“** (statt „Milch“). Ohne Vergleichswert – ob das an beam 1 liegt, ist offen |
| W3 | Erkennungszeit | im Mittel 4,20 s gegen 4,13 s gestern – über diesen Weg kein Gewinn messbar |

**Gegenprobe nach dem Zurückstellen auf beam_size 5 (ca. 12:45 Uhr):** „Ja.“ → **„Homi, Saugi, Saros, Dyson, Sonos.“ (3 von 3)** – Whisper gibt statt des kurzen Wortes seinen Hinweistext zurück (BUG-36). „Nein.“ → „Nein!“, „Schalte das Licht im Büro an.“ richtig. „Setz mich auf die Einkaufsliste“ und „Xeins“ treten auch mit beam 5 auf, liegen also nicht an der Einstellung.

Bewertung: kein klarer Qualitätsverlust, aber auch kein messbarer Zeitgewinn. Kritisch wäre „Ja.“ → „Yeah.“ für Rückfragen; einmal beobachtet. Die Stimme ist synthetisch – echte Sprecher am Tablet können anders ausfallen.

# Nachprüfung BUG-31, -32, -35 – 2026-12-08, 12:37–12:40 Uhr (niemand zu Hause)

Vorher selbst geprüft: beide Personen `not_home`, `zone.home` = 0. Endzustand 12:40: alle Lampen aus, Ruhemodus aus, Fernseher aus, Tablet-Pipeline „Homi“. **Das Tablet ist seit etwa 12:36 komplett nicht erreichbar** (alle Werte „unavailable“; zuletzt Akku 32 %, lädt nicht).

| Nr. | Satz / Prüfung | Tatsächlich | Ergebnis |
|---|---|---|---|
| N33 (BUG-31) | 3 Lampen an → „Alles aus“, „Mach alles aus“, „Schalte überall das Licht aus“ | jedes Mal alle Lampen aus, Antwort „Alle Lichter sind aus.“, lokal 0,3–0,4 s; sonst nichts geändert | bestanden |
| N34 (BUG-31) | 3 Lampen an → „Wir gehen schlafen“, „Gute Nacht“ | Lampen aus, Ruhemodus an, Tablet-Pipeline wechselt auf „Homi Nacht“; Antwort „Gute Nacht. Die Lichter und der Fernseher sind aus.“ | bestanden |
| N35 (BUG-32) | Ruhemodus an, Pipeline „Homi Nacht“: „Schalte das Licht im Wohnzimmer an“, „Dimme … auf 40 Prozent“, „Schalte den Fernseher an“ | jeweils „Nachts schalte ich nur das Nachtlicht.“ in 0,5 s, nichts geschaltet | bestanden |
| N36 (BUG-32) | „Mach alle Lichter an“ (Nacht) | „Das habe ich nicht verstanden.“, nichts geschaltet | bestanden (Antwort passt nicht ganz) |
| N37 (BUG-32) | Nacht: Nachtlicht an, Schlafzimmerlicht aus, „Alles aus“, Uhrzeit, Wetter | alles geht; „Alles aus“ weiter lokal in 0,3 s | bestanden |
| N38 (BUG-32) | Ruhemodus aus | Tablet-Pipeline wieder „Homi“ | bestanden |
| N39 (BUG-35) | „Schalte den Fernseher an“ / „… aus“ (Tag) | „Fernseher eingeschaltet“, Home Assistant meldet „an“ nach 9 s; „ausgeschaltet“, „aus“ nach 6 s | bestanden |
| N40 (BUG-34) | Mund bei wiederholter Ansage, Rückfall 2 s | nicht prüfbar – Tablet nicht erreichbar | offen |

Hinweis: Die Nachtsperre hängt jetzt daran, dass das Tablet auf die Pipeline „Homi Nacht“ umgestellt wird. Ist das Tablet beim Start des Ruhemodus nicht erreichbar, bleibt es nach dem Wiederverbinden womöglich auf „Homi“ – nicht geprüft.

# Nachprüfung BUG-36 (neuer Whisper-Hinweis) – 2026-12-08, 12:52–12:59 Uhr

Neuer Hinweis laut Home-Assistant-Sitzung: „Ja, Homi. Saugi, Saros, Dyson und Sonos.“ Stimme → Whisper ohne Wiedergabe; Phantomsätze danach als Text durch die Pipeline.

| Nr. | Prüfung | Tatsächlich | Ergebnis |
|---|---|---|---|
| N41 | „Ja.“ (0,48 s Ton), 3× | 3 von 3 „Ja.“ | bestanden (BUG-36) |
| N42 | Nein, Ok, Stopp, Ja bitte, Danke, Homi | alle richtig | bestanden |
| N43 | 9 Befehle (Büro an, Alles aus, Gute Nacht, Saugi, Dyson aus, Sonos leiser, Wetter …) | 7 richtig; weiter „Setz mich auf die Einkaufsliste“ und „Xeins“ | bestanden bis auf BUG-37 |
| N44 | Stille 0,2 s / 5 s | „Vielen Dank.“ – geht zur KI, Homi antwortet „Gerne geschehen! …“ | **Fehler** (BUG-08 Rest: nichts geschaltet, aber Homi spricht ohne Anlass) |
| N45 | Stille 2 s, Rauschen leise/mittel | „Dyson und Sonos.“ → Wächter: „Ich habe nichts verstanden.“ | bestanden (abgefedert) |
| N46 | Rauschen laut 5 s | „Ja, Homi. Saugi, Saros.“ → Wächter verwirft | bestanden (abgefedert) |
| N47 | Text: „Ja, Homi. Saugi, Saros, Dyson und Sonos.“, „Saugi, Saros.“ | verworfen, nichts geschaltet | bestanden |
| N48 | Folgegespräch: Keller → „Ja, im Büro“ → „Und wieder aus“ | Büro an, Büro aus | bestanden |
| N49 | **„Ja, bitte.“ ohne vorherige Frage** | KI schaltet **beide Wohnzimmerlampen ein** („Ich habe das Licht im Wohnzimmer eingeschaltet.“) | **Fehler** (BUG-38) |
| N50 | „Ja.“ ohne vorherige Frage | nichts geschaltet, aber Antwort „Alles klar, ich habe die Aktion ausgeführt.“ | **Fehler** (BUG-38) |

**Eigener Fehler im Test:** Der Satz „Schalte den Dyson und Sonos aus, ja?“ sollte nur die Phantom-Regel prüfen, ist aber ein echter Befehl – der Dyson ging um 12:58 für etwa 40 s aus. Sofort zurückgestellt (Lüfterbetrieb, 50 %) und geprüft; ebenso die Wohnzimmerlampen aus N49. Endzustand 12:58:38: alle Lampen aus, Dyson wie vorher, Ruhemodus aus.

# Nachprüfung BUG-38 – 2026-12-08, 13:01–13:02 Uhr (niemand zu Hause)

| Nr. | Prüfung | Tatsächlich | Ergebnis |
|---|---|---|---|
| N51 | Zustimmung ohne Vorlauf: „Ja, bitte.“ ×3, „Ja.“ ×2, „Okay, mach das.“, „Genau.“, „Ja klar, mach das bitte.“, „Okay.“ | 9 von 9: „Ich habe gerade nichts gefragt.“, 0 s, nichts geschaltet | bestanden |
| N52 | „Mach das.“, „Bitte.“, „Danke.“ ohne Vorlauf | gehen zur KI: Rückfrage bzw. „Gerne geschehen!“, nichts geschaltet | bestanden |
| N53 | Echte Befehle mit „Ja“: „Ja, schalte das Licht im Büro an / aus“, „Ja, wie spät ist es?“ | werden ausgeführt bzw. beantwortet | bestanden |
| N54 | „Ja“ nach echter Rückfrage (Keller → „in welchem Raum?“ → „Ja“ → „Im Büro“ → „Und wieder aus“) | „Ja“ geht zur KI („Welches Gerät meinst du?“), danach Büro an und wieder aus | bestanden |
| N55 | „Ja, bitte.“ nach einer Antwort ohne Frage (Uhrzeit) | „Ich habe gerade nichts gefragt.“ | bestanden |

Endzustand 13:02: alle Lampen aus, Ruhemodus aus, Dyson im Lüfterbetrieb, Fernseher aus.

# Tablet wieder da – 2026-12-08, 15:34 Uhr (nur lesend; Person A ist seit 15:28 zu Hause)

| Nr. | Prüfung | Tatsächlich | Ergebnis |
|---|---|---|---|
| N56 | Tablet erreichbar | Sprachteil „idle“ seit 15:33:31, Bildschirm an (225), Seite „Gesicht“, Pipeline „Homi“, Weckwort „Hey Homi“, Lautstärken 100 | bestanden |
| N57 (BUG-32 Rest) | Automation holt Einstellungen nach, wenn das Tablet zurückkommt | Lauf um 15:33:42 (11 s nach Rückkehr), Auslöser Sprachteil, Tag-Zweig: Pipeline „Homi“, Weckwort-Feinabstimmung 0, Lautstärke 100, Bildschirm 225; ohne Fehler | bestanden |
| N58 | Ausfall 12:16–15:33 | **Befund:** Akku um 09:48 bei 32 % und „lädt nicht“, jetzt 2 % und „lädt“. Das Tablet lief also auf Akku leer bzw. fast leer; die App war 3 Stunden 17 Minuten getrennt | **Fehler** (BUG-39) |

**Mundtest und Dashboard-Regler – 15:37–15:40 Uhr** (Freigabe des Nutzers per Klick: „Ja, jetzt“ und „Ja, Büro ist frei“; der Mundtest wurde auf seinen Wunsch wiederholt):

| Nr. | Prüfung | Tatsächlich | Ergebnis |
|---|---|---|---|
| N59 (BUG-34) | Ansage neu erzeugt, 15:37:04 und 15:38:12 | Mund-Signal an 2,2 s bzw. 2,0 s nach Beginn, aus mit dem Ende der Ansage | bestanden (Hinweis unten) |
| N60 (BUG-34) | dieselbe Ansage aus dem Zwischenspeicher, 15:37:25 und 15:38:35 | Mund-Signal an 2,1 s bzw. 2,0 s nach Beginn, aus mit dem Ende | bestanden (vorher: kam nie) |
| D3a | Büro-Seite: Kachel „Lampe 1“ antippen | Lampe 1 an, Anzeige „30 %“, „2 Geräte an“ | bestanden |
| D4a | Gerätefenster Lampe 1: Helligkeitsregler | Klick bei ca. 60 % → 156/255 = 61 % | bestanden |
| D4b | Farbfläche blau, Farbfläche weiß | blau (94,159,255), weiß (255,254,254) | bestanden |
| D4c | Lichtfarbe-Regler | 3125 K, Markierung wandert mit | bestanden |
| D4d | Schalter „An“ im Gerätefenster | Lampe aus | bestanden |
| D3b | „Raum an“ / „Raum aus“ | alle 3 Bürolampen an bzw. aus; Tablet-Bildschirm und andere Räume unberührt | bestanden |
| D3c | Kachel „Alle“ | alle 3 an, erneut: alle 3 aus | bestanden |
| D3d | Zähler | bei 3 Lampen an steht „Hier sind 4 Geräte aktiv“ / „4 Geräte an“ – die Gruppe „Alle“ wird mitgezählt | **Fehler** (klein, BUG-40) |

Hinweis zu N59: Bei neu erzeugten Sätzen kommt das Mund-Signal jetzt nach 2 s über den Rückfall, der Ton vermutlich erst später (Ansage 1 dauerte 8,9 s, Ansage 2 mit gleichem Text 4,9 s). Der Mund bewegt sich dann wohl rund 3–4 s vor dem Ton. Das lässt sich nur am Gerät sehen – Video des Nutzers abwarten.

**Auswertung des Nutzer-Videos (26,6 s, zweiter Mundtest 15:38):** Tonspur und Einzelbilder im Viertelsekundentakt verglichen.

| Nr. | Abschnitt | Ton | Bild | Ergebnis |
|---|---|---|---|---|
| V1 | Ansage 1 (neu erzeugt) | Sprache von 3,5 s bis 9,1 s | Mund wechselt schon ab etwa 0,3 s zwischen Strich und kleinem Lächeln – **rund 3 s vor dem Ton** | **Fehler** (BUG-41) |
| V2 | Ansage 2 (Zwischenspeicher) | Sprache von 21,3 s bis 26,3 s | Mund steht bis etwa 23,0 s still, bewegt sich erst danach – **knapp 2 s Sprache ohne Mundbewegung** | **Fehler** (BUG-41) |
| V3 | nach Ansage 1 | Stille | ab 9,25 s für 8 s lachendes Gesicht mit geschlossenen Augen („Tschüss“-Ausdruck, laut Dashboard-Code so gewollt), danach normales Lächeln | bestanden |
| V4 | Hinweiszeile | – | „Dyson: Wassertank auffüllen · Dyson: Filter wechseln“ unter dem Gesicht lesbar | bestanden |
| V5 | Mundbewegung an sich | – | vorhanden, aber klein (Strich ↔ kleines Lächeln, 2–4 Wechsel pro Sekunde); der auffälligste Ausdruck kommt erst nach dem Sprechen | Hinweis |

Endzustand 15:40: Bürolampen auf 6535 K / Helligkeit 77 und aus, Ruhemodus aus. Tablet-Akku 2 %, lädt.

Offen am Tablet (braucht echte Stimme): Mikrofon, Timer.

### Nachprüfung BUG-40 – Gerätezähler Büro-Seite (08.12., 15:46–15:47)

Browser am Hauptrechner, Seite `dashboard-homi/buero`, Lampen per Dienstaufruf geschaltet (Büro vom Nutzer freigegeben).

| Nr. | Zustand | Erwartet | Angezeigt | Ergebnis |
|---|---|---|---|---|
| Z1 | nur Lampe 1 an | „1 Gerät an“ | „1 Gerät an“ | bestanden |
| Z2 | Mitte, Lampe 1, Lampe 2 an (Gruppe „Alle“ damit auch an) | „3 Geräte an“ | „3 Geräte an“, „Hier sind 3 Geräte aktiv.“ | bestanden |

Danach Bürolampen auf Ausgangswerte (Helligkeit 77, 6535 K bzw. xy 0,3117/0,3277) und aus; 15:47:26 keine Bürolampe mehr an.
Nicht geprüft: Schlafzimmer-Seite und Anzeige am Tablet. Beobachtung 15:47: alle vier Schlafzimmerlampen waren an – nicht von diesem Test geschaltet, nicht angefasst.

### Nachprüfung BUG-41 – Mund und Ton (08.12., 16:15–16:16)

Drei Ansagen am Tablet (`assist_satellite.announce`), vom Nutzer per Klick freigegeben („Ja, ohne Video“). Gemessen sind nur die Zeitstempel in Home Assistant, gerechnet ab Dienstaufruf. Ob Bild und Ton am Tablet wirklich zusammenpassen, ist **nicht** geprüft (kein Video).

| Nr. | Fall | Synthese-Start gemeldet | Mund an (`homi_spricht`) | Erwartet | Ergebnis |
|---|---|---|---|---|---|
| M1 | neuer Satz, 60 Zeichen | +0,08 s | +2,26 s | Mund wartet auf Ton-Meldung (ca. 2,5 s) | bestanden |
| M2 | derselbe Satz nochmal (Zwischenspeicher) | – (keine Synthese) | +0,47 s | Mund fast sofort | bestanden |
| M3 | neuer Satz, 124 Zeichen (Satzteilung an) | +0,04 s | +3,31 s | Mund wartet auf Ton-Meldung (3–5 s) | bestanden |

Vorher (Video 15:40): neuer Satz Mund 3 s zu früh, Zwischenspeicher-Satz Mund 2 s zu spät.
Am Ende `homi_spricht` aus, Satellit frei. Konfiguration von `homi_tablet_sprechsignal` gelesen: entspricht der Beschreibung (6-s-Fenster, Rückfall 8 s, 0,4 s Wartezeit).
Nicht geprüft: KI-Antwort im Gespräch (braucht echtes Mikrofon), Rückfall nach 8 s, tatsächlicher Tonbeginn am Tablet.

### Fehlersuche 9.12., 20:05–20:10 (nur gelesen, 8 stille Fragen, nichts geschaltet)

Geprüft: Zustände, nicht erreichbare Geräte, Systemlog, 167 Automations-Läufe, Konfiguration der neuen Automationen (Saugen, Drucker-Wächter, Heimkommen, Alle weg, Ausfälle melden, Nach Standby), Verlauf von Anwesenheit und Saugern, Energie-Ereignisse von PC 2 (nur Ereignisanzeige gelesen).

| Nr. | Prüfung | Ergebnis |
|---|---|---|
| F1 | HA durchgehend erreichbar? | **nein** – 07:17–12:10 und 12:32–16:17 Standby von PC 2 → BUG-42 |
| F2 | Anwesenheit plausibel? | **nein** – Person B „zu Hause“ aus App-Standort von 05:40 → BUG-43 |
| F3 | Logik „Saugen, wenn alle weg“ | **Lücke** vor 07:45 / Frage 07:30 → BUG-44 |
| F4 | Drucker-Wächter-Läufe | 4× „failed_single“ 19:44 → BUG-45 |
| F5 | „Ist ein Wecker gestellt?“ | „kein Wecker gestellt“ – richtig |
| F6 | „Wer ist gerade zu Hause?“ / „Ist Person A zu Hause?“ | gibt den HA-Stand wieder (Person B ja, Person A nein) – Stand selbst fraglich, BUG-43 |
| F7 | „Ist der Gäste-Modus an?“ | „nicht gefunden“ → BUG-46 |
| F8 | „Druckt der X2D gerade?“ / „Läuft ein Timer?“ / „Heute schon gesaugt?“ | richtig bzw. ehrlich („kann ich nicht sehen“) |
| F9 | „Sind die Kameras erreichbar?“ | „keine Kameras gefunden“ – Kameras alle nicht verfügbar |

Nicht geprüft: Dashboard (Browser abgemeldet), Wecker-Ablauf, Kino-Licht, Abendlicht, Schlafzimmer-Tablet, Handy-Meldungen – alles mit Schaltwirkung oder Ton, braucht Freigabe.

**Stand vor diesem Lauf (überholt):** B13 („Mach mal an“), B18 (Waschraum), Wohnzimmer-Verhörer, R9 („Gute Nacht“ live), R13b–d („Alles aus“ live), Saugerstart, R10 (echtes Tablet/Mikrofon), Timer am Tablet, D3/D4 (Dashboard-Regler), D9 (Mund).
