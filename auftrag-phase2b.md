Auftrag Phase 2b (NUR LESEN, nichts in Home Assistant aendern): Raumvorschlag erstellen.

Nutze das MCP-Werkzeug des Servers ha-mcp (Read-only-Modus ist aktiv).
1. Alle Geraete (Device-Registry) mit Hersteller, Modell, Integration, aktuellem Bereich und ihren wichtigsten Entitaeten auflisten. Bereiche: aktuell Kueche, Schlafzimmer, Wohnzimmer (keine Etagen).
2. Fuer jedes Geraet ohne Bereich einen Bereich vorschlagen. Grundlage: Name des Geraets, Hue-Raeume/Zonen und Hue-Szenennamen (Hue-Gruppen verraten oft den Raum), FRITZ!-DECT-Namen, Roborock-Kartenraeume. Wenn nicht eindeutig: "unklar" mit kurzer Begruendung. Fehlen offensichtlich Bereiche (z. B. Bad, Flur, Buero), neue Bereiche vorschlagen.
3. Infrastruktur (FRITZ!Box, Router-Tracker, Updates, Hue Bridge) als "Technik" vorschlagen oder ohne Raum lassen.
4. Auffaelligkeiten: unnoetige/doppelte Entitaeten (z. B. viele FRITZ-Switches fuer Portfreigaben/Geraete-Internetzugang), die man ausblenden sollte – nur vorschlagen.

Ausgabe in F:\EZ Tech & Solutions\homi\raumvorschlag.md als Tabelle (Geraet | Hersteller/Modell | Integration | jetzt | Vorschlag | Begruendung), plus Liste neuer Bereiche und Ausblend-Vorschlaege. Deutsch, kompakt. Keine Secrets, keine E-Mail-Adressen ausgeben. Keine anderen Dateien aendern.
