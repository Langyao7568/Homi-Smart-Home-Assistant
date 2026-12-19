# Homi Heilung

Startet einen ausgefallenen Homi-Dienst auf dem Betriebsrechner von selbst neu. Ziel aus dem Abnahmetest: Wiederanlauf in unter 2 Minuten.

## Was geprüft wird

| Dienst | Prüfung | Aufgabe, die neu gestartet wird |
|---|---|---|
| Ollama (intern, 127.0.0.1:11434) | `GET /api/version` | `Ollama Start` |
| Wächter (LAN-Adresse, Port 11434) | `GET /api/version`, jede HTTP-Antwort zählt | `Homi Waechter` |
| Zuhören (Port 10300) | Wyoming `describe` → `info` | `Homi Zuhoeren` |
| Stimme (Port 10210) | Wyoming `describe` → `info` | `Homi Stimme` |

Die Prüfungen lösen weder ein Gespräch noch eine Sprachausgabe aus.

## Ablauf

- Alle 20 s werden alle Dienste geprüft. Fällt eine Prüfung aus, folgt nach 5 s eine zweite. Erst wenn auch sie ausfällt, startet die Heilung die passende Aufgabe neu: laufende Aufgabe stoppen, einen hängenden Lauscher dieses Ports beenden, Aufgabe starten.
- **Schonfrist:** Eine Aufgabe, die vor weniger als 90 s gestartet wurde, wird nicht angefasst. Das gilt auch beim Hochfahren.
- **Grenze:** höchstens 3 Neustarts je Dienst in 15 Minuten. Die Zählung steht in `zustand.json` und gilt auch nach einem Neustart der Heilung weiter.
- **Pause:** Kein Neustart, solange `C:\Homi\OLLAMA_BELEGT.txt`, `C:\Chatbot-Projekt\OLLAMA_BELEGT.txt` oder `C:\Homi\heilung\PAUSE.txt` vorhanden ist. Ausfälle werden in dieser Zeit trotzdem protokolliert.
- **Wächter und Ollama:** Antwortet Ollama nicht, wird der Wächter nicht neu gestartet, weil er nur an Ollama durchreicht.
- **Heilung selbst:** Die Aufgabe `Homi Heilung` hat einen Anmeldetrigger und einen Minutentrigger mit „IgnoreNew“. Wird die Heilung beendet, etwa mit 0xC000013A, startet sie spätestens nach einer Minute neu. Eine zweite Instanz beendet sich sofort.

## Log

`C:\Homi\heilung\logs\heilung.log`, ab 5 MB wird es nach `heilung.log.1` verschoben.

```
AUSFALL Zuhoeren (127.0.0.1:10300): ... (letzte gute Prüfung: 12:00:01)
NEUSTART Zuhoeren: Aufgabe 'Homi Zuhoeren' gestartet (vorher: Ready)
WIEDER DA Zuhoeren nach 41,2 s ab Erkennung, höchstens 61,5 s ab letzter guter Prüfung, 33,0 s nach Neustart
```

Weitere Einträge: `START`, `PAUSE`, `GRENZE`, `FEHLER`, stündlich `STATUS`.

## Einrichten auf dem Betriebsrechner

1. Ordner `C:\Homi\heilung` anlegen und `heilung.ps1` und `setup-pc2.ps1` hineinkopieren.
2. Als normaler Benutzer ausführen: `powershell -ExecutionPolicy Bypass -File C:\Homi\heilung\setup-pc2.ps1`

Die Adresse des Wächters ermittelt die Heilung selbst, über die Schnittstelle mit der Standardroute. Abweichend lässt sie sich mit `-WaechterHost` setzen.

**Rückweg:** `Unregister-ScheduledTask -TaskName 'Homi Heilung' -Confirm:$false`. Die Homi-Dienste bleiben davon unberührt.

## Test

`powershell -ExecutionPolicy Bypass -File test-heilung.ps1` prüft auf dem Entwicklungsrechner Ausfall, Grenze, Pause, Wiederanlauf und die Einzelinstanz. Der Test nutzt nur Probelauf und falsche Dienste auf freien Ports und fasst keine Aufgabe an.
