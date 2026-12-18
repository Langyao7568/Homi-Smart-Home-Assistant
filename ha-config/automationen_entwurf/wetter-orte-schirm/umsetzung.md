# Umsetzung (Codex)

## Ortsauswahl

Im lokalen Chromium mit Touch-Emulation war A gewählt. Ein Tipp auf B löste den Aufruf für B aus. Vor der simulierten Rückmeldung hatten in drei von drei Durchläufen **A und B denselben Akzentrahmen**. Nur A hatte `data-pressed`. Nach Abschalten des Hover-Rahmens blieb nur A umrandet. Erst der gemeldete Zustand B verschob die Markierung. Damit sind sowohl der hängen gebliebene Hover-Stil als auch die verzögerte Auswahl bestätigt.

Ein zweiter Fehler ließ sich mit den gespeicherten Einträgen „A“ und „a“ auslösen. Beide waren tatsächlich gedrückt. Der Verlauf wird jetzt vor der Begrenzung auf vier Orte bereinigt. Groß- und Kleinschreibung, Unicode-Normalisierung sowie äußere und mehrfache Leerzeichen werden beim Vergleich berücksichtigt. `unknown`, `unavailable` und ein leeres Feld führen zu „Zuhause“. Ein gleichzeitiger Zweifingertipp erzeugte im Testbrowser keinen Klick und ließ die Auswahl unverändert.

In `ha-config/gen_homi_orbit.py` bestimmt der letzte Tipp sofort die Akzentfläche und `aria-pressed`. Schrift und × verwenden die Abzeichenfarbe. Nur bei feinem Zeiger mit Hover gibt es einen dezenten Rahmen. In der Wiederholungsprobe war unmittelbar nach dem Tipp ausschließlich B markiert. Auch bei B → C → B blieb B während der drei nachgereichten Zustände markiert.

Die Karte verfolgt offene Tipps in ihrer Reihenfolge. Ein anderer, unerwarteter Wert aus Home Assistant übernimmt sofort. Scheitert der letzte Aufruf oder bleibt die Bestätigung drei Sekunden lang aus, gilt wieder der aktuelle Zustand aus Home Assistant. Das gilt auch beim Löschen des aktiven Orts. Die Wetterdaten folgen weiterhin dem bestätigten Ort. Enter, ×, „Zuhause“ und das Abfangen der Touch- und Mausereignisse bleiben erhalten.

## Figur und Zubehör

Beide Figuren nutzen dieselbe Schirmzeichnung innerhalb der bewegten Körpergruppe. Die verlängerte Antenne trägt das Schirmdach mittig über dem Haus. Seitlicher Stock, Haken und Hand sind entfernt. Bei Regen ersetzt die Schirmspitze die Antennenkugel und zeigt gegebenenfalls das Licht an. Funkwellen und der zweite Bommel am Sternendach sind dann ausgeblendet. Mütze und Schal bleiben sichtbar.

Weitere Hände gab es am Popcornbecher und über der Tastatur. Der Becher sitzt jetzt direkt vor dem unteren Gehäuserand, die Tastatur an der Unterkante. Popcorn und Tasten bewegen sich weiter. Bei Brillen, Kopfbedeckungen, Schlafmaske, Schal, Handtuch, Werkzeug, Headset, Eis am Stiel und den übrigen Effekten fanden sich keine weiteren Arme, Hände oder Finger.

Die kleine Figur bekommt nur mit Schirm einen größeren quadratischen SVG-Ausschnitt. In kalten Regenszenen steht Homi etwas höher, damit der Schal beim Zusammenzucken im Kreis bleibt. Die bestehenden Auslöser in Übersicht, Raumseiten und Gesicht sind unverändert. Das große Gesicht hat eine eigene Zeichnung ohne Schirm.

## Prüfung

- Generator mit lokalem Bestandsabbild und isolierten Ausgabepfaden ausgeführt. Vorher und nachher **34 Ansichten**. Die gespeicherten Dashboard-Dateien und die HTML-Vorschau im Repo blieben unverändert.
- Neue Tests in `tests/werkzeuge/test_orbit_generator.py` prüfen das erzeugte JavaScript mit Node.js, die Hover-Regeln sowie Schirm und Zubehör. Vor der Korrektur zeigten sie zwei gedrückte Einträge, die fehlende Hover-Abfrage und die Hand. Eine zusätzliche Probe deckte den zwischenzeitlichen Rücksprung bei B → C → B auf.
- `python -m unittest discover -s tests/werkzeuge -p "test_*.py"` ergab `Ran 39 tests` und `OK`. Der erste Lauf ohne die lokalen Testpakete endete mit `ModuleNotFoundError: No module named 'pytest'` und `FAILED (errors=9)`. Für die Wiederholung wurden die vorhandenen Pakete aus dem lokalen uv-Cache über `PYTHONPATH` eingebunden.
- Zusätzlich lief pytest für `tests/werkzeuge` mit **171 bestandenen Tests und 31 bestandenen Untertests**. Nach `PermissionError: [WinError 5] Zugriff verweigert` beim Anlegen der temporären Testverzeichnisse (`71 passed, 100 errors`) wurde ein eigener temporärer Ordner verwendet. Zwei Warnungen betreffen eine bestehende veraltete WLAN-Regel.
- `python werkzeuge/pruefe_oeffentlich.py` meldete „Keine Befunde“.
- Zehn lokale PNGs liegen in `ha-config/lokal/wetter-orte-schirm/`. Für `rainy`, `pouring`, `lightning-rainy`, `hail` und `schirm` gibt es je eine helle und eine dunkle Probe. Die kleine Figur ist jeweils pur, mit Mütze und Schal sowie mit Sternendach und Licht zu sehen. Bei 101 Stichproben über die Bewegungen blieben Schirm und Schal in den geprüften Bildgrenzen.

## Grenzen und Rückweg

Chromium führte die generierten Vorlagen mit lokal nachgebildeten Kartenfunktionen und Zustandsmeldungen aus. Ein echter Wechsel zwischen zwei Tablets wurde nicht geprüft. Meldet das zweite Tablet genau einen noch offenen früheren Tipp, lässt sich dieser Wert allein anhand des Orts nicht von einer Zwischenbestätigung unterscheiden. Die lokale Auswahl ist auf drei Sekunden ab dem letzten Tipp begrenzt.

Home Assistant und Tablets wurden nicht verändert. Es gab keinen Commit. Für den Rückweg genügen die vorherigen Fassungen von Generator und Testdatei aus dem unveränderten Git-Stand.
