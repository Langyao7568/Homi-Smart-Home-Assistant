# Zuhause-Beschreibung

Pro Zuhause gibt es eine private Datei `zuhause/zuhause.toml`. Git ignoriert sie.
[beispiel.toml](beispiel.toml) zeigt ein erfundenes Zuhause.

Die Datei beschreibt Homis Persönlichkeit, Menschen und ihre Rollen, Satelliten
und die Regeln für Sprache und Dashboard.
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

## Regeln für Sprache und Dashboard

Unter `[regeln]` stehen folgende Angaben. Leere Listen schalten die jeweilige
Auswahl aus. Die beiden Domänenlisten benötigen mindestens einen Eintrag.

- `geschuetzte_entitaeten` nennt die HA-Entitäts-IDs in Anzeigereihenfolge.
  Ihre Knoten und Favoriten öffnen nur die Geräteinfo. Die Raumknöpfe
  überspringen sie. Bei geschützten Lichtern oder einer anderen Auswahl als
  nur Licht verwendet „Alles aus“ die ungeschützten Dashboard-Geräte der
  `alles_aus_domaenen`. Sonst bleibt der Aufruf des bisherigen HA-Skripts
  erhalten. Was andere HA-Skripte, Szenen und Gruppen intern schalten,
  ist im Abbild nicht enthalten.
- `gesperrte_begriffe` sperrt Schaltziele per Sprache. Großschreibung spielt
  keine Rolle. Teilwörter zählen mit. Eine Wortgrenze lässt sich mit
  `\b` am Anfang oder Ende angeben, etwa `'\bpumpe'`. Dafür einfache
  TOML-Anführungszeichen verwenden. Sonstige Zeichen gelten wörtlich.
- `raum_an_aus_domaenen` begrenzt Sprachbefehle für Bereiche und Etagen.
  Ohne passende Domäne gilt die erste. `max_einschalten` begrenzt die Zahl
  der Einschaltaufrufe je Antwort. Darüber entfallen alle Einschaltaufrufe.
- `skript_schalter` enthält die Werkzeuge, deren Erfolg eine Schaltmeldung
  erlaubt. `gruppe_zu_bereich` ordnet Lichtgruppen bei Farb- und
  Farbtemperaturbefehlen einem HA-Bereich zu.
- `druckerbegriffe` legt die Suchreihenfolge für Statusfragen fest.
  Mit zwei Wortgrenzen markierte Begriffe wie `'\bp7\b'` sind Modellnamen.
  Bei einem Treffer fragt der Wächter das gesamte Modell ab. Eine leere
  Liste entfernt auch die Druckerhinweise aus der Anweisung.
- Der optionale Abschnitt `[regeln.nacht]` enthält die Ruhemodus-`entitaet`,
  die `marke` für den Wächter, den Begriff `nachtlicht` und die Liste
  `erlaubt` mit Werkzeugen und Skripten. Abfragen mit dem Präfix `Get`
  und Timer bleiben wie bisher möglich. Zusätzlich zur Marke gilt das
  Zeitfenster von `von` einschließlich bis `bis` ausschließlich (Vorgabe 0
  bis 6 Uhr). Gleiche Stunden deaktivieren das Zeitfenster. Ohne diesen
  Abschnitt entfallen Nachtregeln, Nachttext und Ruhemodus für die Timer-Glocke.

Alte Dateien mit `haupt_wlan_ausschalten_erlaubt` bekommen einen Hinweis.
Bei `false` sucht der Lader die beiden Haupt-WLAN-Schalter im Abbild,
bei `true` entfällt dieser Knopfschutz. Die bisherigen Sprachsperren bleiben
erhalten. Beim Umstieg das alte Feld durch die konkrete Liste ersetzen
und die Sprachregeln ergänzen. Auch ohne Beschreibung schützt der
Dashboard-Erzeuger weiterhin das Haupt-WLAN.

## Regeldatei und Anweisung offline erzeugen

1. `python werkzeuge/regeln_export.py` schreibt `zuhause/regeln.json`.
   Der Export ergänzt für geschützte Entitäten IDs, Namen und Aliase aus
   dem lokalen Abbild, soweit sie nicht bereits unter die Sperrbegriffe fallen.
   Ohne Abbild stehen nur die IDs und daraus abgeleitete Wörter zur Verfügung.
   Nach Namens- oder Aliasänderungen den Export mit aktuellem Abbild wiederholen.
   Bei einem Sammelaufruf auf eine zusätzlich geschützte Domäne kann der
   Wächter die einzelnen Ziele nicht ausschließen und sperrt den Aufruf.
2. `python werkzeuge/anweisung_erzeugen.py` benötigt Jinja2 und schreibt
   `zuhause/anweisung.txt` in UTF-8 mit LF. Die öffentliche
   [Vorlage](anweisung.vorlage.txt) verwendet `[[ ... ]]` und `[% ... %]`,
   damit die HA-Bedingung erst in HA ausgewertet wird. `spitznamen` enthält
   kurze Zuordnungen in Sprechreihenfolge. Das Abbild enthält weder die
   Freigaben für Sprache noch die gewünschten Formulierungen.
   `raumbeispiele` ordnet Verhörern eine Bereichs-ID oder einen Ausdruck zu.
   Gibt es zur ID einen Bereich, erscheint dessen aktueller Name, sonst
   der angegebene Ausdruck. Unter `[regeln.wortlaut]` können einzelne
   Formulierungen der Vorlage sowie das Verhörbeispiel `befehl` privat
   festgelegt werden. Die Ausgabe passt zu `anweisung.py --datei` aus #69.

Beide Dateien sind privat und werden beim Erzeugen ersetzt. Die Werkzeuge
lesen optional `zuhause/ha-bestand.json` oder den Pfad aus `HOMI_HA_BESTAND`.
Keines der Werkzeuge verbindet sich mit HA oder verteilt Dateien.
Der Wächter liest beim Start den JSON-Pfad aus `HOMI_REGELN`. Ohne Pfad
oder bei fehlender Datei gelten die eingebauten Werte. Bei ungültiger
Datei bricht der Start ab. Für den Rückweg die vorherige Beschreibung
aus der privaten Sicherung wiederherstellen und die Ausgaben neu erzeugen.
Für die eingebauten Wächterregeln `HOMI_REGELN` beim nächsten Start weglassen.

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

## Automationen erzeugen und prüfen

Bei `[[menschen]]` zählt `person_entitaet` für die Anwesenheit der Bewohner.
Mit `meldungen = false` entfällt der Handyversand einschließlich der Einkaufsliste
beim Verlassen. Dann darf `notify_dienst` fehlen. Gäste bleiben bei beidem außen vor.

Bei `[[satelliten]]` kennzeichnet eine feste positive `nummer` ein Tablet.
Für `art = "kiosk_satellite"` (Standard) liefert das HA-Abbild Gerät und Raum
über den Sprachsensor zum `geraetepraefix`. Die kleinste Nummer ist das Haupttablet für Ansagen und Meldungen.
Jede `timer_entitaet` bekommt eine eigene Ablaufregel. Die Akku-Pflege verwendet
den Kurznamen oder eine bisherige `pflege_id`. Nummern beim Umsortieren behalten.

Für die Homi-App ersetzt dieser Block im jeweiligen Satelliten das `geraetepraefix`.
Die acht Entitäten einzeln aus HA übernehmen. Der optionale `raum` dient als
Anzeigename, wenn das Abbild der Assist-Entität noch keinen Bereich zuordnet.

```toml
art = "homi_app"
raum = "Flur"
assist_satellite = "assist_satellite.probe"
speaking = "binary_sensor.probe_speaking"
battery = "sensor.probe_battery"
charging = "binary_sensor.probe_charging"
status = "sensor.panel_status"
navigieren = "text.panel_ziel"
bildschirm = "light.panel"
media_player = "media_player.panel"
```

HA ordnet `panel_assistant_speaking` über `device_id(assist_satellite)` zur
Laufzeit dem Tablet zu. Der Ruhemodus dimmt nur den eingeschalteten
App-Bildschirm. Ansagen verwenden `assist_satellite.announce`. Navigation und
Mediaplayer bleiben vorerst ungenutzt. Ohne letzte Berührung und aktuelle Seite
entfallen Bildschirmschoner und automatische Seitenwechsel auch beim Timer.
Weckwort-Mitschrift und Wecker setzen weiterhin Kiosk Satellite voraus.

Unter `[automationen]` stehen der Kurzname des Wecker-Tablets, Lichtziele,
Szenen und optional der Saugplan für das vorhandene Saugerpaar. `seiten_basis`
ist der Teil der Tablet-Adresse direkt vor dem Dashboard-Pfad, mit abschließendem
Schrägstrich. Siehe [Beispiel](beispiel.toml). Historische HA-Beschreibungen
lassen sich privat nach ID unter `[automationen.beschreibungen]` erhalten.
Die vorhandenen Sammelskripte für Meldungen und Saugfragen bleiben nur aktiv,
wenn `skript_empfaenger` die zugehörigen Handy-Dienste in derselben Reihenfolge
wie die aktiven Empfänger enthält. Sonst sendet Homi direkt an diese Empfänger.

Diese drei Schritte laufen offline. Alle Ein- und Ausgaben bleiben privat.

1. `python werkzeuge/automationen_erzeugen.py` liest die Beschreibung und
   `zuhause/ha-bestand.json` und ersetzt `zuhause/automationen.json`.
2. `python werkzeuge/automationen_vergleich.py zuhause/automationen-live.json`
   erzeugt im Speicher neu und vergleicht jede erzeugte ID mit dem HA-Export.
   Nur die Reihenfolge von Objektschlüsseln ist egal. Abweichungen ergeben
   Rückgabecode 1 und eine Liste von IDs und Pfaden. Mit
   `--datei zuhause/automationen.json` wird die gespeicherte Ausgabe geprüft.
3. `python werkzeuge/automationen_einspielen.py --dry-run --live-datei zuhause/automationen-live.json`
   prüft die gespeicherte Ausgabe gegen den Export, ohne HA zu kontaktieren.

Nur Claude führt den Live-Abgleich nach Freigabe aus. Ohne `--live-datei`
liest das Einspielwerkzeug HA per REST mit `HA_TOKEN` aus der Umgebung.
Standard ist der Probelauf. `--ausfuehren` sichert nur geänderte Automationen
unter `zuhause/sicherung/`, liest sie unmittelbar vor jedem Schreiben erneut
und prüft anschließend den Sollstand. Fehlende IDs führen zum Abbruch.
Es werden keine Automationen angelegt oder gelöscht. Entfallene Regeln daher
getrennt prüfen, etwa nach dem Abschalten von Handy-Meldungen.
Für den Rückweg auch nach einem Teilabbruch
`python werkzeuge/automationen_einspielen.py --zurueck SICHERUNG` mit dem
ausgegebenen Pfad aufrufen. Bei fremden Änderungen bricht der Rückweg ab.
Die vorherige private TOML-Datei separat sichern und bei Bedarf wiederherstellen.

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
