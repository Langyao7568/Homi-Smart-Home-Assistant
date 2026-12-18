import re
from math import hypot, sumprod
from pathlib import Path

import requests

UNBEKANNT = "Das weiß ich leider nicht, ich notiere einen Rückruf."
BEGRIFFE = {
    "zeiten": r"geöffnet|öffnungs|offen\b|wann .*auf|schließen|uhrzeit|erreichbar",
    "adresse": r"adresse|anfahrt|straße|standort|wo .*praxis|wo .*finde",
    "sprechstunden": r"sprechstund|sprechzeit|ohne termin",
    "leistungen": r"leistung|angebot|vorsorge|impf|blutab|untersuch|bieten",
    "rezept": r"rezept",
    "krankmeldung": r"krankmeld|krankschreib|arbeitsunfähig|\bau\b",
    "parken": r"park|stellpl",
    "urlaub": r"urlaub|vertretung|ferien",
    "notfall": r"notfall",
}


def ollama(pfad, **daten):
    with requests.Session() as s:
        s.trust_env = False
        r = s.post("http://127.0.0.1:11434/api/" + pfad, json=daten,
                   timeout=(4, 120), allow_redirects=False)
        r.raise_for_status()
        return r.json()


def einbetten(texte):
    return ollama("embed", model="embeddinggemma", input=texte)["embeddings"]


class Wissen:
    def __init__(self, embed=einbetten):
        self.texte = {p.stem: p.read_text("utf-8").strip() for p in
                      sorted(Path(__file__).with_name("wissen").glob("*.md"))}
        self.embed = embed
        self.vektoren = None

    def wissen_suchen(self, frage):
        passend = [k for k in self.texte if re.search(BEGRIFFE[k], frage, re.I)]
        if "sprechstunden" in passend and "zeiten" in passend:
            passend.remove("zeiten")
        methode = "Stichwörter"
        try:
            if self.vektoren is None:
                self.vektoren = self.embed(list(self.texte.values()))
            q, = self.embed([frage])
            werte = {k: sumprod(q, v) / (hypot(*q) * hypot(*v))
                     for k, v in zip(self.texte, self.vektoren, strict=True)}
            # Schwache, mehrdeutige nächste Nachbarn sind keine Belege.
            rang = sorted(werte, key=werte.get, reverse=True)
            if not passend and werte[rang[0]] >= .72 and werte[rang[0]] - werte[rang[1]] >= .09:
                passend = rang[:1]
            passend.sort(key=werte.get, reverse=True)
            methode = "Embedding"
        except (requests.RequestException, OSError, KeyError, ValueError, ZeroDivisionError):
            pass
        key = passend[0] if passend else None
        return {"abschnitt": key, "methode": methode,
                "text": self.texte[key].split("\n", 1)[1] if key else UNBEKANNT}
