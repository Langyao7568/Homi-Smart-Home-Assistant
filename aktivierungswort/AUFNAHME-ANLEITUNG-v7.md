# „Hey Homi“ v7: Aufnahmen – so geht's

**Wozu:** Homi soll euch beide zuverlässiger hören, ohne öfter grundlos aufzuwachen.
**Wer:** Sprecher A und Sprecher B. Dateinamen beginnen mit `a_` bzw. `b_`, nie mit echten Namen.
**Wo:** im Büro, am Büro-Tablet. Das Tablet bleibt an seinem normalen Platz und wird nicht in die Hand genommen.
**Wie lange:** Tag 1 etwa 15 Minuten pro Person, Tag 2 etwa 8 Minuten pro Person. Dazu 1–2 Stunden Hintergrund, die nebenbei laufen.

---

## Material

| Was | Wofür |
|---|---|
| Büro-Tablet an seinem Platz, Akku > 50 % oder am Ladekabel | nimmt alles auf, mit dem Mikrofon, das Homi später benutzt |
| App **Rekorder** auf dem Tablet (vorinstalliert, oft im Ordner „Tools“) | Aufnahme |
| diese Anleitung auf dem Handy | Ablauf und Sätze ablesen |
| USB-C-Kabel zu PC 1 | Dateien übertragen, ohne Cloud |
| optional: Zettel und Stift | Strichliste, Uhrzeiten von Versprechern |

Nicht nötig: Handy-Aufnahmen oder WhatsApp. Die klingen anders als das Tablet-Mikrofon.

---

## Schritt 1: Tablet vorbereiten (2 Minuten)

1. **Homis Weckwort aus:** Homis Gesicht 3 Sekunden gedrückt halten, dann öffnen sich die Einstellungen. Dort **Weckwort ausschalten**. Sonst belegt Homi das Mikrofon und springt bei jedem Ruf an.
2. **Rekorder einstellen:** Rekorder öffnen, dann Einstellungen:
   - Modus **Standard/Normal**, nicht „Interview“ oder „Besprechung“
   - Qualität **hoch**
   - Rauschunterdrückung **aus**, falls vorhanden
3. **Probe:** 5 Sekunden aufnehmen und dabei „Hey Homi“ sagen, dann abspielen. Ist nichts zu hören, aufhören und Claude Bescheid sagen.
4. Fenster zu, damit kein Straßenlärm stört. Der PC darf laufen, das Lüftergeräusch ist sogar gut.

---

## Schritt 2: Die drei Plätze

```
   [Tablet]
      |
   0,5 m  ← Platz N: direkt am Schreibtisch, normal sitzen
      |
   2 m    ← Platz M: Raummitte, stehend
      |
   4 m    ← Platz W: an der Tür oder in der hintersten Ecke
```

Ein Platz ist ein grober Abstand, keine exakte Messung. Wichtig ist nur, dass N, M und W deutlich verschieden sind.

---

## Schritt 3: Tag 1, Aufnahmen fürs Training

Immer **eine Person, eine Aufnahme, ein Platz**. Aufnahme starten, sprechen, Aufnahme stoppen und gleich umbenennen. Umbenennen geht in der Rekorder-Liste: Datei lange drücken und „Umbenennen“ wählen.

**So rufen:** „Hey Homi“, danach **3 Sekunden Pause**, dann der nächste Ruf. Bitte abwechseln: normal, leise, schnell, müde, gelangweilt, einmal vom Tablet weggedreht, einmal nebenbei, während du etwas anderes tust.

| Nr. | Platz | Was | Anzahl | Dateiname A / B |
|---|---|---|---|---|
| 1 | N | nur „Hey Homi“ | 20× | `a_t1_nah` / `b_t1_nah` |
| 2 | M | nur „Hey Homi“ | 20× | `a_t1_mittel` / `b_t1_mittel` |
| 3 | W | nur „Hey Homi“, auch leise | 20× | `a_t1_weit` / `b_t1_weit` |
| 4 | M | „Hey Homi“ **mit Befehl ohne Pause**, Sätze siehe unten | 10× | `a_t1_befehl` / `b_t1_befehl` |
| 5 | M | nur „Hey Homi“, **Spiel- oder Fernsehton läuft** normal laut | 20× | `a_t1_stoer` / `b_t1_stoer` |

**Sätze für Nr. 4** (der Reihe nach, einfach ablesen):
1. Hey Homi, mach das Licht an.
2. Hey Homi, wie spät ist es?
3. Hey Homi, mach die Musik leiser.
4. Hey Homi, wie wird das Wetter morgen?
5. Hey Homi, schalte das Büro aus.
6. Hey Homi, ist die Haustür zu?
7. Hey Homi, starte Saugi.
8. Hey Homi, mach es wärmer.
9. Hey Homi, gute Nacht.
10. Hey Homi, was steht heute an?

Pro Person ergibt das 5 Dateien, zusammen 10.

---

## Schritt 4: Tag 2, Aufnahmen für die Prüfung

An einem **anderen Tag**, gern zu einer anderen Tageszeit. Ablauf wie Tag 1, aber je **10 Rufe**:

| Nr. | Platz | Was | Dateiname A / B |
|---|---|---|---|
| 1 | N | nur „Hey Homi“ | `a_t2_nah` / `b_t2_nah` |
| 2 | M | nur „Hey Homi“ | `a_t2_mittel` / `b_t2_mittel` |
| 3 | W | nur „Hey Homi“ | `a_t2_weit` / `b_t2_weit` |
| 4 | M | mit Spiel- oder Fernsehton | `a_t2_stoer` / `b_t2_stoer` |

Diese Dateien bekommt das Training **nie** zu sehen. Nur damit lässt sich ehrlich prüfen, ob v7 euch besser hört als v6.

---

## Schritt 5: Hintergrund ohne „Hey Homi“ (läuft nebenbei)

Das Tablet bleibt am Platz, Homis Weckwort bleibt aus, der Rekorder läuft. Ihr macht einfach euren normalen Abend.

| Was | Dauer | Dateiname |
|---|---|---|
| normaler Abend: spielen, reden, Musik | 30–60 Min. | `neg_abend` |
| Fernsehen oder Video in normaler Lautstärke | 30–60 Min. | `neg_tv` |

- **Niemand sagt „Hey Homi“.** Rutscht es doch heraus, die Uhrzeit notieren und Claude sagen.
- Voice-Chat mit anderen bitte nur, wenn die anderen einverstanden sind, sonst in der Zeit pausieren.
- **Besonders wertvoll:** genau die Situation, in der Homi zuletzt grundlos aufgewacht ist, wie am Abend des 17.12. Wenn möglich, dasselbe Spiel oder dieselbe Sendung nehmen.
- Weitere Hintergründe sind willkommen, Name immer `neg_…`.

---

## Schritt 6: Fertig machen

1. **Homis Weckwort wieder einschalten:** Gesicht 3 Sekunden drücken, dann Weckwort an. **Nicht vergessen.**
2. Tablet per USB-C an **PC 1** anstecken. Am Tablet die Meldung „USB verwenden für …“ antippen und **Dateiübertragung** wählen.
3. Am PC im Explorer: **Dieser PC → Tablet → Interner Speicher → Sounds** (oder **Recordings**). Wenn du den Ordner nicht findest: in der Rekorder-App bei einer Datei „Details“ öffnen, dort steht er.
4. Alle `a_…`-, `b_…`- und `neg_…`-Dateien kopieren nach:
   **`F:\EZ Tech & Solutions\homi\aktivierungswort\aufnahmen\v7\`**
5. Claude Bescheid sagen. Tag 1 und Tag 2 dürfen auch getrennt kommen.

Die Aufnahmen bleiben lokal auf PC 1. Der Ordner ist vom öffentlichen Git-Repo ausgeschlossen.

---

## Was danach passiert (macht Claude)

1. Die Rufe werden automatisch geschnitten und geprüft, ob die Zahl der Rufe zur Tabelle passt.
2. Codex trainiert v7 auf PC 1 nach dem v6-Rezept, dazu kommen eure Tag-1-Rufe und die Hintergründe.
3. Gemessen wird v7 gegen v6, bei „Normal“ (0,97) und „Niedrig“ (0,99):
   - Wie viele eurer Tag-2-Rufe werden erkannt?
   - Wie oft löst er pro Stunde Hintergrund aus?
4. Du bekommst die Zahlen und entscheidest, ob v7 aufs Tablet kommt.

## Spickzettel (für unterwegs)

- Weckwort aus → Rekorder: normal, hoch, ohne Rauschfilter → Probe
- Tag 1 pro Person: N 20, M 20, W 20, Befehl 10, Störung 20
- Tag 2 pro Person: N 10, M 10, W 10, Störung 10
- Hintergrund: `neg_abend`, `neg_tv`, je 30–60 Min., kein „Hey Homi“
- Weckwort wieder an → USB → `aktivierungswort\aufnahmen\v7\`
