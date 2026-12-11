Auftrag Phase 3: Homi-Dashboard (vom Nutzer freigegeben). Nutze fuer Home Assistant ausschliesslich das MCP-Werkzeug des Servers ha-mcp. Vor jeder Aenderung in HA in einem Satz auf Deutsch sagen, was du jetzt aenderst. Keine Geraete schalten, keine Skripte ausfuehren, keine Secrets oder E-Mail-Adressen ausgeben.

Vorlage: Entwurf C 'Homi' aus F:\EZ Tech & Solutions\homi\design\project\Assistent.dc.html (Tag) und Assistent-Nacht.dc.html (Nacht), Palette 'Meer'. Bitte lesen und Layout, Texte, Farben und das SVG-Maskottchen (Haus mit Gesicht, Dach, Antenne) uebernehmen. Zielgeraet: Honor MagicPad 4 quer (ca. 1280x800), ohne Scrollen.

Farben Meer:
- Tag: Hintergrund #f3f6f8, Karte #ffffff, Text #1c2b36, gedaempft #5b6b78, Linie #dde4ea, Akzent #0e9aa7, Dach #0b6f78, Homi-Sprechblase #e0f3f4
- Nacht: Hintergrund #0f1720, Karte #18232e, Text #e7eef4, gedaempft #93a4b3, Linie #263443, Akzent #3fc1c9, Dach #2a8f96, Homi-Sprechblase #16343a

Entitaeten (lesend verifizieren; wenn eine nicht passt, im Bericht nennen, nicht raten):
- Fernsi: media_player.wohnzimmer_fernsi_ue65ru7379uxzg
- Wohnzimmer-Lichter: light.wohnzimmer_wohnzimmer_1, light.wohnzimmer_wohnzimmer_2
- Schlafzimmer-Lichter: light.schlafzimmer_schlafzimmer (Gruppe), Szenen scene.schlafzimmer_schlafzimmer_*
- Buero: light.buro_buro (Gruppe)
- Saugi Saugi: vacuum.SAUGER (Kueche)
- Saros: vacuum.bad_saros_20_sonic (Bad)
- Sonos: vermutlich media_player.schlafzimmer_schlafzimmer (pruefen, ob das der Sonos ist; media_player.schlafzimmer ist Google Cast)
- Gast-WLAN: switch.fritz_box_6591_cable_wlan_gast
- Sonne: sun.sun

Schritte:
1. Marketplace (HACS) Frontend-Erweiterungen 'button-card' und 'card-mod' installieren und als Dashboard-Ressource registrieren, falls ha-mcp das kann. Wenn nicht moeglich: genau sagen, was der Nutzer klicken muss, und mit Schritt 2 weitermachen.
2. Zwei Themes 'Homi Tag' und 'Homi Nacht' mit obigen Farben (primary-background-color, card-background-color, primary-text-color, secondary-text-color, primary-color, accent-color, ha-card-border-radius 24px, Schrift Nunito wenn moeglich). Die YAML-Datei immer lokal unter F:\EZ Tech & Solutions\homi\ha-config\themes\homi.yaml ablegen. Wenn ha-mcp Dateien in /config schreiben kann: nach /config/themes/homi.yaml schreiben und pruefen, ob configuration.yaml 'frontend: themes: !include_dir_merge_named themes' enthaelt (nur dann ergaenzen, sonst nichts an configuration.yaml aendern) und frontend.reload_themes aufrufen. Wenn nicht moeglich: im Bericht sagen.
3. Drei Skripte anlegen (NICHT ausfuehren):
   - script.homi_gute_nacht 'Gute Nacht': Szene scene.schlafzimmer_schlafzimmer_nachtlicht, alle anderen Lichter aus, Fernsi aus.
   - script.homi_alle_schlafen 'Alle schlafen lassen': alle Lichter aus, alle media_player aus.
   - script.homi_jetzt_saugen 'Jetzt saugen': beide Sauger starten.
4. Neues Dashboard 'Homi' (url_path homi, Icon mdi:home-heart, in der Seitenleiste) anlegen, Ansicht im Panel- oder Sections-Layout ohne Scrollen auf 1280x800:
   - Links: Maskottchen (SVG inline in button-card custom_fields oder markdown), Titel 'Homi', Gruss je nach Tageszeit plus Datum/Uhrzeit. Darunter eine Homi-Sprechblase (Markdown mit Template), die zusammenfasst, was gerade an ist (z. B. 'Fernsi laeuft, 2 Wohnzimmer-Lichter an, Saugi Saugi schlaeft in der Station'). Darunter Schnellbefehle als Chips fuer die drei Skripte. Unten grosser Knopf 'Homi, hoer zu' mit tap_action action: assist, start_listening: true.
   - Rechts: Ueberschrift 'Homis Team' und 6 Charakterkarten (button-card, Fallback tile-Karten): Fernsi, Wohnzimmer-Lichter, Saugi Saugi, Saros, Schlafzimmer-Lichter, Sonos. Jede Karte: Gesicht-SVG wie im Entwurf, Name, Zustand in Worten auf Deutsch, Spruch je nach Zustand (z. B. Saugi Saugi docked 'Ich rieche Kruemel ...', cleaning 'Bin unterwegs!'; Fernsi an 'Noch eine Folge?', aus 'Pause.'). Aktive Geraete bekommen 3px Rahmen in Akzentfarbe. Tippen: Lichter und Fernsi umschalten, Sauger und Sonos oeffnen Details (more-info), damit nichts aus Versehen startet.
   - Unten rechts schmale Leiste: Buero-Zustand und Gast-WLAN-Zustand, Tippen oeffnet Details.
   Die Dashboard-Konfiguration zusaetzlich lokal unter F:\EZ Tech & Solutions\homi\ha-config\dashboard-homi.yaml speichern.
5. Automation 'Homi Tag/Nacht' anlegen: bei Sonnenuntergang frontend.set_theme name 'Homi Nacht', bei Sonnenaufgang 'Homi Tag' (mode: dark/light passend). Nur anlegen, wenn Schritt 2 in HA geklappt hat.

Regeln: Nur das oben Genannte anlegen. Keine bestehenden Geraete, Entitaeten, Bereiche, Automationen, Dashboards oder Einstellungen aendern oder loeschen. Kein Standard-Dashboard ersetzen.
Am Ende lesend pruefen und kurze Zusammenfassung geben: was angelegt wurde, was nicht ging und was der Nutzer noch klicken muss. Das Ergebnis unten an F:\EZ Tech & Solutions\homi\phase2-protokoll.md anhaengen (Ueberschrift 'Phase 3 Dashboard').
