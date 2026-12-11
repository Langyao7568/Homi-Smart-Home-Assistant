"""Tests für die deutsche Sprechform (pytest oder python -m unittest)."""

import unittest

from zahlen_de import number_words, ordinal_words, speak_numbers


class ZahlwortTest(unittest.TestCase):
    def test_ganze_zahlen(self):
        cases = {
            0: "null", 1: "eins", 7: "sieben", 16: "sechzehn", 17: "siebzehn",
            21: "einundzwanzig", 30: "dreißig", 99: "neunundneunzig", 100: "hundert",
            101: "hunderteins", 121: "hunderteinundzwanzig", 200: "zweihundert",
            1000: "tausend", 1001: "tausendeins", 2026: "zweitausendsechsundzwanzig",
            21000: "einundzwanzigtausend", 101000: "hunderteintausend",
            999999: "neunhundertneunundneunzigtausendneunhundertneunundneunzig",
            1000000: "eine Million", 2500000: "zwei Millionen fünfhunderttausend",
        }
        for number, words in cases.items():
            with self.subTest(number=number):
                self.assertEqual(number_words(number), words)

    def test_ordnungszahlen(self):
        self.assertEqual(ordinal_words(1), "erster")
        self.assertEqual(ordinal_words(3), "dritter")
        self.assertEqual(ordinal_words(7), "siebter")
        self.assertEqual(ordinal_words(8, "ten"), "achten")
        self.assertEqual(ordinal_words(12), "zwölfter")
        self.assertEqual(ordinal_words(20, "te"), "zwanzigste")
        self.assertEqual(ordinal_words(31, "ten"), "einunddreißigsten")


class SprechformTest(unittest.TestCase):
    def check(self, text, expected):
        self.assertEqual(speak_numbers(text), expected)

    def test_echte_ha_antworten(self):
        self.check("Es ist jetzt 20:32 Uhr.", "Es ist jetzt zwanzig Uhr zweiunddreißig.")
        self.check("-0,5 Grad und klare Nacht", "minus null Komma fünf Grad und klare Nacht")
        self.check("24,1 °C", "vierundzwanzig Komma eins Grad")
        self.check("46 % Luftfeuchte", "sechsundvierzig Prozent Luftfeuchte")

    def test_uhrzeiten(self):
        self.check("um 8:00", "um acht Uhr")
        self.check("um 8:00 Uhr.", "um acht Uhr.")
        self.check("0:05 Uhr", "null Uhr fünf")
        self.check("1:01", "ein Uhr eins")
        self.check("23:59 Uhr", "dreiundzwanzig Uhr neunundfünfzig")
        self.check("von 20:00-22:30", "von zwanzig Uhr bis zweiundzwanzig Uhr dreißig")

    def test_ungueltige_uhrzeit_bleibt_zahl(self):
        self.check("Spielstand 25:61", "Spielstand fünfundzwanzig:einundsechzig")

    def test_negativ_dezimal_und_einheiten(self):
        self.check("Draußen sind -1 °C.", "Draußen sind minus eins Grad.")
        self.check("Draußen sind −3°.", "Draußen sind minus drei Grad.")
        self.check("21.5 Grad", "einundzwanzig Komma fünf Grad")
        self.check("100%", "hundert Prozent")
        self.check("1.250 Watt", "tausendzweihundertfünfzig Watt")
        self.check("3-4 Tage", "drei bis vier Tage")

    def test_bindestrich_bleibt(self):
        self.check("WLAN-Steckdose", "WLAN-Steckdose")
        self.check("Raum E-2", "Raum E-zwei")

    def test_datum(self):
        self.check("am 7.12. um 8:00 Uhr", "am siebten Zwölften um acht Uhr")
        self.check("Heute ist der 7.12.", "Heute ist der siebte Zwölfte")
        self.check("7.12.2026", "siebter Zwölfter zweitausendsechsundzwanzig")
        self.check("am 1. Dezember", "am ersten Dezember")

    def test_text_ohne_zahlen_unveraendert(self):
        text = "Das Licht im Wohnzimmer ist an. Gute Nacht!"
        self.assertIs(speak_numbers(text), text)


class SatzgrenzenTest(unittest.TestCase):
    """take_sentences normalisiert erst den fertigen Satz, auch über Chunk-Grenzen."""

    @classmethod
    def setUpClass(cls):
        try:
            from server import take_sentences
        except ImportError as error:  # regex/wyoming fehlen außerhalb der Dienst-venv
            raise unittest.SkipTest(f"server.py nicht importierbar: {error}") from error
        cls.take_sentences = staticmethod(take_sentences)

    def stream(self, chunks):
        spoken, pending = [], ""
        for chunk in chunks:
            sentences, pending = self.take_sentences(pending + chunk, final=False)
            spoken += sentences
        sentences, _ = self.take_sentences(pending, final=True)
        return spoken + sentences

    def test_uhrzeit_ueber_chunks(self):
        self.assertEqual(
            self.stream(["Es ist jetzt 20:", "32 Uhr."]),
            ["Es ist jetzt zwanzig Uhr zweiunddreißig."],
        )

    def test_dezimal_ueber_chunks(self):
        self.assertEqual(
            self.stream(["Im Bad sind es 21.", "5 Grad warm."]),
            ["Im Bad sind es einundzwanzig Komma fünf Grad warm."],
        )

    def test_datum_ist_kein_satzende(self):
        self.assertEqual(
            self.stream(["Der Termin ist am 7. Dezember um 9:30 Uhr. ", "Soll ich erinnern?"]),
            ["Der Termin ist am siebten Dezember um neun Uhr dreißig.", "Soll ich erinnern?"],
        )

    def test_satz_ohne_zahl(self):
        self.assertEqual(
            self.stream(["Das Licht ist an. ", "Gute Nacht!"]),
            ["Das Licht ist an.", "Gute Nacht!"],
        )


if __name__ == "__main__":
    unittest.main()
