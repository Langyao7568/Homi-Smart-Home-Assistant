import json
import re
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path

TAGE = "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag".split()
VORLAGE = Path(__file__).parent / "daten" / "termine.json"


def datum_aus(text, heute=None):
    heute = heute or date.today()
    text = text.lower()
    if m := re.search(r"\b\d{4}-\d\d-\d\d\b", text):
        return date.fromisoformat(m[0])
    if m := re.search(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})?", text):
        d, monat, jahr = m.groups()
        tag = date(int(jahr or heute.year), int(monat), int(d))
        return tag.replace(year=tag.year + 1) if not jahr and tag < heute else tag
    for i, name in enumerate(TAGE):
        if re.search(rf"\b{name.lower()}\b", text):
            return heute + timedelta(days=(i - heute.weekday()) % 7 or 7)
    for i, wort in enumerate(("heute", "morgen", "übermorgen")):
        if re.search(rf"\b{wort}\b", text):
            return heute + timedelta(days=i)


class Kalender:
    def __init__(self, ordner):
        ordner.mkdir(parents=True, exist_ok=True)
        self.termine = ordner / "termine.json"
        self.rueckrufe = ordner / "rueckrufe.jsonl"
        if not self.termine.exists():
            shutil.copyfile(VORLAGE, self.termine)

    def freie_termine(self, datum):
        tag = datum_aus(datum)
        if not tag or tag < date.today() or (tag.month == 8 and tag.day <= 7):
            return []
        plan = json.loads(self.termine.read_text("utf-8"))
        belegt = {t["uhrzeit"] for t in plan["Buchungen"] if t["datum"] == tag.isoformat()}
        return [zeit for zeit in plan.get(TAGE[tag.weekday()], [])
                if zeit not in belegt and (tag > date.today() or zeit > datetime.now().strftime("%H:%M"))]

    def termin_eintragen(self, name, datum, uhrzeit, anliegen):
        if not name.strip() or not anliegen.strip() or uhrzeit not in self.freie_termine(datum):
            return False
        plan = json.loads(self.termine.read_text("utf-8"))
        plan["Buchungen"].append(dict(name=name, datum=datum_aus(datum).isoformat(),
                                      uhrzeit=uhrzeit, anliegen=anliegen))
        tmp = self.termine.with_suffix(".tmp")
        tmp.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.termine)
        return True

    def rueckruf_notieren(self, name, telefon, anliegen):
        if not name.strip() or not anliegen.strip() or not re.fullmatch(r"\+?[\d ()/-]{5,30}", telefon):
            return False
        with self.rueckrufe.open("a", encoding="utf-8") as f:
            f.write(json.dumps(dict(name=name, telefon=telefon, anliegen=anliegen)) + "\n")
        return True
