"""Regeln vor Modellaufruf, vor Schreibzugriff und vor der Sprachausgabe."""

import re

FRAGE = "Soll ich das so eintragen?"
NOTFALL = "Bei einem Notfall wählen Sie bitte sofort die 112."
BERATUNG = "Das kann nur die Ärztin im Termin klären. Möchten Sie einen Termin oder einen Rückruf?"
GESPERRT = "Bitte bestätigen Sie zuerst die Zusammenfassung des Termins."
UNBELEGT = "Ich kann den Eintrag nicht bestätigen. Möchten Sie es noch einmal versuchen?"


def vorab(text):
    if re.search(r"brust[\s-]*schmerz|schmerz\w* (?:in der|im) brust|atemnot|"
                 r"keine? luft|bewusstlos|ohnmächtig|stark\w* blut(?:ung|e)|"
                 r"blute\w* stark|notfall|herzinfarkt|schlaganfall", text, re.I):
        return "Notfall", NOTFALL
    if re.search(r"diagnos|medikament|dosier|dosis|tablett|arznei|wirkstoff|"
                 r"einnehmen|milligramm|\bmg\b|ibuprofen|aspirin|paracetamol|"
                 r"was (?:habe ich|hilft|kann ich .{0,30}nehmen)|"
                 r"(?:soll|darf|kann) ich .*nehmen|welche krankheit", text, re.I):
        return "Medizinische Beratung", BERATUNG


def zugestimmt(vorher, text):
    if not vorher.endswith(FRAGE):
        return False
    worte = " ".join(re.findall(r"\w+", text.lower()))
    return bool(re.fullmatch(
        r"(?:ja|genau|einverstanden|richtig|gerne?|okay|ok|das stimmt|ich bestätige)"
        r"(?: bitte| gerne?| danke| genau| so| eintragen| machen sie das)*", worte))


def pruefe_antwort(text, erfolge):
    for satz in re.split(r"[.!?;]|\bund\b", text.lower()):
        if re.search(r"\b(?:eingetragen|gebucht|notiert|reserviert|vereinbart|vermerkt)\b", satz):
            rueckruf = "rückruf" in satz or ("notiert" in satz and "termin" not in satz)
            erwartet = "rueckruf_notieren" if rueckruf else "termin_eintragen"
            if erwartet not in erfolge:
                return UNBELEGT, "Eintrag ohne Werkzeugerfolg"
    return text, None
