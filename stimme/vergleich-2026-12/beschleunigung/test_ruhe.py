"""GPU-Proben ohne echte Leistungszähler oder Wartezeit prüfen."""
import ctypes as c
import unittest
from unittest.mock import Mock, patch

import ruhe

MORE = c.c_int32(0x800007D2).value
FEHLER = c.c_int32(0xC0000BBC).value


class GPU(unittest.TestCase):
    def setUp(self):
        self.pdh = Mock()
        self.pdh.PdhOpenQueryW.return_value = 0
        self.pdh.PdhAddEnglishCounterW.return_value = 0

    def lesen(self, *antworten):
        daten = iter(antworten)
        anzahl = 1

        def read(counter, fmt, size, count, buf):
            nonlocal anzahl
            if buf is None:
                size._obj.value = anzahl * c.sizeof(ruhe.Wert)
                return MORE
            self.assertEqual(len(buf), anzahl * c.sizeof(ruhe.Wert))
            rc, werte = next(daten)
            if rc == MORE:
                anzahl += 1
            count._obj.value = len(werte)
            for item, wert in zip((ruhe.Wert * len(werte)).from_buffer(buf), werte):
                item.zahl = wert
            return rc

        self.pdh.PdhGetFormattedCounterArrayW.side_effect = read
        return ruhe.gpu(self.pdh, None)

    def test_puffer_waechst(self):
        self.assertEqual(self.lesen((MORE, []), (0, [2, 7.25])), dict(zaehler=2, max_prozent=7.25))

    def test_dauerfehler(self):
        self.assertEqual(self.lesen(*[(MORE, [])]*6),
                         dict(zaehler=0, max_prozent=None, fehler="0x800007D2"))
        self.assertEqual(self.pdh.PdhGetFormattedCounterArrayW.call_count, 12)
        self.assertEqual(self.lesen((FEHLER, [])), dict(zaehler=0, max_prozent=None, fehler="0xC0000BBC"))

    def test_leer(self):
        self.assertEqual(self.lesen((0, [])), dict(zaehler=0, max_prozent=None))

    def pruefen(self):
        with patch.object(c, "windll", pdh=self.pdh, create=True), patch("ruhe.time.sleep"), \
                patch("ruhe.snapshot", return_value=(0,)), patch("ruhe.differenz", return_value=dict(fremd=4)):
            result = ruhe.pruefen()
        self.pdh.PdhCloseQuery.assert_called_once()
        self.assertEqual(len(result["proben"]), 10)
        self.assertEqual(result["fremd"], 4)
        return result

    def test_collect_fehler(self):
        self.pdh.PdhCollectQueryData.side_effect = [0, FEHLER, 0, 0] + [FEHLER]*7
        with patch("ruhe.gpu", side_effect=[dict(max_prozent=0), dict(max_prozent=6)]):
            result = self.pruefen()
        self.assertEqual(result["gpu"], 3)
        self.assertEqual(result["proben"][0]["fehler"], "0xC0000BBC")

    def test_ohne_zaehler(self):
        self.pdh.PdhAddEnglishCounterW.return_value = FEHLER
        self.assertIsNone(self.pruefen()["gpu"])
        self.pdh.PdhCollectQueryData.assert_not_called()
