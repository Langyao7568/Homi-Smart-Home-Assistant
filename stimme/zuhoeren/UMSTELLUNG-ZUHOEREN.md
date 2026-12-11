# Umstellplan Stufe 2: Homi-Zuhören auf PC 2 (NICHT ohne Freigabe ausführen)

**Ziel:** Die Pipeline „Homi“ nutzt für die Spracherkennung den neuen Dienst auf dem Host von PC 2 (Whisper turbo auf der 7900 XT) statt des Whisper-Add-ons in der HA-VM. Das Add-on bleibt installiert und läuft weiter als Rückfall.

**Erwartung:** Die Spracherkennung dauert ca. 0,4 s statt ca. 4 s, also etwa 3,5 s weniger pro Befehl. Die Erkennungsqualität bleibt gleich (Messung auf PC 1, siehe `LIESMICH.md` und `../zuhoeren-messung.md`).

## Was geändert wird
| # | Wo | Änderung | Wer |
|---|---|---|---|
| 1 | PC 2 `C:\Homi\zuhoeren\` (neu) | Kopieren: `dienst\` (dieser Ordner), `modelle\whisper-large-v3-turbo` und `modelle\faster-whisper-large-v3-turbo` (zusammen 3,1 GB, von PC 1 per scp) | Claude per ssh |
| 2 | PC 2 | Mit `setup-pc2.ps1 -NurVenv` ein eigenes venv anlegen (torch-ROCm 7.2.1 und transformers 4.57.3 wie beim Stimmdienst, dazu faster-whisper und wyoming) und den Selbsttest laufen lassen. Ändert nichts am Stimmdienst. | Claude per ssh |
| 3 | PC 2 | Probelauf von Hand auf Port 10300, ohne HA: Aufwärmen, Log und Grafikspeicher prüfen. Ollama muss geladen bleiben (gemma4 ca. 9,5 GB + Whisper ca. 2 GB von 20 GB). | Claude per ssh |
| 4 | PC 2 | `setup-pc2.ps1` vollständig: Aufgabe „Homi Zuhoeren“ (bei Anmeldung, versteckt, 3 Neustarts) und Firewall-Regel TCP 10300 nur von HA-ADRESSE (HA) und PC1-ADRESSE (PC 1). **Die Firewall braucht Admin-Rechte.** Per ssh als marie geht das, wenn die ssh-Sitzung erhöht ist (so wurde die Regel des Stimmdienstes angelegt). Sonst führt der Nutzer das Skript einmal als Administrator aus. | Claude, ggf. Nutzer |
| 5 | PC 1 → PC 2 | Lauf über die 192 Testdateien per Wyoming (`messe_wyoming.py … PC2-ADRESSE 10300`). Die Werte müssen zur Tabelle von PC 1 passen; die 7900 XT ist ca. 15–20 % langsamer. | Claude |
| 6 | HA | Integration **Wyoming Protocol** hinzufügen: Host `PC2-ADRESSE`, Port `10300`. Es entsteht eine neue STT-Entität (Name aus Describe: „homi-zuhoeren“). | HA-Sitzung |
| 7 | HA | Pipeline „Homi“: Spracherkennung vom Add-on (faster-whisper) auf die neue Entität umstellen, Sprache Deutsch. Sonst nichts an der Pipeline ändern. Vorher die Pipeline-Einstellungen sichern. | HA-Sitzung |

**Nicht geändert:** Stimmdienst (Port 10210), Ollama, Automationen, Whisper-Add-on (bleibt an), Tablet-Einstellungen.

## Messung vorher/nachher (Satzende bis Antwort)
- **Gerätetest ohne Mikrofon:** wie in der Antwortzeit-Analyse vom 8.12.
  - Je 3 Läufe pro Satz über die Pipeline „Homi“ mit echten Audiodateien, in Echtzeit gestreamt wie vom Tablet. Nichts wird abgespielt.
  - Sätze: die beiden Hedda-Fragen, dazu „Homi, wie spät ist es?“, „Stell die Heizung im Bad auf 21 Grad.“ und „Mach das Bürolicht blau.“.
  - Aus den Pipeline-Ereignissen gemessen: `stt-vad-end`/Audioende → `stt-end` (Spracherkennung) und Audioende → `tts-start` (Satzende bis Antwortbeginn).
  - Einmal vorher (Add-on), einmal nachher (neuer Dienst).
- **Echter Test am Büro-Tablet (Nutzer):** dieselben 5 Befehle vorher und nachher sprechen.
  - Danach aus dem Pipeline-Debug (Einstellungen → Sprachassistenten → Homi → Debug) die STT-Dauer und die Zeit bis zur Antwort ablesen.
  - Zusätzlich gefühlt bewerten, ob Homi richtig verstanden hat. Das sind gleichzeitig die echten Mikrofonaufnahmen, die in der Messung gefehlt haben.
- **Ziel nachher:** STT unter 1 s, kein Befehl schlechter verstanden als vorher.

## Rückweg (unter 1 Minute)
1. HA: In der Pipeline „Homi“ die Spracherkennung zurück auf das Whisper-Add-on stellen. Das Add-on läuft weiter.
2. PC 2: `Stop-ScheduledTask 'Homi Zuhoeren'; Disable-ScheduledTask 'Homi Zuhoeren'`.
3. Ganz zurück: Aufgabe und Firewall-Regel „Homi Zuhoeren“ löschen, `C:\Homi\zuhoeren` löschen, Wyoming-Integration in HA entfernen.

## Risiken und Absicherung
| Risiko | Absicherung |
|---|---|
| ROCm-Hänger unter Windows (beim Training einmal gesehen) | Zeitlimit 5 s je Anfrage. Der GPU-Prozess wird beendet und neu gestartet, die Anfrage rechnet die CPU (ca. 3–6 s einmalig). Die Selbstprüfung alle 10 min findet Hänger auch im Leerlauf. |
| Treiber hängt so, dass sich der Prozess nicht beenden lässt | Der Dienst bleibt auf der CPU, das steht im Log. Behebung durch Neustart von PC 2. |
| Grafikspeicher: Ollama und Whisper gemeinsam | gemma4 ca. 9,5 GB + Whisper ca. 2 GB, das passt in 20 GB. Beide laufen nacheinander (erst Zuhören, dann KI). |
| Neustart von PC 2 | Die Aufgabe startet bei der Anmeldung, wie „Homi Stimme“. Solange der Dienst nicht läuft, meldet HA die Wyoming-Entität als nicht verfügbar; dann im Rückweg Schritt 1 auf das Add-on stellen. |
| Erster Befehl nach dem Start | Wird beim Start aufgewärmt (3 Durchläufe). Laden plus Aufwärmen dauert ca. 30–60 s. |
| Halluzinationen bei Stille | Die VAD-Prüfung vor Whisper und der Schutz (siehe LIESMICH) liefern einen leeren Text statt „Homi, Saugi …“. |

## Was der Nutzer tun muss
- Stufe 2 freigeben.
- Falls die ssh-Sitzung nicht erhöht ist: `setup-pc2.ps1` einmal als Administrator auf PC 2 ausführen (wegen der Firewall).
- Vorher und nachher am Büro-Tablet die 5 Testbefehle sprechen.
