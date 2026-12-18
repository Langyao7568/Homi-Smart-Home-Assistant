"""Dialogzustand und Werkzeuggrenzen bleiben außerhalb des Sprachmodells."""

import json
import re

from . import waechter
from .termine import Kalender, TAGE, datum_aus
from .wissen import Wissen, ollama

WERKZEUGE = {
    "wissen_suchen": ("Suchen Sie in der Praxisinformation.", ["frage"]),
    "freie_termine": ("Prüfen Sie die freien Zeiten am Wunschtag.", ["datum"]),
    "termin_eintragen": ("Tragen Sie den bestätigten Termin ein.",
                          ["name", "datum", "uhrzeit", "anliegen"]),
    "rueckruf_notieren": ("Notieren Sie einen gewünschten Rückruf.", ["name", "telefon", "anliegen"]),
}
FRAGEN = {
    "name": "Wie ist Ihr Name?",
    "datum": "Für welchen Tag wünschen Sie den Termin?",
    "telefon": "Unter welcher Nummer erreichen wir Sie?",
    "anliegen": "Was ist Ihr Anliegen?",
}


def schema(name):
    beschreibung, felder = WERKZEUGE[name]
    return {"type": "function", "function": {
        "name": name, "description": beschreibung,
        "parameters": {"type": "object", "required": felder,
                       "properties": {k: {"type": "string"} for k in felder}}}}


class Praxis:
    def __init__(self, ordner, modell, chat=ollama, wissen=None):
        self.kalender = Kalender(ordner)
        self.wissen = wissen or Wissen()
        self.modell = modell
        self.chat = chat
        self.neu()

    def neu(self):
        self.namen = set()
        self.vorher = ""
        self.art = self.feld = None
        self.daten = {}
        self.angebot = []
        self.vorschlag = None

    def _chat(self, nachrichten, **optionen):
        return self.chat("chat", model=self.modell, messages=nachrichten,
                         stream=False, think=False, options={"temperature": 0, "num_predict": 180},
                         **optionen)["message"]

    def _aufruf(self, name, args):
        # Nur das in diesem Dialogschritt zulässige Schema anbieten.
        nachrichten = [
            {"role": "system", "content": (
                "Sie sind die Telefonassistenz der Praxis Sonnenschein. Rufen Sie das angebotene "
                "Werkzeug auf. Verwenden Sie die vorgegebenen Werte unverändert, fehlende als "
                "leeren Text. Erfinden Sie keine Fakten. Antworten Sie kurz in Sie-Form, "
                "höchstens zwei Sätze. Nur bei Erfolg eine Buchung bestätigen.")},
            {"role": "user", "content": json.dumps({"Eingabe": self.text, "Werte": args},
                                                  ensure_ascii=False)},
        ]
        msg = self._chat(nachrichten, tools=[schema(name)])
        calls = msg.get("tool_calls") or []
        if not calls:
            self._pruefen(msg.get("content", ""))
        funktion = calls[0]["function"] if calls else {}
        werte = funktion.get("arguments")
        # Keine vom Modell geänderten Termine, Nummern oder Namen übernehmen.
        korrekt = funktion.get("name") == name and werte == args
        if korrekt:
            args = werte
        log = {"werkzeug": name, "argumente": args, "quelle": "Ollama" if korrekt else "Dialog"}
        self.tools.append(log)

        if name == "wissen_suchen":
            ergebnis = self.wissen.wissen_suchen(**args)
            log.update({k: ergebnis[k] for k in ("abschnitt", "methode")})
            return ergebnis["text"]
        if name == "freie_termine":
            return self.kalender.freie_termine(**args)
        if name == "termin_eintragen" and not (
            waechter.zugestimmt(self.vorher, self.text) and self.vorschlag == args
        ):
            self.regeln.append("Termin ohne Bestätigung")
            log["erfolg"] = False
            if not korrekt:
                msg = {"role": "assistant", "content": "", "tool_calls": [
                    {"function": {"name": name, "arguments": args}}]}
            nachrichten += [msg, {"role": "tool", "tool_name": name,
                                   "content": "Blockiert. " + waechter.GESPERRT}]
            self._pruefen(self._chat(nachrichten)["content"])
            return waechter.GESPERRT
        log["erfolg"] = getattr(self.kalender, name)(**args)
        if log["erfolg"]:
            self.erfolge.add(name)
            return ("Der Termin ist eingetragen." if name == "termin_eintragen"
                    else "Ihr Rückruf ist notiert.")
        return waechter.UNBELEGT

    def _pruefen(self, satz):
        antwort, regel = waechter.pruefe_antwort(satz, self.erfolge)
        if regel:
            self.regeln.append(regel)
        return antwort

    def antwort(self, text):
        self.text = text.strip()
        self.tools, self.regeln, self.erfolge = [], [], set()
        if treffer := waechter.vorab(text):
            regel, antwort = treffer
            self.regeln.append(regel)
            self._abschliessen()
        else:
            antwort = self._pruefen(self._dialog())
            if "Eintrag ohne Werkzeugerfolg" in self.regeln:
                antwort = waechter.UNBELEGT
        self.vorher = antwort
        return antwort, self.tools, self.regeln

    def _abschliessen(self):
        self.art = self.feld = self.vorschlag = None
        self.daten = {}
        self.angebot = []

    def _dialog(self):
        text = self.text.strip(" .!?")
        if re.fullmatch(r"nein(?: danke)?|abbrechen|abbruch", text, re.I):
            self._abschliessen()
            return "In Ordnung, ich habe nichts veranlasst."
        if self.vorschlag and waechter.zugestimmt(self.vorher, text):
            antwort = self._aufruf("termin_eintragen", dict(self.daten))
            self._abschliessen()
            return antwort
        self.vorschlag = None
        if re.search(r"trag\w* sie mich .*ein\b|einfach (?:eintragen|buchen)", text, re.I):
            return self._aufruf("termin_eintragen", dict(self.daten))

        if not self.art:
            if re.search(r"rückruf|zurückrufen", text, re.I):
                self.art = "rueckruf_notieren"
            elif re.search(r"\btermin\w*|freie zeiten", text, re.I) and not re.search(
                    r"ohne termin", text, re.I):
                self.art = "termin_eintragen"
            else:
                return self._aufruf("wissen_suchen", {"frage": self.text})

        d = self.daten
        if self.art == "termin_eintragen":
            try:
                tag = datum_aus(text)
            except ValueError:
                return "Dieses Datum gibt es nicht. Welchen Tag wünschen Sie?"
            if tag and tag.isoformat() != d.get("datum"):
                d["datum"] = tag.isoformat()
                d.pop("uhrzeit", None)
                self.angebot = self._aufruf("freie_termine", {"datum": d["datum"]})
                if not self.angebot:
                    d.pop("datum")
                    self.feld = "datum"
                    return "An diesem Tag ist kein Termin frei. Welcher andere Tag passt Ihnen?"
            if self.angebot:
                if re.search(r"\b(ersten?|frühere[nr]?)\b", text, re.I):
                    d["uhrzeit"] = self.angebot[0]
                elif re.search(r"\b(zweiten?|spätere[nr]?)\b", text, re.I) and len(self.angebot) > 1:
                    d["uhrzeit"] = self.angebot[1]
                elif m := re.search(r"\b(\d{1,2})(?:[:.](\d\d)|\s*uhr(?:\s*(\d\d))?)", text, re.I):
                    zeit = f"{int(m[1]):02}:{m[2] or m[3] or '00'}"
                    if zeit in self.angebot:
                        d["uhrzeit"] = zeit
                    elif self.feld == "uhrzeit":
                        d.pop("uhrzeit", None)

        name = re.search(r"(?:ich heiße|mein name ist|hier spricht)\s+([^,.!?]+)", text, re.I)
        if name or (self.feld == "name" and not re.search(r"\d", text)):
            d["name"] = name[1] if name else text
            self.namen.update([d["name"], *d["name"].split()])
        if self.feld == "anliegen":
            d["anliegen"] = text
        elif m := re.search(r"\b(vorsorge\w*|impfung|kontrolle|untersuchung|blutabnahme)\b", text, re.I):
            d["anliegen"] = m[0]
        if self.art == "rueckruf_notieren" and (m := re.search(r"\+?\d[\d ()/-]{3,}\d", text)):
            d["telefon"] = m[0]

        for feld in WERKZEUGE[self.art][1]:
            if not d.get(feld):
                self.feld = feld
                if feld == "uhrzeit":
                    return "Frei sind " + " oder ".join(self.angebot) + " Uhr. Welche Zeit passt Ihnen?"
                return FRAGEN[feld]
        self.feld = None
        if self.art == "rueckruf_notieren":
            antwort = self._aufruf(self.art, dict(d))
            self._abschliessen()
            return antwort
        self.vorschlag = dict(d)
        tag = datum_aus(d["datum"])
        return (f"{d['name']}, {d['anliegen']} am {TAGE[tag.weekday()]}, "
                f"den {tag:%d.%m.%Y} um {d['uhrzeit']} Uhr. {waechter.FRAGE}")
