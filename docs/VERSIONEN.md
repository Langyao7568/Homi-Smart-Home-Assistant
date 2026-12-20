# Homi-Versionen

Hier steht, was sich in jeder Version von Homi geändert hat. Homi besteht aus zwei Teilen, die getrennt nummeriert werden:

- **Tablet-App** (Android, Paket `de.homi.tablet`): Gesicht, Ruhebild, Zuhören und Einstellungen am Wand-Tablet.
- **HA-Integration** (`panel_assistant`): verbindet die Tablets mit Home Assistant, Sprachpipeline, Vorschläge.

Solange Homi in der Beta ist, bleiben alle Versionen bei 0.x.x. Version 1.0.0 gibt es erst beim Ausrollen an Kunden.
Beide Teile sind Weiterentwicklungen von Panel Assistant (Apache 2.0); die Herkunft steht jeweils in `NOTICE-HOMI.md`.

Neue Versionen kommen oben dazu, sobald sie gebaut und geprüft sind.

---

## Tablet-App

### 0.4.9 – 20.12.2026 (vorbereitet, noch nicht installiert)
- **Homi merkt, wenn das Mikrofon nicht mehr ankommt.** Unten links erscheint im gewohnten Hinweis „Mikrofon von anderer App belegt“ (etwa bei einem Anruf), „Mikrofon von Android gesperrt“ (Datenschutzschalter) oder „Mikrofon liefert keinen Ton“ (10 s nur Nullen).
- Ist das Mikrofon wieder frei, hört Homi von selbst weiter und zeigt kurz „Mikrofon an“. Liefert die Aufnahme 30 s lang nur Nullen, startet Homi sie einmal neu.
- Der Grund geht als Feld `blocked` an Home Assistant und steht in der lokalen Mikrofon-Statusabfrage. HA zeigt ihn noch nicht an.

### 0.4.8 – 18.12.2026
- **Vorschläge im Ruhebild:** Homi zeigt neben dem Gesicht eine Sprechblase mit einer Idee und den Knöpfen Ja und Nein. Neue Automatisierungen brauchen eine zweite Bestätigung.
- **Privater Raum** lässt sich pro Tablet einstellen. Nur dort erscheinen persönliche Vorschläge wie Einkauf und Erinnerungen.

### 0.4.7 – 18.12.2026
- **Kein Absturz mehr nach einem WebView-Update.** Verweigert Android den Neustart im Vordergrund, beendet sich der Dienst sauber und versucht es nach 10 s, 1 min und 5 min erneut.
- **Nachtansicht „Schlafender Homi“:** In der Nachtruhe zeigt das Tablet einen schlafenden Homi mit Sternen, Uhr und Wecker statt eines schwarzen Bildschirms. Helligkeit pro Tablet einstellbar (Standard 8 %), Tippen hellt 8 s auf.

### 0.4.6 – 18.12.2026
- **Verständlicher Bereich „Erweitert“:** vier Seiten (Sprache & Zuhören, Bildschirm & Gesicht, Strom sparen, Verbindung) mit 21 Alltagseinstellungen. Der Technikerbereich ist eingeklappt und warnt vorher.
- Einstellungsseiten halten den Bildschirm wach und kehren nach 5 Minuten ohne Berührung zur Wandansicht zurück.

### 0.4.5 – 17.12.2026
- **Weckwort-Mitschnitt zur Fehlersuche** bei Fehlstarts: freiwillig, standardmäßig aus, endet nach 48 h, höchstens 200 verschlüsselte Ausschnitte.

### 0.4.4 – 17.12.2026
- Ein Tipp aufs Gesicht führt zuverlässig zum Start-Dashboard, auch nach einem Neustart von Home Assistant.

### 0.4.3 – 17.12.2026
- Der Satzanfang nach dem Weckton wird nicht mehr abgeschnitten. Statt rund einer Sekunde wird nur noch der hörbare Teil des Tons ausgeblendet.

### 0.4.2 – 17.12.2026
- Homi wacht nach der Nachtruhe zuverlässig auf und zeigt sich statt des Android-Sperrbildschirms. Eine PIN wird dabei nie umgangen.

### 0.4.1 – 17.12.2026
- Die Antenne sitzt wieder richtig in der Stirnleiste.

### 0.4.0 – 17.12.2026
- **Kopplungsassistent** in sechs Schritten: Raum, Rolle, Bestätigung für private Räume, Hörtest.
- **Einführung** mit fünf Karten, überspringbar und wiederholbar.
- Einfache Homi-Einstellungen; technische Seite unter „Erweitert“. Bestehende Kopplungen bleiben erhalten.

### 0.3.6 – 17.12.2026
- Native Bibliotheken sind für 16-KB-Speicherseiten vorbereitet; der Build prüft das.

### 0.3.5 – 16.12.2026
- Aufgeräumter Wetterkreis: Szene ganz im Kreis, weicher Ring, saubere Mondsichel.

### 0.3.4 – 16.12.2026
- Untertitel und Antworttext erscheinen auch bei echten Sprachanfragen.

### 0.3.3 – 16.12.2026
- Die Wandansicht reicht randlos bis an die Bildschirmkante.

### 0.3.2 – 16.12.2026
- Nachtbetrieb standardmäßig von 0 bis 6 Uhr.

### 0.3.1 – 16.12.2026
- **Deutliche Zuhör-Anzeige:** Sprachleiste mit Live-Pegel, leuchtende Antenne, Statustexte und kurz das Verstandene. „Nicht verstanden“ wird freundlich angezeigt.

### 0.3.0 – 16.12.2026
- **Homis Gesicht (Orbit), Ruhebild und Szenen** direkt in der App: Ruhebild nach 60 s mit Uhr, Wetter und Hinweisen; Mund folgt dem echten Ton; Szenen für Timer, Saugroboter, Drucker, Musik und mehr.
- Technische Warnungen erscheinen nicht mehr an der Wand.

### 0.2.0 – 16.12.2026
- **Erste Beta-Version.** Sparmodus standardmäßig an, Autostart nach Neustart und Update, Lademeldung wenn das Netzteil zu schwach ist.
- Davor (15.–16.12.): Homi-Name und -Symbol, Akku als HA-Entität, Signal für Homis Mund, Anmeldepflicht für die Web-Verwaltung und Kopplung per 4-stelligem Code ohne Login.

---

## HA-Integration

### 0.5.0 – 18.12.2026
- **Vorschläge im Ruhebild:** Zuhause-Tipps und Tagesplanung. Feste Regeln suchen die Ideen aus, die KI formuliert nur den Text.
- Höchstens 3 am Tag, nachts keine, ohne Antwort nach 2 h wieder weg. „Nein“ sperrt die Idee 30 Tage lang.
- Schlösser, Garage, Alarm, Kameras, Netzwerk und Internetzugang sind fest ausgeschlossen.
- Persönliche Vorschläge nur auf Tablets in privaten Räumen.

### 0.4.2 – 17.12.2026
- Erfundene Texte der Spracherkennung (etwa „Vielen Dank.“ ohne dass jemand spricht) werden still verworfen. Höchstens eine Folgefrage pro Gespräch, einstellbar von 0 bis 4.

### 0.4.1 – 17.12.2026
- Kurze gesprochene Bestätigung statt eines Pieptons, wenn Homi einen Befehl lokal erledigt.

### 0.4.0 – 17.12.2026
- Die angezeigte Homi-Version ist die App-Version des Tablets.

### 0.3.4 – 16.12.2026
- Antworttext für Untertitel auch dann, wenn der Sprachagent keinen eigenen Text liefert.

### 0.3.0 – 16.12.2026
- Gegenstück zur App 0.3.0: Gesicht, Ruhebild und Szenen (`panel_assistant.show_scene`).

### 0.2.0 – 16.12.2026
- **Erste Beta-Version.** Davor (15.–16.12.): Signal für Homis Mund, signierte Anfragen an das Tablet, Kopplung per Code (SPAKE2) mit Bestätigung in Home Assistant und Kunden-PIN.
