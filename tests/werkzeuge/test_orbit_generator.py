import json
import math
import os
import re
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
        for modul in ("lokal.py", "zuhause.py", "pruefe_oeffentlich.py"):
            shutil.copyfile(REPO / "werkzeuge" / modul, kopie / "werkzeuge" / modul)
        self.sauger = "vacuum.roborock_" + "zz_" + "246831"
        self.ip = ".".join(map(str, (192, 168, 23, 45)))
        (kopie / "homi.lokal.json").write_text(json.dumps({
            "SAUGER_ENTITAET": self.sauger,
            "HA_URL": "http://" + self.ip,
        }), encoding="utf-8")
        self.umgebung = os.environ.copy()
        self.umgebung.pop("HOMI_ZUHAUSE", None)
        self.umgebung.pop("HOMI_SAUGER_ENTITAET", None)
        self.umgebung.pop("HA_URL", None)
        self.oeffentlich = self.ha_config / "dashboard-homi-orbit.json"
        self.lokal = self.ha_config / "lokal" / self.oeffentlich.name

    def generiere(self, *argumente):
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-B", str(self.generator), *argumente],
            cwd=self.ha_config.parent, env=self.umgebung, capture_output=True, encoding="utf-8",
        )

    def pruefe_native_kartenstile(self, stile):
        stil = {name: wert for angabe in stile for name, wert in angabe.items()}
        self.assertEqual(stil["--ha-card-background"], "transparent")
        self.assertEqual(stil["--card-background-color"], "transparent")
        self.assertEqual(stil["--ha-card-border-width"], "0")
        self.assertEqual(stil["--ha-card-box-shadow"], "none")
        self.assertEqual(stil["--primary-text-color"], "var(--o-text)")
        self.assertEqual(stil["--secondary-text-color"], "var(--o-muted)")
        return stil

    def test_standardpfade_und_oeffentlicher_inhalt(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        oeffentlich = self.oeffentlich.read_bytes()
        lokal = self.lokal.read_bytes()
        self.assertIn(b"vacuum.SAUGER", oeffentlich)
        self.assertFalse(list(finde_befunde(oeffentlich.decode("utf-8"))))
        self.assertTrue(lokal.replace(self.sauger.encode("utf-8"), b"vacuum.SAUGER") == oeffentlich)
        ansichten = len(json.loads(oeffentlich)["views"])
        self.assertEqual(ansichten, 34)
        self.assertEqual(ansichten, len(json.loads(lokal)["views"]))

    def test_wecker_und_timer_nutzen_die_detailvorlage(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.oeffentlich.read_text(encoding="utf-8"))
        karten = {ansicht["path"]: ansicht["cards"][0] for ansicht in config["views"]}
        erwartungen = {
            "wecker": (["input_datetime.homi_weckzeit", "input_boolean.homi_wecker_aktiv"], None),
            "timer": (["timer.homi_tablet_timer"], "1s"),
        }
        for pfad, (entitaeten, intervall) in erwartungen.items():
            with self.subTest(pfad=pfad):
                karte = karten[pfad]
                self.assertEqual(karte["template"], "orbit_screen")
                felder = karte["custom_fields"]
                self.assertEqual(set(felder), {"back", "homi", "sheet"})
                self.assertEqual(felder["back"]["card"]["tap_action"]["navigation_path"], "/dashboard-homi/homi")
                steuerung = felder["sheet"]["card"]["custom_fields"]["c1"]
                self.assertTrue(steuerung["do_not_eval"])
                self.assertEqual(steuerung["card"]["triggers_update"], entitaeten)
                self.assertEqual(steuerung["card"].get("update_timer"), intervall)

    def test_reglerkopf_verwendet_die_entitaet_der_nativen_karte(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.oeffentlich.read_text(encoding="utf-8"))
        knoten = [config["views"]]
        merkmale = set()
        while knoten:
            element = knoten.pop()
            if isinstance(element, list):
                knoten.extend(element)
            if not isinstance(element, dict):
                continue
            knoten.extend(element.values())
            felder = element.get("custom_fields", {})
            if not isinstance(felder, dict) or not isinstance(felder.get("c1"), dict):
                continue
            stapel = felder["c1"].get("card", {})
            if stapel.get("type") != "vertical-stack" or stapel["cards"][0]["type"] != "tile":
                continue
            regler, = stapel["cards"]
            kopf = felder["c0"]["card"]
            self.assertTrue(felder["c0"]["do_not_eval"])
            self.assertEqual(kopf["entity"], regler["entity"])
            self.assertEqual(kopf["name"], regler["name"])
            self.assertTrue(kopf["show_label"])
            self.assertEqual(regler["tap_action"], {"action": "none"})
            merkmal = regler["features"][0]["type"]
            merkmale.add(merkmal)
            stil = self.pruefe_native_kartenstile(element["styles"]["custom_fields"]["c1"])
            self.assertEqual(stil["min-height"], "48px" if merkmal == "light-color-temp" else "56px")
            style = regler["card_mod"]["style"]
            self.assertIn(".content { display: none", style["ha-tile-container $"])
            self.assertIn('ha-tile-info[slot="info"] { display: none', style["."])
            self.assertIn(f"hui-{merkmal}-card-feature $", style["hui-card-features $"]["hui-card-feature $"])
        self.assertTrue({"light-brightness", "media-player-volume-slider", "fan-speed", "target-humidity"} <= merkmale)

    def test_native_karten_auf_wetter_und_einkauf_erben_die_palette(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.oeffentlich.read_text(encoding="utf-8"))
        karten = {ansicht["path"]: ansicht["cards"][0] for ansicht in config["views"]}

        einkauf = karten["einkauf"]["custom_fields"]["sheet"]["card"]
        self.assertEqual(einkauf["custom_fields"]["c1"]["card"]["type"], "todo-list")
        self.pruefe_native_kartenstile(einkauf["styles"]["custom_fields"]["c1"])
        self.assertIn({"grid-template-rows": "auto minmax(0, 1fr)"}, einkauf["styles"]["grid"])

        wetter = karten["wetter"]["custom_fields"]["sheet"]["card"]["custom_fields"]
        suche = wetter["c1"]["card"]
        self.assertEqual(suche["custom_fields"]["search"]["card"]["cards"][0]["type"], "entities")
        self.pruefe_native_kartenstile(suche["styles"]["custom_fields"]["search"])

        prognosen = wetter["c2"]["card"]["custom_fields"]["home"]["card"]["custom_fields"]
        for feld in prognosen.values():
            prognose = feld["card"]
            self.assertEqual(prognose["custom_fields"]["c1"]["card"]["type"], "weather-forecast")
            stil = self.pruefe_native_kartenstile(prognose["styles"]["custom_fields"]["c1"])
            self.assertEqual(stil["background"], "var(--o-soft)")

    def test_tablet_hochformat_der_uebersicht_raum_und_detailseiten(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.oeffentlich.read_text(encoding="utf-8"))
        karten = {ansicht["path"]: ansicht["cards"][0] for ansicht in config["views"]}
        vorlage = config["button_card_templates"]["orbit_screen"]
        self.assertEqual(vorlage["variables"]["portrait"], "'clock clock' 'orbit orbit' 'left right'")
        self.assertIn("@media (aspect-ratio < 1 / 1)", vorlage["extra_styles"])
        self.assertIn("@container (700px < width <= 1000px)", vorlage["extra_styles"])

        uebersicht = karten["homi"]
        felder = uebersicht["custom_fields"]
        self.assertEqual(set(felder), {"clock", "orbit", "left", "right"})
        block = felder["clock"]["card"]
        self.assertEqual(block["tap_action"]["navigation_path"], "/dashboard-homi/wetter")
        uhrfeld = block["custom_fields"]["clock"]
        self.assertTrue(uhrfeld["do_not_eval"])
        uhr = uhrfeld["card"]
        self.assertEqual(uhr["type"], "custom:button-card")
        self.assertNotIn("entity", uhr)
        self.assertEqual(uhr["update_timer"], "5s")
        self.assertIn("new Date()", uhr["custom_fields"]["display"])
        self.assertIn({"height": "calc(29px * var(--o-s, 1))"}, block["styles"]["custom_fields"]["weather"])
        self.assertIn("text-overflow: ellipsis", block["extra_styles"])
        self.assertTrue(felder["left"]["do_not_eval"])

        for karte in karten.values():
            if karte is not uebersicht and "orbit" in karte["custom_fields"]:
                self.assertEqual(karte["variables"]["portrait"], "'left' 'orbit' 'right'")
            if "sheet" in karte["custom_fields"]:
                self.assertIn("@container (700px < width <= 1000px)", karte["extra_styles"])
                self.assertIn("grid-template-areas: 'back' 'homi' 'sheet'", karte["extra_styles"])

    def test_schnellknoepfe_sind_nach_aktion_gruppiert(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        uebersicht = json.loads(self.oeffentlich.read_text(encoding="utf-8"))["views"][0]["cards"][0]
        felder = uebersicht["custom_fields"]
        links = felder["left"]["card"]
        knoepfe = {name: feld["card"] for name, feld in links["custom_fields"].items()}
        favoriten = felder["right"]["card"]["custom_fields"]["top"]["card"]["custom_fields"]["c0"]["card"]
        for name, titel in (("schnell", "Schnell"), ("szenen", "Szenen")):
            self.assertEqual(knoepfe[name]["custom_fields"]["t"], titel)
            self.assertEqual(knoepfe[name]["styles"], favoriten["styles"])

        raster = links["styles"]["grid"][0]["grid-template-areas"]
        self.assertIn("'schnell schnell' 'wecker timer' 'alles_aus saugen' 'modus licht_aus' "
                      "'szenen szenen' 'gute_nacht arbeiten' 'film gemuetlich' 'zocken feierabend'", raster)
        self.assertIn("'schnell schnell' 'wecker timer' 'alles_aus saugen' 'modus .' "
                      "'szenen szenen' 'gute_nacht arbeiten' 'film gemuetlich' 'nachtlicht zocken'", raster)
        self.assertEqual(knoepfe["licht_aus"], knoepfe["nachtlicht"])
        self.assertIn('"scene.turn_on" : "light.turn_off"', knoepfe["licht_aus"]["tap_action"]["perform_action"])
        for name in ("wecker", "timer"):
            self.assertEqual(knoepfe[name]["tap_action"]["navigation_path"], f"/dashboard-homi/{name}")
        for karte in knoepfe.values():
            if karte["template"] == "orbit_action":
                stil = {name: wert for angabe in karte["styles"]["card"] for name, wert in angabe.items()}
                self.assertGreaterEqual(int(stil["min-height"].removesuffix("px")), 56)

    def test_raumringe_verteilen_nur_echte_knoten(self):
        quelltext = self.generator.read_text(encoding="utf-8")
        probe = ('for anzahl in (0, 2):\n'
                 '    config["views"].append(room_view({"key": f"probe-{anzahl}", "name": "Probe",\n'
                 '                                      "devices": ROOMS[0]["devices"][:anzahl]}))\n\n')
        einstieg = 'if __name__ == "__main__":'
        self.generator.write_text(quelltext.replace(einstieg, probe + einstieg), encoding="utf-8")
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.oeffentlich.read_text(encoding="utf-8"))
        karten = {ansicht["path"]: ansicht["cards"][0] for ansicht in config["views"]}
        self.assertNotIn("orbit_empty", config["button_card_templates"])
        anzahl_knoten = {"wohnzimmer": 5, "schlafzimmer": 8, "kueche": 1, "bad": 5,
                        "werkstatt": 3, "technik": 3, "buero": 7, "probe-0": 0, "probe-2": 2}
        for pfad, anzahl in anzahl_knoten.items():
            with self.subTest(pfad=pfad):
                orbit = karten[pfad]["custom_fields"]["orbit"]["card"]
                felder = orbit["custom_fields"]
                knoten = [name for name in felder if name.startswith("n")]
                self.assertEqual(knoten, [f"n{i}" for i in range(anzahl)])
                if anzahl == 0:
                    self.assertEqual(set(felder), {"center"})
                    continue

                daten = re.search(r"const P=(.*?);const slots=(.*?);", felder["rings"])
                self.assertIsNotNone(daten)
                punkte, slots = map(json.loads, daten.groups())
                self.assertEqual(len(punkte), anzahl)
                self.assertEqual(len(slots), anzahl)
                self.assertEqual(punkte[0][0], 304)
                radius_y = 372 - punkte[0][1]
                self.assertGreater(radius_y, 0)
                stile = orbit["styles"]["custom_fields"]
                for i, (name, punkt, slot) in enumerate(zip(knoten, punkte, slots)):
                    karte = felder[name]["card"]
                    x, y = punkt
                    winkel = math.atan2((y - 372) / radius_y, (x - 304) / 228)
                    self.assertAlmostEqual((winkel + math.pi / 2) % math.tau, math.tau * i / anzahl, places=3)
                    self.assertEqual(karte["variables"]["top"], i == 0)
                    self.assertEqual(slot, [] if karte["entity"].startswith("scene.") else [karte["entity"]])
                    links, oben = f"{x / 608:.2%}", f"{y / 744:.2%}"
                    self.assertIn({"left": links}, stile[name])
                    self.assertIn({"top": oben}, stile[name])
                    if karte["hold_action"]["action"] == "navigate":
                        gear = f"gear{i}"
                        self.assertEqual(felder[gear]["card"]["tap_action"], karte["hold_action"])
                        gear_stil = {prop: wert for stil in stile[gear] for prop, wert in stil.items()}
                        self.assertIn(links, gear_stil["left"])
                        self.assertIn(oben, gear_stil["top"])
                    else:
                        self.assertNotIn(f"gear{i}", felder)

    def test_raumtitel_und_raumknopf_passen_in_ihre_spalten(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        vorlagen = json.loads(self.oeffentlich.read_text(encoding="utf-8"))["button_card_templates"]

        kopf = vorlagen["orbit_roomhead"]
        titel = {name: wert for stil in kopf["styles"]["custom_fields"]["h"] for name, wert in stil.items()}
        self.assertEqual(titel["white-space"], "nowrap")
        self.assertIn("clamp(30px, 14cqi, 44px)", titel["font"])
        self.assertIn("container-type: inline-size", kopf["extra_styles"])

        knopf = vorlagen["orbit_roomoff"]
        karte = {name: wert for stil in knopf["styles"]["card"] for name, wert in stil.items()}
        self.assertNotIn("width", karte)
        self.assertEqual(karte["min-height"], "56px")
        self.assertIn("#aspect-ratio { display: block !important; }", knopf["extra_styles"])
        self.assertIn({"justify-content": "center"}, knopf["styles"]["grid"])

    def test_raumknopf_beobachtet_schaltbare_geraete_auch_ohne_lampen(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.oeffentlich.read_text(encoding="utf-8"))
        ziel = config["button_card_templates"]["orbit_roomoff"]["tap_action"]["target"]
        self.assertEqual(
            ziel["entity_id"],
            "[[[ return variables.any_on ? variables.toggles.join(', ') : variables.lamps.join(', '); ]]]",
        )
        karten = {ansicht["path"]: ansicht["cards"][0] for ansicht in config["views"]}

        for pfad, hat_lampen in (("werkstatt", False), ("schlafzimmer", True)):
            with self.subTest(pfad=pfad):
                rechts = karten[pfad]["custom_fields"]["right"]["card"]
                steuerung = rechts["custom_fields"]["top"]["card"]
                knopf = steuerung["custom_fields"]["c1"]["card"]
                variablen = knopf["variables"]
                self.assertEqual(knopf["template"], "orbit_roomoff")
                self.assertTrue(variablen["toggles"])
                self.assertEqual(knopf["triggers_update"], variablen["toggles"])
                self.assertEqual(bool(variablen["lamps"]), hat_lampen)
                self.assertTrue(set(variablen["lamps"]) <= set(variablen["toggles"]))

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
