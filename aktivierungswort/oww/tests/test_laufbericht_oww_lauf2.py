import argparse
import tempfile
import unittest
from pathlib import Path

from oww import abnahme_oww as abnahme
from oww import laufbericht_oww_lauf2 as lauf2
from oww.laufbericht_oww import QUELLEN


class Lauf2BerichtTest(unittest.TestCase):
    def setUp(self):
        self.clips = [{"gruppe": "alt_positiv"}] * 3 + [
            {"gruppe": gruppe, "bedingung": "2m_normal_tv" if gruppe == "neu_raster" else ""}
            for gruppe in abnahme.CLIPSPALTEN if gruppe not in ("alt_positiv", "tv")
        ]
        self.spuren = [{"gruppe": spur, "samples": 7 * 3600 * abnahme.RATE}
                       for spur in abnahme.SPUREN]
        self.manifest = {"schema": 1, "kurz": False, "clips": self.clips, "spuren": self.spuren}
        self.cache_id = "test-cache"
        self.v2 = self.messung("v2", [0.98], [0.99, 0.99, 0.98], [2])
        self.v5 = self.messung("v5", [0.99], [1.0, 0.98, 0.98], [3])
        self.lauf1 = self.messung("openWakeWord", [0.90, 0.95], [0.96, 0.95, 0.90], [120, 110])
        self.oww = self.messung(
            "openWakeWord",
            abnahme.OWW_SCHWELLEN,
            [0.995, 0.985, 0.955],
            [3] * (len(abnahme.OWW_SCHWELLEN) - 4) + [2, 1, 1, 0],
        )

    def messung(self, name, schwellen, alte_maxima, dinner):
        erg = abnahme.ergebnis(self.cache_id, name, schwellen)
        erg["clip_maxima"] = alte_maxima + [1.0] * (len(self.clips) - len(alte_maxima))
        erg["spur_ereignisse"]["dinner_party"] = dinner
        return erg

    def test_schwellenwahl_bevorzugt_treffer_dann_fehlstarts_dann_niedrige_schwelle(self):
        wahl = lauf2.schwellenwahl(self.oww, self.v2, [0, 1, 2])
        self.assertEqual(self.oww["schwellen"][wahl], 0.97)
        self.oww["spur_ereignisse"]["dinner_party"][-4:] = [2, 3, 3, 0]
        wahl = lauf2.schwellenwahl(self.oww, self.v2, [0, 1, 2])
        self.assertEqual(self.oww["schwellen"][wahl], 0.96)

    def test_kriterium_verlangt_beide_grenzen_gleichzeitig(self):
        self.oww["spur_ereignisse"]["dinner_party"][-4:] = [3, 3, 3, 0]
        zeilen = lauf2.messbericht(self.manifest, self.cache_id, self.v2, self.v5, self.oww, self.lauf1)
        self.assertIn("keine Schwelle erfüllt das Kriterium", "\n".join(zeilen))
        self.assertFalse(any(zeile.startswith("| Lauf 2 @") for zeile in zeilen))

    def test_hauptlauf_verlangt_lauf1_auf_demselben_cache(self):
        with self.assertRaisesRegex(ValueError, "Hauptlauf benötigt"):
            lauf2.messbericht(self.manifest, self.cache_id, self.v2, self.v5, self.oww, None)
        self.lauf1["cache_id"] = "anderer Cache"
        with self.assertRaisesRegex(ValueError, "anderen WAV-Cache"):
            lauf2.messbericht(self.manifest, self.cache_id, self.v2, self.v5, self.oww, self.lauf1)
        self.manifest["kurz"] = True
        lauf2.messbericht(self.manifest, self.cache_id, self.v2, self.v5, self.oww, None)

    def test_bericht_enthaelt_training_vergleich_und_schwellenkurve(self):
        with tempfile.TemporaryDirectory() as temp:
            ordner = Path(temp)
            args = argparse.Namespace(cache=ordner, mww=ordner / "mww.json", oww=ordner / "oww.json",
                                      lauf1=ordner / "alt.json", daten=ordner / "daten.json",
                                      modelle=ordner, aus=ordner / "ABNAHME_oww_lauf2.md")
            abnahme.schreibe_json(ordner / "manifest.json", self.manifest)
            _, cache_id = abnahme.lies_manifest(ordner)
            for erg in (self.v2, self.v5, self.oww, self.lauf1):
                erg["cache_id"] = cache_id
            abnahme.schreibe_json(args.mww, [self.v2, self.v5])
            abnahme.schreibe_json(args.oww, [self.oww])
            abnahme.schreibe_json(args.lauf1, [self.lauf1])
            abnahme.schreibe_json(args.daten, {
                **{name: dict.fromkeys(QUELLEN, 1) for name in
                   ("wav_verfuegbar", "wav_nach_pruefung", "wav_verwendet", "merkmalsfenster")},
                "pruefung": {
                    "trainingsclips_geprueft": 6,
                    "test_wavs_geprueft": 5,
                    "dateinamen_schnittmenge": 0,
                    "dateipfade_schnittmenge": 0,
                    "gehaltene_stimmen_schnittmenge": 0,
                    "piper_homi_stimme_geteilt": True,
                    "ausgeschlossen": {"name_oder_datei": 0, "gehaltene_stimme": 0, "v5_fern_testmusik": 0},
                    "augmentierung_dateipfade_schnittmenge": {"mit_rirs": 0, "audioset_16k": 0, "fma_16k": 0},
                },
                "augmentierung": {"mit_rirs": 1, "audioset_16k": 1, "fma_16k": 1},
            })
            abnahme.schreibe_json(ordner / "train.json", {
                "schritte": 60_000,
                "phasen": [{"schritte": n, "max_negative_weight": w}
                           for n, w in ((50_000, 1500), (5000, 3000), (5000, 6000))],
                "batchgroessen": [1024, 50, 50],
                "acav_genutzte_fenster": 20,
                "acav_verfuegbare_fenster": 20,
                "validierung": {
                    "stunden": 10.0, "merkmalsrahmen": 100, "bewertete_fenster": 85,
                    "checkpoint_schwelle": 0.50, "ziel_fehlstarts_pro_stunde": 0.20, "ziel_erreicht": False,
                    "ausgewaehlter_checkpoint": {"schritt": 42, "fehlstarts_pro_stunde": 0.30,
                                                 "fehlfenster": 3, "recall": 0.95},
                },
            })
            abnahme.schreibe_json(ordner / "pruefung.json", {"onnx": {"bloecke": 3, "max_score": 0.75}})
            lauf2.bericht(args)
            bericht = args.aus.read_text(encoding="utf-8")

        for schwelle in (0.95, 0.96, 0.97, 0.98, 0.99):
            self.assertIn(f"| {schwelle:.2f} |", bericht)
        self.assertIn("| Lauf 1 @ 0.95 | 33.3% (1/3)", bericht)
        self.assertIn("| Lauf 2 @ 0.97 | 66.7% (2/3)", bericht)
        self.assertIn("Die beste Schwelle für Lauf 2 ist **0.97**", bericht)
        self.assertIn("50000 + 5000 + 5000 Schritte", bericht)
        self.assertIn("Obergrenzen 1500, 3000, 6000", bericht)
        self.assertIn("wurde verfehlt", bericht)
        self.assertIn("Checkpoint aus Schritt 42", bericht)
        self.assertIn("openwakeword.Model", bericht)
        self.assertIn("`echt/roh` ist leer (siehe #64)", bericht)
        self.assertIn("## Empfehlung (Claude)", bericht)


if __name__ == "__main__":
    unittest.main()
