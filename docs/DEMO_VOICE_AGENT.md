# Homi als Voice Agent – Vorführung im Vorstellungsgespräch

Stand: 14.12.2026. Ziel: In 5 Minuten per Videocall zeigen, wie eine Sprachkette mit KI-Agent, Werkzeugen und Schutzschicht gebaut ist – an Homi (Smart Home) und an einem Beispiel-Telefonassistenten für eine erfundene Arztpraxis.

Ehrlichkeitsregel für das Gespräch: Nur Zahlen nennen, die hier als gemessen stehen. Was ungeprüft ist, steht als ungeprüft da.

---

## 1. Was die Sprachkette heute kann (Bestandsaufnahme)

| Stufe | Baustein | Stand | Beleg |
|---|---|---|---|
| Aktivierungswort | „Hey Homi“, selbst trainiert, läuft auf dem Wand-Tablet | läuft; erkennt etwa 9 von 10 Rufen, schlägt im Schnitt etwa alle 5 Stunden grundlos an | `aktivierungswort/` (Abnahme v5/v6) |
| Spracherkennung | Whisper large-v3-turbo auf der Grafikkarte, eigener Wyoming-Dienst mit Schutz gegen erfundene Sätze und CPU-Rückfall | läuft; Median 0,23 s pro Befehl (synthetische Stimmen, PC 1) | `stimme/zuhoeren/LIESMICH.md` |
| Sprachmodell / Agent | Ollama `gemma4:12b` mit Home-Assistant-Werkzeugen (Schalten, Abfragen, Skripte wie Wettervorhersage) | läuft; einfache Befehle erledigt Home Assistant lokal ohne KI | Testläufe 14.12. (unten) |
| Wächter | Proxy zwischen Home Assistant und Ollama: verwirft Phantomsätze, sperrt Kameras/Router/Heizung, Massenschaltung, Nachtmodus, „Ja“ ohne Rückfrage, ersetzt erfundene Erfolgsmeldungen | läuft; eigene Tests | `waechter/LIESMICH.md` |
| Sprachausgabe | Eigene Stimme (Qwen3-TTS-Stimmklon, tiefer gestimmt), satzweise gestreamt | läuft; erster Ton nach 0,6–1,7 s je nach Satzlänge | `stimme/dienst/KENNZAHLEN.md` |

### Lücken gegenüber einem echten Telefon-Voice-Agent

| Lücke | Stand bei Homi |
|---|---|
| Mehrstufiger Dialog | Vorhanden über die Gesprächs-ID von Home Assistant; Rückfragen halten das Gespräch offen. Getestet nur mit Fragen, nicht mit Schaltbefehlen. |
| Datum und Wochentage | Schwach: Auf „Und am Wochenende?“ hat Homi am 14.12. Werte von Mittwoch/Donnerstag als Samstag/Sonntag genannt. Im Praxis-Assistenten rechnet deshalb der Code das Datum, nicht das Modell. |
| Unterbrechen (Barge-in) | Fehlt. Homi spricht seinen Satz zu Ende. |
| Antwortzeit | Kette ist schneller geworden (Spracherkennung 4 s → 0,23 s), eine Ende-zu-Ende-Messung vom gesprochenen Satz bis zum ersten Ton steht in Abschnitt 4. |
| Telefonie | Fehlt. Homi hört über Tablet-Mikrofone, nicht über eine Telefonleitung. |
| Fachwissen (RAG) | Homi kennt nur Hauszustände. Der Praxis-Assistent zeigt eine kleine Wissensbasis. |
| Übergabe an Menschen | Fehlt bei Homi; der Praxis-Assistent notiert Rückrufe. |

---

## 2. Aufbau in einfacher Sprache

```
 Mikrofon ──► Aktivierungswort ──► Spracherkennung ──► Agent (Sprachmodell + Werkzeuge) ──► Wächter ──► Stimme ──► Lautsprecher
 (Tablet/PC)   „Hey Homi“           Whisper, lokal       Ollama, lokal                         prüft jede   eigene Stimme,
                                                          Werkzeuge: Home Assistant              Antwort      lokal
                                                          bzw. Wissensbasis + Terminbuch
```

- **Alles läuft lokal.** Sprache und Text verlassen das eigene Netz nicht. Nur Geräte, die selbst Internet brauchen (z. B. Wetter), gehen nach außen.
- **Der Agent handelt über Werkzeuge**, nicht über Text. „Licht an“ ist ein Werkzeugaufruf an Home Assistant, „Termin eintragen“ ein Werkzeugaufruf an das Terminbuch.
- **Der Wächter glaubt dem Modell nicht.** Behauptet das Modell eine Handlung, die kein Werkzeug bestätigt hat, wird die Antwort ersetzt. Dieselbe Idee schützt im Praxis-Assistenten vor erfundenen Buchungen.

---

## 3. Startanleitung

*(wird nach der Umsetzung ergänzt)*

---

## 4. Demo-Drehbuch (5 Minuten)

*(wird mit den tatsächlichen Antworten aus dem Testlauf ergänzt)*

---

## 5. Ton im Videocall

*(wird ergänzt)*

---

## 6. Notfallplan

*(wird ergänzt)*

---

## 7. Übertragung auf einen Telefonassistenten für Kunden

*(wird ergänzt)*
