"""Texte und Stimmplan fuer "Hey Homi" v5 (rein synthetisch, gezielt gegen die Schwaechen vom 9.12.)."""
import random

# Referenzsatz fuer die Stimmgestaltung: enthaelt das Wort im Fluss, damit der Klon es spaeter sauber spricht.
REF_TEXT = "Heute Morgen öffne ich das Fenster und sage: Hey Homi, mach bitte das Licht an."

# Einzelrufe (Teil 1-3 des Sprechtexts): Schreibweisen fuer Akzent-/Vokalvarianten, Satzzeichen fuer Betonung.
RUFE = (
    "Hey Homi!", "Hey Homi.", "Hey Homi?", "Hey, Homi!", "Hey, Homi?", "Hey Homi …",
    "Hei Homi!", "He Homi!", "Hey Hommi!", "Hey Hoomi.", "Hey Ho-mi!", "Hey Homi! Hey Homi!",
)

# Mit Befehl direkt dahinter (Teil 4); geschnitten wird spaeter hinter "Homi".
BEFEHLE = (
    "Hey Homi, mach das Licht im Büro an.", "Hey Homi, wie wird das Wetter morgen?", "Hey Homi, Timer zehn Minuten.",
    "Hey Homi, gute Nacht.", "Hey Homi, setz Milch auf die Einkaufsliste.", "Hey Homi, Zocken im Büro.",
    "Hey Homi, mach alles aus.", "Hey Homi, wie spät ist es?", "Hey Homi, erinnere mich in zwanzig Minuten an die Wäsche.",
    "Hey Homi, mach das Licht im Wohnzimmer gemütlich.", "Hey Homi, wie lange druckt der Drucker noch?",
    "Hey Homi, weck mich um halb sieben.", "Hey Homi, was steht auf der Einkaufsliste?",
    "Hey Homi, mach das Licht im Schlafzimmer in zwanzig Minuten aus.", "Hey Homi, stopp.",
    "Hey Homi, lauter.", "Hey Homi, wie warm ist es draußen?", "Hey Homi, schalte den Fernseher aus.",
    "Hei Homi, mach das Licht an.", "He Homi, wie spät ist es?",
)

# Aehnlich klingend, darf NICHT ausloesen (Teil 5 des Sprechtexts + Schwachstellen aus v1-v4).
HARTE_NEGATIVE = (
    "Hey Romy, kommst du mal?", "Hey Tommy!", "Hallo Mimi.", "Na, Homie, alles klar?", "Hey, komm mal her.",
    "Hey, oh nein.", "Der Hobbit ist ein guter Film.", "Ich bin im Homeoffice.", "Hey, Mami hat angerufen.",
    "Hey Google, hey Siri, Alexa.", "Okay, so mache ich das.", "Heute Morgen war es kalt.", "Hey, wo bist du?",
    "Homöopathie hilft da nicht.", "Ich hole mir einen Kaffee.", "Hey, Moment mal.", "Roomie, Bonnie, Conny, Sunny.",
    "Hey, Emil, hör mal zu.", "Das ist mein Hobby.", "Hey ho, let's go.",
    "Hey Home!", "Hey Hoomie!", "Hey Romi!", "Hey Oma!", "Hey Moni!", "Hallo Romy!", "Hey Tony!", "Hey Naomi!",
    "Oh mein Gott.", "Hey, hol mir mal das Handy.", "Homepage", "Hey Jonny!", "Hey Holly!", "Hey Honey!",
)

# Fernseh-/Nachrichtensprache (selbst formuliert, keine Mitschnitte). Die Ausloeser vom 9.12. waren solche Saetze.
NACHRICHTEN = (
    "Guten Abend, meine Damen und Herren, ich begrüße Sie zu den Nachrichten.",
    "Die Landesregierung hat am Abend neue Maßnahmen beschlossen.",
    "Bei der Ministerpräsidentenwahl im Landtag kam es zu einer Überraschung.",
    "Die Demokratie lebt vom Mitmachen, sagte der Bundespräsident in seiner Rede.",
    "In Berlin haben heute tausende Menschen gegen die Pläne demonstriert.",
    "Die Opposition kritisierte den Haushaltsentwurf als unzureichend.",
    "Der Deutsche Aktienindex schloss mit einem leichten Plus.",
    "Die Inflationsrate ist im November leicht gesunken.",
    "Im Süden des Landes wird in der Nacht mit Glätte gerechnet.",
    "Das Wetter: Morgen im Norden Regen, im Süden zeitweise sonnig, Höchstwerte um acht Grad.",
    "Auf der Autobahn sieben kam es nach einem Unfall zu einem langen Stau.",
    "Die Polizei bittet um Hinweise aus der Bevölkerung.",
    "Der Bundestag debattierte am Nachmittag über das neue Gesetz.",
    "Die Gewerkschaft hat für Donnerstag zu einem Warnstreik aufgerufen.",
    "Die Verhandlungen in Brüssel wurden am späten Abend unterbrochen.",
    "Nach Angaben des Ministeriums sollen die Hilfen schnell ausgezahlt werden.",
    "Im Fußball gewann der Tabellenführer mit zwei zu eins.",
    "Die Nationalmannschaft bereitet sich auf das nächste Spiel vor.",
    "Experten warnen vor steigenden Energiepreisen im Winter.",
    "Der Kanzler traf sich heute mit den Regierungschefs der Länder.",
    "Die Ermittlungen dauern nach Angaben der Staatsanwaltschaft noch an.",
    "Vielen Dank fürs Zuschauen, und bis morgen.",
    "Und damit zurück ins Studio.",
    "Hier ist das Erste Deutsche Fernsehen mit der Tagesschau.",
    "Wir schalten jetzt live zu unserer Korrespondentin.",
    "Wie unser Reporter berichtet, ist die Lage vor Ort angespannt.",
    "Die Wahlbeteiligung lag bei knapp siebzig Prozent.",
    "Die Partei erreichte nach ersten Hochrechnungen zweiundzwanzig Prozent.",
    "Die Bahn meldet bundesweit Verspätungen wegen des Sturms.",
    "Die Forscher stellten ihre Ergebnisse auf einer Konferenz in Hamburg vor.",
    "Der Prozess wird am kommenden Montag fortgesetzt.",
    "Die Stadt plant neue Radwege in der Innenstadt.",
    "Der Mietpreis ist in vielen Großstädten weiter gestiegen.",
    "In der Talkshow diskutierten die Gäste über die Zukunft der Rente.",
    "Das sehe ich ganz anders, da muss ich Ihnen widersprechen.",
    "Lassen Sie mich bitte ausreden, Herr Minister.",
    "Herzlich willkommen zu unserer Sendung, heute mit spannenden Gästen.",
    "Nach der Werbung geht es weiter.",
    "Die Meldungen im Überblick.",
    "Ein Sprecher des Unternehmens wollte sich dazu nicht äußern.",
)

STIMM_STILE = ("ruhig und neutral", "müde, wie morgens im Halbschlaf", "leise, fast geflüstert", "laut, wie ins Nebenzimmer",
               "fröhlich", "ungeduldig", "nebenbei, beiläufig", "schnell", "langsam und gedehnt", "fragend")
NACHRICHTEN_STILE = ("Nachrichtensprecher im Fernsehen, sachlich und klar", "Reporterin vor Ort, etwas gehetzt",
                     "Talkshow-Gast, engagiert diskutierend", "Moderatorin einer Abendsendung, freundlich",
                     "Politiker bei einer Rede im Parlament, betont", "Sportkommentator, lebhaft")
AKZENTE = ["Hochdeutsch"] * 7 + [
    "mit leicht bayerischer Färbung", "mit schwäbischer Färbung", "mit sächsischer Färbung", "mit norddeutscher Färbung",
    "mit österreichischer Färbung", "mit schweizerischer Färbung", "mit rheinischer Färbung"] + [
    f"spricht Deutsch mit {staerke} {land} Akzent"
    for land in ("chinesischem", "chinesischem", "chinesischem", "vietnamesischem", "koreanischem", "japanischem",
                 "türkischem", "russischem", "polnischem", "arabischem", "englischem", "italienischem", "spanischem",
                 "französischem", "ukrainischem", "persischem", "indischem", "rumänischem")
    for staerke in ("leichtem", "deutlichem")]


def stimmplan(anzahl: int, seed: int = 5):
    rng = random.Random(seed)
    stimmen = []
    for i in range(anzahl):
        geschlecht = ("Frau", "Mann")[i % 2]
        alter = rng.choice(("junge", "erwachsene", "erwachsene", "ältere"))
        lage = rng.choice(("tiefe", "mittlere", "hohe"))
        akzent = rng.choice(AKZENTE)
        stil = rng.choice(STIMM_STILE)
        beschreibung = f"{alter.capitalize()} {geschlecht}, {lage} Stimme, {akzent}, spricht {stil}."
        stimmen.append({"name": f"v5s_{i:03d}", "beschreibung": beschreibung, "seed": rng.getrandbits(31),
                        "test": i % 8 == 7})
    return stimmen


def nachrichtenplan(anzahl: int, seed: int = 6):
    rng = random.Random(seed)
    return [{"name": f"v5n_{i:03d}", "seed": rng.getrandbits(31), "test": i % 5 == 4,
             "beschreibung": f"{rng.choice(('Frau', 'Mann'))}, {rng.choice(NACHRICHTEN_STILE)}, Hochdeutsch."}
            for i in range(anzahl)]
