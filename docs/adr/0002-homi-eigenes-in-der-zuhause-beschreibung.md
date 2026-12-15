# Homi-Eigenes steht in der Zuhause-Beschreibung, Geräte kennt Home Assistant

Homi soll von unserer Wohnung auf ein Haus und auf die Zuhause von Kunden wachsen, ohne dass jemand jedes Zuhause von Hand nachbaut. Deshalb hat jedes Zuhause eine Zuhause-Beschreibung. Darin steht nur, was Home Assistant nicht weiß: die Persönlichkeit, die Menschen und ihre Rollen, welche Geräte Homi steuern darf und Homis Regeln, etwa dass „Alles aus“ nur Lichter meint. Geräte, ihre Namen und ihre Räume kennt allein Home Assistant. Dashboard, Automationen und Homis Anweisungstext werden aus beidem erzeugt und nicht mehr von Hand gepflegt. Welche Geräte das Dashboard zeigt, bestimmt das Label „Homi-Dashboard“ in Home Assistant, die Favoriten bestimmt das Label „Homi-Favorit“. So pflegt ein Kunde das in der gewohnten App.

## Considered Options

- **Jedes Zuhause von Hand bauen** (bisheriger Stand für unsere Wohnung): verworfen, weil jeder weitere Raum und jeder Kunde Handarbeit kosten würde.
- **Auch Geräte und Räume in der Beschreibung**: verworfen, weil Kunden neue Geräte in Home Assistant anmelden und umbenennen. Zwei Quellen für dieselben Geräte würden auseinanderlaufen, oder der nächste Erzeugungslauf würde die Änderungen des Kunden überschreiben.

## Consequences

Was heute in unserer Wohnung fest eingebaut ist, muss raus aus dem Code: die Raumliste im Dashboard-Erzeuger, die Drucker, Saugi, die Tablets und die Namen im Anweisungstext. Räume und Geräte kommen dann aus Home Assistant, Homi-Eigenes aus der Beschreibung.
