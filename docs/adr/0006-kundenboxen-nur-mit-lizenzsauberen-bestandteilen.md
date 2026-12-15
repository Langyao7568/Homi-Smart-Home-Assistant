# In Kundenboxen kommen nur Bestandteile, die gewerblich weitergegeben werden dürfen

In unserem Zuhause nutzen wir einige Bestandteile, die nur privat oder nichtkommerziell freigegeben sind. Laut Lizenzrecherche vom 15.12.2026 (`docs/lizenzen-recherche-2026-12-15.md`) betrifft das drei Stellen. Die Tablet-App Kiosk Satellite steht unter CC BY-NC-ND. Das Weckwort „Hey Homi“ wurde mit Negativdaten aus `kahrendt/microwakeword` trainiert, und die stehen unter CC BY-NC. Bei einigen Cloud-KI-Anbietern sind private Endkunden oder Haushalte mit Kindern ausgeschlossen.

Eine Homi-Box für Kunden enthält deshalb nur Bestandteile mit einer Lizenz, die gewerbliche Weitergabe erlaubt. Für die Tablet-App prüfen wir vor dem ersten Kunden eine lizenzsaubere Alternative oder bauen eine eigene. Das Weckwort trainieren wir mit gewerblich freigegebenen Daten und eigenen Aufnahmen neu. Als Cloud-KI sind nur Anbieter erlaubt, die den Kunden als eigenen Vertragspartner und Haushalte mit Kindern zulassen. In unserem Zuhause bleibt das Bisherige, bis der Ersatz mindestens gleich gut ist.

Die leichte Homi-Stimme ist sauber. Sie wurde mit Sätzen aus Qwen3-TTS (Apache 2.0) trainiert und baut auf `thorsten-medium` auf, das von `rdh` abgeleitet ist. Beide stehen unter CC0.

## Consequences

Piper steht unter GPL-3.0, der Linux-Kern im System unter GPLv2. Jede Box braucht deshalb Lizenztexte und ein Angebot für den Quellcode der ausgelieferten Fassungen.
