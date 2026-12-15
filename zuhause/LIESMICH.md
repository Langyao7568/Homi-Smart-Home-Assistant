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
