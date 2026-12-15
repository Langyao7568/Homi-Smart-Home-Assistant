"""Gemeinsame HA-Bausteine für den Offline-Erzeuger."""

from dataclasses import dataclass


def automation(kennung, alias, triggers, actions, conditions=(), mode="single", **optionen):
    ergebnis = {"id": "homi_" + kennung, "alias": alias, "triggers": triggers,
                "actions": actions, "mode": mode, **optionen}
    if conditions is not None:
        ergebnis["conditions"] = list(conditions)
    return ergebnis


def aktion(dienst, entitaet=None, *, optional=False, **daten):
    schritt = {"action": dienst}
    if entitaet is not None:
        schritt["target"] = {"entity_id": entitaet}
    if daten:
        schritt["data"] = daten
    if optional:
        schritt["continue_on_error"] = True
    return schritt


def ansage(ziel, text, vorton=True):
    return aktion("assist_satellite.announce", ziel, message=text, preannounce=vorton, optional=True)


def wechsel(ziel, kennung, nach=None, *, vorher=None, minuten=None):
    trigger = {"trigger": "state", "entity_id": ziel, "id": kennung}
    if nach is not None:
        trigger["to"] = nach
    if vorher is not None:
        trigger["from"] = vorher
    if minuten:
        trigger["for"] = {"minutes": minuten}
    return trigger


def zustand(ziel, wert):
    return {"condition": "state", "entity_id": ziel, "state": wert}


def tagsueber(nacht):
    return [zustand(nacht.entitaet, "off")] if nacht else []


def vorlage(ausdruck):
    return {"condition": "template", "value_template": "{{ " + ausdruck + " }}"}


def fall(kennung, schritte, *bedingungen):
    return {"conditions": [{"condition": "trigger", "id": kennung}, *bedingungen],
            "sequence": schritte}


def zitat(text):
    """Stringliteral innerhalb einer HA-Jinja-Vorlage."""
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n") + "'"


def liste(werte):
    return "[" + ",".join(map(zitat, werte)) + "]"


def zuordnung(werte):
    return "{" + ",".join(zitat(k) + ":" + zitat(v) for k, v in werte.items()) + "}"


@dataclass(frozen=True)
class Handys:
    empfaenger: tuple
    skripte: bool

    @classmethod
    def aus(cls, zuhause):
        empfaenger = tuple(m for m in zuhause.menschen if m.meldungen and m.rolle != "gast")
        # Nur bei unveränderter Empfängerliste dürfen die bisherigen Sammelskripte senden.
        dienste = tuple(m.notify_dienst for m in empfaenger)
        return cls(empfaenger, bool(dienste) and dienste == zuhause.automationen.skript_empfaenger)

    def meldung(self, titel, text, *, optional=False, **optionen):
        if self.skripte:
            return [aktion("script.homi_handy_meldung", titel=titel, text=text,
                           optional=optional, **optionen)]
        schritte = []
        for i, mensch in enumerate(self.empfaenger):
            senden = aktion(mensch.notify_dienst, title=titel, message=text, optional=True)
            if i and "test" in optionen:
                senden = {"if": [vorlage("not probe")], "then": [senden]}
            schritte.append(senden)
        return schritte
