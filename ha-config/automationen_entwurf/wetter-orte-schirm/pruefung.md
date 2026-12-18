# Prüfung (Claude) – Wetterorte und Regenschirm

Umsetzung durch Codex (Denkstufe high), `auftrag.md` und `umsetzung.md`.

## Geprüft
- Diff des Generators gelesen.
- Generator: 34 Ansichten. `test_orbit_generator`: 22 Tests grün. Alle Werkzeug-Tests mit pytest: 170 grün, 1 Fehler (`test_ha_bestand`, in der Testumgebung fehlte das Paket `websockets`; die Datei ist unverändert). `pruefe_oeffentlich.py`: „Keine Befunde“.
- Bildproben angesehen: `rainy` hell, `lightning-rainy` dunkel, kleine Figur hell (normal, Mütze und Schal, Sternendach mit Licht). Keine Hand, nichts abgeschnitten.
- Vergleich mit dem Live-Stand vor dem Einspielen: 72 geänderte Textstellen, 66 zur Figur, 6 zur Ortsauswahl, sonst nichts.
- Vom Auftraggeber freigegeben und am 15.12.2026 eingespielt. Danach live gleich Generator-Ausgabe, Neuladen beider Tablets ausgelöst.

## Grenzen
- Im echten Dashboard nicht angesehen, der Prüf-Browser war abgemeldet. Antippen an den Tablets nicht geprüft.
- Popcornbecher und Tastatur ohne Hände: nur im Diff gesehen, keine Bildprobe.

## Rückweg
Nicht versioniert in `ha-config/lokal/`: `gen_homi_orbit.vor-wetterfix.py`. Der Live-Stand davor entspricht `backup-dashboard-homi-vor-issue70-etappe4.json`.
