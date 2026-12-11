import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "werkzeuge"))
import lokal


class LokalTest(unittest.TestCase):
    def setUp(self):
        ordner = self.enterContext(tempfile.TemporaryDirectory())
        self.datei = Path(ordner) / "homi.lokal.json"
        self.enterContext(patch.object(lokal, "_DATEI", self.datei))
        self.enterContext(patch.dict(os.environ, clear=True))

    def test_umgebung_hat_vorrang(self):
        self.datei.write_text('{"PC2_HOST": "datei.example"}', encoding="utf-8")
        os.environ["HOMI_PC2_HOST"] = "umgebung.example"
        self.assertEqual(lokal.lokaler_wert("PC2_HOST"), "umgebung.example")

    def test_datei_bei_leerer_umgebung(self):
        self.datei.write_text('{"PC2_HOST": "datei.example"}', encoding="utf-8")
        os.environ["HOMI_PC2_HOST"] = " "
        self.assertEqual(lokal.lokaler_wert("PC2_HOST"), "datei.example")

    def test_schluessel_fehlt(self):
        self.datei.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, r"HOMI_PC2_HOST.*homi\.lokal\.beispiel\.json"):
            lokal.lokaler_wert("PC2_HOST")

    def test_datei_fehlt(self):
        with self.assertRaisesRegex(SystemExit, r"HA_URL.*homi\.lokal\.beispiel\.json"):
            lokal.lokaler_wert("HA_URL")
        os.environ["HA_URL"] = "https://ha.example/"
        self.assertEqual(lokal.ha_websocket_url(), "wss://ha.example/api/websocket")

    def test_fehlerhafte_datei(self):
        self.datei.write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, r"JSON-Objekt.*homi\.lokal\.beispiel\.json"):
            lokal.lokaler_wert("HA_URL")


if __name__ == "__main__":
    unittest.main()
