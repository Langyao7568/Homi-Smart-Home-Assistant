# Hören und Sprechen bleiben lokal, nur das Denken ist wählbar

Homi soll später auch zu zahlenden Kunden. Einige Kunden wollen keine teure Hardware für eine lokale KI. Deshalb wählt jeder Kunde seine KI-Anbindung, lokal oder Cloud. Spracherkennung und Homis Stimme laufen dagegen immer lokal auf der Homi-Box. So verlassen nie Sprachaufnahmen das Zuhause, höchstens der erkannte Text geht an eine Cloud-KI.

## Considered Options

- **Alles lokal für jeden Kunden** (bisheriger Stand, so steht es auch im README): verworfen, weil jede Homi-Box dann eine lokale KI tragen müsste und das für viele Kunden zu teuer wäre.
- **Auch Hören und Sprechen wählbar**: verworfen. Die Box wäre billiger, aber Sprachaufnahmen würden das Haus verlassen. Außerdem hängt Homis eigene Stimme an lokaler Hardware.

## Consequences

Jede Homi-Box muss Spracherkennung und Homis Stimme selbst berechnen können, auch die günstigste. Das bestimmt die kleinste mögliche Hardware.
