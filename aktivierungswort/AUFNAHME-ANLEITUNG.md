# „Hey Homi“ nachtrainieren: Aufnahmen machen

**Dauer:** etwa 45 Minuten für dich und Person B zusammen, plus eine Stunde Hintergrund, die nebenbei läuft.

**Was danach passiert:** Claude schneidet die Aufnahmen auf PC 1, trainiert das neue Modell v5 und vergleicht es mit dem alten.

## 0. Vorher: Welches Modell ist gerade geladen?
1. Am Büro-Tablet die App **Kiosk Satellite** öffnen und in die Einstellungen gehen.
2. **Voice Satellite → Wake Word → Custom Models** öffnen.
3. Beim Eintrag **Hey Homi** nachsehen, was angezeigt wird:
   - **0.97** oder Import am 7.12. → **v1**
   - **0.98** oder Import am 8.12. morgens → **v2**
4. Bitte nur ansehen, nichts ändern. Das Ergebnis Claude sagen. Wenn dort weder Wert noch Datum steht, auch das sagen.

## 1. Die App: der Rekorder des Tablets
1. Die vorinstallierte App **Rekorder** öffnen (meist im Ordner „Tools“).
2. In ihren Einstellungen den **normalen Aufnahmemodus** mit **hoher Qualität** wählen.
   - **Nicht** „Interview“, „Besprechung“ oder Rauschunterdrückung: Das neue Modell soll den Ton so hören, wie Homi ihn hört.
3. Falls es keinen Rekorder gibt: Aus dem Play Store einen einfachen Rekorder installieren, der WAV oder M4A speichert, z. B. „Easy Voice Recorder“.

## 2. Homi kurz stummschalten
- Homi muss stumm sein, solange aufgenommen wird. Sonst wacht er bei jedem Ruf auf und hält das Mikrofon belegt.
- **Das macht Claude für dich:** Sag „Aufnahme beginnt“, dann wird `switch.hey_homi_vs_mute` eingeschaltet. Bei „Aufnahme fertig“ wird er wieder ausgeschaltet.
- Von Hand geht es so: Home Assistant → Gerät „Hey Homi“ → Schalter **Mute** an. Danach wieder **aus** nicht vergessen.
- **Erst 5 Sekunden zur Probe aufnehmen und abspielen.** Ist nichts zu hören, sag es Claude, bevor du weitermachst.

## 3. Rufe aufnehmen: 3 Aufnahmen pro Person
- **Ablauf je Aufnahme:**
  - Aufnahme starten.
  - **15–20× „Hey Homi“** sagen, nach jedem Ruf **2–3 Sekunden Pause**. Nur „Hey Homi“, ohne Befehl dahinter.
  - Aufnahme stoppen.
- **Abwechslung hilft:** normal, etwas schneller, müde oder leise, einmal von der Seite oder vom Tablet weggedreht.

| Aufnahme | Abstand zum Tablet | Lautstärke | Dateiname |
|---|---|---|---|
| nah | ca. 0,5 m (am Schreibtisch) | normal | `person_a_nah` |
| mittel | ca. 2 m (Raummitte) | normal | `person_a_mittel` |
| weit | ca. 4 m oder Tür | normal bis leise | `person_a_weit` |

- Person B macht dasselbe: `person_b_nah`, `person_b_mittel`, `person_b_weit`.
- **Zweite Runde** an einem anderen Tag oder einer anderen Stelle (gern!): `_2` anhängen, z. B. `person_a_nah_2`.
- **Umbenennen:** Die Dateien direkt in der Rekorder-App umbenennen (lange drücken → Umbenennen). Die Endung (.m4a usw.) bleibt.

## 4. Hintergrund aufnehmen: ohne „Hey Homi“
Das Tablet steht dabei an seinem normalen Platz. Niemand ruft „Hey Homi“. Jede Aufnahme möglichst 20–30 Minuten.

| Was | Wie | Dateiname |
|---|---|---|
| Büro-Betrieb | normal arbeiten oder spielen, PC- und Spielton an, gern auch reden | `neg_buero` |
| Fernsehen | Nachrichten oder Talkshow in normaler Lautstärke | `neg_tv` |
| Homis Ansagen | Claude lässt Homi 10 Minuten lang Sätze ansagen, während der Rekorder läuft | `neg_homi` |

- Weitere Hintergrund-Aufnahmen: Namen mit `neg_` beginnen, z. B. `neg_gespraech`.
- Für den Fernseher reichen auch zwei Aufnahmen: `neg_tv`, `neg_tv_2`.
- Homi bleibt bei allen Hintergrund-Aufnahmen stumm (Punkt 2). Er würde sonst den Ton aufnehmen, auf den er gerade reagiert.

## 5. Dateien auf PC 1 bringen: mit USB-Kabel, ohne Cloud
1. Tablet per **USB-C-Kabel** an PC 1 anschließen.
2. Auf dem Tablet erscheint „USB verwenden für…“: **Dateiübertragung** wählen. Falls nicht: Benachrichtigung „USB…“ antippen.
3. Am PC im Explorer **Dieser PC → HONOR …** öffnen, dann **Interner Speicher**.
4. Ordner **Sounds** oder **Recordings** öffnen. Falls nicht da: In der Rekorder-App bei einer Datei auf „Details“ tippen, dort steht der Ordner.
5. Alle Aufnahmen kopieren nach:
   `F:\EZ Tech & Solutions\homi\aktivierungswort\echt\roh\`
6. Claude Bescheid sagen. Den Rest macht Claude.

## 6. Messung vorher und nachher
Damit man sieht, ob v5 wirklich besser ist, wird zweimal gleich gemessen:
- einmal **jetzt** mit dem heutigen Modell,
- einmal **nach dem Einspielen von v5**.

Dabei gelten jedes Mal dieselben Einstellungen wie heute ab 18:59 Uhr, mit „Okay Nabu“ als zweitem Wort.

**Trefferquote (ca. 15 Minuten):**
- Je Person 20 Rufe an jedem von 3 Plätzen: Schreibtisch, Raummitte, Tür.
- Jeder Ruf heißt „Hey Homi, wie spät ist es?“, mit ca. 8 Sekunden Abstand.
- Vor jedem Block Claude kurz sagen, wer wo steht. Claude zählt danach die Reaktionen.
- **Ziel:** mindestens 18 von 20 (90 %).

**Fehlauslöser (nebenbei):**
- Ein normaler Abend und eine Nacht, mindestens 8 Stunden, mit Fernsehen und Homis Ansagen.
- Niemand ruft absichtlich, oder du sagst Claude, wann du gerufen hast.
- Claude zählt jedes Aufwachen und zeigt, was Homi dabei gehört hat.
- **Ziel:** höchstens 1 in 8 Stunden.

**Dazu ohne dein Zutun:** Claude prüft auf PC 1 alle Modelle (v1, v2, v5) mit den zurückgehaltenen 20 % deiner Aufnahmen. Diese Aufnahmen sieht v5 im Training nie.
