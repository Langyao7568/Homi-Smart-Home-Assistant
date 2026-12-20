# Homi-Box Prototyp: Zwischenbericht

Stand 20.12.2026. Ziel ist die erste Homi-Box in der Stufe Basis, also ohne Grafikkarte, Test im Januar 2027. Bis zum Kauf der Hardware läuft alles auf einem Betriebsrechner mit Grafikkarte. Was die Box allein mit dem Prozessor schafft, wurde auf einem zweiten Rechner nur mit der CPU gemessen.

## Abnahmegrenzwerte

| Grenzwert | Ziel | Stand | Bewertung |
|---|---|---|---|
| Dauerbetrieb | 48 h ohne Eingriff | Generalprobe steht noch aus | offen |
| Fehlstarts „Hey Homi“ | höchstens 1 pro Tag | Weckwort v7 läuft, die 48-h-Messung endet am 21.12. | offen |
| Wiederanlauf nach Absturz | höchstens 2 min | Heilung: Zuhören war nach 50 s wieder da (#71). Ein stilles Hängen des Weckworts in der App ist noch nicht abgedeckt (#79). | teilweise |
| Erster Ton nach einem Gerätebefehl | höchstens 2,5 s | Lokal in HA erkannt: unter 1 s für die Erkennung, dazu die Stimme. Über die KI: 6–9 s auf dem Mini-PC. | nur lokal erfüllt |
| Speicher aller Homi-Dienste | höchstens 24 GB | etwa 19 GB mit qwen06, mit Home Assistant auf der Box 22–23 GB (#72) | erfüllt (hochgerechnet) |

## Was seit dem 18.12. erreicht wurde

- **Selbstheilung (#71):** Ein Wächter startet ausgefallene Dienste binnen 2 min neu. Er arbeitet mit einer Neustartgrenze, einer Pause während Messungen und einem Protokoll.
- **Speicher (#72):** Der Prompt-Cache der KI ist auf 2 GB begrenzt. Der KI-Prozess belegt damit 8 statt 14,5 GB, Tempo und Qualität bleiben gleich.
- **Cache und Ruhemodus (#73):** Die Ruhemodus-Zeile steht jetzt am Ende des Prompts. Damit bricht der Cache um 0 und 6 Uhr nicht mehr, sonst hätte die Box danach 2–4 min für die erste Antwort gebraucht. Die Prüfung im Betrieb steht noch aus.
- **KI nur auf der CPU (#78):**
  - gemma4:12b trifft 96,7 % ohne falsche Schaltung, genauso gut wie auf der Grafikkarte.
  - Kleinere Modelle schalten zu oft falsch.
  - Über die KI dauert die erste Antwort auf einem Mini-PC 6–9 s. Bei freien Fragen steht der erste Satz nach 3–4 s.
- **Mehr Befehle ohne KI (#76):** Der Anteil lokal erkannter Gerätebefehle steigt von 40 % auf erwartet 60 %, bei Statusfragen von 58 % auf 79 %. Neu sind Szenen per Satz, Wetter, „Ist das Licht hier an?“ und Einträge in die Einkaufsliste.
- **„Zu dunkel hier“:** Homi versteht „hier“ als den Raum des zuhörenden Tablets.
- **Tablet-App:**
  - 0.4.9 (#74) erkennt ein blockiertes Mikrofon.
  - 0.4.10 (#75) bringt eine neue Techniker-Seite, zuverlässiges Bestätigen und eine Techniker-PIN; die erste PIN bestätigt Home Assistant.
  - Beides ist gebaut, aber noch nicht installiert.
- **Weckwort:** v7 ist auf dem Bürotablet. Trefferquote 88 % ohne Hintergrund und 89 % mit Geräuschkulisse; v6 lag bei 25 % und 50 %.

## Offene Risiken

1. **Gerätebefehle über die KI sind zu langsam.** Etwa 40 % der Gerätebefehle landen heute noch bei der KI. Auf der Box dauern sie 6–9 s.
2. **Die Stimme qwen06 ist auf der CPU zu langsam.** Der erste Ton kommt nach 1,1–1,9 s, und die Wiedergabe stockt. qwen06 bleibt trotzdem, weil sie besser klingt als Piper. Die Beschleunigung wird gemessen (#77).
3. **Die Weckwort-Erkennung hängt in der App manchmal still.** Danach hilft nur ein Neustart der App (#79).
4. **Der Betriebsrechner hat kaum freien Speicher.** Das kann die Generalprobe verfälschen.
5. **Ab und zu wird falsch gehört**, etwa „Führerlicht“ statt „Bürolicht“. Mit „random“ als Farbe schickt die KI außerdem ungültige Werte (#80).

## Annahme zur Hardware (noch nicht gekauft)

- Mini-PC mit 8 Kernen der Klasse Ryzen 8845HS / HX 370
- DDR5-5600 mit 32 GB
- keine Grafikkarte

Gekauft wird erst nach der Generalprobe und der Messung zur Stimme.

## Entscheidungen vom 20.12.

| Frage | Entscheidung | Issue |
|---|---|---|
| Gerätebefehle über die KI sind zu langsam | Box mit starker integrierter Grafik oder NPU prüfen | #81 |
| Generalprobe | nach dem Tablet-Update vom 21.12. | #83 |
| Hardwarekauf | erst nach der Generalprobe | – |
| Weitere Funktionen | Weckwort zuverlässiger, Hörfehler reduzieren, Wecker am Tablet, Einkaufsliste | #79, #82, #61, #67, #68 |

## Nächste Schritte

| Wann | Was |
|---|---|
| Nacht zum 21.12. | Messung qwen06 auf der CPU (#77) |
| 21.12. morgens | Prüfen, ob der Cache nach dem Ruhemodus-Wechsel hält (#73) |
| 21.12. ab 17:30 | Auswerten der v7-Messung; App 0.4.11 und HA-Integration 0.5.1 einspielen (#74, #75, #79) |
| danach | Generalprobe: 48 h mit allen Grenzwerten |
| danach | Hardware-Entscheidung |
