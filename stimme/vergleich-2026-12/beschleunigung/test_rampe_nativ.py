"""Klang und Varianten ohne Zeitmessung, Lastprozess oder Netzwerk prüfen."""
import csv
import json
import os
import unittest
import wave
from dataclasses import asdict, replace
from unittest.mock import patch

import numpy as np

import auswerten
from messen import ANTWORTEN, ROOT, R3, TEMP, RAMPENVERGLEICH, auswahl, kerne, plan
from prototyp import RAMPE_NATIV, VARIANTEN, Startpuffer, ausgeben, port_optionen
from qualitaet import AUSWAHL, PROBEN, lesen


def tsv(name):
    with (ROOT/f"klang-rampe-nativ{name}.tsv").open(encoding="utf8") as file:
        return list(csv.DictReader(file, delimiter="\t"))


class RampeNativ(unittest.TestCase):
    def test_varianten(self):
        for name in ("rampe-nativ", "rampe-nativ-adaptiv"):
            with self.subTest(name=name), patch.dict(os.environ):
                v = VARIANTEN[name]
                self.assertEqual(v, replace(VARIANTEN["basis"], build="nativ", kurz=True,
                                            adaptiv=name.endswith("-adaptiv")))
                self.assertEqual(v.dateien()[1:], VARIANTEN["basis"].dateien()[1:])
                port_optionen(VARIANTEN["kombi2"])
                port_optionen(v)
                self.assertEqual(os.environ["HOMI_KURZ"], "1")
                for key in ("HOMI_POOL", "HOMI_KV", "HOMI_PIPELINE", "HOMI_FALTUNG"):
                    self.assertNotIn(key, os.environ)

    def test_build(self):
        for ordner in (R3/"build", ROOT/"bau-nativ"):
            cache = (ordner/"CMakeCache.txt").read_text("utf8").splitlines()
            self.assertIn("GGML_NATIVE:BOOL=ON", cache)
            for flag in ("OPENMP", "LLAMAFILE", "AVX_VNNI", "AVX512_VNNI"):
                self.assertIn(f"GGML_{flag}:BOOL=OFF", cache)
            ninja = (ordner/"build.ninja").read_text("utf8")
            self.assertIn("/arch:AVX512", ninja)
            self.assertNotIn("GGML_USE_LLAMAFILE", ninja)
            self.assertNotIn("VNNI", ninja)

    def test_auswahl(self):
        args = auswahl(["--rampe-nativ"])
        self.assertEqual(args.varianten, ["basis", "rampe-nativ", "rampe-nativ-adaptiv"])
        self.assertFalse(args.sichtung)
        self.assertEqual([(t,m) for t,m,_ in plan(kerne())],
                         [(4,"last"), (4,"frei"), (4,"4k"), (4,"2k-smt"), (8,"frei")])

    def test_archiv_und_auswertung(self):
        # Nur Archiv lesen, die beiden noch offenen Varianten im Speicher
        # durch Testdaten ersetzen. Keine Ausgabe in die Ergebnistabellen.
        with patch("builtins.print"):
            basis = auswerten.lesen(True, ("basis",))
        # Nur die fünf Fälle der Rampenreihe; die Box-Reihe ergänzt weitere.
        basis = {k: v for k, v in basis.items() if (k[1], k[2]) in {(t, m) for t, m, _ in plan(kerne())}}
        self.assertEqual(len(basis), 5)
        configs = dict(basis)
        for (engine, t, m, sichtung), runs in basis.items():
            self.assertEqual((engine, sichtung, len(runs)), ("basis", False, 3))
            for name in RAMPE_NATIV:
                configs[name,t,m,False] = [dict(r, engine=name, variante=asdict(VARIANTEN[name])) for r in runs]
        with patch("auswerten.tabelle") as tab, patch("profil.tabelle") as profil, patch("builtins.print"):
            auswerten.ergebnis(configs, None, rampe_nativ=True)
            rows, zusatz = tab.call_args.args
            self.assertEqual(zusatz, "-rampe-nativ")
            self.assertEqual(len(rows), 3*5*3)
            self.assertEqual({r["engine"] for r in rows}, set(RAMPENVERGLEICH))
            self.assertEqual(profil.call_args.args[0], "profil-rampe-nativ")
            configs["rampe-nativ",4,"last",False].pop()
            with self.assertRaises(AssertionError):
                auswerten.ergebnis(configs, None, rampe_nativ=True)

    def test_sprachcodes(self):
        vergleich = {(x["a"], x["b"]): x for x in tsv("-blockprobe")}
        for paar in (("basis","nativ"), ("nativ","rampe-nativ"), ("nativ","pool")):
            r = vergleich[paar]
            self.assertEqual((r["codes_ungleich"], r["pcm_ungleich"]), ("0","0"))
            self.assertEqual(r["samples_a"], r["samples_b"])
        self.assertGreater(int(vergleich["pool","simd"]["codes_ungleich"]), 0)
        self.assertEqual(vergleich["simd","rampe"]["codes_ungleich"], "0")
        self.assertGreater(int(vergleich["simd","rampe"]["pcm_ungleich"]), 0)

    def test_bloecke_und_pcm(self):
        for name in RAMPE_NATIV:
            ordner = TEMP/"hoerprobe"/name
            folgen = json.loads((ordner/"bloecke.json").read_bytes())
            self.assertEqual(sum(map(len, folgen.values())), 10)
            for i in PROBEN:
                for folge in folgen[str(i)]:
                    self.assertEqual(folge[:6], [1,1,1,2,2,4])
                    self.assertTrue(set(folge) <= {1,2,4})
                    self.assertEqual(folge[5:], sorted(folge[5:], reverse=True))
                basis = TEMP/f"basis-4-last-1/satz{i:02}.wav"
                self.assertEqual((ordner/f"satz{i:02}.wav").read_bytes(), basis.read_bytes(), (name,i))

    def test_klang(self):
        gruppen = tsv("")
        self.assertEqual({r["variante"] for r in gruppen}, {"Basis", *RAMPE_NATIV})
        for r in gruppen:
            self.assertEqual((r["signale"], r["pcm_gleich"], r["volltreffer"]), ("7","7","7"))
        rows = tsv("-sprache")
        for i in PROBEN:
            teil = [r for r in rows if int(r["satz"]) == i]
            self.assertEqual(len(teil), 3)
            for k in ("sha256", "erkannt", "whisper", "median_hz", "spanne_ht"):
                self.assertEqual(len({r[k] for r in teil}), 1, (i,k))

    def test_hoerproben(self):
        ziel = ROOT/"vergleich/rampe-nativ"
        self.assertEqual(len(list(ziel.glob("*.wav"))), 18)
        for i in AUSWAHL:
            alt = ROOT/f"vergleich/rampe/satz{i:02}-1-basis.wav"
            for j, name in enumerate(RAMPENVERGLEICH, 1):
                wav = ziel/f"satz{i:02}-{j}-{name}.wav"
                samples, rate = lesen(wav)
                self.assertEqual(rate, 44100)
                self.assertAlmostEqual(20*np.log10(np.sqrt(np.mean(samples**2))), -23, delta=.001)
                self.assertEqual(wav.read_bytes(), alt.read_bytes(), (name,i))


class Adaptiv(unittest.IsolatedAsyncioTestCase):
    async def test_pcm_durch_startpuffer(self):
        ordner = TEMP/"hoerprobe/rampe-nativ-adaptiv"
        with wave.open(str(ordner/"satz06.wav")) as w:
            pcm = w.readframes(w.getnframes())
        # Bei Satz 06 liegen die ersten beiden Frames vor dem Stillenschnitt.
        folge, = json.loads((ordner/"bloecke.json").read_bytes())["6"]
        laengen = [n*1920 for n in folge[3:]]
        erster = len(pcm)//2 - sum(laengen)
        self.assertEqual(erster, 960)
        quelle, ziel = [], []

        async def erzeugen(eingang):
            eingang.teil = 0
            start = 0
            for n in [erster, *laengen]:
                quelle.append(pcm[start:start+2*n])
                start += 2*n
                await eingang.send(quelle[-1])

        class Ausgabe:
            async def send(self, audio):
                ziel.append(audio)

        with patch("prototyp.time") as uhr:
            uhr.perf_counter.return_value = .1
            await ausgeben(Startpuffer([ANTWORTEN[6]]), 0, erzeugen, Ausgabe())
        self.assertTrue(1 < len(ziel) < len(quelle))
        self.assertEqual(b"".join(ziel), pcm)
