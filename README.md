<p align="center">
  <img src="design/meldung/homi_banner.png" alt="Homi – ein kleines Haus mit Gesicht und Antenne" width="720">
</p>

<h1 align="center">Homi – Smart Home Assistant</h1>

<p align="center">
  <em>„Hey Homi!“ – und irgendwo im Wohnzimmer wacht ein kleines Haus mit Gesicht und Antenne auf.</em>
</p>

<p align="center">
  <img alt="Sprache und KI laufen lokal" src="https://img.shields.io/badge/Sprache%20%26%20KI-lokal-0e9aa7">
  <img alt="Home Assistant" src="https://img.shields.io/badge/Home%20Assistant-Dashboard%20%26%20Automationen-18bcf2">
  <img alt="Ollama" src="https://img.shields.io/badge/KI-Ollama-1c3b44">
  <img alt="Eigenes Aktivierungswort" src="https://img.shields.io/badge/Aktivierungswort-Hey%20Homi-3fbf5f">
  <img alt="Spricht Deutsch" src="https://img.shields.io/badge/spricht-Deutsch-f2b705">
</p>

<p align="center">
  <a href="#so-sieht-homi-aus">Bilder</a> ·
  <a href="#wie-homi-entstanden-ist">Geschichte</a> ·
  <a href="#warum-nicht-einfach-alexa">Warum nicht Alexa?</a> ·
  <a href="#wer-an-homi-arbeitet">Team</a> ·
  <a href="#technik-in-kürze">Technik</a>
</p>

Homi ist unser privater Smart-Home-Assistent. Er läuft auf Home Assistant, denkt mit einer eigenen KI auf unserem Rechner, spricht mit seiner eigenen Stimme – und was wir zu ihm sagen, verlässt dafür nicht die Wohnung.

| Hört zu | Denkt | Spricht | Zeigt |
|:---:|:---:|:---:|:---:|
| Eigenes Aktivierungswort und Spracherkennung im Heimnetz | Lokales Sprachmodell, ein Wächter prüft jede Antwort | Eigene, warme Stimme auf Deutsch | Dashboard „Orbit“ auf zwei Wand-Tablets, mit Gesicht und Animationen |

## So sieht Homi aus

**Orbit – Homi in der Mitte, die Räume kreisen um ihn.** Links Uhr, Wetter und die wichtigsten Knöpfe, rechts die Lieblingsgeräte und „Homi, hör zu“.

![Orbit-Übersicht](docs/screenshots/orbit-uebersicht.jpg)

**Ein Raum von innen.** Im Schlafzimmer trägt Homi seine Schlafmaske, die Geräte schauen mit eigenen Gesichtern um ihn herum.

![Schlafzimmer](docs/screenshots/raum-schlafzimmer.jpg)

**Ein Gerätefenster.** Der Saugroboter wohnt in der Küche und wartet gerade in seiner Station.

![Gerätefenster Saugroboter](docs/screenshots/geraet-saugi.jpg)

### Homi zieht sich für jeden Raum um

Homi passt sich an den Raum an, in dem man gerade ist.

| | |
|---|---|
| ![Wohnzimmer](docs/screenshots/raum-wohnzimmer.jpg) | ![Küche](docs/screenshots/raum-kueche.jpg) |
| **Wohnzimmer:** Der Fernseher läuft, Homi knabbert Popcorn. | **Küche:** Homi trägt Kochmütze, der Saugroboter schläft in der Station. |
| ![Werkstatt](docs/screenshots/raum-werkstatt.jpg) | ![Drucker X1C](docs/screenshots/geraet-drucker.jpg) |
| **Werkstatt:** Mit Bauhelm passt Homi auf die 3D-Drucker auf. | **Drucker:** Fortschritt, Schichten, Temperaturen und Restzeit auf einen Blick. |

**Wetter.** Homi schaut aus dem Fenster und gibt einen Tipp für den Tag.

![Wetter](docs/screenshots/wetter-live.jpg)

### Aus der Design-Werkstatt

**Homi bei jedem Wetter.** Sonnenbrille und Eis im Sommer, Schal in klaren Nächten, Wolken, Regen und Schnee – Homi zeigt das Wetter, ohne dass man eine Zahl lesen muss.

![Homi in allen Wetterlagen](docs/screenshots/wetter-szenen.jpg)

**Gute Nacht, Homi.** Auf dem Schlafzimmer-Tablet trägt Homi abends eine Zipfelmütze, die Antenne verschwindet darunter.

![Homi mit Zipfelmütze](docs/screenshots/zipfelmuetze.jpg)

**Homi fährt mit.** Solange ein Saugroboter unterwegs ist, fährt Homi auf ihm durch die Wohnung.

![Homi fährt auf dem Saugroboter](docs/screenshots/homi-saugt.jpg)

## Wie Homi entstanden ist

Am Anfang stand eine Wohnung voller kluger Geräte, die nichts voneinander wussten. Ein Fernseher, zwei Saugroboter, ein Lautsprecher im Schlafzimmer, Lampen, Kameras, ein 3D-Drucker – und für jedes eine eigene App. Gemütlich war anders.

Also haben wir uns gefragt: Was, wenn das Zuhause selbst jemand wäre? Jemand Freundliches, den man einfach ansprechen kann?

So ist **Homi** entstanden – unser Hausmaskottchen. Ein kleines Haus mit Gesicht und Antenne, ein bisschen kitschig, und genau so wollen wir ihn haben. Homi kümmert sich um die Wohnung und gibt unsere Wünsche an die Geräte weiter.

Homi antwortet immer auf Deutsch, kurz und herzlich, in höchstens zwei Sätzen – schließlich liest er alles vor.

### Die Etappen

1. **Der erste Prototyp (November 2026)** – Home Assistant, ein lokales Sprachmodell über Ollama und eine kleine Web-App. Daraus haben wir gelernt, was wir wirklich wollen.
2. **Homi bekommt ein Zuhause (6. Dezember 2026)** – Bestandsaufnahme der Wohnung, Räume angelegt, Geräte aufgeräumt. Dann das eigene Dashboard **„Orbit“**: Räume, die um Homi kreisen, mit Tag- und Nachtmodus, Wetter-Szenen und einem kleinen Raum-Homi in jedem Zimmer.
3. **Homi bekommt eine Stimme** – viele Hörproben, Stimmen gemischt, tiefer und wärmer gestimmt, bis er nach *unserem* Homi klang. Zahlen und Uhrzeiten spricht er inzwischen sauber auf Deutsch aus.
4. **Homi hört zu (7./8. Dezember 2026)** – ein eigenes Aktivierungswort **„Hey Homi“**, über Nacht trainiert. Die empfohlene Version erkennt etwa 9 von 10 Rufen und schlägt im Schnitt nur alle fünf Stunden grundlos an.
5. **Homi passt auf sich selbst auf** – der **Wächter** sitzt zwischen Home Assistant und der KI. Behauptet Homi, etwas geschaltet zu haben, ohne es wirklich getan zu haben, oder hat sich die Spracherkennung in der Stille etwas zusammengereimt, greift der Wächter ein. Ein ausführlicher Testlauf hat die übrigen Fehler in `tests/BUGS.md` gesammelt.

### Wohin die Reise geht

Heute kümmert sich Homi um unsere Wohnung. Irgendwann soll er mit uns ins eigene Haus umziehen – mit mehr Räumen, mehr Geräten und hoffentlich genauso viel Herz. Homi ist deshalb so gebaut, dass er mitwachsen kann.

## Warum nicht einfach Alexa?

Die Frage hören wir oft. Ein fertiger Lautsprecher aus dem Laden wäre schneller eingerichtet. Wir haben uns trotzdem für Homi entschieden:

- **Was zu Hause gesagt wird, bleibt zu Hause.** Ein Cloud-Assistent schickt Sprache an die Server des Herstellers. Bei Homi laufen Spracherkennung, KI und Stimme in unserem eigenen Netz. Kein Konto, kein Mithören, keine Werbung.
- **Alle Geräte unter einem Dach.** Lampen, Saugroboter, Fernseher, Lautsprecher und 3D-Drucker kommen von verschiedenen Herstellern. Home Assistant bringt sie zusammen, statt dass jedes Gerät seine eigene App und sein eigenes Ökosystem mitbringt.
- **Homi gehört uns.** Wir entscheiden, wie er heißt, wie er klingt, wie er aussieht und was er darf. Er hat eine eigene Stimme, ein eigenes Aktivierungswort und Spitznamen für jedes Gerät. Einen Mitbewohner mit Kochmütze und Zipfelmütze gibt es in keinem Laden.
- **Homi schaltet nur, was er wirklich geschaltet hat.** Der Wächter verhindert, dass Homi etwas behauptet, das gar nicht passiert ist. Solche Regeln können wir selbst bauen, statt auf ein Update zu warten.
- **Er wächst mit uns.** Heute die Wohnung, später das Haus. Neue Räume und Geräte kommen einfach dazu, ohne dass wir das System wechseln müssen.
- **Und ehrlich gesagt: Es macht einfach Spaß.** Homi ist unser gemeinsames Projekt. Jede neue Mütze und jeder neue Satz von ihm ist ein kleines Stück Zuhause.

Natürlich hat das seinen Preis: Homi braucht einen eigenen Rechner mit Grafikkarte, ohne Internet geht nicht alles, und manches ist noch nicht so schnell oder ausgereift wie bei den großen Anbietern. Die offenen Punkte stehen in den Issues.

## Wer an Homi arbeitet

Homi entsteht zu dritt: ein Mensch und zwei KI-Assistenten. Jeder hat eine feste Aufgabe.

| Wer | Rolle | Aufgabe |
|---|---|---|
| **Langyao7568** (Mensch) | Auftraggeber | Sagt, was Homi können soll, testet in der Wohnung und gibt jede Änderung frei. |
| **Claude** (Anthropic) | Projektleitung und Prüfung | Schreibt die Issues, verteilt die Arbeit, liest jeden Diff, lässt die Tests selbst laufen und berichtet. Schreibt die Texte, aber keinen Code. |
| **Codex** (OpenAI) | Umsetzung | Schreibt den gesamten Code samt Tests und beschreibt seine Arbeit im Issue. |

So läuft ein Issue ab:

1. Claude legt das Issue an – mit Ziel, betroffenem Bereich, Vorgaben und „fertig, wenn“.
2. Codex setzt es um und fasst die Arbeit im Issue zusammen.
3. Claude prüft das Ergebnis selbst und schreibt die Prüfung dazu. Bei Mängeln geht es mit konkretem Feedback zurück an Codex.
4. Der Auftraggeber entscheidet. Erst nach seiner Freigabe wird etwas in der Wohnung eingespielt und das Issue geschlossen.

In den Issue-Kommentaren steht deshalb, von wem ein Abschnitt stammt („Umsetzung (Codex)“, „Prüfung (Claude)“). Commits nennen die beteiligten Assistenten als Mitautoren. Die Regeln für die Assistenten stehen in [`AGENTS.md`](AGENTS.md).

## Was in diesem Repo steckt

| Ordner / Datei | Zweck |
|---|---|
| `ha-config/` | Dashboard-Generator (`gen_homi_orbit.py`), Dashboard-Stände, Theme `homi.yaml`, Tablet-Automationen |
| `design/` | Design-Entwürfe und Vorschauseiten (Tag/Nacht-Varianten, Raum-Homi, Wetter-Szenen) |
| `aktivierungswort/` | „Hey Homi“: Recherche, Probenerzeugung, Training, exportierte Modelle, Empfehlung fürs Tablet |
| `stimme/` | Stimmdienst (Wyoming-TTS für PC 2), Stimmkandidaten, Tonhöhe, Zahlen, leichtere Stimmvariante |
| `waechter/` | Proxy zwischen Home Assistant und Ollama gegen falsche Schaltmeldungen und Phantomsätze |
| `tests/` | Testplan, Testprotokoll, Fehlerliste und Prüfwerkzeuge |
| `*.ps1` | Werkzeuge zum Einspielen von Dashboards und zur Home-Assistant-Verwaltung |
| `phase*-*.md`, `auftrag-*.md` | Bestandsaufnahme, Protokolle und Arbeitsaufträge |

## Technik in Kürze

- **Home Assistant** steuert alle Geräte in der Wohnung.
- **Ollama** auf PC 2 führt das Sprachmodell aus (`gemma4:12b`) – Homis Kopf.
- **Whisper** versteht, was wir sagen, der **Stimmdienst** spricht Homis Antworten.
- **Der Wächter** prüft jede Antwort, bevor sie bei uns ankommt.
- Sprache und KI laufen lokal im eigenen Netz. Manche Geräte und Dienste, etwa das Wetter, brauchen weiterhin Internet.

## Voraussetzungen

- Home Assistant im lokalen Netz
- Langlebiges Zugriffstoken als Benutzer-Umgebungsvariable `HA_TOKEN` (wird nie im Repo gespeichert)
- Für Stimme und KI: PC 2 mit Ollama und dem Stimmdienst (siehe `stimme/dienst/LIESMICH.md`)
- Große Trainings- und Sprachdaten (Korpus, Piper-Daten, Zwischenstände) liegen nicht im Repo und werden lokal erzeugt.
