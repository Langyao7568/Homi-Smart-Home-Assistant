# Zuhause-Beschreibung

Pro Zuhause gibt es eine private Datei `zuhause/zuhause.toml`. Git ignoriert sie.
[beispiel.toml](beispiel.toml) zeigt ein erfundenes Zuhause.

Die Datei beschreibt Homis Persönlichkeit, Menschen und ihre Rollen, Satelliten
und die Regeln für das Haupt-WLAN, „Alles aus“ und „Raum an/aus“.
Mögliche Rollen sind `erwachsener`, `kind` und `gast`. Ein Gast ist kein Bewohner.
Bis Homi Stimmen erkennt, zählt die Rolle des Satelliten.

Geräte, Gerätenamen, Räume und Etagen kommen aus Home Assistant.
Die Verweise auf Entitäten und Dienste sowie die Werte in `[anschluss]`
verbinden Homi mit den bisherigen Werkzeugen. Zugangsdaten bleiben in der Umgebung.

## Persönlichkeit und Gerätenamen

Unter `[persoenlichkeit]` stehen der Anzeigename `name`, das vollständige
`weckwort` und die `stimme`. Für `gesicht` ist derzeit nur das eingebaute
Maskottchen `"homi"` verfügbar. Es wird auch ohne Angabe verwendet.
`erkennungshinweis` ist ein optionaler, ausgefüllter Satz für die Spracherkennung.
Der Hinweis legt keine Gerätenamen fest.

Das lokale Dashboard zeigt den Registry-Namen der Entität, sonst den effektiven
HA-Namen. Aliase dienen der Sprache. Ein vorangestellter Raumname mit Leerzeichen
entfällt in der Anzeige. Ein Licht mit dem Namen des Raums heißt „Licht“, eine
gleichnamige Lichtgruppe „Alle“. Drucker und Kameraschalter mit technischem
Statuszusatz verwenden den Gerätenamen aus HA, sofern vorhanden. Dafür das
HA-Abbild neu einlesen. Diese Anzeigeregeln ändern nichts in HA.
Die öffentliche Fassung verwendet Platzhalter. Dashboard-Pfade, HA-Labels und
Entitäts-IDs bleiben bei einem Wechsel der Persönlichkeit erhalten.

Der Wächter liest beim Start `HOMI_NAME` und `HOMI_ERKENNUNGSHINWEIS` aus
seiner eigenen Umgebung. Die Werte aus der Beschreibung müssen dort getrennt
gesetzt werden. Ohne diese Angaben gelten weiterhin „Homi“ und der Hinweis
„Ja, Homi. Saugi, Saros, Dyson und Sonos.“ Ein leer gesetzter Hinweis schaltet die
wortbasierte Echo-Prüfung aus.

Für den Entwurf zu #63 erzeugt
`python ha-config/automationen_entwurf/issue-63/gen_automationen.py`
die private Datei `issue-63/lokal/automationen.yaml` mit dem Weckwort.
Eine vorhandene Fassung bleibt erhalten. Vor erneutem Erzeugen die bisherige
Datei im lokalen Ordner umbenennen. Für den Rückweg die vorige Fassung
wieder unter dem ursprünglichen Namen ablegen. Die fünf Entitäten bleiben
Platzhalter. Der Entwurf zu #69 sucht die beiden Pipelines mit dem Namen
des Assistenten und dem Zusatz „Nacht“ für die zweite Pipeline.

## Raumtyp und Reihenfolge

Ein optionaler Abschnitt `[[raeume]]` verweist mit `bereich` auf den Namen oder
die ID eines HA-Bereichs. `typ` legt Symbol, Kostüm, Stimmung und die
raumabhängige Bedienung fest. Der Name auf dem Dashboard kommt weiterhin aus HA.
Die Einträge stehen in der gewünschten Reihenfolge.

```toml
[[raeume]]
bereich = "Koje"
typ = "schlafzimmer"

[[raeume]]
bereich = "galerie_oben"
typ = "sonstiges"
```

Zur Wahl stehen `wohnzimmer`, `schlafzimmer`, `kueche`, `bad`, `werkstatt`,
`technik`, `buero` und `sonstiges`. Weitere Bereiche folgen in der Reihenfolge
des HA-Abbilds. Homi erkennt beispielsweise „Küche“ und „Büro“ am Namen.
Unbekannte Namen bekommen den Typ `sonstiges`. Mehrere Räume desselben Typs
erhalten eigene Pfade. Die Etage bleibt am Bereich im Abbild hinterlegt.

## Auswahl und Erzeugung des Orbit-Dashboards

Das Label `Homi-Dashboard` gehört an jede gewünschte **Entität**, auch bei
Szenen. Der Bereich der Entität hat Vorrang vor dem ihres Geräts. Nur Bereiche
mit mindestens einer markierten Entität erscheinen. `Homi-Favorit` wählt
unabhängig davon die Favoriten. Für einen Bambu-Drucker den Druckstatus
markieren, für einen Dyson die Lüfter-Entität. Die Detailkarten finden die
zugehörigen Sensoren und Knöpfe über das gemeinsame HA-Gerät. Für die
Klimaanzeige im Raumkopf sind keine zusätzlichen Labels erforderlich.

1. `python werkzeuge/ha_bestand.py` liest über WebSocket die Register und
   Zustandsattribute. Dafür werden `websockets`, die lokale HA-Adresse und
   `HA_TOKEN` aus der Umgebung benötigt. Das reduzierte Abbild liegt privat
   unter `zuhause/ha-bestand.json`. Nach Änderungen in HA erneut einlesen.
2. `python ha-config/gen_homi_orbit.py` erzeugt offline die lokale Fassung
   unter `ha-config/lokal/` und die öffentliche Fassung mit Platzhaltern unter
   `ha-config/`. Beide heißen `dashboard-homi-orbit.json`. Nur die lokale
   Fassung enthält die tatsächlichen Verweise.

Für einen Offline-Test in PowerShell einen eigenen Ausgabenamen wählen,
damit die bisherigen Dashboard-Dateien erhalten bleiben.

```powershell
$env:HOMI_HA_BESTAND = "tests/werkzeuge/daten/ha-bestand-beispiel.json"
python ha-config/gen_homi_orbit.py ha-config/backup-dashboard-beispiel.json
Remove-Item Env:HOMI_HA_BESTAND
```

## Einmaliger Label-Umzug und Rückweg

Nur Claude führt den Umzug nach Freigabe aus. Die private
`zuhause/dashboard-umzug.json` enthält je bisherigem Knoten `entity_id`,
`bereich` und `favorit`. Der Generator liest diese Liste nicht.

1. `python werkzeuge/dashboard_label.py --dry-run` liest die Register und
   prüft die Liste. Fehlende Entitäten oder nicht zuordenbare Bereiche
   verhindern die Ausführung.
2. `python werkzeuge/dashboard_label.py --ausfuehren` sichert die bisherigen
   Labels und direkten Bereiche unter `zuhause/sicherung/`. Es ergänzt fehlende
   Labels und ordnet nur Entitäten ohne eigenen oder geerbten Bereich zu.
   Anschließend liest es den Sollstand zurück. Den ausgegebenen Sicherungspfad
   auch bei einem Abbruch aufbewahren.
3. Das HA-Abbild neu einlesen. Vor dem Ersetzen des lokalen Dashboards
   `python werkzeuge/dashboard_vergleich.py zuhause/sicherung/dashboard-vor-etappe-2.json`
   aufrufen. Der Vergleich erzeugt die neue Fassung im Speicher und meldet
   Abweichungen bei Ansichten, Räumen, Geräteknoten und Knöpfen. Bei
   Abweichungen ist der Rückgabecode 1. `--bestand PFAD` wählt ein anderes
   Abbild, `--oeffentlich` vergleicht die Fassung mit Platzhaltern.
4. Für den Rückweg `python werkzeuge/dashboard_label.py --zurueck SICHERUNG`
   mit der **Umzugssicherung** aus Schritt 2 aufrufen. Der Rückweg bricht bei
   zwischenzeitlichen Änderungen an betroffenen Einträgen ab. Nur selbst
   angelegte, noch gekennzeichnete und unbenutzte Labels werden gelöscht.
   Anschließend das Abbild aktualisieren. Die bisherige lokale Dashboard-JSON
   liegt separat unter `zuhause/sicherung/dashboard-vor-etappe-2.json`.

Abbild, Umzugsliste, Sicherungen und Vergleichsausgaben sind privat.
Keines dieser Werkzeuge spielt das Dashboard live ein.

## Einmaliger Namensabgleich und Rückweg

Nur Claude führt den Abgleich nach Freigabe aus. Grundlage ist die private
`ha-config/lokal/backup-dashboard-homi-vor-issue70-etappe2.json`. Die Entität
jedes Geräteknotens bestimmt die Zuordnung zum bisherigen Dashboard-Namen.

1. `python werkzeuge/ha_namen.py --dry-run` zeigt die verbleibenden Unterschiede
   nach Anwendung der Anzeigeregeln. Die Ausgabe enthält private Namen.
2. `python werkzeuge/ha_namen.py --ausfuehren` sichert Registry-Namen und Aliase
   unter `zuhause/sicherung/`. Es setzt die bisherigen Dashboard-Namen und hängt
   fehlende bisherige HA-Namen an die Aliaslisten an. Es prüft den Sollstand.
   Den ausgegebenen Sicherungspfad auch bei einem Abbruch aufbewahren.
3. Für den Rückweg `python werkzeuge/ha_namen.py --zurueck SICHERUNG` mit der
   Namenssicherung aus Schritt 2 aufrufen. Bei fremden Änderungen an Namen oder
   Aliasen bricht der Rückweg ab. Er funktioniert auch nach einem Teilabbruch.
4. Nach Ausführung oder Rückweg das HA-Abbild neu einlesen und mit
   `python werkzeuge/dashboard_vergleich.py ha-config/lokal/backup-dashboard-homi-vor-issue70-etappe2.json`
   vergleichen.

## Umstieg und Rückweg

Im Projektordner erzeugt `python werkzeuge/zuhause_aus_lokal.py` die private Datei
aus `homi.lokal.json`. Nur `--ueberschreiben` ersetzt eine bestehende Datei.
Die JSON-Datei bleibt erhalten. Mit `HOMI_ZUHAUSE` lässt sich zum Lesen ein anderer
Pfad wählen.

Für jeden bisherigen Schlüssel prüft `lokaler_wert` zuerst die Umgebung, dann die
Zuhause-Beschreibung und zuletzt `homi.lokal.json`. Die Kurznamen `a` und `b`
verbinden die Bewohner mit den bisherigen Schlüsseln für `person` und `notify`,
`buero` und `schlafzimmer` die Satelliten mit den Tablet-Diensten.

Für den Rückweg `HOMI_ZUHAUSE` entfernen und die private TOML-Datei an einen
sicheren Ort außerhalb des Repos verschieben. Bei einer fehlerhaften
Zuhause-Beschreibung meldet der Lader den Fehler und bricht ab.
