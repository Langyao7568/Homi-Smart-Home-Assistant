import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WERKZEUGE = Path(__file__).resolve().parents[2] / "werkzeuge"
sys.path.insert(0, str(WERKZEUGE))
from pruefe_oeffentlich import finde_befunde


def adresse(*oktette):
    return ".".join(map(str, oktette))


class BefundeTest(unittest.TestCase):
    def test_interne_ipv4_bereiche(self):
        for oktette in [(10, 0, 0, 1), (10, 255, 255, 254), (172, 16, 0, 1),
                        (172, 31, 255, 254), (192, 168, 0, 42)]:
            ip = adresse(*oktette)
            with self.subTest(oktette=oktette):
                self.assertEqual(list(finde_befunde(f"Adresse ist {ip}.")), [("Interne IPv4-Adresse", ip)])

    def test_oeffentliche_und_ungueltige_ipv4(self):
        for oktette in [(100, 0, 0, 1), (172, 15, 0, 1), (172, 32, 0, 1),
                        (192, 169, 0, 42), (10, 0, 0, 256), (10, 256, 1, 5), (10, 0, 0, 1, 5)]:
            with self.subTest(oktette=oktette):
                self.assertFalse(list(finde_befunde(adresse(*oktette))))

    def test_mac_formate(self):
        teile = ["A2", "b3", "C4", "d5", "00", "01"]
        for mac in (":".join(teile), "-".join(teile), ".".join(("a2b3", "c4d5", "0001"))):
            with self.subTest(mac=mac):
                self.assertEqual(list(finde_befunde(mac)), [("MAC-Adresse", mac)])

    def test_ha_entitaeten(self):
        geraet = "roborock_" + "zz_" + "248135"
        dienst = "mobile_app_" + "test_telefon"
        self.assertEqual(
            list(finde_befunde(f"sensor.{geraet}_battery notify.{dienst}")),
            [("Roborock-Gerätenummer", geraet), ("Mobile-App-Dienst", dienst)],
        )
        self.assertFalse(list(finde_befunde("vacuum.SAUGER notify.TABLET_BUERO")))

    def test_benutzerpfade(self):
        for pfad in ("C:/Users/" + "Testkonto", r"C:\Users" + r"\Testkonto", r"C:\\Users" + r"\\Testkonto"):
            with self.subTest(pfad=pfad):
                self.assertEqual(list(finde_befunde(pfad + "/.codex/config.toml")), [("Windows-Benutzerpfad", pfad)])
        self.assertFalse(list(finde_befunde(r"%USERPROFILE%\.codex\config.toml")))

    def test_token_laenge(self):
        token = ".".join(("eyJ" + "A" * 12, "B" * 16, "C" * 24))
        self.assertEqual(list(finde_befunde(token)), [("JWT-artiger Token", token)])
        self.assertFalse(list(finde_befunde("eyJkurz.punkt.kurz")))


class GitPruefungTest(unittest.TestCase):
    def setUp(self):
        self.repo = Path(self.enterContext(tempfile.TemporaryDirectory()))
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True, capture_output=True)

    def schreibe(self, pfad, inhalt, kodierung="utf-8"):
        (self.repo / pfad).write_text(inhalt, encoding=kodierung)

    def pruefe(self):
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-B", str(WERKZEUGE / "pruefe_oeffentlich.py")],
            cwd=self.repo, capture_output=True, encoding="utf-8",
        )

    def test_unversionierte_datei_und_ignorierter_inhalt(self):
        geheim = adresse(192, 168, 23, 45)
        self.schreibe(".gitignore", "/privat.txt\n")
        self.schreibe("privat.txt", geheim)
        (self.repo / "audio.wav").write_bytes(b"RIFF\0" + geheim.encode("ascii"))
        ausgabe = self.pruefe()
        self.assertEqual(ausgabe.returncode, 0, ausgabe.stdout)
        self.assertIn("Keine Befunde.", ausgabe.stdout)

        self.schreibe("Übersicht mit Leerzeichen.txt", f"Erste Zeile\n{geheim}\n", "utf-16")
        ausgabe = self.pruefe()
        self.assertEqual(ausgabe.returncode, 1, ausgabe.stdout)
        self.assertIn("Übersicht mit Leerzeichen.txt:2: Interne IPv4-Adresse (192....)", ausgabe.stdout)
        self.assertNotIn(geheim, ausgabe.stdout)
        self.assertNotIn("privat.txt", ausgabe.stdout)

    def test_clean_filter_namen_sind_getrennte_hinweise(self):
        name = "Testvorname"
        ip = adresse(10, 3, 5, 7)
        self.schreibe(".gitattributes", "*.txt filter=anon\n")
        self.schreibe(".git/anon.sed", f"s/{name}/Platzhalter/g\ns/{ip}/Adresse/g\n")
        subprocess.run(
            ["git", "config", "--local", "filter.anon.clean", "sed -f .git/anon.sed"],
            cwd=self.repo, check=True, capture_output=True,
        )
        self.schreibe("mit-filter.txt", name)
        self.schreibe("ohne-filter.md", name)
        ausgabe = self.pruefe()
        self.assertEqual(ausgabe.returncode, 0, ausgabe.stdout)
        self.assertIn("mit-filter.txt:1: Vorname (Test...) wird beim Einchecken vom Filter ersetzt", ausgabe.stdout)
        self.assertNotIn(name, ausgabe.stdout)
        self.assertNotIn("ohne-filter.md", ausgabe.stdout)

        self.schreibe("mit-filter.txt", f"{name}\n{ip}\n")
        ausgabe = self.pruefe()
        self.assertEqual(ausgabe.returncode, 1, ausgabe.stdout)
        self.assertIn("mit-filter.txt:2: Interne IPv4-Adresse", ausgabe.stdout)
        self.assertNotIn(ip, ausgabe.stdout)
        self.assertEqual((self.repo / "mit-filter.txt").read_text(encoding="utf-8"), f"{name}\n{ip}\n")


if __name__ == "__main__":
    unittest.main()
