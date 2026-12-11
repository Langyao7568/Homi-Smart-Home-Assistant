# Homi-Stimme: Stand für morgen

**Live auf PC 2 seit 7.12., 23:00:** G3, also der heutige Klon, danach per PSOLA 2,5 Halbtöne tiefer, mit Zahlen-Aussprache und Ton-Start-Webhook. Sicherungen der alten Fassung liegen auf PC 2 als `server.py.vor-tonhoehe` und `start.ps1.vor-tonhoehe`. Committet ist nichts.

## Entscheidung offen: G3 oder R2

Zum Anhören liegen in diesem Ordner jeweils `G3-heute-satzN.wav` und `R2-direkt-satzN.wav` für die Sätze 0 bis 4.

| | G3 heute | R2 direkt geklont |
|---|---|---|
| Verfahren | Klon aus de-1.wav, danach −2,5 HT per PSOLA | Klon aus 6 G3-Sätzen (20 s), ohne Nachbearbeitung |
| Tonhöhe | genau −2,5 HT unter dem alten Klon, in jedem Satz gleich | schwankt: 299 / 483 / 472 / 277 / 359 Hz (G3: 340 / 481 / 489 / 334 / 320) |
| Klangfarbe | wie heute | fast wie G3 (R1 und R3 klingen dumpfer) |
| Zeit bis zum ersten Ton | gleich | gleich |
| Umstellung | keine, läuft schon | nur die Klon-Vorlage auf PC 2 tauschen (ref-R2.wav + Text) |

Meine Empfehlung ist G3 zu behalten, weil es verlässlicher ist. R2 lohnt sich nur, wenn es beim Anhören natürlicher klingt.

## Vorschlag: kürzere Pause vor der Antwort (nicht umgesetzt)

Der erste Ton kommt erst, wenn der ganze erste Satz fertig berechnet ist. Bei einem langen ersten Satz dauert das gemessen etwa 6,7 s.

Idee: Ist der erste Satz länger als etwa 60 Zeichen, teilt `take_sentences` ihn schon am ersten Komma, aber erst nach mindestens 20 Zeichen. Nur der erste Satz einer Antwort wird so geteilt, alle weiteren bleiben ganz. Dann kommt der erste Ton nach etwa 1,5 bis 2 s, und der Rest wird berechnet, während Homi schon spricht.

Risiko: An der Kommastelle kann eine kleine hörbare Naht entstehen, weil Qwen die zwei Teile getrennt erzeugt. Vor dem Einbau also erst Hörproben machen (auf PC 1).

## Weitere offene Punkte

- Sätze unter 12 Zeichen wie „Okay.“ hängt `take_sentences` an den nächsten Satz an. Dadurch kommt „Okay.“ in längeren Antworten nicht sofort. Das könnte man zusammen mit dem Vorschlag oben angehen.
- Fine-Tuning auf die G3-Stimme kommt nur infrage, wenn weder G3 noch R2 reicht. Aufwand: etwa 30 bis 60 Minuten Material, Stunden Training auf PC 1, unklar, ob es mit ROCm läuft.
- Prüfordner auf PC 2 (`C:\Homi\stimme\pruefung`) kann weg.
