"""Kleine synthetische Grenzfälle ohne Dienst und Modell."""

import unittest

import numpy as np

from auswerten import kennzahlen, pruefe_antwort
from messen import signal


class Messung(unittest.TestCase):
    def test_ton_nach_unterlauf(self):
        # 30 ms Stille. Paket 2 kommt 5 ms, Paket 4 weitere 10 ms zu spät.
        pcm = np.zeros(1920, dtype="<i2")
        pcm[720:] = 400
        times = [.1, .125, .13, .175]
        lengths = [480]*4
        row = signal(pcm, 24000, times, lengths)
        self.assertAlmostEqual(row["ton_s"], .135)
        self.assertAlmostEqual(row["chunk_s"], .125)
        self.assertEqual(row["luecken"], 2)
        self.assertAlmostEqual(row["unterlauf_s"], .015)
        self.assertAlmostEqual(row["max_luecke_s"], .01)
        pruefe_antwort(dict(**row, zeiten_s=times, samples=lengths, rate=24000,
                            gesamt_s=.18, ws_bytes=1, privat_bytes=1, ram_proben=3, cpu_s=.1))

    def test_mitte_grenze_und_gewichtung(self):
        runs = []
        for w in range(1, 4):
            rows = [dict(ton_s=w/2, gesamt_s=w, audio_s=w*w, luecken=int(w == 2),
                         unterlauf_s=.01 if w == 2 else 0, cpu_s=4*w,
                         ws_bytes=w*2**20, privat_bytes=2**20)]*18
            runs.append(dict(engine="test", threads=4, modus="frei", wiederholung=w,
                             messungen=rows, logisch=32, bereit_ws_bytes=10, bereit_privat_bytes=20,
                             laden_s=1, dienststart_s=2, last_prozent=0, system_prozent=15))
        result = kennzahlen(runs, "lang")
        self.assertEqual(result["n"], 9)
        self.assertEqual(result["bis_1s"], 6)
        self.assertEqual(result["bis_1s_lueckenlos"], 3)
        self.assertEqual(result["ton_median_ms"], 1000)
        self.assertEqual(result["ton_p90_ms"], 1500)
        self.assertAlmostEqual(result["rtf"], 6/14)
        self.assertEqual(result["dienst_prozent"], 12.5)
        self.assertEqual(result["ws_max_mib"], 3)

    def test_schwelle_und_paketgrenze(self):
        pcm = np.repeat(np.array([327, 328], dtype="<i2"), 240)
        row = signal(pcm, 24000, [.1, .105], [240, 240])
        self.assertAlmostEqual(row["ton_s"], .11)
        self.assertEqual(row["chunk_s"], .105)
        self.assertEqual(row["luecken"], 0)
