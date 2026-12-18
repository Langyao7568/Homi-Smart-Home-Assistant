"""Eine gemeinsame Ausgabegrenze für Browser und Prüfdateien."""

import re

VERDECKT = "[geschützt]"
PRIVAT = re.compile(
    r"anwesend|abwesend|anwesenheit|abwesenheit|zu\s*hause|daheim|"
    r"nach hause|haus verlassen|heimgekommen|occupancy|presence|"
    r"device_tracker|person\.|not_home|\bhome\b", re.I)
ADRESSE = re.compile(r"(?:https?|wss?)://\S+|\b(?:\d{1,3}\.){3}\d{1,3}\b(?::\d+)?|"
                     r"(?<!\w)[a-z_]\w*(?:\.[\w-]+)+|\b[a-f\d]{32}\b", re.I)
FELD = re.compile(r"name|telefon|phone|person|address|adresse|token|location|"
                  r"ort$|(?:^|_)id[s]?$|latitude|longitude|anwesen|presence", re.I)


def maskiere(wert, namen=()):
    if isinstance(wert, dict):
        return {maskiere(k, namen): VERDECKT if FELD.search(k) else maskiere(v, namen)
                for k, v in wert.items()}
    if isinstance(wert, (list, tuple)):
        return [maskiere(v, namen) for v in wert]
    if not isinstance(wert, str):
        return wert
    if PRIVAT.search(wert):
        return VERDECKT
    wert = ADRESSE.sub(VERDECKT, wert)
    for name in namen:
        if name:
            wert = re.sub(re.escape(name), VERDECKT, wert, flags=re.I)
    wert = re.sub(r"\b(ich heiße|mein name ist|hier spricht|frau|herr)\s+[^,.!?]+",
                  r"\1 " + VERDECKT, wert, flags=re.I)
    return re.sub(r"(?<!\d)\+?\d(?:[ /()-]?\d){6,}\b", VERDECKT, wert)


def oeffentlich(runde, namen):
    return {k: maskiere(v, namen) if k in ("text", "antwort", "werkzeuge") else v
            for k, v in runde.items()}
