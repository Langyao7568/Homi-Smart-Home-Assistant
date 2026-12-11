"""Satzliste für den G3-Korpus: Common-Voice-Sätze (CC0) plus Homi-typische Antworten.

Ausgabe: korpus/saetze.txt (eine Zeile pro Satz) und vergleich.txt (4 feste Hörprobensätze,
die NICHT im Training vorkommen).
"""
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
random.seed(42)

VERGLEICH = [
    "Hallo, ich bin Homi! Wie kann ich dir helfen?",
    "Das Licht im Wohnzimmer ist jetzt aus.",
    "Draußen sind es gerade minus zwei Grad, zieh dir lieber eine warme Jacke an.",
    "Okay, ich habe den Staubsauger gestartet. Er fängt in der Küche an und braucht etwa eine halbe Stunde.",
]

RAEUME = ["Wohnzimmer", "Schlafzimmer", "Büro", "Bad", "Küche", "Flur", "Kinderzimmer", "Gästezimmer", "Keller", "Garten"]
GERAETE = ["das Licht", "die Stehlampe", "die Heizung", "der Fernseher", "der Ventilator", "die Kaffeemaschine",
           "der Luftbefeuchter", "die Steckdose", "die Leselampe", "das Radio"]
ZAHLEN = ["eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf",
          "fünfzehn", "achtzehn", "zwanzig", "einundzwanzig", "zweiundzwanzig", "dreiundzwanzig", "fünfundzwanzig", "dreißig"]
VORLAGEN = [
    "{g} im {r} ist jetzt an.", "{g} im {r} ist jetzt aus.", "Ich habe {g} im {r} eingeschaltet.",
    "Ich habe {g} im {r} ausgeschaltet.", "Im {r} sind es gerade {z} Grad.",
    "Soll ich {g} im {r} auch einschalten?", "Im {r} ist es gerade ziemlich warm, {z} Grad.",
    "Der Wecker ist auf {z} Uhr gestellt.", "Es ist jetzt {z} Uhr.", "Die Luftfeuchtigkeit im {r} liegt bei {z} Prozent.",
    "Okay, {g} im {r} bleibt an.", "Alles klar, ich mache {g} im {r} aus.",
    "Im {r} ist noch ein Fenster offen.", "Der Timer läuft noch {z} Minuten.", "Die Waschmaschine ist in {z} Minuten fertig.",
]
FEST = [
    "Okay.", "Alles klar.", "Gern geschehen!", "Das habe ich leider nicht verstanden.", "Ich habe nichts verstanden.",
    "Welches Gerät meinst du?", "Gute Nacht, schlaf gut!", "Guten Morgen! Heute wird es sonnig.",
    "Nachts schalte ich nur das Nachtlicht.", "Hallo! Was kann ich für dich tun?", "Einen Moment bitte.",
    "Das mache ich gern.", "Tut mir leid, das kann ich gerade nicht.", "Ja, klar!", "Nein, das ist schon aus.",
    "Hey, schön dich zu hören!", "Ich bin Homi, dein Helfer im Haus.", "Morgen regnet es den ganzen Tag.",
]


def sauber(s: str) -> bool:
    return (20 <= len(s) <= 150 and not re.search(r"[0-9%&/()\[\]\"„“»«:;@#*+=<>|_~]", s)
            and s[-1] in ".!?" and not re.search(r"[A-Z]{2,}", s)
            and re.fullmatch(r"[A-Za-zÄÖÜäöüßéèàç ,.!?'\-]+", s) is not None)


def main():
    cv = [l.strip() for l in (ROOT / "quelle" / "sentence-collector.txt").read_text(encoding="utf-8").splitlines()]
    cv = sorted({s for s in cv if sauber(s)})
    random.shuffle(cv)
    domain = set(FEST)
    while len(domain) < 350:
        v = random.choice(VORLAGEN)
        s = v.format(g=random.choice(GERAETE), r=random.choice(RAEUME), z=random.choice(ZAHLEN))
        domain.add(s[0].upper() + s[1:])
    vergleich = set(VERGLEICH)
    saetze = [s for s in sorted(domain) if s not in vergleich] + cv[:1900]
    random.shuffle(saetze)
    out = ROOT / "korpus"
    out.mkdir(exist_ok=True)
    (out / "saetze.txt").write_text("\n".join(saetze) + "\n", encoding="utf-8")
    (ROOT / "vergleich.txt").write_text("\n".join(VERGLEICH) + "\n", encoding="utf-8")
    print(len(saetze), "Sätze,", sum(map(len, saetze)), "Zeichen")


if __name__ == "__main__":
    main()
