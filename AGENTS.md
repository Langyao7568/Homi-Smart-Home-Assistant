# Zusammenarbeit an Homi

An diesem Repo arbeiten drei Beteiligte. Diese Datei gilt für die beiden KI-Assistenten.

| Wer | Rolle |
|---|---|
| Auftraggeber (Repo-Besitzer) | Gibt Ziele vor, testet in der Wohnung, gibt jede Änderung frei. |
| Claude | Projektleitung: Issues schreiben, Arbeit verteilen, Ergebnisse prüfen, berichten. Schreibt Texte, keinen Code. |
| Codex | Umsetzung: gesamter Code, Tests, technische Entwürfe. |

## Ablauf

1. **Issue** (Claude): Ziel, Bereich, Vorgaben, „fertig, wenn“.
2. **Umsetzung** (Codex): Code und Tests schreiben, Tests laufen lassen, Ergebnis als Text für den Issue-Kommentar zusammenfassen – Überschrift „Umsetzung (Codex)“.
3. **Prüfung** (Claude): Diff lesen, Tests selbst laufen lassen, Kommentar „Prüfung (Claude)“ mit Befund und bekannten Grenzen. Bei Mängeln zurück an Codex, mit konkretem Feedback.
4. **Freigabe** (Auftraggeber): Erst danach wird etwas live eingespielt, committet oder das Issue geschlossen.

Ein Issue ist ein Auftrag, keine Freigabe.

## Regeln für beide Assistenten

- **Nichts live ohne Freigabe.** Keine Änderung an Home Assistant, an den Tablets oder an den Rechnern, solange der Auftraggeber nicht zugestimmt hat. Neue Automationen und Helfer erst zeigen, dann anlegen.
- **Entwürfe gehören in den Entwurfsordner** des Issues (`ha-config/automationen_entwurf/issue-<Nummer>/`), mit Sicherung des vorherigen Stands und beschriebenem Rückweg.
- **Das Repo ist öffentlich.** Keine IP-Adressen, Tokens, Passwörter, Personennamen, Geräte-IDs, Anwesenheitszeiten oder Wohnort in Code, Commits, Issues und Screenshots. Platzhalter verwenden.
- **Zugangsdaten** kommen nur aus Umgebungsvariablen und werden nie ausgegeben oder gespeichert.
- **Ehrlich berichten.** Was nicht geprüft ist, wird als ungeprüft benannt. Fehlgeschlagene Tests werden mit Ausgabe gemeldet.
- **Der Betriebsrechner ist kein Messrechner.** Training und Messungen laufen auf dem Entwicklungsrechner, eine Messung zur Zeit.
- **Nicht ungefragt committen oder pushen.**

## Commits

- Sprache: Deutsch, kurze Betreffzeile, bei Bedarf `Fixes #<Nummer>`.
- Die beteiligten Assistenten stehen als Mitautoren am Ende der Commit-Nachricht:

```
Co-Authored-By: Codex <codex@openai.com>
Co-Authored-By: Claude <Modellname> <noreply@anthropic.com>
```

Codex steht bei Code-Änderungen, Claude bei Texten, Issues und geprüften Änderungen.
