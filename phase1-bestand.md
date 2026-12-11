# Home Assistant · Bestand Phase 1

**Stand 6. Dezember 2026.** Der direkte MCP-Lesetest mit ha-mcp **9.4.0** war erfolgreich. Home Assistant **Core 2026.12.0** antwortete unter `http://HA-ADRESSE`. Der Server meldete `read_only_mode: true`. Der Test rief weder Home-Assistant-Dienste auf noch öffnete oder bestätigte er Discovery-Flows.

## Entitäten und Räume

**32 Entitäten in 14 Domains.**

| Domain | Anzahl | Domain | Anzahl |
|---|---:|---|---:|
| `binary_sensor` | 1 | `sensor` | 11 |
| `conversation` | 1 | `sun` | 1 |
| `event` | 1 | `switch` | 4 |
| `media_player` | 2 | `todo` | 1 |
| `number` | 3 | `tts` | 1 |
| `person` | 1 | `update` | 3 |
| `zone` | 1 | `weather` | 1 |

**3 Bereiche ohne Etagenzuordnung.** Küche, Schlafzimmer und Wohnzimmer. Es sind 0 Etagen eingerichtet.

## Integrationen

**12 konfigurierte Einträge, alle geladen.** Analytics (`analytics`), Backup (`backup`), Google Cast (`cast`), Google Translate Text-to-Speech (`google_translate`), go2rtc (`go2rtc`), Marketplace (`marketplace`), Radio Browser (`radio_browser`), Shopping List (`shopping_list`), Sonos (`sonos`), Sun (`sun`), Supervisor (`hassio`) und Wetter „Home“ (`met`).

## Offene Discovery-Flows

Die sieben Zeilen entsprechen offenen Einrichtungsangeboten. Mehrere Angebote können zum selben Gerät gehören. Der Fortschrittsabruf liefert Handler, Quelle, Schritt und ggf. Titelplatzhalter. Die Eingaben wurden für die gemeldeten Schritte anhand des Quellcodes von Core 2026.12.0 ermittelt. [Core-Fortschrittsabruf](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/helpers/data_entry_flow.py#L97-L108)

| Handler | Titel oder Name | Quelle | Eingabe oder Aktion erforderlich |
|---|---|---|---|
| `dlna_dms` | AVM FRITZ!Mediaserver | `ssdp` | Nur bestätigen. [Quellcode](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/components/dlna_dms/config_flow.py#L115-L122) |
| `fritz` | 6591 Cable | `ssdp` | Benutzername und Passwort eingeben. [Quellcode](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/components/fritz/config_flow.py#L282-L308) |
| `hue` | Philips Hue (Integrationstitel) | `zeroconf` | Link-Taste an der Bridge drücken und in Home Assistant bestätigen. Keine Formularfelder. [Quellcode](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/components/hue/config_flow.py#L176-L214) |
| `upnp` | FRITZ!Box 6591 Cable | `ssdp` | Nur bestätigen. [Quellcode](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/components/upnp/config_flow.py#L250-L260) |
| `upnp` | InternetGatewayDeviceV2 - FRITZ!Box 6591 Cable | `ssdp` | Nur bestätigen. [Quellcode](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/components/upnp/config_flow.py#L250-L260) |
| `fritzbox` | FRITZ!Box 6591 Cable | `ssdp` | Passwort eingeben. Der Benutzername ist vorbelegt. [Quellcode](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/components/fritzbox/config_flow.py#L47-L54) |
| `roborock` | Roborock (Integrationstitel) | `dhcp` | E-Mail-Adresse eingeben und anschließend den Bestätigungscode. Die Region ist standardmäßig automatisch. Bei benutzerdefinierter Region ist eine Server-URL erforderlich. [Quellcode](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/components/roborock/config_flow.py#L73-L112) |

## Codex und Schreibschutz

Der getestete [TOML-Block](.ha-mcp/codex-ha-mcp.toml) ist bereit zum Eintragen. Windows gewährt dem Sandbox-Konto lediglich Lesezugriff auf `%USERPROFILE%\.codex\config.toml`. Die [Sicherung im Arbeitsordner](.ha-mcp/config.toml.vor-phase1-20261206-121451.bak) ist bytegleich mit der globalen Datei.

1. Den TOML-Block mit einem Konto mit Schreibzugriff an `%USERPROFILE%\.codex\config.toml` anhängen.
2. Codex aus einer Umgebung mit gesetztem `HA_TOKEN` starten oder neu starten. `env_vars` reicht den Wert an den lokalen Startprozess weiter. Dieser setzt `HOMEASSISTANT_TOKEN` im Prozessspeicher und startet ha-mcp per `uvx` über STDIO. `codex mcp get ha-mcp` zeigt den Eintrag, `/mcp` in Codex prüft die aktive Verbindung. [Codex-MCP-Dokumentation](https://developers.openai.com/codex/mcp)
3. Für den Schreibschutz `READ_ONLY_MODE = "true"` unter `[mcp_servers.ha-mcp.env]` setzen und Codex neu starten. Der Wert ist im Block bereits gesetzt. Codex begrenzt das Angebot zusätzlich auf `ha_get_overview`, `ha_list_floors_areas`, `ha_get_integration` und `ha_get_system_health`. ha-mcp blendet im Read-only-Modus Schreibwerkzeuge wie `ha_call_service` und `ha_set_integration` aus. Bei kombinierten Werkzeugen sperrt der Server die Schreibaktionen. [Werkzeugliste](https://homeassistant-ai.github.io/ha-mcp/tools/) · [Read-only-Implementierung](https://github.com/homeassistant-ai/ha-mcp/blob/v9.4.0/src/ha_mcp/read_only.py)

Vorhanden sind `uv` und `uvx` **0.13.1** sowie Python **3.14.7**. `uvx` verwendet das auf 9.4.0 fixierte Paket und den Cache in `.ha-mcp`. Das Paket lässt sich alternativ per `python -m pip install ha-mcp==9.4.0` in einer lokalen virtuellen Umgebung installieren. STDIO funktioniert mit 9.4.0 und ist upstream als veraltet markiert. Der aktuell unterstützte lokale Standalone-Einstieg ist `ha-mcp-web` über HTTP. [Upstream-Installation](https://github.com/homeassistant-ai/ha-mcp#other-install-methods) · [PyPI-Paket](https://pypi.org/project/ha-mcp/9.4.0/)
