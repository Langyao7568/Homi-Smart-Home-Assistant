import argparse
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch
from scipy.io import wavfile

from oww import trainieren_oww_lauf2 as training


class TrainingLauf2Test(unittest.TestCase):
    def test_acav_zaehler_und_umlauf(self):
        strom = training.Merkmalsstrom(np.arange(7))
        np.testing.assert_array_equal(strom.batch(5), [0, 1, 2, 3, 4])
        np.testing.assert_array_equal(strom.batch(5), [5, 6, 0, 1, 2])
        self.assertEqual(strom.gelesen, 10)

    def test_checkpoint_ziel_und_fallback(self):
        def punkt(rate, recall):
            return {"fehlstarts_pro_stunde": rate, "recall": recall}

        kandidaten = [punkt(0.1, 0.6), punkt(0.2, 0.8), punkt(0.3, 0.99)]
        self.assertEqual(min(kandidaten, key=training.checkpoint_rang), kandidaten[1])
        kandidaten = [punkt(0.3, 0.4), punkt(0.4, 0.99), punkt(0.3, 0.5)]
        self.assertEqual(min(kandidaten, key=training.checkpoint_rang), kandidaten[2])

    def test_validierungsgrenze_und_letzter_teilbatch(self):
        fenster = np.zeros((5, 16, 96), dtype=np.float32)
        fenster[:, 0, 0] = [0.1, 0.5, 0.9, 0.1, 0.6]
        with patch.object(training, "VALIDIERUNGSBATCH", 3):
            self.assertEqual(training.bewerten(lambda x: x[:, 0, 0], fenster), 3)

    def test_kurztraining_mit_npy_und_onnx_export(self):
        threads = torch.get_num_threads()
        self.addCleanup(torch.set_num_threads, threads)
        torch.set_num_threads(2)
        rng = np.random.default_rng(42)
        with tempfile.TemporaryDirectory() as temp:
            ordner = Path(temp)
            args = argparse.Namespace(features=ordner, acav=ordner / "acav.npy",
                                      validation=ordner / "validierung.npy", output=ordner / "modelle",
                                      probe=ordner / "probe.wav", kurz=True)
            np.save(ordner / "positiv.npy", rng.normal(size=(11, 16, 96)).astype(np.float32))
            np.save(ordner / "negativ.npy", rng.normal(size=(13, 16, 96)).astype(np.float32))
            np.save(args.acav, rng.normal(size=(17, 16, 96)).astype(np.float16))
            np.save(args.validation, rng.normal(size=(16, 96)).astype(np.float32))
            wavfile.write(args.probe, 16000, np.zeros(3456, dtype=np.int16))

            def dummy_wav_pruefung(pfad, pcm, backend):
                self.assertEqual(pfad.name, "hey_homi.onnx")
                self.assertTrue(pfad.is_file())
                self.assertEqual(backend, "onnx")
                self.assertEqual(pcm.size % 1280, 0)
                return {"ok": True, "hinweis": "simulierte WAV-Prüfung"}

            with patch.object(training.lauf1, "wav_pruefen", side_effect=dummy_wav_pruefung) as pruefung:
                with contextlib.redirect_stdout(io.StringIO()):
                    training.trainieren(args)
                pruefung.assert_called_once()

            self.assertTrue((args.output / "hey_homi.onnx").is_file())
            info = json.loads((args.output / "train.json").read_text(encoding="utf-8"))
            self.assertEqual(info["schritte"], sum(training.KURZ_PHASEN))
            self.assertGreater(info["optimizer_updates"], 0)
            self.assertEqual(info["acav_genutzte_fenster"], 17)
            self.assertEqual(info["validierung"]["bewertete_fenster"], 1)
            self.assertLessEqual(info["validierung"]["ausgewaehlter_checkpoint"]["schritt"], info["schritte"])

            args.kurz = False
            with self.assertRaisesRegex(ValueError, "vollständigen offiziellen"):
                training.trainieren(args)


if __name__ == "__main__":
    unittest.main()
