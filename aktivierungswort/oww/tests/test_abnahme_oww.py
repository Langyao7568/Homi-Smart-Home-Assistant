import argparse
import tempfile
import unittest
from pathlib import Path

import numpy as np

from oww import abnahme_oww as abnahme


class AbnahmeTest(unittest.TestCase):
    def test_strikter_schwellwert_und_cooldown(self):
        scores = np.array([0.5, 0.6, 0.9, 0.5, 0.8, 0.9])
        self.assertEqual(abnahme.eventzahl(scores, schwelle=0.5, cooldown=3), 2)
        self.assertEqual(abnahme.eventzahl(scores, schwelle=0.5, cooldown=3, start=3), 1)

    def test_schwellenwahl_und_gemeinsamer_cache(self):
        with tempfile.TemporaryDirectory() as temp:
            ordner = Path(temp)
            args = argparse.Namespace(cache=ordner, mww=ordner / "mww.json", oww=ordner / "oww.json",
                                      aus=ordner / "abnahme.md", training=None)
            clips = [{"gruppe": gruppe, "bedingung": "2m_normal_tv" if gruppe == "neu_raster" else ""}
                     for gruppe in abnahme.CLIPSPALTEN if gruppe != "tv"]
            spuren = [{"gruppe": spur, "samples": 3600 * abnahme.RATE} for spur in abnahme.SPUREN]
            abnahme.schreibe_json(ordner / "manifest.json", {"schema": 1, "kurz": True,
                                                           "clips": clips, "spuren": spuren})
            _, cache_id = abnahme.lies_manifest(ordner)

            def modell(name, schwellen, dinner):
                ergebnis = abnahme.ergebnis(cache_id, name, schwellen)
                ergebnis["clip_maxima"] = [0.99] * len(clips)
                ergebnis["spur_ereignisse"]["dinner_party"] = dinner
                return ergebnis

            abnahme.schreibe_json(args.mww, [modell("v2", (0.98,), [1]), modell("v5", (0.99,), [0])])
            oww = modell("openWakeWord", abnahme.OWW_SCHWELLEN,
                         [2, 1] + [0] * (len(abnahme.OWW_SCHWELLEN) - 2))
            abnahme.schreibe_json(args.oww, [oww])
            abnahme.bericht(args)
            text = args.aus.read_text(encoding="utf-8")
            self.assertIn("Gewählte openWakeWord-Schwelle 0.15", text)
            self.assertIn("| openWakeWord @ 0.15 |", text)
            self.assertIn("| 0.95 |", text)
            self.assertIn("1.00 (1)", text)
            oww["spur_ereignisse"]["dinner_party"] = [2] * len(abnahme.OWW_SCHWELLEN)
            abnahme.schreibe_json(args.oww, [oww])
            abnahme.bericht(args)
            self.assertIn("Keine getestete openWakeWord-Schwelle", args.aus.read_text(encoding="utf-8"))
            oww["cache_id"] = "anderer Cache"
            abnahme.schreibe_json(args.oww, [oww])
            with self.assertRaisesRegex(ValueError, "anderen WAV-Cache"):
                abnahme.bericht(args)


if __name__ == "__main__":
    unittest.main()
