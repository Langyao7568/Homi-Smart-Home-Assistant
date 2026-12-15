# Auftrag Optik, Paket B: Detailseiten, Einkaufsliste, Schieberegler, Raumseiten

Der Auftraggeber hat acht Optik-Vorschläge freigegeben. Die Entwürfe stehen als Attrappen in `ha-config/proben/optik-vorschlaege.html` (Abschnitte 2, 4, 5 gehören zu diesem Paket). Paket A (Wecker/Timer, Wetter-Suchfeld, Gesicht) ist bereits umgesetzt und live – darauf aufbauen, nichts davon zurücknehmen. Die Attrappen zeigen die Richtung; maßgeblich ist, dass es im echten Dashboard stimmig aussieht.

## Bereich
- Nur `ha-config/gen_homi_orbit.py`; bei Bedarf Tests in `tests/werkzeuge/test_orbit_generator.py`.
- Keine Änderung an Logik: Entitäten, Dienste, `tap_action`, `triggers_update`, JS-Zustandslogik bleiben. Nur Aussehen und Anordnung.
- Home Assistant nicht anfassen, nichts einspielen, nichts committen. Repo ist öffentlich.
- Zielgerät: Wandtablet quer, 1280×800 CSS-Pixel. Hochformat kommt in Paket C; hier nichts verschlechtern (vorhandene `@container`-Regeln beibehalten).

## 2. Detailseiten (`detail_screen`, `detail_sheet`) und Einkaufsliste (`einkauf_view`)
Ist: Das Blatt rechts beginnt oben, die Figur links sitzt mittig; bei kurzen Blättern (z. B. nur eine Schalterzeile) bleibt über die Hälfte der Seite leer und Blatt und Figur stehen auf verschiedenen Höhen. Die Zurück-Pille wandert je nach Blatthöhe.
Soll:
- Zurück-Pille immer an derselben Stelle oben links (fester Abstand zum Rand), unabhängig von der Blatthöhe.
- Figur und Blatt vertikal auf einer gemeinsamen Mittelachse; ein hohes Blatt (Drucker mit Kamerabild) darf die ganze Höhe nutzen und scrollt bei Bedarf innerhalb der Seite, ohne unter die Zurück-Pille zu geraten.
- Gilt für alle Seiten, die `detail_screen` nutzen (Geräte, Wetter, Einkauf, Wecker, Timer).
- Einkaufsliste: Das Blatt bekommt eine Mindesthöhe von etwa 70 % der Seitenhöhe; die Liste füllt den Platz und scrollt innerhalb des Blatts, wenn sie länger wird. Eingabefeld „Eintrag hinzufügen“ als deutliches Feld (Fläche `var(--o-soft)`, mindestens 52 px hoch, abgerundet), Plus-Knopf rechts gut treffbar (mindestens 48 px). Einträge linksbündig direkt neben dem Kästchen (heute steht der Text mittig, weit weg vom Kästchen – Ursache im Frontend-Quelltext Stand 20261125.5 nachsehen: `hui-todo-list-card.ts`, `ha-list-item-option`/`ha-row-item.ts`; vermutlich `text-align` aus der umgebenden button-card geerbt). Zeilenhöhe mindestens 52 px, Schrift 18 px. Erledigte Einträge durchgestrichen in `var(--o-muted)`.
- Die Farbzuordnung aus Issue 67 (`ORBIT_INPUT_STYLE`, Variablen auf `ha-card`) bleibt erhalten.

## 4. Schieberegler auf den Geräteseiten (`tile`-Karte mit Schieberegler-Feature, siehe `"type": "tile"` und die Beschriftungskarte darüber)
Ist: Bei ausgeschaltetem Gerät ist der Regler eine leere helle Fläche ohne Griff; die Beschriftung („Helligkeit“, „Lautstärke“, „Stärke“ …) steht mittig, weit weg vom Symbol; der aktuelle Wert fehlt.
Soll:
- Kopfzeile je Regler: Symbol und Name linksbündig nebeneinander, rechts der aktuelle Wert (z. B. „60 %“, bei ausgeschaltetem Gerät „aus“). Den Wert aus dem passenden Attribut der Entität lesen (Helligkeit, Lautstärke, Lüfterstufe, Ziel-Feuchte, Farbtemperatur in Kelvin – je nachdem, was der Regler steuert); wo kein sinnvoller Wert verfügbar ist, die rechte Seite leer lassen.
- Der Regler ist auch bei 0/aus als Regler erkennbar: sichtbarer Rand `var(--o-line)` um die Spur und – soweit das Frontend es zulässt – ein sichtbarer Griff. Bitte in `ha-control-slider.ts` (Stand 20261125.5) nachsehen, welche Variablen/Teile es dafür gibt; nicht raten. Wenn ein Griff bei „aus“ nicht sauber möglich ist, reicht Rand + gedämpfte Spur; im Bericht nennen.
- Höhe des Reglers mindestens 48 px (ist vermutlich schon so – prüfen).

## 5. Raumseiten (`room_view`)
Ist: Links über dem Raumnamen eine winzige Statuszeile („1 Gerät an · 23,2 °C · 44 % Luftfeuchte“), rechts zwei kleine Karten (Sprechblase mit Figur, Knopf „Raum an/aus“). Beide Spalten wirken neben dem großen Ring verloren.
Soll:
- Links: Zurück-Pille, Raumname groß wie bisher, darunter die Statusangaben als einzelne Plättchen (Pillen mit `var(--o-soft)`, Schrift 15–16 px, umbrechend), statt der winzigen Zeile über dem Namen. Die Angaben selbst und ihre Logik bleiben gleich.
- Rechts: Sprechblase mit 16 px Schrift; der Knopf „Raum an/aus“ mindestens 56 px hoch, volle Spaltenbreite; im Zustand „Raum aus“ (es läuft etwas) gefüllt in `var(--o-accent)` mit Text `var(--o-badge)`, im Zustand „Raum an“ als ruhige Fläche wie bisher.
- Der Ring in der Mitte bleibt unverändert.

## Fertig, wenn
- `python ha-config/gen_homi_orbit.py` läuft; 34 Ansichten.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` grün.
- `python werkzeuge/pruefe_oeffentlich.py`: „Keine Befunde“.
- Bericht in `ha-config/automationen_entwurf/optik/umsetzung-b.md` („Umsetzung (Codex)“): was geändert, Fundstellen im Frontend, was nicht ging, bekannte Grenzen.
- Keine Hilfs- oder Sicherungsordner mit kompletten Dashboard-Kopien im Repo hinterlassen (falls du lokale Proben brauchst: unter `ha-config/automationen_entwurf/optik/lokal/`, das ist nicht versioniert).
