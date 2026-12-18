# Einkaufsliste aufs Handy · Issue 68

## Ablauf

- **Auf Zuruf.** „Schick mir die Einkaufsliste aufs Handy“ sendet die offenen Einträge an beide Handys, weil das Tablet die fragende Person nicht erkennt. Homi nennt die Anzahl oder sagt bei leerer Liste „Die Einkaufsliste ist leer.“ In diesem Fall gibt es keine Benachrichtigung.
- **Beim Verlassen.** Wechselt eine Person von `home` auf `not_home` und bleibt dort zwei Minuten, bekommt nur ihr Handy die Liste, sofern Einträge offen sind und die Sperre abgelaufen ist. Der Hinweis bleibt stumm auf dem Tablet.

Der Titel zählt alle offenen Einträge. Der Text enthält bis zu 30 Einträge in Listenreihenfolge und ggf. „… und n weitere“. Zeilenumbrüche innerhalb eines Eintrags werden zu Leerzeichen.

Die beiden Abgangsautomationen prüfen ihren eigenen Zeitstempel `this.attributes.last_triggered` vor den Aktionen. Der Zahlenzustand der To-do-Entität muss größer als null sein, damit Home Assistant den Lauf zählt. Nach dem Abruf prüft jede Automation erneut, ob tatsächlich offene Einträge vorliegen. Drei Stunden nach dem Start des letzten Laufs ist für dieselbe Person ein neuer Lauf möglich. Die andere Person und der Sprachbefehl haben davon unabhängige Abläufe. [Home Assistant · To-do-Zustand](https://www.home-assistant.io/integrations/todo/#to-do-list-states), [Home Assistant · `last_triggered`](https://www.home-assistant.io/docs/automation/trigger-data/#state-of-the-automation)

## Lokale Werte

| Platzhalter | Schlüssel in `homi.lokal.json` | Wert in Home Assistant |
|---|---|---|
| `notify.HANDY_A` | `HANDY_A_DIENST` | Benachrichtigungsaktion der Companion-App für Handy A unter Entwicklerwerkzeuge → Aktionen |
| `notify.HANDY_B` | `HANDY_B_DIENST` | Benachrichtigungsaktion der Companion-App für Handy B unter Entwicklerwerkzeuge → Aktionen |
| `person.PERSON_A` | `PERSON_A_ENTITAET` | Entitäts-ID der Person zu Handy A unter Einstellungen → Personen |
| `person.PERSON_B` | `PERSON_B_ENTITAET` | Entitäts-ID der Person zu Handy B unter Einstellungen → Personen |

Die beiden Personenschlüssel stehen in `homi.lokal.beispiel.json` zur Übernahme in die lokale Datei. Die Zuordnung von Personen und Handys muss zu den Buchstaben A und B in der Tabelle passen.

## Einspielen nach Freigabe

Vorschau aus dem Repo-Stamm aufrufen.

```powershell
python ha-config/automationen_entwurf/issue-68/einspielen.py --dry-run
```

Die Vorschau gibt drei aufgelöste JSON-Objekte in einem Array aus. Die Ausgabe enthält lokale Personen- und Dienstkennungen und bleibt privat. Der Modus braucht weder `HA_URL` noch `HA_TOKEN` und bleibt offline.

Nach Freigabe speichert `--ausfuehren` die Entwürfe per POST auf `/api/config/automation/config/<id>`. Das Skript benutzt `HA_URL` aus der lokalen Konfiguration und ein Admin-Token aus der Umgebungsvariable `HA_TOKEN`. Es prüft alle Entwürfe vor dem ersten POST auf verbliebene Platzhalter. Scheitert ein POST, können zuvor bestätigte Automationen bereits gespeichert sein. Ein erneuter Lauf verwendet dieselben IDs.

## Sicherung und Rückweg

Die drei IDs sind für Neuanlagen vorgesehen. Falls eine ID vor dem ersten Einspielen bereits vergeben ist, ihre Konfiguration mit derselben ID im lokal ignorierten Unterordner `lokal/` sichern. Beim Rückweg die neu angelegten Automationen in Home Assistant löschen. Bei einer schon zuvor vorhandenen ID die gesicherte Konfiguration wiederherstellen.

- `homi_satz_einkaufsliste_handy`
- `homi_einkaufsliste_beim_gehen_a`
- `homi_einkaufsliste_beim_gehen_b`

## Bekannte Grenzen

- Die Nachricht ist eine Momentaufnahme. Änderungen an der Liste nach dem Abruf erscheinen erst in einer neuen Nachricht.
- Die Anwesenheit ist laut Issue 62 unzuverlässig. Ein länger falscher Tracker-Stand kann eine Meldung zu früh auslösen oder ganz verhindern. Ein Wechsel über `unavailable` oder direkt in eine andere Zone erfüllt `home` → `not_home` nicht. Ein Neustart oder das Neuladen der Automation unterbricht die offene Zwei-Minuten-Frist. [Issue 62](../issue-62/VORSCHLAG.md)
- Die Sperre zählt gestartete Läufe. Ein Sendefehler oder eine zwischen den beiden Leerprüfungen geleerte Liste kann deshalb die Sperre belegen. Die Sprachantwort bestätigt den Sendeversuch. Für beide Handys müssen gültige Benachrichtigungsaktionen eingerichtet sein.
- Die Satzmuster verwenden die lokale Assist-Syntax. Ob sie auf der installierten Version mit vorhandenen Einkaufsliste-Sätzen konkurrieren und wie die Zielpipeline sie erkennt, ist ohne Live-Test offen. [Home Assistant · Satz-Trigger](https://www.home-assistant.io/triggers/conversation/#writing-sentences)
