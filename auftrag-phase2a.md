Auftrag Phase 2a (vom Nutzer freigegeben): Nur diese Discovery-Flows in Home Assistant bestaetigen, ueber das MCP-Werkzeug des Servers ha-mcp:

1. `dlna_dms` – AVM FRITZ!Mediaserver (Quelle ssdp)
2. `upnp` – FRITZ!Box 6591 Cable (Quelle ssdp). Es gibt zwei upnp-Eintraege fuers selbe Geraet; einen bestaetigen. Falls der zweite danach noch offen ist und ebenfalls nur eine Bestaetigung braucht, auch bestaetigen; bricht er als "already configured" ab, ist das in Ordnung.

Regeln:
- NICHTS anderes aendern. Insbesondere NICHT anfassen: fritz, fritzbox, hue, roborock (brauchen Eingaben des Nutzers). Keine Dienste aufrufen, keine Raeume aendern, keine anderen Einstellungen.
- Wenn ein Flow ein Formular mit Pflichtfeldern zeigt statt einer reinen Bestaetigung: abbrechen lassen (nicht ausfuellen) und melden.
- Keine Secrets ausgeben. Keine Dateien ausser F:\EZ Tech & Solutions\homi\phase2-protokoll.md aendern.

Danach: Liste der neu entstandenen Config-Entries, Geraete und Entitaeten (Name, entity_id) und welche Discovery-Flows noch offen sind. Ergebnis in phase2-protokoll.md (Deutsch, kompakt) festhalten und kurz ausgeben.
