# Entwürfe: 7 Automationen + Medien (Stand 2026-12-08 22:50, nichts angelegt)

Nachtregel des Nutzers: bis morgen nur Entwürfe. Nichts anlegen, schalten oder testen.

## Was heute Nacht gilt (nur gelesen)
- `automation.homi_ruhemodus` schaltet um 0:00 oder bei „Gute Nacht“ (Skript `homi_gute_nacht` setzt `input_boolean.homi_ruhemodus`) auch das Schlafzimmer-Tablet um:
  - Assistent „Homi Nacht“, Lautstärke 40 %, Signalton aus, Bildschirm aus, nur „Hey Homi“, Feinabstimmung −2.
- Mikrofon bleibt an, wie gewünscht. `vs_mute` ist aus, und die Automation schaltet es nicht.
- Um 6:00 geht es zurück auf Homi, 80 %, Signalton an und Bildschirm-Helligkeit 120.
- Fällt das Tablet aus und kommt wieder, werden die passenden Werte erneut gesetzt.
- Um 22:37 standen die Tagwerte. Das ist richtig, denn der Ruhemodus war noch aus.
- Hinweis: Die Beschreibung der Automation hat kaputte Umlaute (Kodierung). Das ist nur kosmetisch; ich korrigiere es morgen mit, nach Freigabe.

## Was ich vorher gelesen habe
- **Handy-Meldungen:** Es gibt nur `notify.TABLET_BUERO` und `notify.TABLET_SCHLAFZIMMER`.
  - Auf keinem Handy ist die HA-App angemeldet.
  - Ohne App gibt es keine Ja/Nein-Knöpfe (Nr. 2) und kein Bild aufs Handy (Nr. 6).
- **Anwesenheit:** Es gibt 3 Personen.
  - Person A: FRITZ!Box-WLAN-Tracker.
  - Person B: FRITZ!Box-WLAN-Tracker.
    - Das iPhone nutzt eine private MAC-Adresse und einen Zufallsnamen.
    - Um 22:40 stand Person B auf „nicht zuhause“.
  - „Tablet“: Person mit dem Tracker des Schlafzimmer-Tablets, Zustand unbekannt.
  - WLAN-Tracker sind unzuverlässig: iPhones trennen im Standby das WLAN, und private Adressen wechseln. Dann heißt es „alle weg“, obwohl jemand da ist.
  - Die Person „Tablet“ darf bei „alle weg“ nicht mitzählen. Die vorhandene Automation „Alle weg“ prüft deshalb schon nur Person A und Person B.
  - Empfehlung: die HA-App auf beiden Handys. Sie bringt GPS-Anwesenheit und Handy-Meldungen in einem.
- **Kameras:** Cami, Camira und C701 (Xiaomi) sind in HA alle `unavailable`.
  - Damit gibt es keine Personenerkennung, auf der Nr. 6 aufbauen kann.
  - Verfügbar sind nur die Druckerkameras und die Tablet-Kameras, die abgeschaltet sind.
- **Drucker:** Für X1C und X2D gibt es `druckstatus`, `druckfehler`, `hms_fehler`, Filament-Sensoren und `druckraumbeleuchtung`.
  - X2D steht gerade auf `failed`, Druckfehler an.
  - Daran sieht man, dass die bestehende Meldung „Druck fertig“ Fehler verschluckt.
- **Vorhanden:**
  - `homi_alle_weg_lichter_aus` (10 min alle weg → Licht aus)
  - `homi_heimkommen_licht_an`
  - `homi_druck_fertig` (Meldung aufs Tablet)
  - Skript `homi_gute_nacht`
  - Szenen `wohnzimmer_film` und `wohnzimmer_gemutlich`

## 1. Guten Morgen (Wecker, jeden Abend abgefragt)
- **Neu:**
  - `input_datetime.homi_weckzeit` (nur Uhrzeit)
  - `input_boolean.homi_wecker_aktiv`
- **Abfrage:**
  - „Gute Nacht“ antwortet nicht mehr fest, sondern mit „Gute Nacht. Wann soll ich dich wecken?“ (Gespräch bleibt offen).
  - Neuer Satz-Auslöser „(weck mich|wecker) [um] {zeit}“ setzt die Weckzeit und schaltet den Wecker an.
  - Auf „kein Wecker / nicht wecken“ wird der Wecker ausgeschaltet.
  - Der Wächter muss diese Sätze im Ruhemodus erlauben: ein neues Werkzeug auf der Nacht-Erlaubtliste.
- **Auslöser:** Zeit = `input_datetime.homi_weckzeit`. Bedingung: Wecker aktiv.
- **Aktion:**
  1. Genau zur Weckzeit, kein Hochdimmen mehr (9.12. abends umgebaut: „nicht nach und nach, sondern auf eingestellter Zeit mit einer süßen Weckmethode“): Modus Nacht → Auto, Schlafzimmer-Tablet Bildschirm an + Gesicht-Seite, Ruhemodus aus, Schlafzimmerlicht auf 1 % in einem Schritt. Dann `input_datetime.homi_aufgewacht` = jetzt → Aufwach-Animation im Gesicht (6 s: z verblassen, gähnen, strecken, Augen blinzeln auf, Zipfelmütze fliegt weg, fröhlich; Mütze bleibt bis zum nächsten Modus Nacht ab). Danach ein zufälliger von 6 Wecksätzen (nie zweimal hintereinander, `input_text.homi_wecksatz_letzter`) mit 50 % Lautstärke ohne Signalton, Lautstärke zurück auf den vorherigen Tagwert, dann Uhrzeit + Wetter.
  2. Den Ruhemodus beenden, also Ruhemodus aus. Das hebt die 0–6-Uhr-Sperre für diesen Moment auf.
  3. Homi sagt auf dem Schlafzimmer-Tablet Wetter und Termine an.
  4. Den Wecker wieder ausschalten, er gilt nur einmal.
- **Konflikt mit der Nachtsperre:**
  - Die Automation läuft direkt in HA und nicht durch den Wächter, also blockiert der Wächter sie nicht.
  - Zwischen 0 und 6 Uhr müsste der Wächter das Ausschalten des Ruhemodus durch den Wecker hinnehmen.
  - Lösung: Die Ruhemodus-Automation bekommt eine Bedingung: nach dem Wecken bis 6 Uhr nicht wieder einschalten.
- **Offene Fragen:**
  - Dimmdauer 15 min?
  - Termine aus welchem Kalender? In HA gibt es nur den Dyson-Zeitplan. Ein Kalender müsste verbunden werden, das macht der Nutzer.
  - Schlummern („noch 10 Minuten“)?

## 2. Saugen, wenn alle weg sind (mit Rückfrage am Handy)
- **Voraussetzung:** HA-App auf dem Handy (fehlt).
- **Auslöser:** Person A und Person B seit 15 min `not_home`.
- **Bedingungen:**
  - Tag 8–20 Uhr
  - beide Sauger angedockt
  - heute noch nicht gesaugt und heute noch nicht gefragt
- **Aktion:**
  - Meldung „Alle weg. Soll gesaugt werden?“ mit Knöpfen „Saugi“, „Saros“, „Beide“, „Nein“.
  - Warten auf die Antwort, höchstens 60 min.
  - Ohne Antwort passiert nichts.
  - Erst nach „Ja“ startet der gewählte Sauger.
- **Rückfahrt:** Kommt jemand heim, während der Sauger auf Fahrt ist, fährt er zur Station.
- **Offene Fragen:**
  - Welche Handys bekommen die Frage? Nur Person A oder beide?
  - Welcher Sauger ist Standard?
  - Gibt es Räume, die ausgelassen werden sollen?

## 3. Kino-Licht
- **Auslöser:** `media_player.wohnzimmer_fernsi_ue65ru7379uxzg` geht auf `on`.
- **Bedingungen:**
  - Sonne unter dem Horizont
  - Ruhemodus aus
  - Wohnzimmerlicht ist an. Wer das Licht bewusst aus hat, bekommt keins.
- **Aktion:** Szene `wohnzimmer_film`.
- **Gegenstück:** Fernsi geht aus → Szene `wohnzimmer_gemutlich`. Das gilt nur, wenn das Licht noch die Film-Szene zeigt, also niemand zwischendurch geschaltet hat, und nicht im Ruhemodus.
- **Achtung:** „Gute Nacht“ schaltet Fernsi aus. Dann darf „Gemütlich“ nicht wieder Licht anmachen. Die Bedingung „Ruhemodus aus“ deckt das ab, weil das Skript den Ruhemodus zuerst setzt.

## 4. Drucker-Wächter (X1C und X2D)
- **Auslöser je Drucker:**
  - `druckstatus` → `failed` oder `pause`
  - `druckfehler` oder `hms_fehler` → on
  - Filament-Sensor → leer während des Drucks
- **Aktion:** Meldung aufs Tablet (bzw. Handy, sobald eingerichtet).
  - Nicht im Ruhemodus: zusätzlich Ansage „Der X2D meldet einen Fehler.“
  - Im Ruhemodus: nur stille Meldung.
- **Nach dem Druck:** `druckstatus` → `finish` oder `failed` hält 10 min → `druckraumbeleuchtung` aus.
- `homi_druck_fertig` bleibt, wie sie ist.
- **Offene Fragen:**
  - Ansage auf welchem Tablet? Büro?
  - Licht auch bei `failed` ausschalten?

## 5. Abendlicht
- **Auslöser:** Sonnenuntergang.
- **Bedingungen:**
  - Person A oder Person B zuhause
  - Ruhemodus aus
  - in den letzten 30 min nichts bewusst geschaltet: kein „Alles aus“, „Gute Nacht“ und kein Kino-Licht
- **Aktion:** Wohnzimmer und Büro warm einschalten (2700 K, 60 %).
- **Weißton über den Tag:** HA-Bordmittel „Adaptive Lighting“ ist eine Dritt-Integration. Die installiert der Nutzer.
  - Ohne sie: eine kleine Automation stellt die Farbtemperatur bei jedem Einschalten passend zur Uhrzeit ein.
    - Bis 17 Uhr 4000 K
    - Abends 2700 K
    - Nachts 2200 K
- **„Wer zuletzt bewusst schaltet, gewinnt“:**
  - Neuer Helfer `input_datetime.homi_letzte_handschaltung`.
  - „Alles aus“, „Gute Nacht“ und Kino-Licht setzen ihn.
  - Das Abendlicht wartet, wenn er jünger als 30 min ist.
- **Offene Fragen:**
  - Welche Räume?
  - Adaptive Lighting installieren oder die einfache Variante?

## 6. Kamera bei Abwesenheit
- **Zurzeit nicht baubar:**
  - Alle drei Xiaomi-Kameras sind in HA nicht verfügbar.
  - Es fehlt die HA-App auf dem Handy.
- **Entwurf, sobald beides geht:**
  - Auslöser: `event.*_people_motion` bzw. `someone_appeared`.
  - Bedingung: alle weg.
  - Aktion: Schnappschuss → Meldung mit Bild aufs Handy, höchstens eine pro 10 min.
- **Offene Frage:** Soll ich lesen, warum die Kameras nicht verfügbar sind? Das ginge nur lesend; Neu-Anmelden macht der Nutzer.

## 7. „Gute Nacht“-Check
- **Auslöser:** dieselben Sätze wie `homi_satz_gute_nacht`. Am besten wird es in die vorhandene Satz-Automation eingebaut, statt zweimal auszulösen.
- **Aktion:** Die Antwort wird dynamisch, zum Beispiel: „Gute Nacht. Der X2D druckt noch 40 Minuten. Saugi ist unterwegs.“ Danach folgt die Weckfrage aus Nr. 1.
- **Geprüft wird:**
  - Drucker mit `druckstatus` running/pause
  - Fernsi an (vor dem Ausschalten)
  - Sauger nicht angedockt
  - offene Timer
- **Offene Frage:** Soll Homi einen laufenden Sauger dann zurückschicken? Vorschlag: nur nennen, nicht schalten.

## Medien (Spotify/Netflix/YouTube)
Entwurf in `homi\ha-config\medien_entwurf\ENTWURF.md`, Anleitung in `homi\anleitung-spotify.html`. Wartet auf Freigabe und Spotify-Einrichtung durch den Nutzer.

## Morgen gebündelt fragen
1. Medien-Entwurf so anlegen?
2. HA-App auf welchen Handys? Ich schreibe eine Anleitung; die Anmeldung macht der Nutzer.
3. Wecker: Dimmdauer, Kalender, Schlummern?
4. Saugen: wer wird gefragt, welcher Sauger ist Standard?
5. Abendlicht: welche Räume, Adaptive Lighting ja/nein?
6. Kameras: Ursache für „nicht verfügbar“ lesen?
7. Gute-Nacht-Check: laufenden Sauger nur nennen?
8. Drucker: Ansage auf welchem Tablet?

Reihenfolge, wenn freigegeben:
- 3, 4 und 7 gehen sofort.
- 1 braucht einen Wächter-Eintrag.
- 5 braucht die Klärung der Räume.
- 2 und 6 brauchen erst die Handy-App, für 6 auch die Kameras.

## Nachtrag: Handy-App mit 2 Konten (Entscheidung des Nutzers)

### Schritte für den Nutzer (morgen; Konten, Passwörter, App und Anmeldung macht er selbst)
1. **HA am PC:** Einstellungen → Personen → **Person B** → „Darf sich anmelden“ einschalten.
   - Benutzername und Passwort vergibst du selbst.
   - „Administrator“ bleibt aus, es ist ein normales Konto.
   - Dein eigenes Konto bleibt Verwalter.
2. **App auf beiden Handys:**
   - Android: „Home Assistant“ aus dem Play Store.
   - iPhone: „Home Assistant“ aus dem App Store.
3. **Anmelden:**
   - Adresse `http://HA-ADRESSE`.
   - Jede Person meldet sich mit ihrem **eigenen** Konto an.
   - Gerätename: „Handy Person A“ bzw. „iPhone Person B“.
4. **Berechtigungen:**
   - Standort auf **„Immer“** (Android: „Immer zulassen“ und „Genauer Standort“).
   - **Mitteilungen erlauben.**
   - Android: Akku-Optimierung für die App aus.
5. **Fertig melden:** Danach ordne ich die neuen `device_tracker` den Personen zu und richte die Meldungen ein. Das mache ich erst nach Freigabe.
6. **Person „Tablet“:** Der Tracker des Schlafzimmer-Tablets sollte keine Person sein, die bei „zuhause“ mitzählt. Vorschlag: Person „Tablet“ ohne Tracker lassen. Das zeige ich vor der Änderung.

### FRITZ!Box-Tracker: belassen oder entfernen?
Vorschlag: **belassen, aber nur für „zuhause“**. Die Begründung hängt davon ab, ob es einen Zugang von außen gibt.
- **HA-Regel für Personen mit mehreren Trackern:**
  - Ist ein Router-Tracker „zuhause“, gilt die Person als zuhause.
  - Sonst gilt der zuletzt aktualisierte App-Standort.
  - Ein „weg“ vom Router zählt dann nicht mehr.
- **Ohne Zugang von außen:**
  - Die App kann beim Verlassen ihren Standort nicht an HA melden, denn HA ist von unterwegs nicht erreichbar.
  - Ihr letzter Stand bleibt „zuhause“, und die Person gälte dauerhaft als zuhause.
  - Deshalb bis zum Zugang von außen: **App-Tracker noch nicht den Personen zuordnen.** Die App wird zunächst nur für Meldungen genutzt.
  - Anwesenheit bleibt bei der FRITZ!Box.
  - Für Person Bs iPhone ist „Privates WLAN-Adresse“ für das Heim-WLAN auszuschalten (macht sie selbst), damit die FRITZ!Box es zuverlässig erkennt.
- **Mit Zugang von außen (WireGuard):**
  - App-Tracker zuordnen und FRITZ!Box-Tracker als Zweitquelle behalten.
  - Die Zweitquelle beschleunigt „zuhause“ beim Heimkommen.

### Was Nr. 2 und Nr. 6 ohne Zugang von außen können
Die Mitteilungen selbst kommen überall an. HA schickt sie über den Push-Dienst von Google bzw. Apple; HA braucht dafür nur Internet nach außen. Alles, was das Handy **zurück** an HA schicken oder von HA **abholen** muss, geht unterwegs nur mit Zugang von außen.

- **Nr. 2, Saug-Frage:**
  - Die Frage kommt unterwegs an. Ein Tipp auf „Ja“ erreicht HA aber nicht, und der Sauger startet nicht.
  - Weil die Frage ja genau dann kommt, wenn alle weg sind, ist das so nicht brauchbar.
  - **Alternative ohne Zugang von außen:**
    - Homi fragt morgens zu Hause (Handy-Meldung oder Tablet): „Soll heute gesaugt werden, wenn alle weg sind?“
    - Das „Ja“ wird im WLAN gegeben und gespeichert (`input_boolean.homi_saugen_freigegeben`, gilt nur heute).
    - Sind später alle 15 min weg, startet der Sauger nur mit dieser Freigabe.
    - Unterwegs kommt eine reine Info: „Saugi saugt jetzt.“
    - Kein Start ohne Ja, wie gewünscht.
    - Rückfahrt beim Heimkommen funktioniert, denn die FRITZ!Box erkennt das.
  - Mit Zugang von außen gehen auch die ursprünglichen Ja/Nein-Knöpfe unterwegs.
- **Nr. 6, Kamera-Bild:**
  - Die Text-Meldung „Kamera X sieht eine Person“ kommt unterwegs an.
  - Das **Bild** holt das Handy bei HA ab und bleibt deshalb unterwegs leer.
  - Ein Tipp auf die Meldung öffnet die App ohne Verbindung.
  - Ohne Zugang von außen bleibt es also eine reine Text-Warnung.
  - Unabhängig davon fehlen weiterhin die Kameras: alle drei Xiaomi sind in HA nicht verfügbar.
- **Nr. 4, Drucker-Meldungen:** Sie gehen auch unterwegs, als reine Info.

Zusatzfrage für morgen: Nr. 2 sofort in der Variante „morgens fragen“ bauen, oder auf WireGuard warten?

## Stand Handy-App (2026-12-08, abends)
- Person A: „Person A Handy“ (HONOR BKQ-N49), Konto Person A (Verwalter). Meldedienst `notify.HANDY_A`. App-Tracker `device_tracker.person_a_handy` ist auf Wunsch des Nutzers **nicht** an der Person (erst nach WireGuard).
- Person B: „iPhone 16 Pro“, Konto Person B (normal; vom Nutzer in der App bestätigt). Meldedienst `notify.HANDY_B`. App-Tracker `device_tracker.iphone_16_pro` ebenso noch nicht an der Person.
- Personen nutzen weiter nur die FRITZ!Box-Tracker (`handy_person_a`, `iphone_person_b`). Sicherung: `homi\ha-config\personen.vor-handyapp.json`.
- Noch keine Testmeldung gesendet.

## Stand 2026-12-09 morgens: gebaut (Freigabe des Nutzers per Klickfragen, über die HA-Sitzung)
Sicherung vorher: `homi\ha-config\automationen.vor-automationen-0912.json` (alle 19 Automationen + Skript Gute Nacht), `homi_alle_schlafen.vor-abendlicht.json`, Wächter `homi\waechter\waechter.vor-wecker.py` (auf PC 2 zusätzlich `vor-wecker2/3`).
Prüfung jeweils: HA-Konfigurationsprüfung „valid“, gespeicherte Konfiguration = gesendete, Templates mit echten und simulierten Werten gerendert. Nichts im Schlafzimmer geschaltet, kein Sauger gestartet, keine Ansage, nichts aufs iPhone.

| Nr. | Gebaut | Entitäten | Wie geprüft |
|---|---|---|---|
| 3 Kino-Licht | ja | `automation.homi_kino_licht` | Konfiguration, Film-Erkennung (38 % / 2200 K ± Toleranz) als Template; kein Echttest (Fernseher nicht ungefragt an) |
| 4 Drucker-Wächter | ja | `automation.homi_drucker_wachter`, `script.homi_drucker_meldung` | 1 stille Testmeldung an Person As Handy, Trace ok; Texte je Auslöser gerendert. Druckraumlicht wird nicht geschaltet. Filament leer = Status „pause“ (eigener Filament-Sensor ist unklar belegt, daher nicht genutzt) |
| 7 Gute-Nacht-Check | ja | `automation.homi_satz_gute_nacht` (erweitert) | Antworttext live (leer) und simuliert: „Der X1C druckt noch 40 Minuten. Der X2D ist pausiert. Saugi ist noch unterwegs.“ Offene Timer: nicht prüfbar (Assist-Timer sind keine Entitäten) |
| 1 Wecker | ja | `input_datetime.homi_weckzeit`, `input_boolean.homi_wecker_aktiv`, `script.homi_wecker_stellen` (für Assist freigegeben), `script.homi_wecker_frage`, `automation.homi_satz_wecker`, `automation.homi_wecker` | Zeiterkennung mit 24 Sätzen („halb acht“, „zehn nach sechs“, „6 Uhr 45“, „kein Wecker“ …); lokale Sätze und KI-Weg je hin und zurück (nur Helfer geschaltet, Wecker am Ende aus); Weckansage mit echter Vorhersage gerendert. Ablauf (seit 9.12. abends): genau zur Weckzeit Aufwach-Animation, Licht 1 %, Wecksatz mit 50 %, dann Uhrzeit + Wetter (vorher: Hochdimmen 15 min bis 80 %, kurz 5 min bis 5 %) (Abbruch, wenn jemand ausschaltet), zur Weckzeit Ruhemodus aus, Ansage Uhrzeit + Wetter im Schlafzimmer. Kein Schlummern, keine Termine. Nach „Gute Nacht“ fragt Homi am Tablet, das es gehört hat, „Wann soll ich dich wecken?“ (ask_question), in der App steht der Hinweis im Text |
| 5 Abendlicht | ja | `automation.homi_abendlicht`, `automation.homi_weisston_nach_uhrzeit`, `input_datetime.homi_letzte_handschaltung`, `input_text.homi_licht_kelvin` | Konfiguration und Bedingungen als Template. Flur: hat keine eigene Lampe, gehört zum Wohnzimmerlicht. „Alles aus“, „Gute Nacht“ und Kino-Licht setzen die Handschaltung. Weißton: nur bei schlichtem Einschalten (gleicher Weißton wie beim letzten Ausschalten), nicht bei Farbe, Szene (letzte 5 s), Automation/Skript |
| 2 Saugen | ja | `automation.homi_saugen_wenn_alle_weg_sind`, `script.homi_saugen_frage`, `input_boolean.homi_saugen_freigegeben/_gefragt/_laeuft`, `input_select.homi_saugen_wahl` | Antworten per simuliertem Knopf-Ereignis (Saros, Beide, Nein, fremd) richtig gesetzt, Freigabe danach aus; Sauger-Auswahl als Template; 1 echte Frage an Person As Handy (heute als „gefragt“ markiert, daher heute 7:30 keine Frage ans iPhone). Kein Sauger gestartet |
| 6 Kamera | nein | – | auf Wunsch später |

Wächter (PC 2): `homi_wecker_stellen` nachts erlaubt; Skript-Ergebnis `{"data":{"result":…},"error":false}` zählt für den Wecker als Erfolg (sonst ersetzte er „Wecker gestellt“ durch „nicht verstanden“). 56 Tests grün.

Nebenbefund: Die Ollama-Integration (Homi-KI) stand seit 05:45 auf „setup_retry“ (nicht verfügbar). Neu geladen um 06:2x, läuft wieder.

### Selbst ausprobieren
- **3:** abends Wohnzimmerlicht an, Fernseher an → Film-Licht; Fernseher aus → Gemütlich.
- **4:** kommt von selbst beim nächsten Druckfehler/Pause (Ansage Büro-Tablet, Meldung beide Handys).
- **7 + 1:** heute Abend „Hey Homi, gute Nacht“ → Antwort + Frage „Wann soll ich dich wecken?“ → z. B. „halb sieben“. Morgen früh um 6:30: Homi wacht auf, Licht 1 %, Wecksatz, Uhrzeit und Wetter.
- **5:** heute Sonnenuntergang (ca. 16:26): Wohnzimmer/Büro gehen warm an, wenn jemand da ist. Tagsüber eine Bürolampe aus- und einschalten → wird 4000 K.
- **2:** Frage auf dem Handy mit „Saugi/Saros/Beide“ beantworten; ab morgen 7:30 auf beiden Handys.

### Offen
- 2: Android zeigt höchstens 3 Knöpfe, dort ist „Nein“ = Wegwischen/Nicht antworten. Uhrzeit 7:30 ist meine Wahl (bitte bestätigen oder ändern). Unterwegs kann nur mit Zugang von außen geantwortet werden.
- 1: Weckfrage (ask_question) und Weckablauf nur stückweise geprüft, nicht als Ganzes am Tablet (Schlafzimmer nur mit Ja des Nutzers).
- 5: Weißton greift nicht bei „Heimkommen“ (Automation), dort bleibt der alte Weißton.
- 6: wartet auf Kameras und Zugang von außen.

## Stand 2026-12-09 nachmittags: 8 neue Automationen + Neuladen (Freigabe „alle umsetzen“)
Sicherung vorher: `homi\ha-config\automationen.vor-neue8-0912.json` (alle Automationen + Gute-Nacht-Skript), Dashboard `dashboard-homi.vor-gaeste.json`, Generator `gen_homi_orbit.vor-gaeste.py`. Konfigurationsprüfung nach jedem Schritt „valid“. Neu: Skript `script.homi_handy_meldung` (beide Handys, `test` = nur Person A leise, im Ruhemodus leise).

| Nr. | Gebaut | Entitäten | Geprüft |
|---|---|---|---|
| 0 Neuladen | ja | `automation.homi_ki_und_stimme_neu_laden` | Trace (Bedingung „nichts weg“ = keine Aktion). Lädt per Entität neu, 10 min Sperre, alle 5 min Nachprüfung |
| 1 Ausfälle | ja | `automation.homi_ausfalle_melden` | 1 stille Probe an Person As Handy. Entwarnung nur nach gemeldetem Ausfall (> 5 min). Schläft PC 2, kann HA nichts melden |
| 2 Begrüßung | ja | `automation.homi_begrussung_beim_heimkommen` | Text mit „weg seit 8 Uhr“ gerendert: „Ein Druck ist fertig geworden. … Saros hat gesaugt.“ Ansage Büro-Tablet nach 45 s. Druck-Infos aus den Auslösungen von „Druck fertig“/Drucker-Wächter |
| 3 Vergessen | ja | `automation.homi_vergessen_wachter` | Bedingung gerendert. Nur Meldung, schaltet nicht |
| 4 Sauger | ja | `automation.homi_sauger_meldungen` | Texte und Filter für 6 Fälle gerendert (Fehlercode „none“/„0“ meldet nicht) |
| 5 Dyson | ja | `automation.homi_dyson_aus_bei_abwesenheit_leise_nachts`, `input_boolean.homi_dyson_nacht_von_homi` | Konfiguration; nicht live geschaltet |
| 6 Gäste | ja | `input_boolean.homi_gaeste`, Knopf „Gäste-Modus“ rechts unten auf der Übersicht | Pausiert: Saugen (Frage + Start), Alle weg → Licht aus, Dyson-aus, Vergessen-Wächter, Ansagen von 2 und 4. Dashboard gespeichert (live = Generator) |
| 7 Urlaub | ja | `input_boolean.homi_urlaub`, `automation.homi_urlaub_licht_wie_bewohnt` | Konfiguration, Zufallszeiten. Pausiert Saugen und Abendlicht |
| 8 Tablet-Akku | ja | `automation.homi_tablet_pflege_akku`, `input_boolean.homi_tablet1/2_akku_gemeldet` | Bedingungen gerendert: Schlafzimmer-Tablet steht auf 12 % und lädt nicht → Meldung an beide Handys spätestens zur nächsten vollen Stunde |

Fix nebenbei: Drucker-Wächter und „Druck fertig“ werteten „offline → failed/finish“ (Neuverbindung nach Standby von PC 2) als echtes Ereignis. Heute 12:11 und 16:17 gab es dadurch falsche Meldungen. Jetzt ausgeschlossen.

Dyson-Luftwerte (nur gelesen): PM2.5, PM10, NO2, VOC, Luftqualitätsindex + Kategorie, dominierender Schadstoff, Innen-Index 15 min, Außen-Index, Temperatur, Luftfeuchte; Filter-Lebensdauer HEPA 8 %, Filterwechsel = an; Fehler Wasserstand = an.
Vorschlag (nicht gebaut): Ist jemand zuhause, kein Ruhemodus und `luftqualitatsindex` > 50 für 10 min (oder PM2.5 > 25), dann Dyson auf Auto. Fällt er 30 min unter 20, wieder aus, aber nur, wenn Homi ihn eingeschaltet hat.

### Selbst ausprobieren
- Gäste-Knopf rechts unten auf der Übersicht antippen (Rahmen und Text „An: …“), dann wieder aus.
- Beim nächsten Heimkommen nach Druck oder Saugen: Begrüßung im Büro.
- Urlaubs-Modus nur zum Ausprobieren einschalten: Ab Sonnenuntergang gehen Wohnzimmer und Büro an.

### Offen
- Dashboard-Knopf nicht am Bildschirm geprüft: Der Browser hier ist nicht angemeldet.
- Saros-Station meldet gerade „dirty_tank_latch_open“ (Schmutzwassertank-Verschluss offen). Das bestand schon vorher, deshalb ist keine Meldung ausgelöst worden.
- Dyson: HEPA-Filter 8 %, Wasserstand-Fehler an.

## Nachtrag 2026-12-09 16:40: Abendlicht verpasst nach Standby
- **Ursache:** Nach dem Standby von PC 2 (bis 16:17) hing `sun.sun`: kein Update seit 16:19, `next_setting` 16:26 lag in der Vergangenheit. Der Sonnenuntergangs-Auslöser hat deshalb nicht gefeuert. Zeitmuster-Auslöser liefen dagegen (16:30).
- **Abhilfe:** Sonne-Integration neu geladen → `below_horizon`, nächster Sonnenuntergang morgen 16:26. Ein HA-Neustart wurde von der Rechteprüfung dieser Sitzung blockiert und ist nicht erfolgt.
- **Abendlicht holt nach:** neue Auslöser „Sonne unter Horizont“ und „HA-Start“. Es holt einmal am Tag nach, bis etwa 1 h nach Sonnenuntergang (Sonnenhöhe > −9°).
- **Neu: `automation.homi_nach_standby_neu_takten`:** Liegt `next_setting` oder `next_rising` mehr als 5 min zurück, werden Sonne und Automationen neu geladen (Sperre 30 min).

## PC 2: Ursache des Standbys am 2026-12-09 (nur gelesen, Windows unverändert)
| Zeit | Auslöser laut Ereignis 187/42 („Application API“) | Aufgewacht |
|---|---|---|
| 07:17:39 → 12:10:20 | `StartMenuExperienceHost.exe`: im Startmenü wurde Netzschalter → „Energie sparen“ angeklickt | Netzschalter |
| 12:32:16 → 16:17:15 | `winlogon.exe`: Energie sparen über das Netzschalter-Symbol am Sperr- oder Anmeldebildschirm (bzw. Strg+Alt+Entf) | Netzschalter |

Kein Automatismus:
- Standby bei Leerlauf am Netz: nie. Ruhezustand nach: nie.
- `powercfg /requests`: nur der Update-Dienst.
- Keine geplante Aufgabe schickt in den Standby (nur die harmlose Xbox-Aufgabe „XblGameSaveTask standby“).
- Hybrid-Standby: nicht verfügbar wegen Hypervisor. Verfügbar: S3, Ruhezustand, Schnellstart.
- HA-VM: Autostart „Start“, Stopp-Aktion „ShutDown“. Beim Standby des Hosts wird sie eingefroren; danach hängen in HA geplante Zeitpunkte (siehe Sonne).

Abhilfe-Vorschlag (macht der Nutzer):
1. Systemsteuerung → Energieoptionen → „Auswählen, was beim Drücken des Netzschalters geschehen soll“ → „Einige Einstellungen sind momentan nicht verfügbar“ → bei den Herunterfahreinstellungen **„Energie sparen“ abwählen**. Das blendet Standby im Startmenü und am Sperrbildschirm aus.
2. Netzschalter-Aktion auf „Herunterfahren“ oder „Nichts unternehmen“ lassen, nicht auf „Energie sparen“. Hier ließ sich die Aktion nicht auslesen.
3. Allen im Haushalt sagen, dass PC 2 Homi betreibt und nur neu gestartet, nicht schlafen gelegt wird.
4. Schon eingebaut: `automation.homi_nach_standby_neu_takten` takt HA nach einem Standby automatisch neu.

## Szenen unterscheidbar (2026-12-09 abends)
Sicherung: `szenen.vor-unterscheidbar.json` (alte HA-Szenen, Hue-Szenenwerte, Sprachfreigaben), `dashboard-homi.vor-szenen2.json`, `gen_homi_orbit.vor-szenen2.py`.
Schlafzimmer: die 4 Lampen (Hue white lamp 1/2, candle 1/2) können **nur Helligkeit**, weder Weißton noch Farbe. Die Hue-Szenen lassen sich in HA nicht bearbeiten. Deshalb gibt es 5 neue HA-Szenen `scene.schlafzimmer_hell/_lesen/_gedimmt/_entspannen/_nachtlicht`. Die Knöpfe und die Raumseite zeigen darauf, und für die Sprache sind sie freigegeben. Die alten Hue-Szenen gleichen Namens sind für die Sprache gesperrt, bleiben aber bestehen.

| Szene | alt | neu |
|---|---|---|
| Büro Arbeiten | 100 %, 4500 K | 100 %, 5500 K |
| Wohnzimmer Gemütlich | 50 %, 2700 K | 2 %, 2200 K (Nutzer: 40 %, 25 %, 12 % zu hell) |
| Wohnzimmer Film | 15 %, 2200 K | 8 %, blau-violett (hs 255/75) |
| Schlafzimmer Hell | Hue 100 % | 100 % |
| Schlafzimmer Lesen | Hue 100 % (gleich wie Hell) | 70 % |
| Schlafzimmer Gedimmt | Hue 30 % | 45 % |
| Schlafzimmer Entspannen | Hue 56 % | 25 % |
| Schlafzimmer Nachtlicht | Hue minimal | 1 % |
Zum Vergleich: Abendlicht 60 %, 2700 K.

Geprüft:
- Film, Gemütlich und Arbeiten kurz aktiviert. Die Lampen meldeten 20/hs 255,75 · 102/2401 K · 255/5524 K, danach wurde der vorherige Zustand per Schnappschuss wiederhergestellt. Das Schlafzimmer wurde nicht aktiviert.
- Kino-Licht erkennt Film jetzt an Helligkeit 20 ± 5, Farbmodus hs und Farbton 255 ± 15. Getestet mit den gemessenen Filmwerten (wahr) und dem jetzigen Stand (falsch).
- Der Weißton-Automation kommt nichts in die Quere: Film ist farbig, und Szenen sind ohnehin ausgenommen.

## Prüfung „Szenen-Knöpfe tun nichts“ (2026-12-09 16:45)
- Logbuch: Das Büro-Tablet (Benutzer „Tablet“) hat Gemütlich und Film um 16:36 gedrückt und Gemütlich 3× um 16:40. Alle Drücke kamen in HA an, und die Wohnzimmer-Lampen (Tuya, melden ihre Werte zurück) haben jedes Mal umgeschaltet.
- Vom Schlafzimmer-Tablet kam heute kein Druck an; das Tablet ist online (Akku 12 %). Im Fehlerprotokoll steht nichts.
- Alle 9 Knopf-Aktionen 1:1 ausgelöst, alle schalten sichtbar (Werte siehe Bericht), danach Zustand per Schnappschuss wiederhergestellt.
- Kein technischer Fehler. Wahrscheinliche Ursache: Auf dem Büro-Tablet schalten 3 von 4 Knöpfen das Wohnzimmer (Film, Gemütlich, Licht aus), nur „Arbeiten“ das Büro. Ein zweiter Druck auf die schon aktive Szene ändert nichts, und die Knöpfe zeigen nicht an, welche Szene gerade aktiv ist.
- Nachtrag 16:46: Laut Nutzer tun alle linken Knöpfe auf dem Büro-Tablet nichts.
  - Logbuch: Seit dem Dashboard-Speichern um ca. 16:38 kamen vom Büro-Tablet nur noch „Gemütlich“-Aufrufe an (16:40 3×, 16:43 ~20× in 6 s). Vorher (16:36) gingen Film und Gäste-Knopf richtig.
  - Konfiguration ist bis auf die Szenen-IDs identisch.
  - Vermutung: Das Live-Neuladen des Dashboards auf dem Tablet hat das Knopfraster in einen kaputten Zustand gebracht.
  - Seite auf dem Tablet per `button.hey_homi_reload_page` neu geladen (16:45:44). Ein Tipp-Test durch den Nutzer steht noch aus.
- 16:57: Büro-Tablet-Knöpfe gehen nach dem Neuladen wieder (Arbeiten, Film, Gemütlich kamen an). Gemütlich auf 25 %, 2200 K gesetzt (Sicherung `szene-gemuetlich.vor-25.json`), gemeldet 64/2199 K.
- 17:0x: Gemütlich auf 12 %, 2200 K (Sicherung `szene-gemuetlich.vor-12.json`), gemeldet 31/2199 K, Tuya-Rohwert 130/1000. Wohnzimmer-Lampen (Tuya): Weiß 10–1000 (Minimum 1 %), Weißton 2000–6500 K, Farbe hs mit Helligkeit 0–1000. Kino-Licht unterscheidet Film (hs) und Gemütlich (color_temp) am Farbmodus.
- Gemütlich dauerhaft auf 2 %, 2200 K (Helligkeit 5/255, Sicherung `szene-gemuetlich.vor-2.json`). Kino-Licht erkennt Film weiter an Farbmodus hs + Farbton 255; bei Gemütlich falsch.

## Büro: Zocken + Feierabend (2026-12-09 17:10)
- **Neue Szenen** (Sicherungen: `automationen.vor-buero-szenen.json`, `dashboard-homi.vor-zocken.json`, `gen_homi_orbit.vor-zocken.py`):
  - `scene.buro_zocken`: Mitte aus; Lampe 1 Violett/Magenta (hs 290/100), Lampe 2 Blau (hs 225/100), je 35 %.
  - `scene.buro_feierabend`: Mitte 15 % 2200 K; Lampe 1+2 Bernstein (hs 28/90) 25 %.
  - Beide für die Sprache freigegeben.
- **Dashboard:**
  - Linkes Raster jetzt 2×5.
  - Büro-Tablet: i = Zocken, j = Feierabend.
  - Schlafzimmer-Tablet: i = Gedimmt, j unsichtbar, weil es keine weitere Schlafzimmer-Szene gibt.
  - Raumseite Büro: zwei Knöpfe dazu.
  - Beide Tablets neu geladen.
- **Abendlicht:** lässt das Büro aus, wenn Zocken oder Feierabend in den letzten 6 h aktiviert wurde. Die Weißton-Automation ignoriert Szenen und Farbe ohnehin.
- **Gemessen:**
  - Feierabend: Mitte 38/2202 K, Lampen 63 hs 28/89.
  - Zocken: Mitte aus, Lampe 1 89 hs 289/87, Lampe 2 89 hs 224/98.
  - Zocken bleibt an.

## Freigaben 9.12. abends (A–E)
### D Dyson immer geregelt (gebaut)
- Sicherung `automationen.vor-dyson-geregelt.json`.
- „Aus, wenn alle weg“ entfernt. Die Automation heißt jetzt `automation.homi_dyson_immer_geregelt` (id `homi_dyson_regeln`).
- **Regel:** Der Dyson läuft immer im **eigenen Auto-Modus**, der nach seinen Luftwerten (PM, VOC, NO2) regelt. Eine eigene Stufenregel ist deshalb nicht nötig.
  - **Ist er aus:** Homi schaltet ihn nach 2 min wieder ein (Auto), außer bei Motor-, System- oder Stromfehler.
  - **Feste Stufe von Hand:** geht nach 60 min zurück auf Auto.
  - **Nachtmodus:** folgt dem Ruhemodus.
  - Wasser- und Filterfehler meldet weiter „Homi: Dyson braucht Pflege“; sie verhindern das Einschalten nicht.
  - Nachprüfung alle 15 min und bei HA-Start.
- **Geprüft:** Konfiguration valid. Einmal ausgelöst: Er stand auf manual 50 % mit Nachtmodus an (Ruhemodus aus) und steht jetzt auf auto, Nachtmodus aus. Run log fehlerfrei.
- **Gäste-Modus:** Dyson-aus entfällt; der Knopftext erwähnte den Dyson nicht.
- `input_boolean.homi_dyson_nacht_von_homi` wird nicht mehr gebraucht.

### E Meldungen im Homi-Design (gebaut)
- **Sicherung:** `automationen.vor-meldung-design.json` und `skripte.vor-meldung-design.json`.
- **Bilder:** aus dem Homi-Maskottchen des Generators gerendert. Sie liegen in `homi\design\meldung\` (`homi_gesicht.png` 512², `homi_banner.png` 1024×512) und wurden in HA unter Medien hochgeladen (`/media/local/…`). Ein Ordner `/local/` (www) ist von hier nicht beschreibbar. Die Companion-App lädt `/media/local/` mit Anmeldung.
- **`script.homi_handy_meldung`** ist jetzt der einzige Versandweg:
  - Titel „Homi: …“.
  - **Android:** großes Symbol = Homis Gesicht, kleines Symbol `mdi:home-heart`, Farbe #0e9aa7, Kanal „Homi“ (leise: „Homi leise“).
  - **iPhone:** Gesicht als Anhang.
  - Neue Felder: `kanal`, `tag`, `aktionen`, `aktionen_ios`, `nur_person_a`, `bild` (Banner).
- **Umgestellt auf das Skript** (eigene Kanäle bleiben):
  - Drucker-Meldung (Kanal „Homi Drucker“).
  - Saugen-Frage (Kanal „Homi Saugen“, Knöpfe und Tag unverändert).
  - „Homi saugt“ (leise).
  - Das Löschen per `clear_notification` bleibt direkt.
- Meldungen an die Tablets (`TABLET_BUERO` …) bleiben unverändert.
- **Geprüft:** 1 stille Probe an Person As Handy, Run log ohne Fehler. iPhone- und Knopf-Daten offline gerendert. Konfiguration valid.
- **Hinweis:** Der neue Kanal „Homi“ hat auf Android die Standard-Wichtigkeit und lässt sich in den App-Einstellungen anpassen. Unterwegs ohne Zugang von außen kommt das Bild nicht an.

### A Timer und Erinnerungen (gebaut)
- **Speicher:** lokale To-do-Liste `todo.homi_erinnerungen` (Kern-Integration local_todo). Einträge mit Fälligkeit, überleben HA-Neustarts. Für die Sprache nicht freigegeben, damit Homi sie nicht mit der Einkaufsliste verwechselt.
- **Werkzeuge** (für die Sprache freigegeben):
  - `script.homi_erinnerung_stellen` (text, minuten oder uhrzeit). Ein reiner Timer hat text = „Timer“. Eine Uhrzeit vor 12, die heute schon vorbei ist, gilt als Abend. Merkt sich das Tablet, das gerade spricht.
  - `script.homi_erinnerungen_abfragen` (mit Restzeit).
  - `script.homi_erinnerung_loeschen` (Teil des Namens oder „alle“).
- **Ansage:** `automation.homi_erinnerungen_und_timer_ansagen`.
  - Prüft jede Minute und nach dem HA-Start.
  - Sagt auf dem fragenden Tablet an (im Ruhemodus still), schickt es über `script.homi_handy_meldung` an beide Handys und löscht den Eintrag dann.
  - Wurde verspätet angesagt (z. B. nach einem Neustart), sagt Homi „Etwas verspätet“.
  - Beschreibung `…|test` = Handy-Meldung nur an Person A, leise.
- **Wächter (PC 2):** Die drei Werkzeuge sind nachts erlaubt; „stellen“ und „löschen“ decken Erfolgsmeldungen. Sicherung `waechter.vor-erinnerung.py`. 57 Tests grün auf PC 2; der Dienst läuft wieder.
- **Geprüft:**
  - Direktaufrufe: 20 min, 18:00 → morgen, ohne Zeit → Rückfrage, Abfrage, löschen einzeln und alle.
  - Echte Fälligkeit: Ansage auf dem Büro-Tablet und stille Probe an Person As Handy um 18:09.
  - Über Homi (Text): „Erinnere mich in 30 Minuten an die Wäsche“, „Timer 10 Minuten“, „Wie lange noch?“, „Lösch die Erinnerung an die Wäsche“, „Timer abbrechen“, „um halb neun an den Müll“ (→ 20:30), „Lösch alle Erinnerungen“. Alles richtig.
- **Hinweis:** Daneben gibt es die eingebauten Assist-Timer der Tablets (nicht neustartfest, ohne Handy). Homi hat in den Tests die eigenen Werkzeuge gewählt.

### B Einkaufsliste (gebaut)
- **Liste:** Kern-Integration Einkaufsliste `todo.einkaufsliste`, war schon da und für die Sprache freigegeben.
- **Sprache geprüft** (Text über Homi):
  - „Setz Milch auf die Einkaufsliste“.
  - „Füg noch Brot und Eier … hinzu“ (2 Einträge).
  - „Was steht auf der Einkaufsliste?“.
  - „Hak Milch … ab“.
  - Alles richtig; die Testeinträge sind wieder entfernt.
- **Dashboard** (Sicherung `dashboard-homi.vor-einkauf.json`, Generator `gen_homi_orbit.vor-einkauf.py`):
  - Knopf „Einkaufsliste“ mit Anzahl („Leer“, „1 Sache offen“, „n Sachen offen“) rechts unten über dem Gäste-Modus.
  - Tippen öffnet die neue Seite `/dashboard-homi/einkauf` (HA-Karte todo-list zum Hinzufügen und Abhaken); lange drücken = Details.
  - Die Handy-Ansicht ist dieselbe Übersicht in einer Spalte, der Knopf ist dort also auch.
  - Fehler „NaN Sachen offen“ gefunden und behoben: Die Vorlagen der Karten unten rechts liefen im falschen Kontext. Das betraf auch den Gäste-Rahmen.
  - Beide Tablets neu geladen. Screenshots vom Büro-Tablet (Übersicht und Listenseite) sind in Ordnung.
- **Nicht geprüft:** Handy-Ansicht am Bildschirm (Browser hier nicht angemeldet). Nachts ist „abhaken“ erst nach dem Wächter-Update mit C erlaubt.

### C Einschlaf-Timer Schlafzimmer (gebaut)
- **`script.homi_einschlaf_timer`** (minuten; 0 = abbrechen), für die Sprache freigegeben: antwortet sofort und startet den internen Ablauf `script.homi_einschlaf_ablauf` (mode restart, nicht freigegeben).
- **Ablauf:** dimmt alle 30 s jede eingeschaltete Schlafzimmerlampe anteilig von ihrer Ausgangshelligkeit herunter und schaltet am Ende aus. Er bricht ab, sobald eine Lampe aus ist oder um mehr als 20 Stufen vom Sollwert abweicht (von Hand verstellt). Ist alles schon aus, antwortet Homi entsprechend.
- **Wächter:** `homi_einschlaf_timer` und `HassListCompleteItem` nachts erlaubt; Sicherung `waechter.vor-einschlaf.py`. 57 Tests grün auf PC 2.
- **Geprüft:**
  - Einmal verkürzt im Schlafzimmer: Lesen (178) → 1 min → nach 30 s ~89 → nach ~70 s aus. Vorher war alles aus, nachher auch.
  - Über Homi (Text): „Mach das Licht im Schlafzimmer in 20 Minuten aus“ (Licht war aus → richtige Antwort), „Brich den Einschlaf-Timer ab“.
- **Nicht geprüft:** Abbruch durch Verstellen von Hand. Das wurde nicht live getestet, nur einmal im Schlafzimmer erlaubt.

## Mund reihenfolge-fest (2026-12-09 18:20)
- **Sicherung:** `automationen.vor-mund-reihenfolge.json`.
- **Problem:** Mit Piper kommt `ton_start` nur ~30–80 ms nach `synthese_start`, teils früher, als das Sprechsignal zu warten beginnt. `wait_for_trigger` auf den Webhook verpasste ihn dann → 8-s-Timeout und starres Sprechgesicht.
- **Neu:**
  - Beide Webhooks werden als Zeitstempel mit Millisekunden gespeichert:
    - `input_text.homi_synthese_zeitstempel` (zusätzlich in „Homi: Synthese-Start merken“).
    - `input_text.homi_ton_zeitstempel` (neue Automation `automation.homi_ton_start_merken`).
  - Beide Sprechsignale (Büro und Schlafzimmer) warten per `wait_template`, bis Ton ≥ Synthese ist (Rückfall 8 s).
  - Danach öffnet der Mund **genau bei Ton-Start + Verzögerung**; der Verzug der Automation wird abgezogen.
  - Der Zweig für gecachte Sätze bleibt (0,15 s, Mund sofort).
  - Der Mund schließt weiter bei jedem anderen Ereignis bzw. idle.
  - Neu ist `input_number.homi_mund_nachlauf` (0 ms), falls der Mund am Ende zu früh schließt.
  - Traces: 40 statt 5; die Trace-Variablen `ton_erkannt` und `mund_nach_ton_ms` dienen als Nachweis.
- **`input_number.homi_mund_verzogerung`:** 400 → **700 ms**. Die Dauer kommt nicht aus der Audiolänge; das Ende hängt am Tablet-Ereignis und wandert deshalb nicht mit.
- **Test auf dem Büro-Tablet** (7 neue Ansagen: „Ja/Okay/Gut/Klar, <Zahl>“ und 3 lange Sätze):
  - 7/7 Ton-Start erkannt, kein Timeout.
  - Abstand Synthese → Ton: 28–85 ms.
  - Mund an = Ton + 701–703 ms.
  - Mund offen bei kurzen Ansagen 1,7–2,1 s, bei langen 7,0–8,2 s; zu bei idle.
- Schlafzimmer gleich umgebaut, nicht getestet.
