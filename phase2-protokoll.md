# Home Assistant – Phase 2a

**Status: blockiert.** Die Lesewerkzeuge von `ha-mcp` waren erreichbar. Die Sitzung hat `ha_set_integration` für `dlna_dms` und den ersten `upnp`-Flow bereits beim Formularabruf abgewiesen. Das Werkzeug erfordert eine Freigabe, die Sitzungsrichtlinie lautet `never`. Ob die Formulare Pflichtfelder enthalten, blieb offen.

**Neu angelegt:** 0 Config-Entries, 0 Geräte, 0 Entitäten. Die Nachprüfung ergab weiterhin null Config-Entries für `dlna_dms` und `upnp` sowie dieselben zehn Geräte im Geräteregister.

## Offene Discovery-Flows

| Integration | Quelle | Gerät oder Hinweis |
| --- | --- | --- |
| `dlna_dms` | `ssdp` | AVM FRITZ!Mediaserver |
| `upnp` | `ssdp` | FRITZ!Box 6591 Cable |
| `upnp` | `ssdp` | FRITZ!Box 6591 Cable (InternetGatewayDeviceV2) |
| `fritz` | `ssdp` | Benutzereingabe vorgesehen |
| `fritzbox` | `ssdp` | Benutzereingabe vorgesehen |
| `hue` | `zeroconf` | Benutzereingabe vorgesehen |
| `roborock` | `dhcp` | Benutzereingabe vorgesehen |

## Phase 2c – 2026-12-06

- Bereich „Technik“ angelegt und neun Geräte zugeordnet: FRITZ!Box 6591 Cable (FRITZ!Box Tools), FRITZ!Box 6591 Cable (UPnP/IGD), InternetGatewayDeviceV2 - FRITZ!Box 6591 Cable (UPnP/IGD), Hue Bridge, Home Assistant Core, Home Assistant Supervisor, Home Assistant Host, Home Assistant Operating System und Backup.
- Google-Cast-Chromecast „Schlafzimmer“ dem Bereich „Schlafzimmer“ zugeordnet.
- 43 Entitäten ausgeblendet: 39 Internetzugang-Schalter der FRITZ!Box-Tools-Tracked-Devices, die drei aktiven IGDv2-Entitäten WAN-Status, Downloadgeschwindigkeit und Uploadgeschwindigkeit sowie `select.buro_buro_szene`.
- Lesend geprüft: beide Bereiche und alle zehn Gerätezuordnungen bestätigt. Bei allen 43 Entitäten ist `hidden_by` auf `user` gesetzt und der Aktivierungszustand unverändert. Die Bereichszuordnungen der 39 Tracked Devices und die Sichtbarkeit der übrigen zwölf IGDv2-Entitäten blieben unverändert. Alle beauftragten Änderungen wurden umgesetzt.

## Xiaomi-Aufraeumen – 2026-12-06 (Claude, Skript xiaomi-aufraeumen.ps1)
- Xiaomi Home (offizielle Integration, Marketplace) eingerichtet: 3 Kameras (offline), 2. Roborock (a15, Kueche), BLE-Thermometer (Buero, ohne Werte).
- Kameras "Xiaomi Smart Camera C701" und "Cami" von "Badezimmer" nach "Bad" verschoben, Bereich "Badezimmer" geloescht.
- 172 technische Kamera-Eintraege ausblendet; sichtbar: Kamera an/aus, Bewegungserkennung. Bereich "Werkstatt" unveraendert.
- Nachpruefung: nichts mehr offen.


## Phase 3 Dashboard

- „Homi“ ist in der Home-Assistant-Seitenleiste verfügbar. Die Panel-Ansicht liegt unter `/dashboard-homi/homi`. Das dedizierte MCP-Werkzeug verlangt einen Bindestrich im Dashboard-Pfad. Die Konfiguration in Home Assistant stimmt mit `ha-config/dashboard-homi.yaml` überein.
- `button-card` v7.1.1 und `card-mod` v4.2.1 sind installiert und als JavaScript-Module registriert. Auf dem Tablet Home Assistant neu laden und „Homi“ in der Seitenleiste öffnen.
- Alle angeforderten IDs sind vorhanden. Saugi Saugi ist der Küche, Saros dem Bad zugeordnet. `media_player.schlafzimmer_schlafzimmer` gehört zur Sonos-Integration. `media_player.schlafzimmer` gehört zu Google Cast. Die Schlafzimmer-Szenen einschließlich Nachtlicht sind vorhanden.
- `script.homi_gute_nacht`, `script.homi_alle_schlafen` und `script.homi_jetzt_saugen` sind gespeichert und lesend geprüft. Alle drei meldeten `last_triggered: null`. „Gute Nacht“ nimmt die Schlafzimmerleuchten von der Ausschaltaktion aus. „Alle schlafen lassen“ stoppt bei Sonos die Wiedergabe, da Sonos keinen Ausschaltbefehl anbietet.
- `ha-config/themes/homi.yaml` enthält „Homi Tag“ und „Homi Nacht“. In dieser MCP-Sitzung fehlen Werkzeuge für `/config`. Der Theme-Include konnte deshalb nicht geprüft werden. Der Theme-Reload und die Automation „Homi Tag/Nacht“ bleiben offen. Das Dashboard wechselt seine Meer-Palette direkt nach `sun.sun`. Falls `configuration.yaml` unter `frontend` bereits `themes: !include_dir_merge_named themes` enthält, kann `homi.yaml` nach `/config/themes/` kopiert und danach unter **Werkzeuge → YAML → Designs neu laden** geladen werden.
- Beide YAML-Dateien, die JavaScript-Zustandslogik und die beiden Markdown-Templates wurden geprüft. Im lokalen Chrome-Layouttest passten Tag und Nacht bei 1280 × 800 ohne Scrollen mit ein- und ausgeklappter Seitenleiste. Die Darstellung in Home Assistant auf dem Honor MagicPad 4 steht noch aus.
