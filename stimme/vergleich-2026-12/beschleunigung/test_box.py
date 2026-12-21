"""Box-Reihe: Betriebsfälle, Lastbindung und Varianten ohne Synthese prüfen."""
import unittest

from auswerten import AFFINITAET, LAST_THREADS
from messen import auswahl, lastprofil, plan
from prototyp import BOX, VARIANTEN
from qualitaet import BOX_KLANG

PAARE = [[i, i + 1] for i in range(0, 32, 2)]


class BoxTest(unittest.TestCase):
    def test_plan_box(self):
        faelle = list(plan(PAARE, box=True))
        self.assertEqual([(t, m) for t, m, _ in faelle],
                         [(8, "8k"), (8, "8k-last"), (8, "frei"), (4, "last")])
        bindung = {m: a for _, m, a in faelle}
        self.assertEqual(bindung["8k"], list(range(0, 16, 2)))
        self.assertEqual(bindung["8k-last"], list(range(16)))
        self.assertIsNone(bindung["frei"])
        for m in ("8k", "8k-last"):
            self.assertEqual(bindung[m], AFFINITAET[m])

    def test_plan_alt_unveraendert(self):
        self.assertEqual([(t, m) for t, m, _ in plan(PAARE)],
                         [(4, "last"), (4, "frei"), (4, "4k"), (4, "2k-smt"), (8, "frei")])

    def test_lastprofil(self):
        acht = list(range(16))
        self.assertEqual(lastprofil("last", 32, None), (16, None))
        self.assertEqual(lastprofil("8k-last", 32, acht), (8, acht))
        for m in ("frei", "8k", "4k", "2k-smt"):
            self.assertEqual(lastprofil(m, 32, [0, 2]), (0, None))
        for m, n in LAST_THREADS.items():
            self.assertEqual(lastprofil(m, 32, acht)[0], n)

    def test_varianten(self):
        self.assertEqual(auswahl(["--box"]).varianten, list(BOX))
        for name in BOX_KLANG:
            v = VARIANTEN[name]
            self.assertEqual((v.build, v.pool, v.codec), ("basis", False, "F32"))
            self.assertIn(name, BOX)
        dll_basis = VARIANTEN["basis"].dateien()[0]
        for name in BOX:
            dll, talker, codec = VARIANTEN[name].dateien()
            self.assertEqual(dll, dll_basis)
            self.assertTrue(talker.is_file() and codec.is_file() and dll.is_file(), name)


if __name__ == "__main__":
    unittest.main()
