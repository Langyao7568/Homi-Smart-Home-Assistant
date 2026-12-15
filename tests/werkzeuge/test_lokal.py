import json
import os
import runpy
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "werkzeuge"))
import lokal
from zuhause_aus_lokal import beschreibung


class LokalTest(unittest.TestCase):
    def setUp(self):
        ordner = self.enterContext(tempfile.TemporaryDirectory())
        self.datei = Path(ordner) / "homi.lokal.json"
        self.toml = Path(ordner) / "zuhause" / "zuhause.toml"
        self.toml.parent.mkdir()
        self.werte = json.loads((REPO / "homi.lokal.beispiel.json").read_text(encoding="utf-8"))
        self.enterContext(patch.object(lokal, "_DATEI", self.datei))
        self.enterContext(patch.dict(os.environ, clear=True))

    def test_einzelkopie_ohne_zuhause_modul(self):
        ordner = self.datei.parent / "werkzeuge"
        ordner.mkdir()
        kopie = shutil.copyfile(lokal.__file__, ordner / "lokal.py")
        self.datei.write_text('{"PC2_HOST": "datei.example"}', encoding="utf-8")
        with patch.dict(sys.modules, {"zuhause": None}):
            lokaler_wert = runpy.run_path(str(kopie))["lokaler_wert"]
            self.assertEqual(lokaler_wert("PC2_HOST"), "datei.example")
            os.environ["HOMI_PC2_HOST"] = "umgebung.example"
            self.assertEqual(lokaler_wert("PC2_HOST"), "umgebung.example")

    def test_umgebung_hat_vorrang(self):
        self.datei.write_text('{"PC2_HOST": "datei.example"}', encoding="utf-8")
        self.toml.write_text(beschreibung(self.werte), encoding="utf-8")
        os.environ["HOMI_PC2_HOST"] = "umgebung.example"
        self.assertEqual(lokal.lokaler_wert("PC2_HOST"), "umgebung.example")

    def test_alle_schluessel_mit_und_ohne_zuhause_beschreibung(self):
        self.assertEqual(len(self.werte), 12)
        rueckweg = {name: "alt-" + wert for name, wert in self.werte.items()}
        self.datei.write_text(json.dumps(rueckweg), encoding="utf-8-sig")
        self.assertEqual({name: lokal.lokaler_wert(name) for name in self.werte}, rueckweg)
        self.toml.write_text(beschreibung(self.werte), encoding="utf-8")
        self.assertEqual({name: lokal.lokaler_wert(name) for name in self.werte}, self.werte)
        for name in self.werte:
            variable = name if name == "HA_URL" else "HOMI_" + name
            os.environ[variable] = "umgebung"
            self.assertEqual(lokal.lokaler_wert(name), "umgebung")

    def test_alternativer_pfad_und_rueckweg_fuer_einzelne_werte(self):
        self.datei.write_text('{"PC2_HOST": "alt.example"}', encoding="utf-8")
        self.toml.write_text(beschreibung(self.werte), encoding="utf-8")
        alternativ = self.datei.with_name("anderes.toml")
        beispiel = (REPO / "zuhause" / "beispiel.toml").read_text(encoding="utf-8")
        alternativ.write_text(beispiel.replace('PC2_HOST = "pc2.example"', ""), encoding="utf-8")
        os.environ["HOMI_ZUHAUSE"] = str(alternativ)
        os.environ["HA_URL"] = " "
        self.assertEqual(lokal.ha_websocket_url(), "wss://ha.example/api/websocket")
        self.assertEqual(lokal.lokaler_wert("PC2_HOST"), "alt.example")

    def test_fehlerhafte_beschreibung_wird_nicht_uebergangen(self):
        self.datei.write_text('{"PC2_HOST": "alt.example"}', encoding="utf-8")
        self.toml.write_text("[fehler", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "Zuhause-Beschreibung.*TOML"):
            lokal.lokaler_wert("PC2_HOST")

    def test_datei_bei_leerer_umgebung(self):
        self.datei.write_text('{"PC2_HOST": "datei.example"}', encoding="utf-8")
        os.environ["HOMI_PC2_HOST"] = " "
        self.assertEqual(lokal.lokaler_wert("PC2_HOST"), "datei.example")

    def test_schluessel_fehlt(self):
        self.datei.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, r"HOMI_PC2_HOST.*homi\.lokal\.beispiel\.json"):
            lokal.lokaler_wert("PC2_HOST")

    def test_datei_fehlt(self):
        with self.assertRaisesRegex(SystemExit, r"HA_URL.*zuhause/zuhause\.toml.*homi\.lokal\.beispiel\.json"):
            lokal.lokaler_wert("HA_URL")
        os.environ["HA_URL"] = "https://ha.example/"
        self.assertEqual(lokal.ha_websocket_url(), "wss://ha.example/api/websocket")

    def test_fehlerhafte_datei(self):
        self.datei.write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, r"JSON-Objekt.*homi\.lokal\.beispiel\.json"):
            lokal.lokaler_wert("HA_URL")


if __name__ == "__main__":
    unittest.main()
