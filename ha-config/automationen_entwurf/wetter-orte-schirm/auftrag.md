# Auftrag: Wetterseite – nur ein Ort markiert, Homi ohne Hände

Rückmeldung des Auftraggebers: In der Wetteranzeige lassen sich zwei Orte gleichzeitig anklicken. Und: Homi soll keine Hände haben, er soll den Regenschirm also nicht mit einer Hand halten, sondern anders.

## Bereich
- `ha-config/gen_homi_orbit.py` und Tests in `tests/werkzeuge/test_orbit_generator.py`. Auf dem aktuellen Stand aufbauen, nichts zurücknehmen.
- Home Assistant nicht anfassen, nichts einspielen, nichts committen. Repo ist öffentlich: keine Adressen, Namen, Geräte-IDs.
- Andere geänderte oder neue Dateien im Arbeitsbaum gehören anderen Sitzungen, nicht anfassen.

## 1. Ortsauswahl (`WEATHER_SEARCH_JS`, `weather_search`)
Soll: Zu jedem Zeitpunkt ist genau ein Ort als gewählt erkennbar, auch direkt nach dem Antippen und bei schnellem Antippen mehrerer Orte nacheinander. Es gilt der zuletzt angetippte Ort.

Verdacht, bitte zuerst nachstellen und bestätigen oder widerlegen:
- `.weather-chips .chip:hover` setzt denselben Akzentrahmen wie `[data-pressed]`. Auf Touch-Geräten bleibt `:hover` am zuletzt berührten Element hängen; dann wirken zwei Orte gewählt. Hover nur bei echten Zeigegeräten (`@media (hover: hover) and (pointer: fine)`) und optisch klar anders als „gewählt“.
- Die Markierung folgt erst der Rückmeldung von `input_text.wetter_ort`. Bis dahin bleibt der alte Ort markiert. Wenn eine sofortige Markierung nötig ist: Sie muss auf den Zustand aus Home Assistant zurückfallen, falls der Aufruf scheitert oder ausbleibt, und darf einen Ortswechsel vom anderen Tablet nicht verdecken.
- Weitere Ursachen prüfen: gleiche Orte in anderer Schreibweise oder mit Leerzeichen, Zustand `unknown`/`unavailable`, Mehrfinger-Tipp.

Der gewählte Ort soll außerdem deutlicher sein als nur ein Rahmen (z. B. Akzentfläche mit `var(--o-badge)` als Textfarbe, auch für das ×). Löschen (×), „Zuhause“, Enter im Suchfeld und das Abfangen der Touch-Ereignisse (BUG-47, BUG-48) bleiben erhalten.

## 2. Regenschirm ohne Hand
Ist: Auf der Wetterseite zeichnet `wx-grip` eine Hand am Schirmgriff; `WEATHER_MASCOT_UMBRELLA` hat einen seitlichen Stock mit Hakengriff. Die kleine Figur (`MASCOT_ANIM`, Gruppe `umbrella`) hat ebenfalls einen seitlich schwebenden Schirm mit Hakengriff.
Soll:
- Der Schirm wächst aus Homis Antenne: Der Antennenstab ist der Schirmstock, das Dach des Schirms sitzt mittig darüber und überspannt das Hausdach. Kein Hakengriff, keine Hand, kein seitlicher Stock.
- `wx-grip` entfällt vollständig (Zeichnung, CSS, Tests).
- Gleiche Idee bei der kleinen Figur, damit beide zusammenpassen. Antennenkugel, Funkwellen, Lampenschein an der Antenne, Mütze und Schal dürfen sich mit dem Schirm nicht unschön überdecken; bei Regen darf die Antennenkugel als Schirmspitze dienen.
- Nichts wird oben oder seitlich abgeschnitten (viewBox, `overflow`), weder in der Wetterszene noch in Übersicht, Raumseiten und Gesicht. Vorhandene Bewegungen laufen mit dem Körper mit.
- Alle übrigen Zubehörteile der Figur durchsehen. Gezeichnete Hände, Arme oder Finger entfernen und den Gegenstand ohne Hand plausibel anbringen. Im Bericht nennen, was gefunden wurde; Gegenstände ohne Hand unverändert lassen.

## Fertig, wenn
- Generator läuft mit unveränderter Zahl der Ansichten; `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` grün; `python werkzeuge/pruefe_oeffentlich.py` meldet „Keine Befunde“.
- Neue Tests: nur ein Ort gewählt; Hover nicht auf Touch; keine `wx-grip`-Reste.
- Wenn ein lokaler Chromium verfügbar ist: Bildprobe der Wetterszene bei `rainy`, `pouring`, `lightning-rainy`, `hail` und der kleinen Figur mit `schirm`, hell und dunkel, als PNG unter `ha-config/lokal/wetter-orte-schirm/`. Sonst im Bericht sagen, dass sie fehlt.
- Bericht `ha-config/automationen_entwurf/wetter-orte-schirm/umsetzung.md`: bestätigte Ursache mit Nachweis, Änderungen, Grenzen.
