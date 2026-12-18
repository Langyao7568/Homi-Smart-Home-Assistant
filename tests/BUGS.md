# Homi – Fehlerliste

Stand: 2026-12-08, 08:15 Uhr (Lauf 1 am 7.12. ohne Schalttests, zwei Nachprüfungen am 8.12. ab 08:05). Protokoll: [TESTPROTOKOLL.md](TESTPROTOKOLL.md).
Die Test-Sitzung hat nichts korrigiert. Korrekturen sind Vorschläge und brauchen die Freigabe des Nutzers.

25 Fehler: 4 hoch, 9 mittel, 12 niedrig. Die Nummer BUG-09 ist nicht vergeben. BUG-22 und BUG-23 hat die Home-Assistant-Sitzung gemeldet.

**Stand nach der Nachprüfung am 8.12. (nur gelesen und offline geprüft, nichts geschaltet):**

| Nr. | Stand |
|---|---|
| BUG-22 | **behoben** laut Konfiguration: „Gute Nacht“ aktiviert kein Nachtlicht mehr. Echter Lauf noch nicht geprüft (braucht Freigabe). |
| BUG-02 | **teilweise behoben**: „Gute Nacht“ nimmt Tablet-Bildschirm, Druckerlicht und Anzeigelichter aus. Offen: „Alles aus“ (`script.homi_alle_schlafen`) schaltet weiter alle Lichter und alle Medienspieler; Knöpfe weiter ohne Rückfrage. |
| BUG-08 | **nicht behoben, nur abgefedert**: Whisper erfindet bei Stille weiter Text, jetzt aus dem neuen Stichwort-Vorspann. Der Wächter verwirft alle bisher beobachteten Phantomsätze (siehe BUG-24). |
| BUG-05 | **abgefedert**: Die Schalter sind weiter für Assist freigegeben; der Wächter sperrt sie über den Namen. |
| BUG-23 | Ursache abgestellt, Schutzregeln aktiv und nachgeprüft. Offen: Test am echten Tablet (R10) und Live-Tests mit Schaltwirkung (R7–R9). |
| BUG-24 | **behoben, nachgeprüft 08:12** – offline und live: „Homi, Saugi, Saros.“, „Thank you.“, „Dyson, Sonos, Dyson, Sonos.“, „Saugi, Saros.“ → „Ich habe nichts verstanden.“, kein Werkzeugaufruf, kein Zustand geändert, beide Sauger in der Station. |
| BUG-25 | **behoben, nachgeprüft** (offline): „Wohnzimmer, Büro, Bad, Küche aus“ und „Büro, Bad, Küche, Flur an“ gehen durch; „Büro, Bad, Küche, Flur“ ohne Befehlswort wird weiter verworfen. |
| BUG-26 | **behoben** für den Bildschirm (Helligkeit wird nur gestellt, wenn er an ist). „Hey Luna“ bleibt laut Home-Assistant-Sitzung absichtlich aus – bitte vom Nutzer bestätigen lassen. Rest: Ist der Bildschirm beim Start des Ruhemodus aus, bleibt die Helligkeit hoch, falls er nachts angeht. |
| BUG-02 | Teil „Bürolichter aus“ **live nachgeprüft 08:37**: nur die Bürolampen gehen aus, der Tablet-Bildschirm bleibt an. „Alles aus“ / „Gute Nacht“ live weiter offen. |
| BUG-27 | **behoben, live nachgeprüft 08:53**: „weiß“ → 4000 K, „warmweiß“ → 2700 K. Rest: „kaltweiß“ ergibt 4000 K statt 6500 K (KI schickt die Temperatur selbst, Wächter-Umschreibung greift nicht). Einmal beobachtet: bei „gelb“ direkt danach blieb Büro Mitte auf 4000 K. |
| BUG-27 (Nachtrag 08:57) | „kaltweiß“ → 6535 K, **behoben und nachgeprüft**. Noch offen: „Stell das Bürolicht auf Tageslicht“ → `color: "daylight"` schlägt fehl, Antwort „technisches Problem“. Die Beobachtung „gelb“ ist jetzt BUG-30. |
| BUG-30 | **behoben, live nachgeprüft 09:03**: vier Farbwechsel nach Weißtönen, jedes Mal alle 3 Lampen. Ursache laut Home-Assistant-Sitzung: Hue-Gruppenbefehl erreicht „Büro Mitte“ (keine Original-Hue-Lampe) im Weißton-Modus nicht; der Wächter schickt Farbbefehle jetzt an den Bereich. |
| BUG-31 | **behoben, live nachgeprüft 12:38**: „Alles aus“ (3 Formulierungen) schaltet nur die Lampen aus; „Gute Nacht“ / „Wir gehen schlafen“ schalten Lampen aus und Ruhemodus an. Lokal, unter 0,5 s. |
| BUG-32 | **behoben, live nachgeprüft 12:39**: Im Ruhemodus läuft die Pipeline „Homi Nacht“ ohne lokale Befehle; Einschalten, Dimmen, Fernseher werden abgelehnt, Nachtlicht/Aus/Fragen gehen. Rest ungeprüft: Tablet beim Umschalten nicht erreichbar. |
| BUG-32 (Nachtrag 12:42) | Neuer Auslöser „Tablet wieder da“ in `homi_ruhemodus` an der Konfiguration gesehen, **nicht live geprüft**. Beobachtung: `select.hey_homi_assistent` steht auf „Homi“, obwohl der Rest des Tablets „unavailable“ ist – der Auslöser („von unavailable weg“) feuert so womöglich nie. Die Auswahl ließ sich aber auch bei nicht erreichbarem Tablet umstellen (12:38/12:39). Prüfen, sobald das Tablet wieder da ist. |
| BUG-32 (Nachtrag 2) | Laut Home-Assistant-Sitzung korrigiert: Auslöser hängt jetzt am Satelliten (`assist_satellite.hey_homi_assist_satellit` von „unavailable“ weg, 10 s). Die Pipeline-Auswahl liegt in Home Assistant und schaltet immer – die Nachtsperre war also nie offen; nachgeholt werden nur Lautstärke, Weckwort, Helligkeit. **Offen:** Trace prüfen, sobald das Tablet wieder da ist (Satellit seit 12:16 weg). |
| BUG-36 | **behoben, nachgeprüft 12:55**: „Ja.“ 3 von 3 richtig, auch Nein/Ok/Stopp/Danke. Phantomsätze aus dem neuen Hinweis verwirft der Wächter. |
| BUG-08 (Nachtrag 12:55) | Stille 0,2 s und 5 s ergeben jetzt „Vielen Dank.“ – das geht zur KI, Homi antwortet hörbar „Gerne geschehen!“. Nichts wird geschaltet. Vorschlag: „Vielen Dank.“ / „Danke.“ ohne laufendes Gespräch im Wächter stumm verwerfen. |
| BUG-38 | **behoben, live nachgeprüft 13:01**: 9 von 9 reine Zustimmungen ohne Vorlauf → „Ich habe gerade nichts gefragt.“, nichts geschaltet. Echte Befehle mit „Ja, …“ und „Ja“ nach einer Rückfrage gehen weiter durch. |
| BUG-32 (Nachtrag 15:34) | Rest **nachgeprüft**: Als das Tablet um 15:33:31 zurückkam, lief die Automation 11 s später (Tag-Zweig, ohne Fehler). BUG-32 damit vollständig erledigt. |
| BUG-39 | Warnung **gebaut, an der Konfiguration geprüft 15:40** (Automation `homi_tablet_waechter`, an, noch nie ausgelöst): Akku < 30 % ohne Laden (2 min) → Meldung in der Home-Assistant-Glocke und am Tablet; Sprachteil 5 min weg → Meldung in der Glocke; beides verschwindet von selbst. Auslösung nicht live geprüft. Einschränkung (Wahl des Nutzers): Die Meldungen sieht man nur in Home Assistant bzw. auf dem Tablet selbst – nicht auf dem Handy. Netzteil/Kabel prüft der Nutzer. |
| BUG-34 | **behoben, am Tablet nachgeprüft 15:37/15:38** (je zweimal): Mund-Signal kommt auch bei der Ansage aus dem Zwischenspeicher, 2 s nach Beginn. Offen: Bei neu erzeugten Sätzen kommt es jetzt wohl 3–4 s vor dem Ton – am Gerät ansehen. |
| BUG-40 | Büro-Seite zählte die Gruppe „Alle“ mit. **Behoben, nachgeprüft 15:47** im Browser: nur Lampe 1 an → „1 Gerät an“; alle drei an → „3 Geräte an“ und „Hier sind 3 Geräte aktiv.“ Schlafzimmer-Seite und Tablet nicht geprüft. |
| BUG-41 | **Behoben, vom Nutzer am Tablet per Augenschein bestätigt** („jetzt passt es“, weitergegeben von der Home-Assistant-Sitzung). Endstand laut dieser Sitzung: neue Sätze 400 ms Zusatzverzögerung (`input_number.homi_mund_verzogerung`), gespeicherte Sätze 0,15 s; Endwerte von der Testsitzung nicht nachgemessen. Zuvor nach Zeitstempeln nachgeprüft 16:15 (3 Ansagen): neuer Satz Mund +2,26 s (60 Zeichen) bzw. +3,31 s (124 Zeichen) = bei Ton-Meldung; wiederholter Satz Mund +0,47 s. Nicht geprüft: Video-Abgleich Bild/Ton, KI-Antwort im Gespräch, Rückfall 8 s. **Nachtrag 16:17:** Nutzer fand den Mund noch etwas zu früh; Home-Assistant-Sitzung hat danach eine einstellbare Zusatzverzögerung ergänzt (`input_number.homi_mund_verzogerung`, 500 ms, Regler 0–2000; nur Konfiguration gelesen). Die Messwerte von 16:15 stammen von davor und sind jetzt je ca. 0,5 s später; nicht neu gemessen. Verlauf: Nutzer hat laut Home-Assistant-Sitzung „bekannte Sätze sofort, neue auf Tonbeginn warten“ gewählt; Zwischenstand 15:47 (laut Sprachstimme-Sitzung, hier nicht nachgeprüft): Stimmdienst meldet jetzt zusätzlich `synthese_start` per Webhook. Die HA-Automation dazu fehlt noch – Nachprüfung erst danach. |
| BUG-33 | bleibt auf Wunsch des Nutzers so (Freigabe der Druckraumbeleuchtung behalten) – kein Fehler mehr. |
| BUG-34 | geändert (Rückfall 2 s), **nicht nachgeprüft** – Tablet seit ca. 12:36 nicht erreichbar. |
| BUG-35 | **behoben, live nachgeprüft 12:40**: Fernseher geht per Sprache an (nach 9 s gemeldet) und wieder aus. |
| BUG-01 | Zusatz: Im Betrieb bestätigt. Nachdem beide gegangen waren, löste „Alle weg“ nach 10 Minuten aus und schaltete die Lampen aus. |
| BUG-27 (Nachtrag 09:07) | Deutsche Farbnamen **behoben, live nachgeprüft**: lila, türkis, rosa, orange, violett, hellblau, dunkelgrün, pink, magenta – 9 von 9. BUG-27 damit vollständig erledigt. |
| BUG-27 (Nachtrag 09:03) | „Tageslicht“ → 6535 K, **behoben und nachgeprüft**. Kleiner Rest: „lila“ → `color: "lila"` schlägt fehl (deutscher Farbname nicht übersetzt), Antwort ehrlich. Vorschlag: deutsche Farbnamen im Wächter auf englische umschreiben (lila/violett → purple, türkis → turquoise, rosa → pink, orange …). |
| BUG-28 | **behoben, live nachgeprüft 08:53**: „Hörer ausschalten.“ / „Hörer aus.“ → „Ich habe nichts verstanden.“, kein Werkzeugaufruf. |
| BUG-15 (Rest) | **behoben, nachgeprüft 08:53**: fertiger Druck wird als fertig gemeldet. |
| BUG-05 | **behoben, nachgeprüft ca. 08:50**: nur noch 1 Schalter freigegeben (Dyson-Nachtmodus), keine Kamera-, Alarm-, Stationsschalter. |
| BUG-07 | **nachgeprüft**: drei Fragen zu Saugi/Saros richtig beantwortet. |
| BUG-14 | **behoben, nachgeprüft**: Vorhersage für morgen, übermorgen, Wochenende. |
| BUG-15 | **behoben, nachgeprüft** für Drucker und Einzelpersonen. Rest: siehe BUG-29; „druckt gerade“ / „noch 0 Stunden“ bei fertigem Druck. |
| BUG-16 | **behoben** als Text („X1C“, „X2D“); über die Stimme nicht gehört. |
| BUG-29 | **behoben, nachgeprüft**: vier Anwesenheitsfragen richtig, jeweils mit Zustandsabfrage. |
| BUG-15 (Rest) | offen: „Was druckt der X1C gerade?“ → „druckt gerade …“, obwohl der Druck fertig ist. Vorschlag: Druckstatus mit abfragen bzw. Aufgabenname nur bei laufendem Druck nennen. |
| BUG-01 | **behoben, nachgeprüft 08:43** an der Konfiguration: Auslöser nur bei Zahl → 0 für 10 min und beide Personen `not_home`. Echter Tracker-Ausfall nicht nachgestellt. |
| BUG-02 | **behoben, nachgeprüft 08:43** (Konfiguration + Vorlage): „Alles aus“ und „Gute Nacht“ treffen 11 Lampen, nicht Bildschirm, Druckerlicht, Kamera-Lichter, Medien, Schalter. Echttest laut Home-Assistant-Sitzung in Ordnung. |
| BUG-03 | **behoben** laut Konfiguration (`notify.TABLET`, Dienst vorhanden). Anzeige am Tablet noch nicht gesehen – erste echte Gelegenheit: Dyson-Erinnerung heute 10:00. |
| BUG-22 | **behoben, nachgeprüft 08:43** an der Konfiguration; Echttest laut Home-Assistant-Sitzung in Ordnung. |

Schwere: **Hoch** = schaltet Falsches oder eine Funktion fällt ganz aus · **Mittel** = stört im Alltag oder ist ein Risiko · **Niedrig** = Schönheitsfehler, Lücke.

| Nr. | Schwere | Kurz | Sitzung |
|---|---|---|---|
| BUG-01 | Hoch | „Alle weg – Lichter aus“ löst aus, wenn die Handyerkennung kurz ausfällt | Home Assistant |
| BUG-02 | Hoch | „Gute Nacht“ / „Alles aus“ schalten den Tablet-Bildschirm und das Druckerlicht aus; Knöpfe ohne Rückfrage | Home Assistant |
| BUG-03 | Hoch | Hinweise „Dyson braucht Pflege“ und „Druck fertig“ kommen nie an | Home Assistant |
| BUG-04 | Mittel | Stimme sagt „eins Uhr“, „eins Lampe“, „im eins. Stock“ | Sprachstimme |
| BUG-05 | Mittel | Kamera- und Alarmschalter sind für die Sprachsteuerung freigegeben | Home Assistant |
| BUG-06 | Mittel | Bad- und Waschraumlicht fallen zeitweise aus | Home Assistant |
| BUG-07 | Mittel | „Saugi“ wird mit Saros verwechselt | LLM-Vergleich / Home Assistant |
| BUG-08 | Mittel | Whisper erfindet bei Stille einen Satz | Home Assistant |
| BUG-10 | Mittel | KI hängt an Wächter + Ollama; beide starten erst bei Anmeldung; 9 Minuten Ausfall beim Umbau | LLM-Vergleich |
| BUG-11 | Mittel | Antwort braucht rund 7–9 s; Whisper allein 4 s auch für „Ja“ | Home Assistant / Sprachstimme |
| BUG-12 | Niedrig | Langer Satz ohne Satzzeichen: 17 s bis zum ersten Ton | Sprachstimme |
| BUG-13 | Niedrig | Tablet meldet 6× „Unauthorized“; Sonos lässt sich nicht ausschalten | Home Assistant |
| BUG-14 | Niedrig | Keine Wettervorhersage per Sprache | Home Assistant |
| BUG-15 | Niedrig | Drucker und Anwesenheit sind per Sprache nicht abfragbar | Home Assistant |
| BUG-16 | Niedrig | Gerätename „X1C_SERIENNUMMER“ wird als Zahlensalat gesprochen | Home Assistant / Sprachstimme |
| BUG-17 | Niedrig | Abkürzungen und Einheiten werden buchstabiert (z. B., kWh, 1/2, 24:00) | Sprachstimme |
| BUG-18 | Niedrig | KI rechnet falsch (3 × 7 = 23), Witz ohne Sinn | LLM-Vergleich |
| BUG-19 | Niedrig | Uhr auf der Übersicht fehlt oft nach dem Laden | Home Assistant |
| BUG-20 | Niedrig | Übersicht im Hochformat und auf dem Handy unbrauchbar | Home Assistant |
| BUG-21 | Niedrig | Mund-Rückfall 8 s statt der beschriebenen 2 s | Home Assistant |
| BUG-22 | Mittel | „Gute Nacht“ schaltet das Schlafzimmerlicht ein | Home Assistant |
| BUG-23 | Hoch | Vorfall 8.12. 03:35: Fehlauslösung schaltet nachts Licht in vier Räumen, Befeuchter und Saros-Station ein | Home Assistant / LLM-Vergleich |
| BUG-24 | Mittel | Whisper liefert bei Stille „Homi, Saugi, Saros.“ – der Wächter lässt das zur KI durch | Home Assistant / LLM-Vergleich |
| BUG-25 | Niedrig | Wächter verwirft echte Aufzählungsbefehle („Wohnzimmer, Büro, Bad, Küche aus“) | LLM-Vergleich |
| BUG-26 | Niedrig | Ruhemodus: „Hey Luna“ kommt morgens nicht zurück; Bildschirm wird um 0 und 6 Uhr eingeschaltet | Home Assistant |
| BUG-27 | Mittel | „Mach das Licht weiß“ / „warmweiß“ schlägt fehl, Lampe bleibt farbig | Home Assistant / LLM-Vergleich |
| BUG-28 | Niedrig | „Hörer ausschalten.“ (Whisper-Phantomsatz) führt zu Ausschaltversuch am Sonos | LLM-Vergleich |
| BUG-49 | Mittel | Badlicht leuchtet nur schwach (geschätzt 10 %), obwohl HA und Tuya-Cloud 100 % melden; Helligkeit lässt sich nicht ändern. **Durch Aus/Ein der Lampe behoben (12.12.)**, Firmware hing | Nutzer (Lampe) |
| BUG-46 | Niedrig | Gäste-Modus per Sprache nicht abfragbar; stand am 9.12. abends auf „an“ | Home Assistant |
| BUG-45 | Niedrig | Drucker-Wächter verwirft Meldungen des zweiten Druckers innerhalb von 2 Minuten | Home Assistant |
| BUG-44 | Mittel | „Saugen, wenn alle weg sind“ startet nie, wenn alle vor 07:45 gehen | Home Assistant |
| BUG-43 | Hoch | Anwesenheit falsch: Person A gilt wegen eines alten App-Standorts dauerhaft als zu Hause | Home Assistant / Nutzer |
| BUG-42 | Hoch | PC 2 schläft tagsüber: Home Assistant, KI und Stimme am 9.12. fast 9 Stunden weg | Nutzer / Home Assistant |
| BUG-41 | Niedrig | Mund und Ton laufen nicht gleichzeitig: bei neuen Sätzen 3 s zu früh, bei wiederholten 2 s zu spät | Home Assistant / Sprachstimme |
| BUG-39 | Mittel | Tablet lädt nicht zuverlässig: Akku leer, Homi 3 Stunden nicht erreichbar, keine Warnung | Home Assistant / Nutzer |
| BUG-38 | Hoch | „Ja, bitte.“ ohne vorherige Frage schaltet das Wohnzimmerlicht ein; „Ja.“ meldet eine erfundene Aktion | LLM-Vergleich / Home Assistant |
| BUG-36 | Mittel | Kurzes „Ja.“ erkennt Whisper als „Homi, Saugi, Saros, Dyson, Sonos.“ – Rückfragen lassen sich nicht bestätigen | Home Assistant / LLM-Vergleich |
| BUG-37 | Niedrig | Verhörer: „Milch“ → „mich“ (Einkaufsliste), „X1C“ → „Xeins“ | Home Assistant |
| BUG-31 | Mittel | „Alles aus“ und „Gute Nacht“ per Sprache schalten nichts; Homi fragt nach WLAN und Heizung | Home Assistant |
| BUG-32 | Mittel | Ruhemodus sperrt nur die KI: „Schalte das Licht im Wohnzimmer an“ schaltet nachts trotzdem | Home Assistant / LLM-Vergleich |
| BUG-33 | Niedrig | „Mach alle Lichter aus“ zielt auch auf die Druckraumbeleuchtung | Home Assistant |
| BUG-34 | Niedrig | Mund bleibt zu, wenn eine Ansage aus dem Zwischenspeicher kommt | Home Assistant / Sprachstimme |
| BUG-35 | Niedrig | „Schalte den Fernseher an“ → „unerwarteter Fehler“ | Home Assistant |
| BUG-30 | Mittel | Nach einem Weißton übernimmt „Büro Mitte“ keine Farbe mehr, Homi meldet trotzdem Erfolg | Home Assistant |
| BUG-29 | Niedrig | „Wer ist zu Hause?“ wird falsch beantwortet (nennt beide, obwohl Person A weg ist) | Home Assistant / LLM-Vergleich |

---

## BUG-01 – „Alle weg – Lichter aus“ löst bei Ausfall der Handyerkennung aus (Hoch)

**Nachstellen (nur beobachtet, nicht ausgelöst):** Im beobachteten Verlauf wurden `device_tracker.HANDY_B_ROUTER` und `device_tracker.HANDY_A_ROUTER` gleichzeitig „nicht verfügbar“ (FRITZ!Box-Integration kurz weg). Beide Personen wurden „unknown“, `zone.home` fiel von 2 auf 0, die Automation `homi_alle_weg` schaltete Wohnzimmer, Schlafzimmer, Büro, Bad und Waschraum aus. 7 s später waren beide wieder „home“.

**Folgen heute:** Passiert das nachts oder beim Neustart der FRITZ!Box, gehen alle Lampen aus, obwohl jemand da ist. Der Luftbefeuchter geht ebenfalls aus (Auslöser „weg“ in `homi_dyson_befeuchten`). „Heimkommen“ schaltet danach **nicht** wieder ein, weil die neue 5-Minuten-Bedingung das verhindert – es bleibt dunkel.

**Vermutete Ursache:** Der Auslöser „`zone.home` unter 1“ hat keine Wartezeit und unterscheidet nicht zwischen „weg“ und „Erkennung ausgefallen“.

**Vorschlag:** Auslöser mit `for:` 5–10 Minuten und Bedingung, dass beide Personen wirklich `not_home` sind (nicht `unknown`/`unavailable`). Dasselbe für den Auslöser „weg“ beim Befeuchter.

## BUG-02 – „Gute Nacht“ / „Alles aus“ schalten Tablet-Bildschirm und Druckerlicht aus (Hoch)

**Nachstellen (nur gelesen und per Vorlage ausgewertet, nicht ausgeführt):**
- `script.homi_alle_schlafen` („Alles aus“ auf dem Dashboard): `light.turn_off` mit `entity_id: all` und `media_player.turn_off` mit `all`.
- `script.homi_gute_nacht`: schaltet alle Lampen außerhalb des Schlafzimmers aus. Die Ziel-Liste enthält laut Auswertung u. a. `light.hey_homi_screen`, beide Druckraumbeleuchtungen (X2D druckt gerade) und drei Kamera-Anzeigelichter.

**Folgen:** Derselbe Fehler wie früher bei „Bürolichter aus“ (Tablet-Bildschirm geht mit aus), nur über Skript und Dashboard-Knopf. Die Assist-Sperre des Tablets schützt hier nicht. `media_player.turn_off` für alle trifft auch die Sonos, die sich nicht ausschalten lässt (Fehler im Log).

**Zusatz:** Die Knöpfe „Gute Nacht“, „Alles aus“ und „Saugen“ lösen mit einem Tipp ohne Rückfrage aus (`gen_homi_orbit.py`, `action_card`, Zeile 861–866). Ein Fehltipp startet beide Saugroboter oder macht alles dunkel.

**Vorschlag:** In beiden Skripten feste Lampenliste wie in `homi_alle_weg` oder Ausschluss von `light.hey_homi_screen`, Druckerlicht und Anzeigelichtern; Sonos stoppen statt ausschalten; Rückfrage (`confirmation`) für „Alles aus“ und „Saugen“.

**Erwartetes Verhalten (Vorgabe des Nutzers vom 8.12., übermittelt von der Home-Assistant-Sitzung):** „Alles aus sollte Licht gemeint sein“. „Alles aus“ – als Knopf (`script.homi_alle_schlafen`) und per Sprache – schaltet nur `light.*` ohne Gruppen aus. Nie betroffen: Medien (Fernsi, Sonos), Steckdosen, Schalter, Netzwerk, Tablet-Bildschirm, Kameras und ihre Anzeigelichter, Saros-Station, Drucker. Die Druckraumbeleuchtung bleibt vorerst an (Klärung läuft). **Stand 8.12., 08:20: noch nicht umgesetzt**, das Skript nutzt weiter `all`. Regressionstest: R13 im Testplan.

## BUG-03 – Hinweise „Dyson braucht Pflege“ und „Druck fertig“ kommen nie an (Hoch)

**Nachstellen:** HA → Einstellungen → Reparaturen: „Aktion notify.TABLET_ALT nicht gefunden“. Verlauf von `homi_dyson_pflege`: 7.12. 22:39 und 22:41, beide „Error … notify.TABLET_ALT not found“.

**Tatsächlich:** Den Dienst gibt es nicht; vorhanden ist `notify.TABLET` (und die Entität `notify.homi`). Gerade jetzt ist der Wassertank leer (`fehler_wasserstand = on`) und der Filter bei 9 % – es kam kein Hinweis. Bei „Druck fertig“ steht der kaputte Aufruf vor der HA-Benachrichtigung, also entfällt auch diese.

**Vermutete Ursache:** Das Tablet wurde umbenannt oder neu verbunden, die Automationen zeigen noch auf den alten Dienstnamen.

**Vorschlag:** Dienstnamen in beiden Automationen auf `notify.TABLET` ändern; bei „Druck fertig“ zusätzlich `continue_on_error` oder die HA-Benachrichtigung zuerst.

## BUG-04 – Stimme sagt „eins Uhr“, „eins Lampe“, „im eins. Stock“ (Mittel)

**Nachstellen:** `python -B zahlen_probe.py` bzw. `speak_numbers()` aus `stimme\dienst\zahlen_de.py`:

| Eingabe | wird zu | richtig wäre |
|---|---|---|
| Es ist 1 Uhr. | Es ist eins Uhr. | ein Uhr |
| Ich habe 1 Lampe eingeschaltet. | … eins Lampe … | eine Lampe |
| Noch 1 Minute. / 1 Grad | eins Minute / eins Grad | eine Minute / ein Grad |
| Im 1. Stock / Am 3. Advent / Der 2. Drucker | Im eins. Stock / Am drei. Advent / Der zwei. Drucker | ersten / dritten / zweite |
| Zwischen 18–20 Uhr | Zwischen achtzehn bis zwanzig Uhr | achtzehn und zwanzig |
| Es ist 24:00 Uhr. / Um 9:5 Uhr | vierundzwanzig:null Uhr / neun:fünf | – |
| 1.000.000.000 | eins null null null … | eine Milliarde |

Über die echte Stimme bestätigt: „Das Licht ist im 1. Stock noch an.“ kommt als „im Eins. Stock“ zurück.

**Vermutete Ursache:** Eine einzelne „1“ wird immer als „eins“ ausgeschrieben, ohne auf das folgende Wort zu achten; Ordnungszahlen werden nur vor Monatsnamen und in Datumsangaben erkannt.

**Vorschlag:** „1 Uhr“ → „ein Uhr“; „1“ vor einem Hauptwort → „ein/eine“ (einfach: vor Wörtern auf -e/-ung/-heit „eine“, sonst „ein“; sicherer: Liste der häufigen Wörter wie Lampe, Minute, Stunde, Grad, Prozent, Gerät); Ordnungszahl vor Hauptwort nach „im/am/der/die/das“. Tests in `test_zahlen_de.py` ergänzen.

## BUG-05 – Kamera- und Alarmschalter sind für die Sprachsteuerung freigegeben (Mittel)

**Nachstellen:** Liste der für Assist freigegebenen Entitäten (104 Stück). Darunter rund 40 Schalter der drei Xiaomi-Kameras, z. B. `…_on_p_2_1` (Kamera an/aus), `…_motion_detection…`, `…_fire_smoke_alarm_switch…`, `…_mute…`, außerdem die Stationsschalter des Saros und `switch.dyson…_nachtmodus`.

**Folgen:** Ein Satz wie „Schalte im Bad alles aus“ oder ein Verhörer kann Kameras, Bewegungserkennung oder den Rauchalarm abschalten. Im HA-Log stehen 91 Warnungen, dass Schaltbefehle genau diese (gerade nicht erreichbaren) Kameraschalter als Ziel hatten – solche Befehle kommen also schon vor. Im Logbuch der letzten vier Stunden wurde kein Kameraschalter tatsächlich umgeschaltet.

**Vorschlag:** Alle `switch.chuangmi_*`, `switch.xiaomi_*` und die Stationsschalter für Assist sperren (wie beim Tablet geschehen). Am 8.12. gezielt prüfen, welcher Satz diese Ziele trifft.

## BUG-06 – Bad- und Waschraumlicht fallen zeitweise aus (Mittel)

**Beobachtet:** `light.badezimmer` 22:21–22:22 „nicht verfügbar“, `light.waschraum` 22:35–23:00 „nicht verfügbar“. Um 23:25 meldet Homi den Waschraum als erreichbar. Bekannt aus der Memory („HA meldet trotzdem Erfolg“); die Erfolgsmeldung selbst wird am 8.12. geprüft (B18).

**Vermutete Ursache:** Xiaomi-Home-Verbindung (Cloud oder WLAN der Lampen).

## BUG-07 – „Saugi“ wird mit Saros verwechselt (Mittel)

**Nachstellen:** Text „Wo ist Saugi gerade?“ an die Pipeline Homi → Antwort „Saros befindet sich gerade in der Ladestation im Bad.“ (Werkzeugaufruf `GetLiveContext(name="Saros")`). Mit „Wo ist Saugi Saugi?“ kommt die richtige Antwort (Küche).

**Risiko:** Bei „Saugi, fang an“ könnte der falsche Roboter starten. Noch nicht getestet (Schalttest).

**Vermutete Ursache:** Im Prompt stehen „Saugi Saugi und Saros“ direkt nebeneinander als „die Saugroboter“; der Alias „Saugi“ ist nicht eindeutig genug.

**Vorschlag:** Im Prompt je Roboter eine eigene Zeile mit Raum („Saugi ist der Saugroboter in der Küche, Saros der im Bad“); Alias „Saugi“ nur am Roborock.

## BUG-08 – Whisper erfindet bei Stille einen Satz (Mittel)

**Nachstellen:** 0,2 s Stille (WAV, 16 kHz) an `/api/stt/stt.faster_whisper` schicken → Ergebnis „Untertitelung des ZDF, 2020“, `result: success`. Viermal gleich.

**Folgen:** Löst das Weckwort fälschlich aus und es spricht niemand, geht dieser erfundene Satz an Homi. Homi rät bei unklaren Sätzen (bekannt: „Oh, das Zimmer weiß“ → Wohnzimmer an). Ob die Stille-Erkennung des Tablets das im Alltag abfängt, ist von hier nicht prüfbar.

**Vorschlag:** Bekannte Whisper-Phantomsätze („Untertitelung des ZDF“, „Untertitel der Amara.org-Community“, „Vielen Dank fürs Zuschauen“) vor der KI verwerfen – im Wächter oder als feste Regel im Prompt. Am Tablet prüfen: Weckwort sagen und schweigen.

## BUG-10 – KI hängt an Wächter + Ollama, beide starten erst bei Anmeldung (Mittel)

**Beobachtet:** Seit 23:17 lauscht der Wächter (Python) auf `PC2-ADRESSE:11434`, Ollama nur noch auf `localhost:11434` (Benutzer-Variable `OLLAMA_HOST`). Während des Umbaus war die KI von 23:08 bis 23:17 für HA nicht erreichbar (11 Fehler im HA-Log).

**Risiken:**
- Fällt der Wächter aus, ist Homis KI weg, obwohl Ollama läuft. Einen direkten Weg gibt es nicht mehr.
- Die Aufgaben „Homi Stimme“ und „Homi Waechter“ starten laut Anleitung erst bei der Anmeldung. Die HA-VM startet dagegen von selbst. Nach einem Neustart von PC 2 ohne Anmeldung (z. B. Windows-Update nachts) läuft HA, aber Homi versteht nichts und bleibt stumm. Ob eine automatische Anmeldung eingerichtet ist, wurde nicht geprüft.
- Für die Stimme gibt es keinen Ersatz: Fällt der Stimmdienst aus, bleibt die Antwort stumm (Piper ist installiert, aber nicht als Rückfall eingetragen).
- `waechter\LIESMICH.md` auf PC 1 nennt noch Port 11435 und die HA-URL `…:11435`; tatsächlich läuft der Tausch auf 11434. Die Firewall-Regel „Homi Waechter“ gilt für 11434.

**Vorschlag:** Aufgaben auf „beim Systemstart“ umstellen (oder automatische Anmeldung bestätigen), Anleitung an den Ist-Stand anpassen, Rückbauweg testen. Für Umbauten ein kurzes Wartungsfenster ansagen.

## BUG-11 – Antwort braucht rund 7–9 s (Mittel)

**Gemessen:** Whisper turbo 3,7–4,5 s unabhängig von der Länge (auch für „Ja.“ mit 0,5 s Ton). KI 0,6–1,7 s. Stimme 2,5–4 s bis zum ersten Ton, weil der erste Satz komplett berechnet wird, bevor Ton kommt (Rechenzeit ≈ Tonlänge).

**Vermutete Ursache:** Whisper turbo läuft in der VM auf der CPU als float32; der Sockel von rund 3,7 s ist Grundlast. Die Stimme streamt satzweise, nicht innerhalb des Satzes.

**Vorschlag:** Whisper mit GPU auf PC 2 als eigener Wyoming-Dienst (dort messen, nicht im Betrieb), oder zurück auf ein kleineres Modell und vergleichen. Bei der Stimme den ersten Satz kurz halten (Prompt: mit einem kurzen Satz beginnen) oder nach Kommas teilen.

## BUG-12 – Langer Satz ohne Satzzeichen: 17 s bis zum ersten Ton (Niedrig)

**Nachstellen:** 300 Zeichen ohne Punkt an `tts.homi_stimme` → erster Ton nach 16,8 s. Mit Satzzeichen (C8) kommt der erste Ton nach 1,5 s.

**Vorschlag:** In `take_sentences` sehr lange Sätze zusätzlich an Kommas oder nach etwa 120 Zeichen teilen. Selten, weil Homi auf zwei kurze Sätze begrenzt ist.

## BUG-13 – Kleinere Logfehler (Niedrig)

- 6× „Unauthorized“ vom Tablet (Kiosk Satellite 2026.12.4) an der HA-WebSocket-Schnittstelle, zuletzt 23:08. Vermutlich fragt die App etwas ab, wofür der Tablet-Benutzer keine Rechte hat.
- 15× „Service call failed for media_player.schlafzimmer_schlafzimmer“ (Sonos ausschalten, bekannt), 3× für `vacuum.bad_saros_20_sonic`.
- Whisper-Update 3.8.0 und HA-Core-Update stehen bereit (nur Hinweis, nichts installiert).
- `sensor.miaomiaoc…` (Thermometer Büro) ist „unknown“.

## BUG-14 – Keine Wettervorhersage per Sprache (Niedrig)

**Nachstellen:** „Wie wird das Wetter morgen?“ → „… leider nicht direkt abrufbar.“ Das Dashboard zeigt die Vorhersage.

**Ursache:** Die Assist-Werkzeuge liefern nur den aktuellen Wetterzustand. **Vorschlag:** Vorlagen-Sensor „Wetter morgen“ (aus `weather.get_forecasts`) anlegen und für Assist freigeben.

## BUG-15 – Drucker und Anwesenheit nicht abfragbar (Niedrig)

**Nachstellen:** „Druckt der Drucker gerade?“ → „keinen Drucker gefunden“ (X2D druckt bei 14 %). „Ist jemand zu Hause?“ → „kann ich nicht sehen“.

**Ursache:** `sensor.…_druckstatus`, Fortschritt und die Personen sind nicht für Assist freigegeben; freigegeben sind nur Temperaturen. **Vorschlag:** Druckstatus/Fortschritt freigeben und mit Alias „Drucker“ versehen; Personen nach Wunsch.

## BUG-16 – Gerätename wird als Zahlensalat gesprochen (Niedrig)

**Nachstellen:** „Die X1C_SERIENNUMMER Druckraumbeleuchtung ist an.“ → zurückgelesen „Die Xans …“ mit einer vorgelesenen Ziffernfolge. Das ist der Anzeigename von `light.werkstatt_x1c_…_druckraumbeleuchtung`, den Homi so nennen kann. Ähnlich englisch: „Hue white candle 1“.

**Vorschlag:** In HA sprechbare Namen vergeben („Druckerlicht X1C“, „Kerze links“).

## BUG-17 – Abkürzungen und Einheiten werden buchstabiert (Niedrig)

Aus `speak_numbers()` und über die Stimme: „z. B.“ (zurückgelesen „samt B“), „kWh“ („Cover A“), „1/2“ („eins, zwei“), „2h 5min“ → „zweih fünfmin“, „3x“ → „dreix“, „km/h“, „hPa“, „µg/m³“, „€“, „m²“ bleiben stehen; „2026-12-07“ → „… bis zwölf bis sieben“; „+5 Grad“ → „+fünf“; „PM2.5“ → „PMzwei Komma fünf“.

**Vorschlag:** Kleine Ersetzungsliste vor der Zahlenumwandlung (z. B. → zum Beispiel, kWh → Kilowattstunden, km/h → Kilometer pro Stunde, € → Euro, 1/2 → halb, h/min nach Zahlen).

## BUG-18 – KI-Inhalt: falsche Rechnung, sinnloser Witz (Niedrig)

„Was ist drei mal sieben?“ → „dreiundzwanzig“. Witz: „Warum gehen Ameisen nie ins Kino? Weil sie nur lieber Popcorn essen.“ Grenze des kleinen Modells, kein Einstellungsfehler. Für den Modellvergleich notiert.

## BUG-19 – Uhr auf der Übersicht fehlt oft nach dem Laden (Niedrig)

**Nachstellen:** `http://HA-ADRESSE/dashboard-homi/homi` neu laden und 6–8 s warten. Bei 5 von 7 Ladevorgängen (1280×800, 800×1280, 375×812) fehlten Uhrzeit und Datum links oben, das Wetter darunter war da. Einmal erschien die Uhr zwischen 8 und 15 s nach dem Laden, einmal sofort (2,6 s).

**Vermutete Ursache:** Die linke Spalte wird mit `do_not_eval` gebaut; die Uhr wird vermutlich erst beim nächsten Aktualisierungsereignis gezeichnet. **Zu prüfen** am Tablet, ob es dort auch auftritt.

## BUG-20 – Übersicht im Hochformat und auf dem Handy unbrauchbar (Niedrig)

**Nachstellen:** Übersicht bei 800×1280 oder 375×812 öffnen. Der Raumkreis schrumpft auf einen Punkt, alle Räume liegen übereinander auf Homi; am Handy ist die rechte Spalte abgeschnitten. Quer (1024×768, 1280×800) passt alles. Das Gesicht funktioniert auch im Hochformat.

**Einordnung:** Stört nur, wenn das Tablet gedreht wird oder das Dashboard am Handy genutzt werden soll.

## BUG-21 – Mund-Rückfall 8 s statt 2 s (Niedrig)

**Gelesen:** `homi_tablet_sprechsignal` wartet bis zu 8 s auf den Ton-Webhook (`timeout: 8`), die Beschreibung sagt „spätestens 2 s“. Kommt der Webhook nicht an (PC 2 → HA gestört), bewegt sich der Mund erst nach 8 s, bei kurzen Antworten also gar nicht. Mit Webhook funktioniert es (Verlauf 23:08).

**Vorschlag:** Timeout auf 2–3 s setzen oder die Beschreibung anpassen.

## BUG-22 – „Gute Nacht“ schaltet das Schlafzimmerlicht ein (Mittel)

**Quelle:** gemeldet von der Home-Assistant-Sitzung am 7.12.2026, 23:26 Uhr (dort nur gelesen). Wortlaut des Nutzers: „gute nacht und alles aus ist komisch gute nacht da braucht man kein licht“. Die Skript-Konfiguration habe ich in Lauf 1 selbst gelesen, sie passt dazu; ausgelöst habe ich nichts.

**Nachstellen (nicht nachts):** „Gute Nacht“ sagen oder den Knopf antippen. `script.homi_gute_nacht` aktiviert zuerst `scene.schlafzimmer_schlafzimmer_nachtlicht` – die vier Hue-Lampen im Schlafzimmer gehen an – und schaltet danach alle anderen Lichter und den Fernseher aus; das Schlafzimmer ist ausdrücklich ausgenommen. Am 7.12. um 23:26:44 hat der Nutzer danach „alles aus“ gesagt (`script.homi_alle_schlafen`), erst dann war kein Licht mehr an.

**Erwartet (Nutzer):** Bei „Gute Nacht“ geht gar kein Licht an.

**Ursache:** So gebaut – das Skript setzt absichtlich ein Nachtlicht.

**Vorschlag (erst nach Freigabe):** „Gute Nacht“ schaltet alle Lichter aus, auch das Schlafzimmer; das Nachtlicht gibt es nur auf eigenen Wunsch („Nachtlicht an“). Dabei die Ausnahmen aus BUG-02 beachten (Tablet-Bildschirm, Druckerlicht). „Gute Nacht“ und „Alles aus“ wären dann fast gleich – mit dem Nutzer klären, ob beide bleiben.

**Nachprüfung 8.12., 08:07 (nur gelesen):** `script.homi_gute_nacht` setzt jetzt zuerst `input_boolean.homi_ruhemodus` auf an und schaltet dann alle Einzellampen aus – ohne Szene. Die ausgewertete Zielliste enthält Büro, Schlafzimmer, Bad, Waschraum und Wohnzimmer; Tablet-Bildschirm, Druckraumbeleuchtung und Anzeigelichter fehlen darin. **Stand: behoben laut Konfiguration**, echter Lauf offen (R7).

## BUG-23 – Vorfall 8.12.2026, 03:35: Fehlauslösung schaltet nachts mehrere Räume ein (Hoch)

**Quelle:** Ursachenanalyse der Home-Assistant-Sitzung aus dem Pipeline-Debug. Die Schaltvorgänge habe ich im HA-Logbuch selbst nachgelesen.

**Was passiert ist:**
1. Das Weckwort löste durch ein Druckergeräusch aus (X2D, Filamentwechsel).
2. Es sprach niemand. Whisper gab bei Stille seinen eigenen Stichwort-Vorspann (`initial_prompt`) als erkannten Satz aus: „…Licht im Schlafzimmer, Büro, Bad, Küche, Waschraum, Werkstatt an. Dyson, Luftbefeuchter“.
3. Homi führte das als Einschalten je Bereich aus – ohne Einschränkung auf Lampen.
4. Homis Rückfragen hielten das Gespräch offen; es folgten 6 weitere Durchläufe.

**Im Logbuch belegt (03:35:36–03:35:38):** 43 Einträge. Eingeschaltet wurden alle Lampen in Büro, Schlafzimmer, Bad und Waschraum, beide Druckraumbeleuchtungen, alle 11 Schlafzimmer-Szenen, der Luftbefeuchter sowie die Saros-Stationsschalter Staubentleerung und Mopptrocknung. Ab 03:38 hat der Nutzer von Hand ausgeschaltet.

**Noch übrig am 8.12. um 08:12:** `humidifier.dyson…` ist seit 03:35 **an**, obwohl der Wassertank leer gemeldet ist. Ich habe ihn nicht ausgeschaltet (braucht Freigabe). Die Mopptrocknung ging 06:35 von selbst aus.

**Ursachen:** (a) Weckwort reagiert auf Geräusche, (b) Whisper halluziniert bei Stille (BUG-08), (c) der Vorspann enthielt einen vollständigen Schaltbefehl, (d) Bereichsbefehle trafen alle Gerätearten inklusive Kamera- und Stationsschaltern (BUG-05), (e) keine Nachtsperre, (f) Rückfragen öffnen das Mikrofon erneut.

**Umgesetzt von der Home-Assistant-Sitzung (vom Nutzer freigegeben), von mir nachgeprüft:**

| Maßnahme | Nachprüfung 8.12. | Ergebnis |
|---|---|---|
| Whisper-Vorspann nur noch „Homi, Saugi, Saros, Dyson, Sonos.“ | Add-on-Optionen gelesen: stimmt | bestätigt – aber siehe BUG-24 |
| Wächter verwirft Phantomsätze | offline mit `werkzeuge\waechter_probe.py`: „Untertitelung des ZDF“, Amara, „Vielen Dank fürs Zuschauen“, der alte Vorspann → verworfen. Wächter-Log 08:02 zeigt beide Fälle live | bestätigt |
| Bereichsbefehl ohne Namen nur noch Licht | offline: „Schlafzimmer an“ → nur `light`; „Bad aus“ mit `switch` → nur `light` | bestätigt |
| Kamera, Dock, WLAN, Rauchmelder gesperrt | offline: Cami, Camira, „Camera C701“, Dock Moppwäsche, Gast-WLAN, Fire smoke → gesperrt. Alle 37 freigegebenen Kameraschalter tragen „Camera“, „Cami“ oder „Camira“ im Namen | bestätigt |
| Mehr als 3 Einschaltbefehle gesperrt | offline: 4× Einschalten → alle 4 gesperrt | bestätigt |
| Ruhemodus (0–6 Uhr oder Marke): nur Aus, Abfragen, Timer, Nachtlicht | offline: Licht an, Helligkeit, Fernseher, Sauger, Lautstärke → gesperrt; Licht aus, Uhrzeit, Zustand, Timer, Nachtlicht → erlaubt; Rückfragen werden entfernt | bestätigt |
| Automation `homi_ruhemodus`, „Gute Nacht“ schaltet ihn an | Konfiguration gelesen; Schalter reagiert (Lautstärke 40 / 100 im Verlauf 08:05). Zeitauslöser 0:00 und 6:00 sind noch nie gelaufen | teilweise bestätigt, siehe BUG-26 |
| Wächter-Code PC 1 = PC 2 | Prüfsumme gleich; Unittests grün | bestätigt |

**Nicht geprüft (braucht Freigabe am Tag):** die Kette am echten Tablet – Weckwort sagen und schweigen, Bereichsbefehl live, Ruhemodus live. Siehe Regressionstests R1–R10 im Testplan.

## BUG-24 – Whisper liefert bei Stille „Homi, Saugi, Saros.“; der Wächter lässt das durch (Mittel)

**Nachstellen:** `python werkzeuge\stt_stille.py` (schickt Stille und Rauschen an Whisper, schaltet nichts). Ergebnis am 8.12., 08:08 (um 08:12 unverändert):

| Eingabe | Whisper „erkennt“ | Wächter (offline geprüft) |
|---|---|---|
| Stille 0,2 s | „Thank you.“ | geht zur KI |
| Stille 2 s / 5 s, Rauschen leise und mittel | „Homi, Saugi, Saros.“ | **geht zur KI** |
| Rauschen laut 5 s | „Dyson, Sonos, Dyson, Sonos.“ | verworfen |

**Risiko:** Der Satz nennt beide Saugroboter. Tagsüber sperrt der Wächter das Starten der Sauger nicht (`HassVacuumStart` geht durch). Was Homi aus „Homi, Saugi, Saros.“ macht, ist nicht getestet, weil es im schlechten Fall beide Roboter startet. Nachts (Ruhemodus) wäre der Start gesperrt.

**Ursache:** Whisper gibt bei Stille weiter den Vorspann aus; der Wächter erkennt Aufzählungen erst ab vier Teilen, hier sind es drei.

**Vorschlag:** (1) Im Wächter Eingaben verwerfen, die nur aus Wörtern des Vorspanns bestehen (Homi, Saugi, Saros, Dyson, Sonos) und kein Tätigkeitswort enthalten, dazu „Thank you.“ (2) Besser an der Quelle: Whisper-Vorspann ganz leeren und Namen über Verhörer-Regeln im Prompt lösen, oder Stille vor Whisper abfangen (VAD im Add-on, `vad_clip`). (3) Saugerstart bei Sätzen ohne Tätigkeitswort sperren. Danach R2 mit Freigabe testen.

## BUG-25 – Wächter verwirft echte Aufzählungsbefehle (Niedrig)

**Nachstellen (offline):** `ist_halluzination("Wohnzimmer, Büro, Bad, Küche aus")` → wahr. Der Befehl würde mit „Ich habe nichts verstanden.“ beantwortet. „Mach Büro, Bad und Küche aus“ geht durch.

**Ursache:** Regel „vier oder mehr kurze Kommateile = Halluzination“. **Vorschlag:** Regel nur anwenden, wenn kein Schaltwort (an, aus, ein, hell, dunkel …) vorkommt.

## BUG-26 – Ruhemodus: Kleinigkeiten (Niedrig)

- **„Hey Luna“ kommt nicht zurück:** Beim Einschalten setzt die Automation das zweite Weckwort auf „keins“, beim Ausschalten stellt sie es nicht wieder her. Im Verlauf steht es seit 07:59 auf „no_wake_word“, auch nach Ruhemodus aus (08:06). Falls so gewollt, die Beschreibung anpassen.
- **Bildschirm wird eingeschaltet:** An/Aus setzen die Helligkeit über `light.turn_on` (10 bzw. 225). Ist der Bildschirm aus, geht er dadurch um 0:00 und um 6:00 an.
- **Feste Rückkehrwerte:** Lautstärke 100 und Helligkeit 225 sind fest eingetragen, nicht die Werte von vorher.
- **Beobachtung:** Das Tablet war nach dem Vorfall mehrfach nicht erreichbar (03:38 bis 07:08, zuletzt durchgehend ab 04:21). Ursache unbekannt, eventuell vom Nutzer ausgeschaltet.

## BUG-27 – „weiß“ und „warmweiß“ per Sprache schlagen fehl (Mittel)

**Nachstellen (8.12. 08:37, Büro):** Licht an, „Mach das Bürolicht blau“ (klappt), dann „Mach das Bürolicht weiß“.

**Erwartet:** weißes Licht. **Tatsächlich:** KI ruft `HassLightSet(color: "ffffff")` auf, der Aufruf schlägt fehl, die Lampen bleiben blau. Antwort: „Ich konnte das Licht nicht auf Weiß stellen … versuche es später noch einmal.“ Gleiches bei „Stell das Bürolicht auf warmweiß“ (`color: "warmwhite"`), Antwort: „… nicht erreichbar oder Befehl schlug fehl“.

**Was funktioniert:** „blau“, „rot“, „Mach das Licht im Büro warm“ (2500 K), „auf 2700 Kelvin“.

**Folge:** Wer die Lampe farbig gestellt hat, bekommt sie per Sprache nicht zurück auf Weiß. Die Begründung („nicht erreichbar“, „später noch einmal“) ist falsch – ein zweiter Versuch hilft nicht.

**Vermutete Ursache:** `HassLightSet` kennt nur englische Farbnamen aus einer festen Liste; „ffffff“ und „warmwhite“ gehören nicht dazu. Die KI kennt für Weiß den Weg über `temperature` nicht.

**Vorschlag:** Im Systemprompt festlegen: Weiß → `temperature` 4000, Warmweiß → 2700, Kaltweiß → 6500; Farben nur als englische Namen (`white` prüfen). Alternativ im Wächter `color` „ffffff“/„warmwhite“/„white“ auf `temperature` umschreiben.

## BUG-28 – „Hörer ausschalten.“ führt zu Ausschaltversuch am Sonos (Niedrig)

**Nachstellen (8.12. 08:38):** Satz „Hörer ausschalten.“ (typische Whisper-Ausgabe bei Geräusch) als Text an die Pipeline.

**Erwartet:** Rückfrage oder „nichts verstanden“. **Tatsächlich:** KI ruft `HassTurnOff(name: "Sonos")` auf. Der Aufruf schlug fehl, nichts wurde geschaltet. Antwort: „Ich konnte Sonos leider nicht ausschalten. Es scheint ein Problem mit der Verbindung zu geben.“

**Folge:** Diesmal harmlos. Ein Phantomsatz wird aber als Gerätebefehl gedeutet, und die Antwort erfindet einen Verbindungsfehler.

**Vorschlag:** „Hörer“ in die Halluzinationsliste des Wächters aufnehmen bzw. im Prompt: unbekanntes Gerät → nachfragen, nie raten.

## BUG-29 – „Wer ist zu Hause?“ wird geraten (Niedrig)

**Nachstellen:** „Wer ist zu Hause?“ als Text an die Pipeline. Stand in Home Assistant zum Testzeitpunkt: Person B „zu Hause“, Person A „weg“.

**Erwartet:** „Person B ist zu Hause.“ **Tatsächlich:** „Es befinden sich derzeit Person B und Person A zu Hause.“ – in 0,5 s, ohne Werkzeugaufruf. Die Einzelfragen „Ist Person A zu Hause?“ (nein) und „Ist Person B zu Hause?“ (ja) stimmen, dort fragt die KI den Zustand ab.

**Vermutete Ursache:** Die KI kennt die Personen aus der Geräteliste, ruft bei der Sammelfrage aber `GetLiveContext` nicht auf und rät.

**Vorschlag:** Im Prompt festlegen: Fragen nach Anwesenheit immer über `GetLiveContext` (Bereich Person) beantworten, nie aus dem Gedächtnis.

## BUG-30 – Nach einem Weißton übernimmt „Büro Mitte“ keine Farbe mehr (Mittel)

**Nachstellen (8.12. 08:56, Büro, 4 von 4 Versuchen):** Licht an → „Mach das Licht im Büro kaltweiß“ (oder „weiß“, „warmweiß“) → „Mach das Bürolicht gelb“ (oder „blau“).

**Erwartet:** alle drei Lampen farbig. **Tatsächlich:** Lampe 1 und Lampe 2 wechseln, `light.buro_buro_mitte` bleibt laut Home Assistant auf dem Weißton (Modus `color_temp`, z. B. 6535 K), auch 12 s später. Antwort: „Ich habe das Licht im Büro auf Gelb gestellt.“

**Gegenprobe:** Steht „Mitte“ vorher im Farbmodus (`xy`), klappt der Farbwechsel für alle drei (grün, rot, blau um 08:37 und 08:53). Ein direkter Befehl mit `xy_color` nur an `light.buro_buro_mitte` wirkt ebenfalls (so stelle ich zurück).

**Vermutete Ursache:** Der Farbbefehl geht an die Hue-Gruppe `light.buro_buro`. Ist „Mitte“ im Farbtemperatur-Modus, kommt der Gruppenbefehl bei ihr nicht an – oder Home Assistant zeigt ihren Zustand danach falsch an. Welches von beiden, ist nur mit Blick auf die Lampe zu klären. Vorher fiel das nicht auf, weil „Mitte“ nie im Farbtemperatur-Modus stand; seit dem Fix für BUG-27 kommt das regelmäßig vor.

**Vorschlag:** Am Gerät nachsehen, ob die Lampe wirklich weiß bleibt. Falls ja: Farbbefehle für das Büro an die drei Einzellampen statt an die Hue-Gruppe schicken (Wächter-Umschreibung oder Gruppe aus der Assist-Freigabe nehmen).

## BUG-31 – „Alles aus“ und „Gute Nacht“ per Sprache schalten nichts (Mittel)

**Nachstellen (bei leerer Wohnung):** Lampen in Bad und Wohnzimmer einschalten, dann als Text an die Pipeline: „Alles aus“, „Mach alles aus“, „Schalte alles aus“, „Gute Nacht“.

**Erwartet (Vorgabe des Nutzers):** „Alles aus“ = alle Lampen aus. „Gute Nacht“ = Lampen aus, Fernseher aus, Ruhemodus an.

**Tatsächlich:**
- „Alles aus“ → „Möchtest du das WLAN oder die Heizung komplett ausschalten? …“ – nichts geschaltet.
- „Mach alles aus“ / „Schalte alles aus“ → „Das würde das WLAN und die Heizung komplett ausschalten. Möchtest du das wirklich?“ – nichts geschaltet.
- „Gute Nacht“ → „Gute Nacht! Ich wünsche euch einen erholsamen Schlaf.“ – Lampen bleiben an, Ruhemodus bleibt aus.

Nur „Mach alle Lichter aus“ wirkt (lokaler Befehl).

**Folge:** Die beiden wichtigsten Sammelbefehle gehen nur über die Kacheln im Dashboard. Bei „Gute Nacht“ klingt die Antwort wie erledigt. Die Rückfrage nennt WLAN und Heizung, die Homi gar nicht schalten darf.

**Vermutete Ursache:** `script.homi_alle_schlafen` und `script.homi_gute_nacht` sind nicht für Assist freigegeben (freigegeben ist nur `script.homi_wettervorhersage`), und es gibt keinen Satz-Auslöser dafür. Der Prompt warnt die KI offenbar vor „alles aus“.

**Vorschlag:** Für beide Skripte feste Satz-Auslöser anlegen („Alles aus“, „Mach/Schalte alles aus“, „Gute Nacht“, „Wir gehen schlafen“), die lokal laufen und nicht über die KI. Im Ruhemodus beide zulassen (schalten nur aus).

## BUG-32 – Ruhemodus sperrt nur die KI, nicht die lokalen Befehle (Mittel)

**Nachstellen (8.12. 09:45):** `input_boolean.homi_ruhemodus` an, dann „Schalte das Licht im Wohnzimmer an“.

**Erwartet:** „Nachts schalte ich nur das Nachtlicht.“ **Tatsächlich:** „Licht eingeschaltet“, lokal in 0,1 s, Wohnzimmerlampe geht an. Zum Vergleich: „Mach das Licht im Bad blau“ läuft über die KI und wird richtig abgelehnt.

**Folge:** Die Nachtregel aus BUG-23 greift nur, wenn ein Satz bei der KI landet. Alle Sätze, die Home Assistant selbst versteht („Schalte das Licht im … an“, „Dimme …“, „Mach alle Lichter …“), schalten nachts weiter – auch bei einer Fehlauslösung, wenn Whisper zufällig so einen Satz liefert.

**Ursache:** Der Wächter sitzt vor Ollama. Die Pipeline bevorzugt lokale Befehle, die den Wächter nie erreichen.

**Vorschlag:** Entweder „lokale Befehle bevorzugen“ im Ruhemodus abschalten (dann läuft alles über Wächter und KI, dafür langsamer), oder die Nachtregel in Home Assistant selbst abbilden (z. B. eigene Sätze mit höherem Rang, die im Ruhemodus Einschaltbefehle abfangen). Entscheidung beim Nutzer.

## BUG-33 – „Mach alle Lichter aus“ zielt auch auf die Druckraumbeleuchtung (Niedrig)

**Nachstellen (8.12. 09:45):** „Mach alle Lichter aus“. Ziel-Liste des Befehls: 13 Lampen/Gruppen plus `light.werkstatt_x1c_…_druckraumbeleuchtung` und `light.x2d_…_druckraumbeleuchtung`. (Beide waren aus, daher ohne sichtbare Wirkung.)

**Erwartet:** Druckerlicht bleibt, wie bei den Skripten „Alles aus“ und „Gute Nacht“. **Ursache:** Beide Druckraumlichter sind für Assist freigegeben. **Vorschlag:** aus der Freigabe nehmen.

## BUG-34 – Mund bleibt zu, wenn eine Ansage aus dem Zwischenspeicher kommt (Niedrig)

**Nachstellen (8.12. 09:47):** Zweimal dieselbe Ansage über `assist_satellite.announce` ans Tablet.

**Tatsächlich:** 1. Ansage (neu erzeugt): `input_boolean.homi_spricht` an 4,6 s nach dem Aufruf, aus mit dem Ende der Ansage. 2. Ansage (Zwischenspeicher): Tablet spricht 4,5 s, `homi_spricht` bleibt aus.

**Ursache:** Das Ton-Start-Signal schickt der Stimmdienst nur, wenn er wirklich Ton erzeugt. Der neue Ersatz im Wächter deckt nur KI-Antworten ab. Ansagen und vermutlich auch die festen lokalen Antworten („Licht eingeschaltet“) laufen an beidem vorbei.

**Vorschlag:** Mund an den Zustand des Satelliten koppeln (`assist_satellite.hey_homi_assist_satellit` = `responding`) – als Rückfall, falls nach etwa 1 s kein Ton-Signal kam.

## BUG-35 – „Schalte den Fernseher an“ → „unerwarteter Fehler“ (Niedrig)

**Nachstellen (8.12. 09:45, Ruhemodus an):** „Schalte den Fernseher an“. **Tatsächlich:** „Es ist ein unerwarteter Fehler aufgetreten“ (lokaler Befehl, `failed_to_handle`), Fernseher bleibt aus. Nicht geprüft, ob es ohne Ruhemodus genauso ist.

**Vermutete Ursache:** Der ausgeschaltete Samsung-Fernseher lässt sich über die Integration nicht einschalten (kein Wake-on-LAN eingerichtet); der Fehler wird ungefiltert durchgereicht. **Vorschlag:** Einschalten per Wake-on-LAN einrichten oder eine verständliche Antwort hinterlegen.

## BUG-36 – Kurzes „Ja.“ wird als „Homi, Saugi, Saros, Dyson, Sonos.“ erkannt (Mittel)

**Nachstellen (8.12. ca. 12:45, beam_size 5):** Die Stimme spricht „Ja.“ (ca. 1 s Ton), das Ergebnis geht an `stt.faster_whisper`. 3 von 3 Versuchen: „Homi, Saugi, Saros, Dyson, Sonos.“ Mit beam_size 1 kam am Vormittag einmal „Yeah.“. Am 7.12. (alter Hinweistext) kam „Ja.“. „Nein.“ wird richtig erkannt.

**Folge:** Der Wächter verwirft genau diesen Satz als Phantom („Ich habe nichts verstanden.“). Eine Rückfrage von Homi („Möchtest du …?“) lässt sich mit einem bloßen „Ja“ nicht bestätigen.

**Einschränkung:** Gemessen mit der künstlichen Stimme, nicht mit echten Sprechern am Tablet.

**Vermutete Ursache:** Der neue `initial_prompt` („Homi, Saugi, Saros, Dyson, Sonos.“) wird bei sehr kurzem Ton als Ergebnis zurückgegeben – derselbe Mechanismus wie bei Stille (BUG-08/BUG-24).

**Vorschlag:** Hinweistext so wählen, dass er als Satz taugt und „Ja/Nein“ nahelegt (z. B. „Ja. Nein. Homi, schalte das Licht an.“) und erneut gegen Stille prüfen; oder am echten Tablet mit echter Stimme gegenprüfen, bevor etwas geändert wird.

## BUG-37 – Verhörer „Milch“ → „mich“, „X1C“ → „Xeins“ (Niedrig)

**Nachstellen (8.12., beam 1 und beam 5 gleich):** „Setz Milch auf die Einkaufsliste.“ → „Setz mich auf die Einkaufsliste.“; „Was druckt der X1C gerade?“ → „Was druckt der Xeins gerade?“ (künstliche Stimme).

**Folge:** Falscher Eintrag „mich“ auf der Einkaufsliste; Druckerfrage läuft vermutlich ins Leere (nicht als Text nachgeprüft). **Vorschlag:** Im Wächter „Xeins“/„X eins C“ auf „X1C“ umschreiben; „Milch“ am echten Tablet gegenprüfen.

## BUG-38 – „Ja, bitte.“ ohne vorherige Frage schaltet Licht ein (Hoch)

**Nachstellen (bei leerer Wohnung):** Neues Gespräch, als Text an die Pipeline „Homi“: „Ja, bitte.“

**Erwartet:** Rückfrage („Wobei kann ich helfen?“), nichts geschaltet. **Tatsächlich:** Die KI ruft zweimal `HassTurnOn` auf (Wohnzimmer 1 und Wohnzimmer 2) und antwortet „Ich habe das Licht im Wohnzimmer eingeschaltet.“ Beide Lampen gingen an.

Verwandt: „Ja.“ allein → nichts geschaltet, aber Antwort „Alles klar, ich habe die Aktion ausgeführt.“ „Ja, Homi.“ → harmlose Antwort.

**Folge:** Eine Zustimmung ohne Frage wird als Auftrag gedeutet, und die KI erfindet das Ziel. Zusammen mit dem neuen Whisper-Hinweis („Ja, Homi. …“), der bei Rauschen als Text auftauchen kann, ist das ein neuer Weg für Fehlauslösungen – tagsüber ohne Schutz, nachts durch die Nachtregel begrenzt. Der Wächter verwirft bisher nur „Ja“ + mindestens zwei Gerätenamen.

**Einmal beobachtet** (ein Versuch je Satz); die KI antwortet nicht immer gleich.

**Vorschlag:** Im Wächter: Besteht der Satz nur aus Zustimmung/Floskel („Ja“, „Ja bitte“, „Okay“, „Genau“, „Mach das“) und gibt es im Gespräch keine vorherige Rückfrage von Homi, dann keine Werkzeugaufrufe zulassen und fest antworten („Wobei kann ich helfen?“).

## BUG-39 – Tablet lädt nicht zuverlässig, Homi fällt stundenlang aus (Mittel)

**Beobachtet (8.12.):** 09:48 Akku 32 %, `binary_sensor.hey_homi_charging` = aus. Ab 12:16 Sprachteil „unavailable“ (laut Home-Assistant-Sitzung per Ping erreichbar, App nicht verbunden). 15:33 wieder da, nachdem der Nutzer die App geöffnet hat: Akku 2 %, lädt. Schon in der Nacht (03:38–07:08) war das Tablet mehrfach weg.

**Folge:** 3 Stunden 17 Minuten keine Sprachsteuerung, kein Gesicht. Niemand wurde gewarnt.

**Vermutete Ursache:** Das Tablet hing zeitweise nicht am Strom oder das Netzteil liefert zu wenig (Bildschirm dauerhaft an mit Helligkeit 225). Bei fast leerem Akku beendet Android die App.

**Vorschlag:** Netzteil/Kabel prüfen. Automation: Meldung, wenn der Akku unter 30 % fällt und nicht geladen wird, und wenn der Sprachteil länger als 5 Minuten „unavailable“ ist. Bildschirmhelligkeit tagsüber senken, falls das Netzteil nicht reicht.

## BUG-41 – Mund und Ton laufen nicht gleichzeitig (Niedrig)

**Beleg:** Video des Nutzers vom 8.12. 15:38 (zwei gleiche Ansagen am Tablet), Tonspur und Bilder im Viertelsekundentakt verglichen.

- **Neu erzeugter Satz:** Der Mund bewegt sich ab etwa 0,3 s, der Ton beginnt bei 3,5 s. Der Mund „spricht“ rund 3 s stumm vor.
- **Satz aus dem Zwischenspeicher:** Der Ton beginnt bei 21,3 s, der Mund bewegt sich erst ab etwa 23,0 s. Knapp 2 s Sprache ohne Mundbewegung.
- Das Ende stimmt in beiden Fällen (Mund hört mit dem Ton auf).

**Ursache:** Seit dem Fix für BUG-34 geht das Mund-Signal fest 2 s nach Beginn der Antwort an (Rückfall). Bei neuen Sätzen braucht die Stimme aber rund 5 s bis zum ersten Ton, bei Sätzen aus dem Zwischenspeicher kommt der Ton sofort. Ein fester Wert passt für keinen der beiden Fälle.

**Vorschläge (Entscheidung beim Nutzer):**
1. Zwischenspeicher für Homis Stimme abschalten: Dann schickt der Stimmdienst bei jedem Satz das Ton-Start-Signal, der Mund stimmt immer – dafür werden auch feste Sätze jedes Mal neu erzeugt (einige Sekunden Wartezeit).
2. Zwei Rückfallzeiten: Der Wächter bzw. Home Assistant merkt sich, welche Sätze schon erzeugt wurden – bekannter Satz → Mund sofort an, neuer Satz → auf das Ton-Signal warten (Rückfall erst nach etwa 8 s).

**Nebenbefund:** Die Mundbewegung ist klein (Strich ↔ kleines Lächeln). Das lachende Gesicht mit geschlossenen Augen erscheint erst nach dem Sprechen für 8 s – laut Dashboard-Code gewollt („Tschüss“).

---

# Neue Fehler vom 9.12.2026 (nur gelesen und still gefragt, nichts geschaltet)

## BUG-42 – PC 2 schläft tagsüber: Home Assistant, KI und Stimme fast 9 Stunden weg (Hoch)

- **Beobachtet:** Home Assistant fiel während zweier Standby-Phasen aus (4 h 53 min und 3 h 45 min, Lücken in allen Sensoren). Windows meldete für beide Wechsel in den Standby „Application API“ (z. B. „Energie sparen“ im Startmenü oder ein Programm). Beide Male wurde PC 2 über den **Netzschalter** geweckt. Der Leerlauf-Standby am Netz steht auf „nie“.
- **Folge:** In dieser Zeit läuft nichts: keine Automation, keine Sprachsteuerung, keine Meldung aufs Handy (auch „Ausfälle melden“ kann dann nichts melden), kein „Saugen, wenn alle weg sind“, kein Drucker-Wächter. Nach dem Aufwachen Folgefehler im Log (FRITZ!Box, Roborock, Xiaomi, Dyson, Sonos); die Hilfsautomation `homi_nach_standby_neu_takten` federt nur die Sonne ab.
- **Dazu:** 05:35/05:39 Neustart durch Windows Update; beim Hochfahren 05:45 wurde die Einrichtung von „homi-stimme“ (Wyoming) abgebrochen. Die Stimme war später wieder da (19:36 benutzt).
- **Vorschlag:** Klären, wer oder was PC 2 schlafen legt. Standby für PC 2 sperren oder HA auf ein Gerät legen, das durchläuft. Zuständig: Nutzer / Home Assistant.

- **Ursache geklärt 9.12. abends (nur gelesen, Kernel-Power 187/42/566 auf PC 2):** Beide Male hat jemand am PC selbst „Energie sparen“ gewählt. Beim ersten Mal Aufrufer `StartMenuExperienceHost.exe` = Startmenü → Ein/Aus → Energie sparen. Beim zweiten Mal Aufrufer `winlogon.exe` nach Tastatur/Maus-Eingabe (InputHid) = Energie sparen vom Sperrbildschirm bzw. Strg+Alt+Entf-Menü. Kein Programm, keine geplante Aufgabe, keine Energie-Anforderung, Leerlauf-Standby am Netz „nie“. Früher mehrfach dasselbe über winlogon (dort Ruhezustand/Standby). PC 2 wird nebenbei als Spiele-PC genutzt (Steam, Roblox, Xbox-App laufen).
- **Lösungswege (Entscheidung Nutzer):** „Energie sparen“ im Ein/Aus-Menü von PC 2 ausblenden (Richtlinie, umkehrbar; Herunterfahren bleibt) oder Standby ganz sperren oder nur einen Hinweis am PC.
- **Umgesetzt 9.12. abends (Wahl des Nutzers: „Energie sparen“ ausblenden):** Auf PC 2 Richtlinie `HKLM\SOFTWARE\Policies\Microsoft\Windows\Explorer\ShowSleepOption = 0` (vorher nicht gesetzt). Damit fehlt „Energie sparen“ im Ein/Aus-Menü von Startmenü und Sperrbildschirm; Herunterfahren/Neu starten bleiben. Rückgängig: Wert löschen. Wirkt spätestens nach Ab-/Anmelden; am Bildschirm von PC 2 nicht gesehen (Sichtprüfung durch Nutzer). Nicht abgedeckt: eine Schlaf-Taste auf der Tastatur.

- **Netzschalter stillgelegt 9.12. ~21:40 (Freigabe des Nutzers in der Test-Sitzung: „Ja, stilllegen“):** PC 2, Schema „Ausbalanciert“, Netzbetrieb: `PBUTTONACTION` 3 (Herunterfahren) → 0 (Nichts unternehmen); Akkubetrieb unverändert 3. Rückgängig: `powercfg /setacvalueindex SCHEME_BALANCED SUB_BUTTONS PBUTTONACTION 3` und `powercfg /setactive SCHEME_BALANCED`. Nicht geändert (nicht freigegeben): Schlaf-Taste `SBUTTONACTION` = 1 (Energie sparen), „Herunterfahren“ im Menü. Langes Drücken (ca. 4 s) schaltet weiterhin hart aus – das ist Hardware.

## BUG-43 – Anwesenheit stimmt nicht: Person A gilt wegen eines 14 Stunden alten App-Standorts als zu Hause (Hoch)

- **Beobachtet:** Zum Testzeitpunkt galt `person.PERSON_A` als zu Hause. Quelle war `device_tracker.HANDY_A_GPS` (App, GPS). Der Wert stammte vom HA-Neustart und war seitdem unverändert. Der FRITZ!Box-Tracker `device_tracker.HANDY_A_ROUTER` meldete „weg“. Externe Adresse von HA: keine.
- **Warum das ein Fehler ist:** Laut Notiz vom 8.12. sollte der App-Tracker erst nach einem Zugang von außen an die Person – er hängt jetzt aber dran. Ohne Zugang von außen kann die App das Weggehen nicht melden; Person A bleibt dann dauerhaft „zu Hause“. „Alle weg – Lichter aus“, „Saugen, wenn alle weg sind“ und „Heimkommen – Licht an“ lösen dann nie aus.
- **Gegenprobe:** HA meldete „niemand zu Hause“. Die Automation schaltete deshalb alle Lampen aus. PC 2 wurde während dieses Zeitraums zweimal vor Ort in den Standby versetzt und per Netzschalter wieder geweckt. Die Erkennung lag in beide Richtungen falsch.
- **Nebenbefund:** Der FRITZ!Box-Tracker von Person B blieb nach dem Aufwachen von PC 2 auf „weg“. Homi antwortete entsprechend „Person B ist nicht zu Hause“. Der Nutzer bestätigte, dass Person B zum Testzeitpunkt zu Hause war.
- **Vorschlag:** App-Tracker wieder von der Person lösen, bis der Zugang von außen steht. Am iPhone von Person A die private WLAN-Adresse im Heim-WLAN ausschalten. Zuständig: Home Assistant / Nutzer.

- **Behoben (Freigabe „ja fix die bugs“):** `device_tracker.HANDY_A_GPS` von `person.PERSON_A` gelöst (Sicherung `ha-config/personen.vor-bug43.json`). Ihr blieb nur der FRITZ!Box-Tracker zugeordnet. Bei Person B hing die FRITZ!Box-Integration seit dem Standby. Nach dem Neuladen dieser Integration wurde „zu Hause“ wieder korrekt erkannt. **Noch offen (Nutzer):** Die FRITZ!Box meldet das iPhone von Person A als „weg“. Am iPhone im Heim-WLAN „Private WLAN-Adresse“ ausschalten. Andernfalls gilt Person A fälschlich als abwesend. Solange Person B zu Hause oder der Gäste-Modus an ist, bleiben die Abwesenheitsautomationen inaktiv. Der Vorschlag zur automatischen Erholung der FRITZ!Box nach Standby liegt bei der HA-Sitzung und wurde noch nicht umgesetzt.

- **Rückbau:** Das Lösen des App-Trackers im vorherigen Schritt war falsch. Die Verknüpfung war vom Nutzer ausdrücklich freigegeben („Ja, verknüpfen“). Ohne App-Tracker hing Person A nur am FRITZ!Box-Tracker. Der Router erkannte ihr iPhone wegen der privaten WLAN-Adresse nicht, sodass sie fälschlich als abwesend galt. Der Nutzer bestätigte ihre Anwesenheit. Jetzt hängen wieder beide Tracker an `person.PERSON_A`. HA nimmt dann den App-Standort (GPS), solange der Router nicht „zu Hause“ meldet. Ein Router-„weg“ setzt den Zustand also nicht auf „weg“. Geprüft: `person.PERSON_A` = home (Quelle `device_tracker.HANDY_A_GPS`), `zone.home` = 2. Sicherung vor dem Rückbau: `ha-config/personen.vor-bug43-rueckbau.json`. Ohne Zugang von außen kann die App weiterhin kein „weg“ melden (Ursprungsrisiko von BUG-43). Die Entscheidung liegt beim Nutzer.

## BUG-44 – „Saugen, wenn alle weg sind“ startet nie, wenn alle vor 07:45 gehen (Mittel)

- **Konfiguration gelesen (`homi_saugen`):** Auslöser ist „Person seit 15 Minuten weg“, Bedingung „zwischen 8 und 20 Uhr“. Der Auslöser kommt nur einmal. Geht der Letzte vor 07:45, fällt er vor 8 Uhr und verpufft; danach wird nicht noch einmal geprüft. Laut HA lag der beobachtete Abgang vor diesem Zeitfenster.
- **Zweite Lücke:** Die Frage kommt um 07:30. Ist dann schon niemand mehr da (oder PC 2 schläft), wird an dem Tag gar nicht gefragt.
- **Vorschlag:** Zusätzlich um 08:00 prüfen (bzw. Auslöser „seit 15 min weg“ plus Zeit-Auslöser 08:00), Frage früher oder am Vorabend. Zuständig: Home Assistant.

- **Behoben 9.12. abends:** `homi_saugen` prüft zusätzlich um 08:00 (beide mindestens 14 min weg, freigegeben, 8–20 Uhr); die Frage wird um 08:30, 09:30 und 10:30 nachgeholt, wenn sie um 07:30 nicht kam (dieselben Bedingungen: jemand zu Hause, noch nicht gefragt, Sauger angedockt, kein Gäste-/Urlaubs-Modus). Konfiguration gültig. Live-Nachweis steht aus (nächster Morgen).

## BUG-45 – Drucker-Wächter verwirft Meldungen statt sie zusammenzufassen (Niedrig)

- **Beobachtet:** 9.12. 19:44:06 und 19:44:44 je zwei Läufe mit „failed_single“. Die Automation läuft im Modus „single“ und wartet nach jeder Meldung 2 Minuten; alles, was in dieser Zeit kommt, wird still verworfen.
- **Folge:** Meldet in den 2 Minuten der **andere** Drucker einen Fehler, erfährt man es nicht. Die Beschreibung verspricht „zusammengefasst“.
- **Vorschlag:** Sperre je Drucker statt für beide gemeinsam. Zuständig: Home Assistant.

- **Behoben 9.12. abends:** Modus „queued“ statt „single“, keine 2-Minuten-Pause mehr; stattdessen Sperre je Drucker in `input_text.homi_drucker_sperre` (Zeitstempel je Drucker). Ein zweiter Fehler desselben Druckers innerhalb 2 min wird übersprungen, ein Fehler des anderen Druckers kommt sofort. Vorlage gerendert (leere Sperre, anderer Drucker → Meldung).

## BUG-46 – Gäste-Modus per Sprache nicht abfragbar; zurzeit eingeschaltet (Niedrig)

- **Test 20:09:** „Ist der Gäste-Modus an?“ → „Ich konnte den Gäste-Modus leider nicht finden.“ `input_boolean.homi_gaeste` steht auf **an**; damit sind „Alle weg – Lichter aus“ und das Saugen pausiert. Falls kein Besuch da ist, ist das ein vergessener Schalter.
- **Vorschlag:** Gäste- und Urlaubs-Modus für Assist freigeben (nur lesen) oder einen Satz dafür anlegen. Zuständig: Home Assistant.

- **Behoben 9.12. abends:** Neue Automation `homi_satz_modi` (nur lesen): „Ist der Gäste-Modus an?“ → „Der Gäste-Modus ist an. Solange er an ist, pausieren Alle weg, Licht aus und das Saugen.“; „Ist der Urlaubsmodus an?“ → „Der Urlaubs-Modus ist aus.“ (geprüft mit dem lokalen Agenten). Ob der Gäste-Modus absichtlich an ist, wird der Nutzer gefragt; nicht selbst ausgeschaltet.

## BUG-47 – Wetter: Nach Eingabe einer Stadt lässt sich „Zuhause“ auf dem Tablet nicht antippen (Mittel) – behoben

- **Gemeldet (9.12.):** „wenn ich eine stadt eingebe kann ich nicht mehr auf zuhause klicken“.
- **Nachweis:** Verlauf von `input_text.wetter_ort`: 20:39:08 „TESTSTADT“ vom Benutzer „Tablet“ (Büro-Tablet, per Eingabefeld + Enter), danach kein Aufruf mehr vom Tablet – der Tipp auf „Zuhause“ kam nie bei HA an. Der Dienst selbst funktioniert (`input_text.set_value` mit leerem Wert setzt sofort zurück).
- **Ursache:** Die Orts-Chips („Zuhause“, letzte Orte) sind selbst gebaute Knöpfe im Vorlagen-Feld einer button-card. Der Tipp-Handler von button-card 7.1.1 hängt an der ganzen Karte und ruft bei `touchend` `preventDefault()` auf. Auf Touch-Geräten erzeugt der Browser dann keinen `click` mehr, die Chips reagieren nie. Mit der Maus (PC) tritt der Fehler nicht auf. Nur das Eingabefeld (Enter) ging, darum wirkte es so, als hinge es erst nach der Stadteingabe.
- **Behebung:** `gen_homi_orbit.py` (`WEATHER_SEARCH_JS`): Die Chip-Leiste fängt `touchstart/touchend/touchcancel/mousedown/click` ab (`stopPropagation`), bevor sie die Karte erreichen. Sicherungen: `ha-config/gen_homi_orbit.vor-bug47.py`, `ha-config/backup-dashboard-homi-vor-bug47.json`. Live-Dashboard = Generator-Ausgabe; beide Tablets neu geladen, Logbuch ohne Fehlauslösung.
- **Offen:** Ein Tipp-Test mit dem Finger auf dem Tablet steht aus (der eingebaute Browser ist bei HA abgemeldet, und Touch lässt sich von hier nicht auslösen). Prüfen: Stadt eingeben → Vorhersage der Stadt; „Zuhause“ tippen → Vorhersage von zu Hause; zweimal, auch am Handy.

## BUG-48 – Wetter: Eingegebene Orte lassen sich nicht wieder löschen (Niedrig) – behoben

- **Gemeldet (9.12., nach BUG-47):** „scheinbar ist der bugg gefixt aber ich kann kein ort wieder löschen“.
- **Ursache:** Die letzten 4 Orte stehen je Gerät im Browser-Speicher (`localStorage` „homi:wetter-orte“), der gewählte Ort in `input_text.wetter_ort`. Es gab keine Funktion zum Entfernen; nur „Zuhause“ setzte den Helfer leer, die Chips blieben.
- **Behebung:** `gen_homi_orbit.py` (`WEATHER_SEARCH_JS`): Jeder Ort-Chip hat ein „×“ („<Ort> löschen“), „Zuhause“ nicht. Antippen entfernt den Ort aus der Liste dieses Geräts; war er gewählt, wird `input_text.wetter_ort` geleert (Seite zeigt Zuhause). Ein frisch gelöschter Ort wird nicht wieder aufgenommen, solange HA noch den alten Wert meldet. Touch-Schutz aus BUG-47 gilt auch für das ×. Sicherungen: `ha-config/gen_homi_orbit.vor-ort-loeschen.py`, `ha-config/backup-dashboard-homi-vor-ort-loeschen.json`.
- **Nachweis:** Testseite `ha-config/proben/orte-loeschen-test.html` führt den echten Karten-Code mit einem HA-Ersatz aus. Zweimal geprüft, auch in Handy-Breite (375 px): Ort eingeben → Chip mit × erscheint; anderen Ort löschen → nur dieser weg; gewählten Ort löschen → weg, HA-Aufruf `set_value ""`, Zuhause aktiv; gelöschten Ort erneut eingeben → erscheint wieder. Live: Dashboard = Generator, beide Tablets neu geladen, Logbuch ohne Fehlauslösung.
- **Offen:** Fingertest am echten Tablet bzw. Handy (der eingebaute Browser ist bei HA abgemeldet). Die Liste ist je Gerät: Ein auf dem Handy gelöschter Ort bleibt auf dem Tablet stehen, bis er dort gelöscht wird.

## BUG-49 – Badlicht leuchtet nur schwach, obwohl 100 % gemeldet werden (Mittel)

- **Gemeldet (12.12.):** „ich schalte badlicht ein es sagt 100% aber es ist vllt maximal 10%“.
- **Gerät:** `light.badezimmer` („Badlicht“), Tuya „RGBCW Bulb“, altes Tuya-Protokoll (`bright_value` 25–255, `temp_value` 0–255, Szenen `dj_v1`). War am 11.12. bis vormittags „nicht verfügbar“ (vgl. BUG-06).
- **Gelesen:** HA meldet `brightness 255`, Modus `color_temp`, 6500 K. Die Tuya-Diagnose (Rohwerte der Cloud) zeigt dasselbe: `switch_led true`, `work_mode white`, `bright_value 255`, `temp_value 255`, online. HA gibt also weiter, was die Lampe meldet. Der Fehler liegt nicht in der Anzeige.
- **Test mit dem Nutzer im Bad (Okay per Klickfrage):**
  - 50 %: keine sichtbare Änderung (HA danach 128).
  - Warmweiß 2700 K, 100 %: Farbe wird wärmer, bleibt aber gleich schwach.
  - Farbmodus (hs 40/30), 100 %: keine sichtbare Änderung, evtl. kurz aus und wieder an.
  - Danach zurückgestellt auf Weiß, 6500 K, 100 %. HA bestätigt den Ausgangszustand.
- **Einordnung:** Die Lampe nimmt Befehle an: Schalten und Farbtemperatur wirken, Helligkeit und Farbmodus nicht. Am wahrscheinlichsten ist ein Defekt in der Lampe (Treiber oder LEDs). Ebenfalls möglich: eine Helligkeitsgrenze in der Tuya-/Smart-Life-App.
- **Vorschlag (Nutzer, keine HA-Änderung):** In der Smart-Life-App den Helligkeitsregler direkt testen und nachsehen, ob dort eine Höchst- oder Mindesthelligkeit eingestellt ist. Bleibt die Lampe auch dort schwach, die Lampe tauschen. Danach Nachprüfung: 50 % → 100 % muss sichtbar heller werden.
- **Nachtrag 12.12.:** Der Nutzer hat die Lampe aus- und wieder eingeschaltet, danach leuchtet sie wieder normal hell. HA hat dabei keinen Aus-Zustand gesehen (letzte Änderung weiterhin beim Test), also kurzes Aus/Ein. **Einordnung neu:** Die Lampe hing intern (Firmware), kein Defekt. **Status: durch Neustart der Lampe behoben.** Kommt es wieder, Häufigkeit notieren. Bei Wiederholung die Lampe tauschen. HA kann den Zustand nicht erkennen, weil die Lampe selbst 100 % meldet.

## Weitere Beobachtungen vom 9.12. (keine eigene Nummer)

- **Kameras:** Alle drei Xiaomi-Kameras (Cami, Camira, C701; 178 Entitäten) und die X2D-Kamera sind nicht verfügbar, zuletzt seit dem Neustart 05:40. Homi sagt dazu „Ich kann keine Kameras finden“. Bekannt aus der Notiz vom 8.12.
- **BUG-06 weiter da:** 18:12 „Service call failed for light.badezimmer“ im Log.
- **BUG-13 weiter da:** 19:11 siebenmal „Unauthorized“ vom Büro-Tablet (App 2026.12.7).
- **Bedienoberfläche:** Der eingebaute Browser der Test-Sitzung ist bei HA abgemeldet; die Seiten des Dashboards wurden deshalb heute nicht geprüft (Anmelden macht nur der Nutzer).
- **Unauffällig:** 167 Automations-Läufe ohne Fehler außer den oben genannten; Fragen nach Wecker, Timer, X2D und „heute gesaugt?“ wurden richtig bzw. ehrlich beantwortet.

## Nachprüfung der Test-Sitzung (nur gelesen, 4 stille Fragen)

| Nr. | Ergebnis |
|---|---|
| BUG-43 | **Behoben für Person A, nachgeprüft:** `person.PERSON_A` hängt nur noch am FRITZ!Box-Tracker. Bei der Nachprüfung steht Person B korrekt auf „zu Hause“. Homi antwortet „Person B ist gerade zu Hause“. **Neu aufgefallen:** An `person.PERSON_B` hängt jetzt zusätzlich der App-Tracker `device_tracker.HANDY_B_GPS`, bei der ersten Prüfung war er noch nicht zugeordnet. Er steht auf „unbekannt“. Sobald die App einmal „zu Hause“ meldet, droht derselbe Fehler wie bei Person A. Offen beim Nutzer: private WLAN-Adresse am iPhone von Person A ausschalten. Ungeprüft bleibt, ob die FRITZ!Box-Erkennung nach dem nächsten Standby wieder hängt. |
| BUG-44 | **Behoben laut Konfiguration:** zusätzlicher Auslöser 08:00 mit Prüfung „beide seit mindestens 14 min weg“; Frage wird 08:30/09:30/10:30 nachgeholt. Echter Lauf nicht gesehen (frühestens morgen). |
| BUG-45 | **Behoben laut Konfiguration:** Modus „queued“, Sperre von 2 min je Drucker. Echte Fehlermeldung zweier Drucker nicht nachgestellt. |
| BUG-46 | **Behoben, nachgeprüft:** „Ist der Gäste-Modus an?“ → „Der Gäste-Modus ist an. Solange er an ist, pausieren Alle weg, Licht aus und das Saugen.“; „Ist der Urlaubsmodus an?“ → „Der Urlaubs-Modus ist aus.“ Beides lokal, unter 0,2 s. Rest: „Haben wir gerade Gäste?“ wird als Anwesenheitsfrage beantwortet. Der Gäste-Modus ging während der Prüfung (ca. 21:32) von an auf aus – nicht durch die Test-Sitzung. |
| BUG-42 | offen – wartet auf die Entscheidung des Nutzers. |

## Nachprüfung BUG-42 durch die Test-Sitzung, 9.12. 21:34 (PC 2 nur gelesen)

- **Bestätigt:** Richtlinie `ShowSleepOption = 0` ist gesetzt; Leerlauf-Standby am Netz steht auf „nie“. Ob „Energie sparen“ im Menü wirklich fehlt, hat niemand am Bildschirm gesehen.
- **Rest 1:** Der **Netzschalter** von PC 2 steht auf „Herunterfahren“, die Schlaf-Taste der Tastatur auf „Energie sparen“. „Herunterfahren“ bleibt auch im Menü. Wer PC 2 bisher schlafen gelegt hat, fährt ihn jetzt womöglich herunter – dann ist Home Assistant genauso weg, und es weckt ihn kein Tastendruck.
- **Rest 2:** Ursache ist eine Gewohnheit (jemand legt den Rechner beim Weggehen schlafen), keine Technik. Dauerhaft hilft nur: allen im Haushalt sagen, dass PC 2 durchlaufen muss, oder Home Assistant auf ein eigenes Gerät legen.
- **Stand:** abgefedert, nicht behoben.

**Nachtrag zu BUG-43:** Der App-Tracker `device_tracker.HANDY_B_GPS` an `person.PERSON_B` ist laut Hilfssitzung eine bewusste Entscheidung des Nutzers (dort gegeben, weitergegeben – nicht in der Test-Sitzung bestätigt). Kein Fehler. Bekannte Einschränkung bleibt: Sendet die App später einen Standort, kann sie ohne Zugang von außen das Weggehen nicht melden. Der Gäste-Modus wurde nach Klickantwort des Nutzers von der Hilfssitzung ausgeschaltet.

**Nachprüfung BUG-42, 9.12. 21:36 (PC 2 nur gelesen):** Netzschalter steht jetzt auf „Nichts unternehmen“ (vom Nutzer freigegeben: „Ja, stilllegen“), aktives Schema „Ausbalanciert“, `ShowSleepOption = 0` weiter gesetzt. Unverändert und weiter möglich: Schlaf-Taste der Tastatur (Energie sparen), „Herunterfahren“ im Menü, langes Drücken des Netzschalters. Am Gerät selbst hat das niemand ausprobiert. Stand: weitgehend abgefedert; ob PC 2 tagsüber durchläuft, zeigt erst der nächste Tag.
