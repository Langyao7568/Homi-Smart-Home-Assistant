import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "werkzeuge"))
from pruefe_oeffentlich import finde_befunde


class OrbitGeneratorTest(unittest.TestCase):
    def setUp(self):
        kopie = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.ha_config = kopie / "ha-config"
        self.ha_config.mkdir()
        (kopie / "werkzeuge").mkdir()
        self.generator = self.ha_config / "gen_homi_orbit.py"
        shutil.copyfile(REPO / "ha-config" / self.generator.name, self.generator)
        for modul in ("lokal.py", "pruefe_oeffentlich.py"):
            shutil.copyfile(REPO / "werkzeuge" / modul, kopie / "werkzeuge" / modul)
        self.sauger = "vacuum.roborock_" + "zz_" + "246831"
        self.ip = ".".join(map(str, (192, 168, 23, 45)))
        (kopie / "homi.lokal.json").write_text(json.dumps({
            "SAUGER_ENTITAET": self.sauger,
            "HA_URL": "http://" + self.ip,
        }), encoding="utf-8")
        self.umgebung = os.environ.copy()
        self.umgebung.pop("HOMI_SAUGER_ENTITAET", None)
        self.umgebung.pop("HA_URL", None)
        self.oeffentlich = self.ha_config / "dashboard-homi-orbit.json"
        self.lokal = self.ha_config / "lokal" / self.oeffentlich.name

    def generiere(self, *argumente):
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-B", str(self.generator), *argumente],
            cwd=self.ha_config.parent, env=self.umgebung, capture_output=True, encoding="utf-8",
        )

    def test_standardpfade_und_oeffentlicher_inhalt(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        oeffentlich = self.oeffentlich.read_bytes()
        lokal = self.lokal.read_bytes()
        self.assertIn(b"vacuum.SAUGER", oeffentlich)
        self.assertFalse(list(finde_befunde(oeffentlich.decode("utf-8"))))
        self.assertTrue(lokal.replace(self.sauger.encode("utf-8"), b"vacuum.SAUGER") == oeffentlich)
        self.assertEqual(len(json.loads(oeffentlich)["views"]), len(json.loads(lokal)["views"]))

    def test_andere_oeffentliche_ausgabe(self):
        ausgabe = self.ha_config.parent / "export.json"
        ergebnis = self.generiere(str(ausgabe))
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        self.assertIn(b"vacuum.SAUGER", ausgabe.read_bytes())
        self.assertIn(self.sauger.encode("utf-8"), self.lokal.with_name(ausgabe.name).read_bytes())

    def test_interne_adresse_und_fremde_geraetenummer_verhindern_ausgabe(self):
        quelltext = self.generator.read_text(encoding="utf-8")
        self.oeffentlich.write_bytes(b"vorheriger Stand")
        for wert in (self.ip, "vacuum.roborock_" + "zz_" + "82364"):
            with self.subTest(wert=wert):
                self.generator.write_text(
                    quelltext.replace('if __name__ == "__main__":', f'config["probe"] = {wert!r}\n\n'
                                      'if __name__ == "__main__":'),
                    encoding="utf-8",
                )
                ergebnis = self.generiere()
                self.assertEqual(ergebnis.returncode, 1, ergebnis.stderr)
                self.assertIn("vertraulichen Wert", ergebnis.stderr)
                self.assertNotIn(wert, ergebnis.stderr)
                self.assertEqual(self.oeffentlich.read_bytes(), b"vorheriger Stand")
                self.assertFalse(self.lokal.exists())


if __name__ == "__main__":
    unittest.main()
