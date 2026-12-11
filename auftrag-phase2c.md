Auftrag Phase 2c (vom Nutzer freigegeben). Nutze ausschliesslich das MCP-Werkzeug des Servers ha-mcp. Fuehre GENAU diese Aenderungen in Home Assistant aus, nichts anderes. Vor jeder Aenderung in einem Satz auf Deutsch sagen, was du jetzt aenderst.

1. Bereich 'Technik' anlegen (falls nicht vorhanden). Folgende Geraete diesem Bereich zuordnen:
   - FRITZ!Box 6591 Cable (Integration FRITZ!Box Tools, das Router-Geraet, NICHT die Tracked devices)
   - FRITZ!Box 6591 Cable (UPnP/IGD) und InternetGatewayDeviceV2 - FRITZ!Box 6591 Cable (UPnP/IGD)
   - Hue Bridge
   - Home Assistant Core, Home Assistant Supervisor, Home Assistant Host, Home Assistant Operating System
   - Backup
2. Geraet 'Schlafzimmer' der Integration Google Cast (Chromecast) dem Bereich 'Schlafzimmer' zuordnen.
3. Ausblenden (hidden, NICHT deaktivieren, NICHT loeschen):
   - alle Entitaeten switch.*_internetzugang* der FRITZ!Box-Tools-Tracked-Devices
   - die drei Entitaeten des Geraets 'InternetGatewayDeviceV2 - FRITZ!Box 6591 Cable' (WAN-Status, Download-, Uploadgeschwindigkeit)
   - select.buro_buro_szene

Regeln: Keine anderen Geraete, Entitaeten, Bereiche, Namen, Automationen oder Einstellungen aendern. Keine Dienste aufrufen, die Geraete schalten. Keine Secrets oder E-Mail-Adressen ausgeben.
Am Ende pruefen (lesend) und eine kurze Zusammenfassung geben: was geaendert wurde, was ggf. nicht ging. Das Ergebnis zusaetzlich in F:\EZ Tech & Solutions\homi\phase2-protokoll.md unten anhaengen.
