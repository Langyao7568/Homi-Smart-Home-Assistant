# Der Kunde hat einen Kundenzugang, wir haben den Admin-Zugang, die Daten bleiben beim Kunden

Eine verkaufte Homi-Box soll für den Kunden einfach bleiben und für uns wartbar. Deshalb bekommt der Kunde einen Kundenzugang zu Home Assistant ohne Admin-Rechte, und den Admin-Zugang halten wir. Aus der Ferne kommen wir trotzdem nur auf die Box, wenn der Kunde den Fernzugang im Fehlerfall freigibt. Geprüfte Homi-Versionen holt sich die Box selbst. Seine Daten trägt der Kunde selbst: Eine Cloud-KI nutzt er mit seinem eigenen Zugang beim Anbieter, und die Box sichert sich verschlüsselt auf seinen USB-Stick oder in seinen Cloud-Speicher. Den Schlüssel dazu hat nur der Kunde. Betreuen wir eine Box nicht mehr, bekommt der Kunde den Admin-Zugang, damit er sie selbst oder mit jemand anderem weiterführen kann.

## Considered Options

- **Kunde mit vollem Admin-Zugang**: verworfen, weil ein Kunde damit Homi-Teile verstellen kann, für die wir einstehen.
- **Ständiger Fernzugang für uns**: verworfen. Der Kunde soll bestimmen, wann jemand von außen auf sein Zuhause schaut.
- **Cloud-KI und Sicherungen über uns**: verworfen, weil wir sonst laufende Kosten hätten und Daten der Kunden verarbeiten würden.
