import http.client
import io
import json
import os
import socket
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import waechter as w

LOKAL = socket.gethostbyname("localhost")

ERFOLG = json.dumps({"speech": {}, "response_type": "action_done",
                     "data": {"success": [{"name": "Bad", "type": "area", "id": "bad"}], "failed": []}})
FEHLSCHLAG = json.dumps({"speech": {}, "response_type": "action_done",
                         "data": {"success": [], "failed": [{"name": "Sonos", "type": "entity", "id": "x"}]}})
NICHT_GEFUNDEN = json.dumps({"response_type": "error", "data": {"code": "no_valid_targets"}})

# Tests laufen tagsüber, egal wann sie gestartet werden.
w.jetzt_stunde = lambda: 12


def aufruf(werkzeug, /, **args):
    return {"function": {"name": werkzeug, "arguments": args}}


def namen(calls):
    return [w._werkzeug(c)[0] for c in calls]


class HalluzinationTest(unittest.TestCase):
    def test_hinweis_der_persoenlichkeit(self):
        hinweis = "Ja, Teststimme. Blink, Stern und Wirbel."
        for text in (hinweis, "BLINK, Stern.", "Ja, Stern, Wirbel.", "Teststimme."):
            self.assertTrue(w.ist_halluzination(text, "Teststimme", hinweis), text)
        for text in ("Ja.", "Ja, Teststimme.", "Ja, Stern und Stern.", "Ja, Teststimme und Stern.",
                     "Stern an.", "Homi, Saugi.", "Ja, Saugi, Saros."):
            self.assertFalse(w.ist_halluzination(text, "Teststimme", hinweis), text)
        self.assertTrue(w.ist_zustimmung("Ja, Teststimme.", "Teststimme"))
        self.assertFalse(w.ist_zustimmung("Ja, Homi.", "Teststimme"))
        self.assertFalse(w.ist_halluzination("Ja, Homi und Saugi."))

    POSITIV = [
        " Untertitelung des ZDF, 2020",
        " Schlafzimmer, Büro, Bad, Küche, Waschraum, Werkstatt an. Dyson, Luftbefeuchter,",
        " Waschraum, Büro, Bad, Küche, Waschraum, Büro, Bad, Küche, Waschraum, Büro, Bad, Küche,",
        " Dyson, Luftbefeuchter, Kapitel, Schlafzimmer, Büro, Bad, Küche, Woment, Kwith und Schlafzimmer.",
        "Vielen Dank fürs Zuschauen!",
        "  ",
        # BUG-24: Whisper bei Stille mit neuem Hinweis
        " Homi, Saugi, Saros.",
        " Saugi, Saros.",
        " Dyson, Sonos, Dyson, Sonos.",
        " Dyson, Sonos.",
        " Hörer ausschalten.",  # BUG-28
        " Ja, Homi. Saugi, Saros, Dyson und Sonos.",  # BUG-36: neuer Hinweis
        " Ja, Saugi, Saros.",
        " Thank you.",
    ]
    NEGATIV = [
        "Alles ausschalten.",
        "Nein.",
        " Ja.",  # BUG-36: Bestätigung muss durchgehen
        " Ja, bitte.",
        " Ja, Saugi soll saugen.",
        "Gar nicht. Wie schalte ich denn die Lichter nur aus?",
        "Schalte das Licht im Wohnzimmer aus.",
        "Licht im Bad und in der Küche an.",
        "Stell einen Timer auf fünf Minuten.",
        "Wie ist das Wetter morgen?",
        "Gute Nacht",
        # BUG-25: echte Aufzählung mit Befehl
        "Wohnzimmer, Büro, Bad, Küche aus.",
        "Saugi, fahr in die Küche.",
        "Homi, wie spät ist es?",
    ]

    def test_positiv(self):
        for t in self.POSITIV:
            with self.subTest(t=t):
                self.assertTrue(w.ist_halluzination(t))

    def test_negativ(self):
        for t in self.NEGATIV:
            with self.subTest(t=t):
                self.assertFalse(w.ist_halluzination(t))


class ZustimmungTest(unittest.TestCase):  # BUG-38
    def test_erkennung(self):
        for t in ("Ja.", " Ja, bitte.", "Okay, mach das.", "Gerne!", "Ja klar", "Yeah."):
            self.assertTrue(w.ist_zustimmung(t), t)
        for t in ("Ja, Saugi soll saugen.", "Danke.", "Bitte.", "Nein.", "Ja, mach das Licht im Bad an.", ""):
            self.assertFalse(w.ist_zustimmung(t), t)

    def test_rueckfrage(self):
        sys_ = {"role": "system", "content": "Prompt"}
        ja = {"role": "user", "content": "Ja, bitte."}
        self.assertFalse(w.hat_rueckfrage([sys_, ja]))
        self.assertTrue(w.hat_rueckfrage([sys_, {"role": "user", "content": "Licht an"},
                                          {"role": "assistant", "content": "In welchem Raum?"}, ja]))
        self.assertFalse(w.hat_rueckfrage([sys_, {"role": "user", "content": "Licht an"},
                                           {"role": "assistant", "content": "Ich habe das Licht eingeschaltet."}, ja]))


class WerkzeugTest(unittest.TestCase):
    def test_vorfall_0335(self):
        calls = [aufruf("HassTurnOn", area=a) for a in ("Schlafzimmer", "Büro", "Bad", "Küche", "Waschraum", "Werkstatt")]
        calls += [aufruf("HassTurnOn", name="Dyson"), aufruf("HassTurnOn", name="Luftbefeuchter")]
        erlaubt, gesperrt = w.pruefe_werkzeuge(calls, nacht=False)
        self.assertEqual(erlaubt, [])
        self.assertEqual(len(gesperrt), 8)

    def test_bereich_nur_licht(self):
        erlaubt, gesperrt = w.pruefe_werkzeuge([aufruf("HassTurnOn", area="Schlafzimmer")], nacht=False)
        self.assertEqual(gesperrt, [])
        self.assertEqual(w._werkzeug(erlaubt[0])[1], {"area": "Schlafzimmer", "domain": ["light"]})

    def test_bereich_mit_erlaubtem_typ_bleibt(self):
        c = aufruf("HassTurnOff", area="Büro", domain=["cover"])
        erlaubt, _ = w.pruefe_werkzeuge([c], nacht=False)
        self.assertEqual(w._werkzeug(erlaubt[0])[1]["domain"], ["cover"])

    def test_bereich_switch_wird_licht(self):
        erlaubt, _ = w.pruefe_werkzeuge([aufruf("HassTurnOff", area="Bad", domain=["switch"])], nacht=False)
        self.assertEqual(w._werkzeug(erlaubt[0])[1]["domain"], ["light"])

    def test_weiss_wird_farbtemperatur(self):  # BUG-27
        faelle = {"ffffff": 4000, "#FFFFFF": 4000, "white": 4000, "weiß": 4000, "warmwhite": 2700,
                  "warmweiß": 2700, "warm white": 2700, "coolwhite": 6500, "kaltweiß": 6500, "daylight": 6500, "Tageslicht": 6500}
        for farbe, kelvin in faelle.items():
            with self.subTest(farbe=farbe):
                erlaubt, gesperrt = w.pruefe_werkzeuge([aufruf("HassLightSet", area="Büro", color=farbe)], nacht=False)
                self.assertEqual(gesperrt, [])
                self.assertEqual(w._werkzeug(erlaubt[0])[1], {"area": "Büro", "temperature": kelvin})

    def test_gesagtes_kaltweiss_geht_vor(self):  # BUG-27 Rest
        c = aufruf("HassLightSet", area="Büro", temperature=4000)
        erlaubt, _ = w.pruefe_werkzeuge([c], nacht=False, user_text="Mach das Licht im Büro kaltweiß")
        self.assertEqual(w._werkzeug(erlaubt[0])[1]["temperature"], 6500)
        erlaubt, _ = w.pruefe_werkzeuge([aufruf("HassLightSet", area="Büro", color="white")], nacht=False,
                                        user_text="Stell das Bürolicht auf warmweiß")
        self.assertEqual(w._werkzeug(erlaubt[0])[1]["temperature"], 2700)
        self.assertEqual(w.pruefe_werkzeuge([c], nacht=False, user_text="Mach das Licht weiß"), ([c], []))

    def test_buerogruppe_farbe_ueber_bereich(self):  # BUG-30
        for n in ("Büro", "Bürolicht", "Licht im Büro", "büro lampen"):
            with self.subTest(n=n):
                erlaubt, _ = w.pruefe_werkzeuge([aufruf("HassLightSet", name=n, color="yellow")], nacht=False)
                self.assertEqual(w._werkzeug(erlaubt[0])[1], {"color": "yellow", "area": "Büro", "domain": ["light"]})
        erlaubt, _ = w.pruefe_werkzeuge([aufruf("HassLightSet", name="Büro", color="white")], nacht=False)
        self.assertEqual(w._werkzeug(erlaubt[0])[1], {"temperature": 4000, "area": "Büro", "domain": ["light"]})
        for c in (aufruf("HassLightSet", name="Büro Mitte", color="yellow"), aufruf("HassLightSet", name="Büro", brightness=50)):
            self.assertEqual(w.pruefe_werkzeuge([c], nacht=False), ([c], []))

    def test_deutsche_farben(self):
        for de, en in (("lila", "purple"), ("Türkis", "turquoise"), ("rosa", "pink"), ("Orange", "orange")):
            with self.subTest(de=de):
                erlaubt, _ = w.pruefe_werkzeuge([aufruf("HassLightSet", name="Hue color lamp 1", color=de)], nacht=False)
                self.assertEqual(w._werkzeug(erlaubt[0])[1]["color"], en)
        erlaubt, _ = w.pruefe_werkzeuge([aufruf("HassLightSet", name="Büro", color="lila")], nacht=False)
        self.assertEqual(w._werkzeug(erlaubt[0])[1], {"color": "purple", "area": "Büro", "domain": ["light"]})

    def test_echte_farbe_bleibt(self):
        c = aufruf("HassLightSet", area="Büro", color="blue")
        self.assertEqual(w.pruefe_werkzeuge([c], nacht=False), ([c], []))

    def test_druckerabfrage_ohne_filter(self):
        erlaubt, _ = w.pruefe_werkzeuge([aufruf("homeassistant__GetLiveContext", name="X1C Name der Aufgabe")], nacht=False)
        self.assertEqual(w._werkzeug(erlaubt[0]), ("GetLiveContext", {"name": "X1C"}))
        c = aufruf("GetLiveContext", name="X2D")
        self.assertEqual(w.pruefe_werkzeuge([c], nacht=False), ([c], []))
        c = aufruf("GetLiveContext", name="Büro")
        self.assertEqual(w.pruefe_werkzeuge([c], nacht=False), ([c], []))

    def test_geraet_mit_name_unveraendert(self):
        c = aufruf("HassTurnOn", name="Saugi", area="Küche")
        erlaubt, gesperrt = w.pruefe_werkzeuge([c], nacht=False)
        self.assertEqual((erlaubt, gesperrt), ([c], []))

    def test_gesperrte_geraete(self):
        for n in ("Cami Camera Control", "Saros Dock Staubentleerung", "FRITZ!Box WLAN", "Heizung Bad", "Kamera Werkstatt", "MiniPC Internetzugang", "Xiaomi Smart Camera C701"):
            with self.subTest(n=n):
                erlaubt, gesperrt = w.pruefe_werkzeuge([aufruf("HassTurnOff", name=n)], nacht=False)
                self.assertEqual(erlaubt, [])
                self.assertEqual(gesperrt[0][1], "gesperrtes Gerät")

    def test_drei_erlaubt_vier_nicht(self):
        drei = [aufruf("HassTurnOn", name=n) for n in ("Badlicht", "Flur", "Küche Decke")]
        self.assertEqual(len(w.pruefe_werkzeuge(drei, nacht=False)[0]), 3)
        vier = drei + [aufruf("HassTurnOn", name="Büro Mitte"), aufruf("HassTurnOff", name="Sonos")]
        erlaubt, gesperrt = w.pruefe_werkzeuge(vier, nacht=False)
        self.assertEqual(namen(erlaubt), ["HassTurnOff"])
        self.assertEqual(len(gesperrt), 4)

    def test_intent_praefix(self):
        erlaubt, gesperrt = w.pruefe_werkzeuge([aufruf("intent__HassTurnOn", name="Kamera")], nacht=False)
        self.assertEqual(erlaubt, [])

    def test_argumente_als_text(self):
        c = {"function": {"name": "HassTurnOn", "arguments": json.dumps({"area": "Bad"})}}
        erlaubt, _ = w.pruefe_werkzeuge([c], nacht=False)
        self.assertEqual(w._werkzeug(erlaubt[0])[1]["domain"], ["light"])

    def test_nacht(self):
        calls = [aufruf("HassTurnOn", name="Schlafzimmer"), aufruf("HassLightSet", name="Bett", brightness=100),
                 aufruf("HassTurnOn", name="Schlafzimmer Nachtlicht"), aufruf("HassTurnOff", area="Büro"),
                 aufruf("GetLiveContext"), aufruf("HassStartTimer", minutes=5), aufruf("HassMediaUnpause"),
                 aufruf("llm__GetDateTime"), aufruf("homi_wettervorhersage"), aufruf("homi_wecker_stellen", zeit="7:30"),
                 aufruf("homi_erinnerung_stellen", text="Wäsche", minuten=20), aufruf("homi_erinnerungen_abfragen"),
                 aufruf("homi_erinnerung_loeschen", text="alle"),
                 aufruf("homi_einschlaf_timer", minuten=20), aufruf("HassListCompleteItem", item="Milch", name="Einkaufsliste")]
        erlaubt, gesperrt = w.pruefe_werkzeuge(calls, nacht=True)
        self.assertEqual(namen(erlaubt), ["HassTurnOn", "HassTurnOff", "GetLiveContext", "HassStartTimer", "GetDateTime",
                                          "homi_wettervorhersage", "homi_wecker_stellen", "homi_erinnerung_stellen",
                                          "homi_erinnerungen_abfragen", "homi_erinnerung_loeschen",
                                          "homi_einschlaf_timer", "HassListCompleteItem"])
        self.assertEqual(w._werkzeug(erlaubt[0])[1]["name"], "Schlafzimmer Nachtlicht")
        self.assertEqual({g for _, g in gesperrt}, {"Ruhemodus"})


class TonMelderTest(unittest.TestCase):
    def setUp(self):
        self.aufrufe = []
        self.ereignis = threading.Event()

        def senden(url):
            self.aufrufe.append(url)
            if len(self.aufrufe) >= len(w.TonMelder.VERZOEGERUNGEN):
                self.ereignis.set()
        self.senden = senden

    def test_neuer_satz_kein_signal_wiederholung_signal(self):
        m = w.TonMelder("http://ha/webhook", senden=self.senden)
        self.assertFalse(m.gesprochen("Es ist jetzt 08:06 Uhr."))
        self.assertTrue(m.gesprochen(" Es ist jetzt 08:06 Uhr. "))
        self.assertTrue(self.ereignis.wait(5))
        self.assertEqual(self.aufrufe, ["http://ha/webhook"] * len(w.TonMelder.VERZOEGERUNGEN))

    def test_feste_saetze_gelten_als_bekannt(self):
        m = w.TonMelder("http://ha/webhook", senden=self.senden)
        self.assertTrue(m.gesprochen(w.ANTWORT_HALLUZINATION))

    def test_datei_ueberlebt_neustart(self):
        with tempfile.TemporaryDirectory() as d:
            datei = Path(d) / "gesprochen.jsonl"
            w.TonMelder("u", senden=lambda u: None, datei=datei).gesprochen("Hallo Welt.")
            self.assertTrue(w.TonMelder("u", senden=lambda u: None, datei=datei).gesprochen("Hallo Welt."))

    def test_ohne_url_aus(self):
        m = w.TonMelder("", senden=self.senden)
        m.gesprochen("x"); self.assertFalse(m.gesprochen("x"))


class SkriptSchalterTest(unittest.TestCase):  # Wecker, 2026-12-09
    def _zug(self, name, inhalt):
        return [{"role": "user", "content": "Ich brauche morgen keinen Wecker."},
                {"role": "assistant", "content": "", "tool_calls": [aufruf("script__" + name, zeit="aus")]},
                {"role": "tool", "content": json.dumps(inhalt)}]

    def test_wecker_erfolg_deckt_meldung(self):
        for inhalt in ({"success": True, "result": {"text": "Okay, kein Wecker."}},
                       {"data": {"success": True, "result": {"text": "Okay"}}, "error": False},
                       {"data": {"result": {"text": "Okay, kein Wecker."}}, "error": False}):  # echtes HA-Format
            zug = w.zug_auswerten(self._zug("homi_wecker_stellen", inhalt))
            self.assertTrue(zug["erfolg"])
            self.assertEqual(w.ersatz_fuer("Alles klar, ich habe den Wecker deaktiviert.", zug), (None, ""))

    def test_anderes_skript_zaehlt_nicht(self):
        zug = w.zug_auswerten(self._zug("homi_wettervorhersage", {"data": {"result": {}}, "error": False}))
        self.assertFalse(zug["erfolg"])

    def test_erinnerung_erfolg_deckt_meldung(self):  # A, 2026-12-09
        inhalt = {"data": {"result": {"success": True, "erinnerung": "die Wäsche", "um": "18:28"}}, "error": False}
        zug = w.zug_auswerten(self._zug("homi_erinnerung_stellen", inhalt))
        self.assertTrue(zug["erfolg"])
        self.assertEqual(w.ersatz_fuer("Okay, ich habe die Erinnerung für 18:28 Uhr gestellt.", zug), (None, ""))

    def test_wecker_fehler_zaehlt_nicht(self):
        zug = w.zug_auswerten(self._zug("homi_wecker_stellen", {"error": True, "error_text": "x"}))
        self.assertFalse(zug["erfolg"])


class NachtTest(unittest.TestCase):
    def tearDown(self):
        w.jetzt_stunde = lambda: 12

    def test_marke(self):
        self.assertTrue(w.ist_nacht([{"role": "system", "content": "Du bist Homi.\nRUHEMODUS AN: leise."}]))
        self.assertFalse(w.ist_nacht([{"role": "system", "content": "Du bist Homi."}]))

    def test_uhrzeit(self):
        for stunde, nacht in ((23, False), (0, True), (3, True), (5, True), (6, False)):
            with self.subTest(stunde=stunde):
                w.jetzt_stunde = lambda s=stunde: s
                self.assertEqual(w.ist_nacht([]), nacht)

    def test_ohne_rueckfragen(self):
        self.assertEqual(w.ohne_rueckfragen("Das Nachtlicht ist an. Brauchst du noch etwas?"), "Das Nachtlicht ist an.")
        self.assertEqual(w.ohne_rueckfragen("Welches Licht meinst du?"), w.ANTWORT_NACHT_UNKLAR)
        self.assertEqual(w.ohne_rueckfragen("Es ist 3 Uhr."), "Es ist 3 Uhr.")


class AbbruchTest(unittest.TestCase):
    def test_satzreste(self):
        for text in ("Heute ist es", "Die Temperatur ist", "Morgen wird", "Der Wind kommt aus dem",
                     "Es regnet mit", "Das gilt FÜR  \n", "Es sind etwa", "Ich denke, dass"):
            with self.subTest(text=text):
                self.assertTrue(w.ist_abgebrochen(text, "stop"))

    def test_vollstaendig(self):
        for text in ("Es ist 12:28", "Es ist 12:28 Uhr", "Heute ist Donnerstag der 17. Dezember 2026",
                     "Alles klar", "Gern geschehen", "Nein", "Das Licht ist an", "Das Fenster ist zu.",
                     "Das war es", "So ist es", "Mach ich", "Danke sehr",
                     "Das war es!", "Wie geht es?", "Heute ist es…", '„Das ist es"', "«Das ist es»",
                     "(Das ist es)", "Das war es🙂", "Das war es ☀️", "Das war es.  \n", ""):
            with self.subTest(text=text):
                self.assertFalse(w.ist_abgebrochen(text, "stop"))

    def test_length_nur_mit_text(self):
        self.assertTrue(w.ist_abgebrochen("Alles klar.", "length"))
        self.assertFalse(w.ist_abgebrochen("  ", "length"))


class BehauptungTest(unittest.TestCase):
    POSITIV = [
        "Ich habe Sonos im Schlafzimmer ausgeschaltet.",
        "Licht ausgeschaltet",
        "Ich habe Saugi zur Station zurückgeschickt.",
        "Ich habe das Badlicht auf Weiß gestellt.",
        "Die Helligkeit im Badezimmer ist auf 50 Prozent gesetzt.",
        "Ich habe die Beleuchtung im Badezimmer auf 50 Prozent gedimmt.",
        "Das Licht im Wohnzimmer ist jetzt an.",
        "Der Rollladen im Büro ist geschlossen.",
        "Fertig, der Fernsi läuft jetzt.",
        "Okay! Ich habe das Licht im Wohnzimmer eingeschaltet.",
        "Die Musik ist pausiert.",
        "Ich habe den Luftbefeuchter aktiviert.",
    ]
    NEGATIV = [
        "Ich konnte Sonos leider nicht finden.",
        "Welches Gerät meinst du?",
        "Das freut mich sehr.",
        "Soll ich das Licht im Bad einschalten?",
        "Habe ich das Wohnzimmer für dich eingeschaltet?",
        "Ich konnte das Wohnzimmer nicht einschalten.",
        "Ich habe das Wohnzimmer nicht eingeschaltet.",
        "Ich habe einen Fehler gemacht.",
        "Meinst du, ich soll das Licht im Waschraum ebenfalls auf Weiß schalten?",
        "Entschuldige, aber ich konnte den Fernsi nicht finden oder ausschalten.",
        "Das hat leider nicht geklappt.",
        "Gute Nacht, schlaf gut!",
        "Im Wohnzimmer sind es gerade 21 Grad.",
        "Kein Problem, sag mir einfach Bescheid.",
        "",
    ]

    def test_positiv(self):
        for satz in self.POSITIV:
            with self.subTest(satz=satz):
                self.assertTrue(w.behauptet_schaltung(satz))

    def test_negativ(self):
        for satz in self.NEGATIV:
            with self.subTest(satz=satz):
                self.assertFalse(w.behauptet_schaltung(satz))


def verlauf(*nachrichten):
    return [{"role": "system", "content": "Du bist Homi."}, *nachrichten]


class PruefregelTest(unittest.TestCase):
    def test_ersatzsaetze_sind_im_tonmelder_bekannt(self):
        melder = w.TonMelder("")
        zug = {"user_text": "Lampe aus.", "erfolg": False, "aktion_versucht": False}
        for versucht, text in ((False, w.ERSATZ_NICHT_VERSTANDEN), (True, w.ERSATZ_NICHT_GEKLAPPT)):
            zug["aktion_versucht"] = versucht
            self.assertEqual(w.ersatz_fuer("Ausgeschaltet.", zug)[0], text)
            self.assertIn(text, melder.bekannt)

    def test_ohne_tool_ersetzt(self):
        zug = w.zug_auswerten(verlauf({"role": "user", "content": "Hörer ausschalten."}))
        self.assertEqual(w.ersatz_fuer("Ich habe Sonos ausgeschaltet.", zug)[0], w.ERSATZ_NICHT_VERSTANDEN)

    def test_tool_ohne_erfolg(self):
        zug = w.zug_auswerten(verlauf(
            {"role": "user", "content": "Sonos aus."},
            {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "HassTurnOff"}}]},
            {"role": "tool", "content": FEHLSCHLAG},
        ))
        self.assertEqual(w.ersatz_fuer("Ich habe Sonos ausgeschaltet.", zug)[0], w.ERSATZ_NICHT_GEKLAPPT)

    def test_tool_fehler(self):
        zug = w.zug_auswerten(verlauf(
            {"role": "user", "content": "Sonos aus."},
            {"role": "tool", "content": NICHT_GEFUNDEN},
        ))
        self.assertEqual(w.ersatz_fuer("Sonos ausgeschaltet.", zug)[0], w.ERSATZ_NICHT_GEKLAPPT)

    def test_nur_kontext_tool(self):
        zug = w.zug_auswerten(verlauf(
            {"role": "user", "content": "Mach das aus."},
            {"role": "tool", "content": json.dumps({"success": True, "result": "Live Context: ..."})},
        ))
        self.assertEqual(w.ersatz_fuer("Ich habe es ausgeschaltet.", zug)[0], w.ERSATZ_NICHT_VERSTANDEN)

    def test_tool_mit_erfolg(self):
        zug = w.zug_auswerten(verlauf(
            {"role": "user", "content": "Badezimmer ausschalten."},
            {"role": "tool", "content": ERFOLG},
        ))
        self.assertEqual(w.ersatz_fuer("Ich habe das Licht im Bad ausgeschaltet.", zug), (None, ""))

    def test_ha_verpacktes_ergebnis(self):
        echt = json.dumps({"data": {"speech": {}, "response_type": "action_done", "data": {
            "success": [{"name": "Dyson", "type": "entity", "id": "humidifier.dyson"}], "failed": []}}, "error": False})
        zug = w.zug_auswerten(verlauf({"role": "user", "content": "Luftbefeuchter aus."},
                                      {"role": "tool", "content": echt}))
        self.assertTrue(zug["erfolg"])
        self.assertEqual(w.ersatz_fuer("Ich habe den Luftbefeuchter ausgeschaltet.", zug), (None, ""))

    def test_ha_verpackter_fehler(self):
        echt = json.dumps({"error": True, "error_text": "Entity not found"})
        zug = w.zug_auswerten(verlauf({"role": "user", "content": "Sonos aus."},
                                      {"role": "tool", "content": echt}))
        self.assertEqual(w.ersatz_fuer("Sonos ausgeschaltet.", zug)[0], w.ERSATZ_NICHT_GEKLAPPT)

    def test_timer_ohne_zielliste(self):
        zug = w.zug_auswerten(verlauf(
            {"role": "user", "content": "Stell einen Timer auf 5 Minuten."},
            {"role": "tool", "content": json.dumps({"response_type": "action_done", "data": {"success": [], "failed": []}})},
        ))
        self.assertTrue(zug["erfolg"])

    def test_frueherer_erfolg_zaehlt_nicht(self):
        zug = w.zug_auswerten(verlauf(
            {"role": "user", "content": "Badezimmer ausschalten."},
            {"role": "tool", "content": ERFOLG},
            {"role": "assistant", "content": "Ich habe das Licht im Bad ausgeschaltet."},
            {"role": "user", "content": "Hörer ausschalten."},
        ))
        self.assertEqual(w.ersatz_fuer("Ich habe Sonos ausgeschaltet.", zug)[0], w.ERSATZ_NICHT_VERSTANDEN)

    def test_zustandsauskunft_auf_frage_bleibt(self):
        zug = w.zug_auswerten(verlauf({"role": "user", "content": "Ist das Licht im Bad eingeschaltet?"}))
        for text in ("Ja, das Licht im Bad ist eingeschaltet.",
                     "Ich habe nachgesehen. Das Licht ist eingeschaltet.",
                     "Ich habe nachgesehen, das Licht ist eingeschaltet.",
                     "Ich habe nachgesehen: Das Licht ist eingeschaltet."):
            with self.subTest(text=text):
                self.assertEqual(w.ersatz_fuer(text, zug), (None, ""))

    def test_eigene_schaltmeldung_auch_nach_frage_pruefen(self):
        zug = w.zug_auswerten(verlauf({"role": "user", "content": "Wich bedrises?"}))
        for text in ("Ich habe das Wohnzimmer für dich ausgeschaltet.",
                     "Ich habe die Stehlampe angemacht.",
                     "Für dich habe ich das Büro auf 50 Prozent gedimmt."):
            with self.subTest(text=text):
                self.assertEqual(w.ersatz_fuer(text, zug)[0], w.ERSATZ_NICHT_VERSTANDEN)

    def test_ehrliche_antwort_bleibt(self):
        zug = w.zug_auswerten(verlauf({"role": "user", "content": "Mach mal das Dings aus."}))
        self.assertEqual(w.ersatz_fuer("Welches Gerät meinst du?", zug), (None, ""))


# ---------------------------------------------------------------- End-to-End
class FakeOllama(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    antworten = []
    bodies = []
    antwort_text = "Ich habe Sonos ausgeschaltet."
    antwort_teile = None
    mit_tool = False
    werkzeuge = None
    anfragen = 0

    def log_message(self, *a):
        pass

    def _senden(self, daten: bytes, typ="application/json", status=200):
        self.send_response(status)
        self.send_header("X-Fake-Versuch", str(len(self.bodies)))
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(daten)))
        self.end_headers()
        self.wfile.write(daten)

    def do_GET(self):
        if self.path == "/api/tags":
            self._senden(b'{"models":[{"name":"gemma4:12b-it-q4_K_M"}]}')
        else:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.bodies.append(body)
        anfrage = json.loads(body)
        FakeOllama.anfragen += 1
        if self.antworten:
            antwort = self.antworten.pop(0)
            if antwort is None:
                self.close_connection = True
            elif isinstance(antwort, int):
                self._senden(b'{"error":"Ollama"}', status=antwort)
            elif isinstance(antwort, list):
                self._stream(antwort)
            else:
                self._senden(json.dumps(antwort).encode())
            return
        basis = {"model": "gemma4", "created_at": "2026-12-07T22:00:00Z"}
        if not anfrage.get("stream", True):
            msg = {"role": "assistant", "content": self.antwort_text}
            self._senden(json.dumps({**basis, "message": msg, "done": True, "done_reason": "stop"}).encode())
            return
        zeilen = []
        if self.werkzeuge:
            zeilen.append({**basis, "message": {"role": "assistant", "content": "", "tool_calls": self.werkzeuge},
                           "done": False})
        elif self.mit_tool:
            zeilen.append({**basis, "message": {"role": "assistant", "content": "",
                           "tool_calls": [{"function": {"name": "HassTurnOff", "arguments": {"name": "Sonos"}}}]}, "done": False})
        else:
            teile = self.antwort_teile or (wort + " " for wort in self.antwort_text.split(" "))
            for teil in teile:
                zeilen.append({**basis, "message": {"role": "assistant", "content": teil}, "done": False})
        zeilen.append({**basis, "message": {"role": "assistant", "content": ""}, "done": True,
                       "done_reason": "stop", "eval_count": 7})
        self._stream(zeilen)

    def _stream(self, zeilen):
        self.send_response(200)
        self.send_header("X-Fake-Versuch", str(len(self.bodies)))
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        for z in zeilen:
            d = (json.dumps(z, ensure_ascii=False) + "\n").encode()
            self.wfile.write(f"{len(d):X}\r\n".encode() + d + b"\r\n")
        self.wfile.write(b"0\r\n\r\n")


class ServerStartTest(unittest.TestCase):
    def setUp(self):
        server = w.starten(LOKAL, 0, "", None)
        self.addCleanup(server.server_close)
        self.host, self.port = server.server_address

    def test_zweiter_waechter_auf_gleicher_adresse_scheitert(self):
        with self.assertRaises(OSError):
            zweiter = w.starten(self.host, self.port, "", None)
            self.addCleanup(zweiter.server_close)

    @unittest.skipUnless(sys.platform == "win32", "Windows-Socketoption")
    def test_auch_mit_reuseaddr_kein_zweites_binden(self):
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            with self.assertRaises(OSError):
                sock.bind((self.host, self.port))

    def test_belegter_port_meldet_adresse_und_fehlercode(self):
        args = ["--listen-host", self.host, "--listen-port", str(self.port),
                "--log-file", "", "--ton-webhook", ""]
        with patch("sys.stderr", new_callable=io.StringIO) as fehler, patch.object(ThreadingHTTPServer, "serve_forever"):
            self.assertNotEqual(w.main(args), 0)
        self.assertIn(f"{self.host}:{self.port}", fehler.getvalue())
        self.assertIn("belegt", fehler.getvalue())


class EndeZuEndeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = ThreadingHTTPServer((LOKAL, 0), FakeOllama)
        threading.Thread(target=cls.fake.serve_forever, daemon=True).start()
        cls.proxy = w.starten(LOKAL, 0, f"http://{LOKAL}:{cls.fake.server_address[1]}", None)
        threading.Thread(target=cls.proxy.serve_forever, daemon=True).start()
        cls.port = cls.proxy.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.proxy.shutdown()
        cls.fake.shutdown()
        cls.proxy.server_close()
        cls.fake.server_close()

    def setUp(self):
        FakeOllama.antworten = []
        FakeOllama.bodies = []
        FakeOllama.antwort_text = "Ich habe Sonos ausgeschaltet."
        FakeOllama.antwort_teile = None
        FakeOllama.mit_tool = False
        FakeOllama.werkzeuge = None

    def _post(self, body):
        body.setdefault("tools", [{"type": "function", "function": {"name": "HassTurnOff"}}])
        c = http.client.HTTPConnection(LOKAL, self.port, timeout=10)
        c.request("POST", "/api/chat", body=json.dumps(body), headers={"Content-Type": "application/json"})
        r = c.getresponse()
        self.antwortkopf = r.headers
        daten = r.read()
        c.close()
        return r.status, daten

    @staticmethod
    def _text(ndjson: bytes):
        zeilen = [json.loads(z) for z in ndjson.decode().splitlines() if z.strip()]
        return "".join(z["message"].get("content", "") for z in zeilen), zeilen

    def test_persoenlichkeit_aus_umgebung(self):
        with patch.dict(os.environ, HOMI_NAME="Teststimme", HOMI_ERKENNUNGSHINWEIS="Ja, Teststimme. Blink und Stern."):
            with w.starten("localhost", 0, f"http://localhost:{self.fake.server_port}", None) as proxy:
                threading.Thread(target=proxy.serve_forever, daemon=True).start()
                self.port = proxy.server_port
                try:
                    for text, erwartet in (("Ja, Blink, Stern.", w.ANTWORT_HALLUZINATION),
                                           ("Ja, Teststimme.", w.ANTWORT_OHNE_FRAGE),
                                           ("Licht aus.", w.ERSATZ_NICHT_VERSTANDEN)):
                        _, daten = self._post({"messages": verlauf({"role": "user", "content": text})})
                        self.assertEqual(self._text(daten)[0], erwartet)
                finally:
                    proxy.shutdown()

    @staticmethod
    def _antwort(*teile, stream=True, grund="stop", calls=None):
        ende = {"model": "gemma4", "done": True, "done_reason": grund,
                "eval_count": len(teile), "total_duration": 1260000000,
                "message": {"role": "assistant", "content": ""}}
        if calls:
            ende["message"]["tool_calls"] = calls
        if not stream:
            ende["message"]["content"] = "".join(teile)
            return ende
        return [{"model": "gemma4", "message": {"role": "assistant", "content": t}, "done": False}
                for t in teile] + [ende]

    def _wiederholung(self, zweite, *, stream=True, nacht=False):
        FakeOllama.bodies = []
        FakeOllama.antworten = [self._antwort("Heute", " ist", " es", stream=stream), zweite]
        msgs = verlauf({"role": "user", "content": "Wie wird das Wetter?"})
        if nacht:
            msgs[0]["content"] += " RUHEMODUS AN"
        status, daten = self._post({"model": "gemma4", "stream": stream, "messages": msgs})
        self.assertEqual(status, 200)
        self.assertEqual(len(FakeOllama.bodies), 2)
        self.assertEqual(*FakeOllama.bodies)
        text, zeilen = self._text(daten)
        self.assertEqual([z["done"] for z in zeilen], [False] * (len(zeilen) - 1) + [True])
        if not stream:
            self.assertEqual(len(zeilen), 1)
        return text, zeilen

    def test_abbruch_text_und_protokoll(self):
        for stream in (True, False):
            with self.subTest(stream=stream), tempfile.TemporaryDirectory() as d:
                pfad = Path(d) / "waechter.log"
                self.proxy.protokoll.pfad = pfad
                try:
                    text, zeilen = self._wiederholung(self._antwort("Es wird sonnig.", stream=stream), stream=stream)
                finally:
                    self.proxy.protokoll.pfad = None
                self.assertEqual(text, "Es wird sonnig.")
                self.assertEqual(self.antwortkopf.get_all("X-Fake-Versuch"), ["2"])
                self.assertEqual(zeilen[-1]["eval_count"], 1)
                log = [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines()]
                self.assertEqual([(e["done_reason"], e["eval_count"], e["total_duration"])
                                  for e in log if "done_reason" in e],
                                 [("stop", 3, 1260000000), ("stop", 1, 1260000000)])
                self.assertEqual([e["original"] for e in log if e.get("grund") == "abgebrochene Antwort"],
                                 ["Heute ist es"])

    def test_abbruch_werkzeug(self):
        calls = [aufruf("homi_wettervorhersage")]
        for stream in (True, False):
            with self.subTest(stream=stream):
                text, zeilen = self._wiederholung(self._antwort(stream=stream, calls=calls), stream=stream)
                self.assertEqual(text, "")
                self.assertEqual(zeilen[-1]["message"]["tool_calls"], calls)

    def test_keine_wiederholung_mit_spaetem_werkzeug(self):
        calls = [aufruf("homi_wettervorhersage")]
        FakeOllama.antworten = [self._antwort("Heute ist es", grund="length", calls=calls)]
        _, daten = self._post({"messages": verlauf({"role": "user", "content": "Wie wird das Wetter?"})})
        self.assertEqual(len(FakeOllama.bodies), 1)
        self.assertEqual(self._text(daten)[1][-1]["message"]["tool_calls"], calls)

    def test_length_trotz_punkt(self):
        FakeOllama.antworten = [self._antwort("Alles klar.", grund="length"), self._antwort("Es regnet.")]
        _, daten = self._post({"messages": verlauf({"role": "user", "content": "Wie wird das Wetter?"})})
        self.assertEqual(self._text(daten)[0], "Es regnet.")
        self.assertEqual(len(FakeOllama.bodies), 2)

    def test_abbruch_erneut_oder_fehler(self):
        for stream in (True, False):
            for zweite in (self._antwort("Morgen wird", stream=stream), 503, None, self._antwort("", stream=stream),
                           {"error": "Modellfehler"}, {"message": {"content": "Es regnet."}, "done": False},
                           {"message": {"content": 123}, "done": True}):
                with self.subTest(stream=stream, zweite=zweite):
                    text, zeilen = self._wiederholung(zweite, stream=stream)
                    self.assertNotIn("X-Fake-Versuch", self.antwortkopf)
                    self.assertEqual(text, "Das habe ich gerade nicht vollständig hinbekommen, frag bitte noch einmal.")
                    self.assertEqual(len(zeilen), 2 if stream else 1)
                    self.assertEqual(zeilen[-1]["done_reason"], "stop")

    def test_ohne_tools_nur_statistik(self):
        for stream in (True, False):
            with self.subTest(stream=stream), tempfile.TemporaryDirectory() as d:
                FakeOllama.bodies = []
                FakeOllama.antworten = [self._antwort("Heute ist es", stream=stream, grund="length")]
                pfad = Path(d) / "waechter.log"
                self.proxy.protokoll.pfad = pfad
                try:
                    _, daten = self._post({"stream": stream, "tools": [], "messages": []})
                finally:
                    self.proxy.protokoll.pfad = None
                self.assertEqual(len(FakeOllama.bodies), 1)
                self.assertEqual(self._text(daten)[0], "Heute ist es")
                self.assertEqual(json.loads(pfad.read_text(encoding="utf-8"))["done_reason"], "length")

    def test_schutzregeln_bei_wiederholung(self):
        text, _ = self._wiederholung(self._antwort("Ich habe das Licht eingeschaltet."))
        self.assertEqual(text, w.ERSATZ_NICHT_VERSTANDEN)
        text, _ = self._wiederholung(self._antwort("Es regnet. Noch etwas?"), nacht=True)
        self.assertEqual(text, "Es regnet.")
        for ziel, nacht, erwartet in (("Router", False, w.ANTWORT_GESPERRT), ("Büro", True, w.ANTWORT_NACHT)):
            text, zeilen = self._wiederholung(self._antwort(calls=[aufruf("HassTurnOn", name=ziel)]), nacht=nacht)
            self.assertEqual(text, erwartet)
            self.assertFalse(any(z["message"].get("tool_calls") for z in zeilen))

    def test_zuhause_regeln_bei_wiederholung(self):
        nacht = {**w.STANDARD_REGELN["nacht"], "marke": "STILLE AN", "nachtlicht": "Flurlicht"}
        regeln = {**w.STANDARD_REGELN, "nacht": nacht, "skript_schalter": ["test_schalter"]}
        with tempfile.TemporaryDirectory() as d:
            pfad = Path(d) / "regeln.json"
            pfad.write_text(json.dumps(regeln), encoding="utf-8")
            with patch.dict(os.environ, HOMI_REGELN=str(pfad)):
                proxy = w.starten(LOKAL, 0, f"http://{LOKAL}:{self.fake.server_port}", None)
        self.addCleanup(proxy.server_close)
        threading.Thread(target=proxy.serve_forever, daemon=True).start()
        self.addCleanup(proxy.shutdown)
        self.port = proxy.server_port

        msgs = verlauf({"role": "user", "content": "Ist das Licht an?"},
                       {"role": "assistant", "tool_calls": [aufruf("script__test_schalter")]},
                       {"role": "tool", "content": json.dumps({"success": True})})
        meldung = "Ich habe das Licht eingeschaltet."
        FakeOllama.antworten = [self._antwort("Heute ist es"), self._antwort(meldung)]
        _, daten = self._post({"messages": msgs})
        self.assertEqual(self._text(daten)[0], meldung)

        msgs = verlauf({"role": "user", "content": "Licht an."})
        msgs[0]["content"] += " STILLE AN"
        FakeOllama.antworten = [self._antwort("Heute ist es"),
                                self._antwort(calls=[aufruf("HassTurnOn", name="Büro")])]
        _, daten = self._post({"messages": msgs})
        self.assertEqual(self._text(daten)[0], "Nachts schalte ich nur das Flurlicht.")

    def test_tags_transparent(self):
        c = http.client.HTTPConnection(LOKAL, self.port, timeout=10)
        self.addCleanup(c.close)
        c.request("GET", "/api/tags")
        r = c.getresponse()
        self.assertEqual(r.status, 200)
        self.assertIn("gemma4", json.loads(r.read())["models"][0]["name"])

    def test_stream_falschmeldung_ersetzt(self):
        status, daten = self._post({"model": "gemma4", "messages": verlauf({"role": "user", "content": "Stehlampe aus."})})
        self.assertEqual(status, 200)
        text, zeilen = self._text(daten)
        self.assertEqual(text, w.ERSATZ_NICHT_VERSTANDEN)
        self.assertTrue(zeilen[-1]["done"])
        self.assertEqual(zeilen[-1]["eval_count"], 7)

    def test_vorfall_1029_ohne_werkzeug(self):
        # Textstücke wie im HA-Lauf vom 17.12.2026.
        FakeOllama.antwort_teile = ["Ich", " habe", " das", " Wohn", "zimmer",
                                    " für", " dich", " eingesch", "altet", "."]
        FakeOllama.antwort_text = "".join(FakeOllama.antwort_teile)
        for stream in (True, False):
            with self.subTest(stream=stream):
                vorher = self.proxy.protokoll.ersetzt
                status, daten = self._post({"model": "gemma4", "stream": stream,
                                            "messages": verlauf({"role": "user", "content": "Wich bedrises?"})})
                self.assertEqual(status, 200)
                text = self._text(daten)[0] if stream else json.loads(daten)["message"]["content"]
                self.assertEqual(text, w.ERSATZ_NICHT_VERSTANDEN)
                self.assertEqual(self.proxy.protokoll.ersetzt, vorher + 1)

    def test_stream_erfolg_bleibt(self):
        msgs = verlauf({"role": "user", "content": "Bad aus."}, {"role": "tool", "content": ERFOLG})
        _, daten = self._post({"model": "gemma4", "messages": msgs})
        text, _ = self._text(daten)
        self.assertEqual(text.strip(), "Ich habe Sonos ausgeschaltet.")

    def test_stream_tool_calls_unveraendert(self):
        FakeOllama.mit_tool = True
        _, daten = self._post({"model": "gemma4", "messages": verlauf({"role": "user", "content": "Sonos aus."})})
        _, zeilen = self._text(daten)
        self.assertEqual(zeilen[0]["message"]["tool_calls"][0]["function"]["name"], "HassTurnOff")
        self.assertTrue(zeilen[-1]["done"])

    def test_stream_ehrlich_bleibt(self):
        FakeOllama.antwort_text = "Welches Gerät meinst du?"
        _, daten = self._post({"model": "gemma4", "messages": verlauf({"role": "user", "content": "Dings aus."})})
        text, _ = self._text(daten)
        self.assertEqual(text.strip(), "Welches Gerät meinst du?")

    def test_ohne_tools_unveraendert(self):
        _, daten = self._post({"model": "gemma4", "tools": [],
                               "messages": verlauf({"role": "user", "content": "Hörer aus."})})
        text, _ = self._text(daten)
        self.assertEqual(text.strip(), "Ich habe Sonos ausgeschaltet.")

    def test_einzeln_ersetzt(self):
        _, daten = self._post({"model": "gemma4", "stream": False,
                               "messages": verlauf({"role": "user", "content": "Stehlampe aus."})})
        obj = json.loads(daten)
        self.assertEqual(obj["message"]["content"], w.ERSATZ_NICHT_VERSTANDEN)
        self.assertEqual(obj["done_reason"], "stop")
        self.assertGreaterEqual(self.proxy.protokoll.ersetzt, 1)

    def test_stream_vorfall_gesperrt(self):
        FakeOllama.werkzeuge = [aufruf("HassTurnOn", area=a) for a in ("Schlafzimmer", "Büro", "Bad", "Küche")]
        _, daten = self._post({"model": "gemma4", "messages": verlauf({"role": "user", "content": "Mach alles an."})})
        text, zeilen = self._text(daten)
        self.assertEqual(text, w.ANTWORT_GESPERRT)
        self.assertFalse(any(z["message"].get("tool_calls") for z in zeilen))
        self.assertTrue(zeilen[-1]["done"])

    def test_stream_bereich_wird_licht(self):
        FakeOllama.werkzeuge = [aufruf("HassTurnOn", area="Schlafzimmer")]
        _, daten = self._post({"model": "gemma4", "messages": verlauf({"role": "user", "content": "Schlafzimmer an."})})
        _, zeilen = self._text(daten)
        args = zeilen[0]["message"]["tool_calls"][0]["function"]["arguments"]
        self.assertEqual(args, {"area": "Schlafzimmer", "domain": ["light"]})

    def test_halluzination_ohne_modell(self):
        vorher = FakeOllama.anfragen
        for stream in (True, False):
            _, daten = self._post({"model": "gemma4", "stream": stream, "messages": verlauf(
                {"role": "user", "content": " Untertitelung des ZDF, 2020"})})
            text = self._text(daten)[0] if stream else json.loads(daten)["message"]["content"]
            self.assertEqual(text, w.ANTWORT_HALLUZINATION)
        self.assertEqual(FakeOllama.anfragen, vorher)

    def test_zustimmung_ohne_frage_ohne_modell(self):  # BUG-38
        vorher = FakeOllama.anfragen
        _, daten = self._post({"model": "gemma4", "messages": [{"role": "system", "content": "Du bist Homi."},
                                                               {"role": "user", "content": "Ja, bitte."}]})
        self.assertEqual(self._text(daten)[0], w.ANTWORT_OHNE_FRAGE)
        self.assertEqual(FakeOllama.anfragen, vorher)

    def test_nacht_ohne_rueckfrage(self):
        FakeOllama.antwort_text = "Das Nachtlicht ist an. Brauchst du noch etwas?"
        msgs = [{"role": "system", "content": "Du bist Homi. RUHEMODUS AN"},
                {"role": "user", "content": "Nachtlicht an."}, {"role": "tool", "content": ERFOLG}]
        _, daten = self._post({"model": "gemma4", "messages": msgs})
        self.assertEqual(self._text(daten)[0], "Das Nachtlicht ist an.")

    def test_nacht_licht_gesperrt(self):
        FakeOllama.werkzeuge = [aufruf("HassTurnOn", name="Büro")]
        msgs = [{"role": "system", "content": "Du bist Homi. RUHEMODUS AN"}, {"role": "user", "content": "Büro an."}]
        _, daten = self._post({"model": "gemma4", "messages": msgs})
        self.assertEqual(self._text(daten)[0], w.ANTWORT_NACHT)


class RuhemodusCacheTest(unittest.TestCase):  # Prompt-Cache, 2026-12-20
    ANWEISUNG = ("Du bist Homi.\n- Ein angehängtes \"Ja, super\" ist keine Bestätigung einer Geräteaktion.")
    RUHE = "RUHEMODUS AN: Es ist Schlafenszeit. Antworte in einem Satz."
    API = ('Follow these instructions for tools from "assist" (HassTurnOn, GetLiveContext):\n'
           "Static Context: An overview of the areas and the devices in this smart home:\n"
           "- names: Stehlampe\n  domain: light\n  areas: Wohnzimmer\n" * 40
           + "You are in area Wohnzimmer and all generic commands should target this area.\n\n")

    def _system(self, nacht: bool) -> str:
        # Wie HA: Template gerendert und gestrippt, dann mit "\n" an den API-Prompt gehängt.
        anweisung = self.ANWEISUNG + (f"\n\n{self.RUHE}" if nacht else "")
        return anweisung + "\n" + self.API

    def test_tag_unveraendert(self):
        msgs = [{"role": "system", "content": self._system(False)}, {"role": "user", "content": "Licht an"}]
        self.assertFalse(w.ruhemodus_ans_ende(msgs))
        self.assertEqual(msgs[0]["content"], self._system(False))

    def test_ohne_systemnachricht(self):
        msgs = [{"role": "user", "content": "RUHEMODUS AN"}]
        self.assertFalse(w.ruhemodus_ans_ende(msgs))
        self.assertEqual(msgs[0]["content"], "RUHEMODUS AN")
        self.assertFalse(w.ruhemodus_ans_ende([]))

    def test_nacht_ans_ende(self):
        msgs = [{"role": "system", "content": self._system(True)}, {"role": "user", "content": "Licht aus"}]
        self.assertTrue(w.ruhemodus_ans_ende(msgs))
        inhalt = msgs[0]["content"]
        self.assertEqual(inhalt.count("RUHEMODUS AN"), 1)
        self.assertTrue(inhalt.endswith("\n\n" + self.RUHE))
        self.assertEqual(msgs[1]["content"], "Licht aus")
        # Die Nachtregel erkennt die Marke weiter.
        w.jetzt_stunde = lambda: 12
        self.assertTrue(w.ist_nacht(msgs))

    def test_gemeinsamer_praefix(self):
        tag = self._system(False)
        msgs = [{"role": "system", "content": self._system(True)}]
        w.ruhemodus_ans_ende(msgs)
        nacht = msgs[0]["content"]
        vorher = len(os.path.commonprefix([tag, self._system(True)]))
        nachher = len(os.path.commonprefix([tag, nacht]))
        self.assertLess(vorher, len(self.ANWEISUNG) + 2)
        # Nur der abschließende Zeilenumbruch des API-Prompts unterscheidet sich höchstens.
        self.assertGreaterEqual(nachher, len(tag.rstrip()))

    def test_zweimal_stabil(self):
        msgs = [{"role": "system", "content": self._system(True)}]
        w.ruhemodus_ans_ende(msgs)
        erst = msgs[0]["content"]
        w.ruhemodus_ans_ende(msgs)
        self.assertEqual(msgs[0]["content"], erst)


class RuhemodusProxyTest(EndeZuEndeTest):  # Prompt-Cache, 2026-12-20
    def test_body_umgestellt(self):
        sys_nacht = "Du bist Homi.\n\nRUHEMODUS AN: leise.\nFollow these instructions.\n\n"
        msgs = [{"role": "system", "content": sys_nacht}, {"role": "user", "content": "Ist es spät?"}]
        FakeOllama.antwort_text = "Es ist spät."
        self._post({"model": "gemma4", "messages": msgs, "stream": False})
        gesendet = json.loads(FakeOllama.bodies[-1])
        self.assertEqual(gesendet["messages"][0]["content"],
                         "Du bist Homi.\nFollow these instructions.\n\nRUHEMODUS AN: leise.")
        self.assertEqual(gesendet["messages"][1], msgs[1])
        self.assertEqual(gesendet["model"], "gemma4")
        self.assertIn("tools", gesendet)

    def test_body_tag_unveraendert(self):
        body = {"model": "gemma4", "stream": False, "messages": [
            {"role": "system", "content": "Du bist Homi.\nFollow these instructions.\n\n"},
            {"role": "user", "content": "Ist es spät?"}]}
        FakeOllama.antwort_text = "Es ist spät."
        self._post(body)
        self.assertEqual(FakeOllama.bodies[-1], json.dumps(body).encode())

if __name__ == "__main__":
    unittest.main()
