# Die Homi-Box läuft auf Home Assistant OS mit eigenen Homi-Add-ons

Jede Homi-Box soll sich geprüfte Homi-Versionen selbst holen, und ein Kunde soll seine Box nicht warten müssen. Deshalb läuft Home Assistant OS direkt auf dem Mini-PC. Stimme, Zuhören, Wächter und bei der Voll-Box die lokale KI laufen als Add-ons aus einem eigenen Homi-Verzeichnis. Updates kommen so auf dem gewohnten Weg von Home Assistant. Diese Wahl steht unter Vorbehalt: Bevor die erste Voll-Box gebaut wird, muss geprüft sein, dass die Grafikkarte aus einem Add-on heraus nutzbar ist.

## Considered Options

- **Windows mit VM und eigenen Diensten** (unser heutiger Betrieb auf PC 2): verworfen, weil sich das nicht ausliefern und nicht ohne Zutun aktualisieren lässt.
- **Linux mit Containern, Home Assistant als einer von mehreren Diensten**: verworfen, weil es je Box mehr Wartung braucht. Bei der Grafikkarte wäre es flexibler. Diese Variante ist der Rückweg, falls die Grafikkarten-Prüfung scheitert.
