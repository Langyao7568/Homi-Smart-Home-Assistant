import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "werkzeuge"))
from pruefe_oeffentlich import finde_befunde

BEISPIEL = Path(__file__).parent / "daten" / "ha-bestand-beispiel.json"


class OrbitGeneratorTest(unittest.TestCase):
    def setUp(self):
        kopie = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.ha_config = kopie / "ha-config"
        self.ha_config.mkdir()
        (kopie / "werkzeuge").mkdir()
        self.generator = self.ha_config / "gen_homi_orbit.py"
        shutil.copyfile(REPO / "ha-config" / self.generator.name, self.generator)
        for modul in ("lokal.py", "zuhause.py", "pruefe_oeffentlich.py", "ha_bestand.py"):
            shutil.copyfile(REPO / "werkzeuge" / modul, kopie / "werkzeuge" / modul)
        self.bestand = json.loads(BEISPIEL.read_bytes())
        self.abbild = kopie / "zuhause" / "ha-bestand.json"
        self.abbild.parent.mkdir()
        self.sauger = "vacuum.roborock_" + "zz_" + "246831"
        self.ip = ".".join(map(str, (192, 168, 23, 45)))
        for e in self.bestand["entities"]:
            if e["entity_id"] == "vacuum.probe_saugi":
                e["entity_id"] = self.sauger
        self.abbild.write_text(json.dumps(self.bestand), encoding="utf-8")
        self.umgebung = os.environ.copy()
        self.umgebung.pop("HOMI_HA_BESTAND", None)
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
        self.assertIn(self.sauger.encode(), lokal)
        self.assertNotIn(self.sauger.encode(), oeffentlich)
        self.assertNotIn(b"probe_", oeffentlich)
        self.assertNotIn(b"luftgeraet", lokal + oeffentlich)
        self.assertNotIn(b"probe_unbeschriftet", lokal)
        ansichten = len(json.loads(oeffentlich)["views"])
        knoten = [e for e in self.bestand["entities"] if "zeigen" in e["labels"]]
        raeume = {e["area_id"] for e in knoten}
        details = [e for e in knoten if e["domain"] != "scene" and "wlan_haupt" not in e["entity_id"]]
        allgemein = {"homi", "wetter", "gesicht", "einkauf", "wecker", "timer"}
        self.assertEqual(ansichten, len(allgemein) + len(raeume) + len(details))
        self.assertEqual(ansichten, len(json.loads(lokal)["views"]))
        pfade = [v["path"] for v in json.loads(lokal)["views"]]
        self.assertEqual(set(pfade), allgemein | raeume | {p for p in pfade if p.startswith("geraet-")})
        self.assertEqual(len(set(pfade)), ansichten)

    def test_fehlendes_abbild_und_umgebungsvariable(self):
        self.umgebung["HOMI_HA_BESTAND"] = str(self.abbild.with_name("fehlt.json"))
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("HA-Abbild fehlt", ergebnis.stderr)
        self.assertIn("werkzeuge/ha_bestand.py", ergebnis.stderr)
        self.assertNotIn("Traceback", ergebnis.stderr)
        self.assertFalse(self.oeffentlich.exists() or self.lokal.exists())
        self.umgebung["HOMI_HA_BESTAND"] = str(BEISPIEL)
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        self.assertIn(b"vacuum.probe_saugi", self.lokal.read_bytes())

    def test_doppelte_entitaet_im_abbild_verhindert_ausgabe(self):
        self.bestand["entities"].append(self.bestand["entities"][0])
        self.abbild.write_text(json.dumps(self.bestand), encoding="utf-8")
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Ungültiges HA-Abbild", ergebnis.stderr)
        self.assertNotIn("Traceback", ergebnis.stderr)
        self.assertFalse(self.oeffentlich.exists() or self.lokal.exists())

    def test_zweites_zuhause_ohne_drucker_mit_zwei_etagen(self):
        self.umgebung["HOMI_ZUHAUSE"] = str(REPO / "zuhause" / "beispiel.toml")
        self.bestand["floors"] = [{"floor_id": "eg", "name": "Unten"}, {"floor_id": "og", "name": "Oben"}]
        self.bestand["areas"] = [
            {"area_id": "oben", "name": "Galerie", "floor_id": "og"},
            {"area_id": "flur", "name": "Flur", "floor_id": "eg"},
            {"area_id": "ruhe_oben", "name": "Koje", "floor_id": "og"},
            {"area_id": "unten", "name": "Wohnküche", "floor_id": "eg"},
            {"area_id": "leer", "name": "Vorrat", "floor_id": "eg"},
        ]
        def eintrag(eid, bereich, name, *labels):
            return {"entity_id": eid, "name": name, "domain": eid.split(".")[0], "device_class": None,
                    "manufacturer": None, "model": None, "area_id": bereich, "device_id": None, "labels": labels}

        self.bestand["entities"] = [
            eintrag("fan.decke", "oben", "Ventilator", "zeigen"),
            eintrag("sensor.dunkel", "flur", "Helligkeit", "zeigen"),
            eintrag("light.tisch", "ruhe_oben", "Leuchte", "zeigen"),
            eintrag("media_player.klein", "ruhe_oben", "Box", "zeigen"),
            eintrag("light.leuchte", "unten", "Leuchte", "zeigen"),
            eintrag("light.stern", "leer", "Stern", "liebling"),
            eintrag("light.kein_bereich", None, "Ohne Bereich", "zeigen"),
        ]
        self.abbild.write_text(json.dumps(self.bestand), encoding="utf-8")
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.lokal.read_bytes())
        karten = {v["path"]: v["cards"][0] for v in config["views"]}
        self.assertEqual(len(karten), len(config["views"]))
        self.assertEqual([(v["path"], v["title"]) for v in config["views"] if v["path"] != "homi"
                          and "orbit" in v["cards"][0]["custom_fields"]],
                         [("kueche", "Wohnküche"), ("schlafzimmer", "Koje"),
                          ("sonstiges", "Galerie"), ("sonstiges-2", "Flur")])
        self.assertNotIn("light.kein_bereich", self.lokal.read_text(encoding="utf-8"))
        self.assertNotIn(b"Koje", self.oeffentlich.read_bytes())
        self.assertNotIn(b"light.tisch", self.oeffentlich.read_bytes())
        self.assertEqual(karten["gesicht"]["variables"]["print_names"], {})
        self.assertEqual(karten["gesicht"]["variables"]["hints"], {})
        self.assertNotIn("target-humidity", json.dumps(karten["geraet-ventilator"]))
        oben = karten["schlafzimmer"]["custom_fields"]["orbit"]["card"]["custom_fields"]
        self.assertIn('const room = "schlafzimmer"', oben["center"])
        self.assertIn("light-color-temp", json.dumps(karten["geraet-leuchte"]["custom_fields"]["sheet"]))
        self.assertNotIn("light-color-temp", json.dumps(karten["geraet-leuchte-2"]["custom_fields"]["sheet"]))
        self.assertEqual(oben["n0"]["card"]["hold_action"]["navigation_path"], "/dashboard-homi/geraet-leuchte-2")
        self.assertEqual(karten["geraet-leuchte-2"]["custom_fields"]["back"]["card"]["name"], "Koje")
        rechts = karten["homi"]["custom_fields"]["right"]["card"]["custom_fields"]["top"]["card"]["custom_fields"]
        self.assertEqual([f["card"]["entity"] for f in rechts.values() if f["card"]["template"] == "orbit_fav"],
                         ["light.stern"])

    def test_andere_persoenlichkeit_und_aliase(self):
        datei = self.abbild.with_name("zuhause.toml")
        vorlage = (REPO / "zuhause" / "beispiel.toml").read_text(encoding="utf-8")
        datei.write_text(vorlage.replace("Homi", "Luna"), encoding="utf-8")
        eintraege = {e["entity_id"]: e for e in self.bestand["entities"]}
        eintraege[self.sauger]["aliases"] = ["Wirbel", "Besen"]
        eintraege["vacuum.probe_putzhilfe"]["aliases"] = []
        eintraege["media_player.probe_fernsi"]["aliases"] = ["Flimmer"]
        eintraege["fan.probe_luft"]["aliases"] = ["Brise"]
        eintraege["scene.probe_wohnzimmer_film"]["aliases"] = ["Kinoabend"]
        eintraege["sensor.probe_drucker_a_druckstatus"]["aliases"] = ["Formwerk"]
        for e in eintraege.values():
            if "wlan_haupt" in e["entity_id"]:
                e["aliases"] = ["Funknetz"]
        self.abbild.write_text(json.dumps(self.bestand), encoding="utf-8")
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        inhalt = self.lokal.read_text(encoding="utf-8")
        config = json.loads(inhalt)
        views = {v["path"]: v for v in config["views"]}
        self.assertEqual(config["title"], "Luna")
        self.assertEqual(views["homi"]["title"], "Luna")
        self.assertEqual(views["gesicht"]["title"], "Luna Gesicht")
        self.assertEqual(views["gesicht"]["back_path"], "/dashboard-homi/homi")
        self.assertIn("input_boolean.homi_ruhemodus", inhalt)
        self.assertIn("Homi Space Grotesk", inhalt)
        self.assertNotIn("Homi", inhalt.replace("Homi Space Grotesk", ""))
        for text in ("Luna, hör zu", "Luna ruht", "Luna schaut nach", "Luna erreicht den Wetterdienst",
                     "Luna meint", "Luftreiniger: Filter wechseln"):
            self.assertIn(text, inhalt)
        for pfad in ("homi", "wetter", "gesicht", "geraet-x1c", "geraet-saugi"):
            self.assertIn('aria-label="Luna"', str(views[pfad]))
        for pfad, titel in (("geraet-saugi", "Saugi"), ("geraet-putzhilfe", "Putzhilfe"),
                            ("geraet-bildschirm", "Bildschirm"), ("geraet-x1c", "X1C")):
            self.assertEqual(views[pfad]["title"], titel)
        self.assertIn("Film", str(views["wohnzimmer"]))
        self.assertIn("Haupt_24_Ghz", str(views["technik"]))
        self.assertNotIn("Stern und Blink", inhalt)
        oeffentlich = self.oeffentlich.read_text(encoding="utf-8")
        for alias in ("Wirbel", "Besen", "Flimmer", "Brise", "Kinoabend", "Formwerk", "Funknetz"):
            self.assertNotIn(alias, inhalt)
            self.assertNotIn(alias, oeffentlich)
        vorschau = (self.ha_config / "proben" / "wetter-szenen.html").read_text(encoding="utf-8")
        self.assertIn("Luna in allen Wetterlagen", vorschau)
        self.assertIn('aria-label="Luna"', vorschau)
        self.assertNotIn("Homi", vorschau)

    def test_ungueltige_aliasliste_verhindert_ausgabe(self):
        self.bestand["entities"][0]["aliases"] = "privat"
        self.abbild.write_text(json.dumps(self.bestand), encoding="utf-8")
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 1)
        self.assertIn("Ungültiges HA-Abbild", ergebnis.stderr)
        self.assertNotIn("privat", ergebnis.stderr)
        self.assertFalse(self.oeffentlich.exists() or self.lokal.exists())

    def test_keine_raumknoten_ohne_dashboard_label(self):
        for e in self.bestand["entities"]:
            e["labels"] = []
        self.abbild.write_text(json.dumps(self.bestand), encoding="utf-8")
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.lokal.read_bytes())
        felder = config["views"][0]["cards"][0]["custom_fields"]["orbit"]["card"]["custom_fields"]
        self.assertEqual(set(felder), {"center"})
        self.assertFalse(any(v["path"].startswith("geraet-") for v in config["views"]))

    @unittest.skipUnless(shutil.which("node"), "JavaScript-Probe braucht Node.js")
    def test_nicht_erreichbar_in_uebersicht_und_raum(self):
        for e in self.bestand["entities"]:
            if e["entity_id"] == "light.probe_badezimmer":
                e["registry_name"] = "Badlicht"
            elif e["entity_id"] == "light.probe_waschraum":
                e["name"] = "Waschraum"
        self.abbild.write_text(json.dumps(self.bestand), encoding="utf-8")
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.lokal.read_bytes())
        karten = {v["path"]: v["cards"][0] for v in config["views"]}
        centers = {pfad: karten[pfad]["custom_fields"]["orbit"]["card"]["custom_fields"]["center"][3:-3]
                   for pfad in ("homi", "bad")}
        for js in centers.values():
            self.assertIn("Nicht erreichbar: ", js)
        probe = """
const assert = require('node:assert/strict');
const {centers, ids, variables} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const states = Object.fromEntries(ids.map(id => [id, {state: 'off'}]));
const html = (parts, ...values) => String.raw(parts, ...values);
function center(js) {
    const render = new Function('states', 'variables', 'html', 'navigator', js).bind({}, states, variables, html, {});
    return () => render().match(/<span class="homi-offline">([^<]+)<\\/span>/)?.[1];
}
const home = center(centers.homi), bad = center(centers.bad);
// Kameras, Drucker und Szenen fehlen durchgehend.
assert.equal(home(), undefined);
states['light.probe_badezimmer'].state = 'unavailable';
assert.equal(home(), 'Nicht erreichbar: Badlicht');
states['light.probe_waschraum'].state = 'offline';
const beide = 'Nicht erreichbar: Badlicht, Waschraum';
assert.equal(home(), beide);
assert.equal(bad(), beide);
delete states['light.probe_buro_buro'];
assert.equal(home(), beide + ', Gruppe');
states['light.probe_buro_buro_mitte'].state = 'offline';
assert.equal(home(), beide + ' und 2 weitere');
states['light.probe_buro_hue_color_lamp_1'].state = 'unavailable';
assert.equal(home(), beide + ' und 3 weitere');
assert.equal(bad(), beide);
for (const id of ids) states[id] = {state: 'off'};
assert.equal(home(), undefined);
assert.equal(bad(), undefined);
"""
        ids = list(karten["gesicht"]["variables"]["watch"])
        for ausnahme in ("switch.probe_eingang", "sensor.probe_drucker_a_druckstatus", "scene.probe_wohnzimmer_film"):
            self.assertNotIn(ausnahme, ids)
        daten = {"centers": centers, "ids": ids,
                 "variables": config["button_card_templates"]["orbit_layout"]["variables"]}
        ergebnis = subprocess.run(["node", "-e", probe], input=json.dumps(daten), capture_output=True, encoding="utf-8")
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)

    def test_geraetefamilien_klima_und_wlan_schutz(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.lokal.read_bytes())
        karten = {v["path"]: v["cards"][0] for v in config["views"]}
        vorlage = config["button_card_templates"]["orbit_layout"]["variables"]
        for e in self.bestand["entities"]:
            if e["entity_id"].endswith("_druckstatus"):
                teile = vorlage["printers"][e["entity_id"]]
                self.assertIn("druckfortschritt", teile)
                self.assertTrue({"pause", "resume", "stop", "kamera", "druckraumbeleuchtung"} <= teile.keys())
                self.assertLessEqual(set(teile.values()), {t["entity_id"] for t in self.bestand["entities"]
                                                           if t["device_id"] == e["device_id"]})
        self.assertEqual(vorlage["humidifiers"], {"fan.probe_luft": "humidifier.probe_vernebler"})
        self.assertIn("sensor.probe_ladung", json.dumps(karten["geraet-putzhilfe"]))
        self.assertIn("binary_sensor.probe_luft_filterwechsel", karten["gesicht"]["variables"]["hints"])
        for raum, klima in (("buero", ["sensor.probe_messung_warm", "sensor.probe_messung_feucht"]),
                            ("werkstatt", []), ("schlafzimmer", ["sensor.probe_luft_temperatur",
                                                                "sensor.probe_luft_luftfeuchtigkeit"])):
            links = karten[raum]["custom_fields"]["left"]["card"]["custom_fields"]["top"]["card"]
            self.assertEqual(links["custom_fields"]["c1"]["card"]["variables"]["climate"], klima)
        technik = karten["technik"]["custom_fields"]
        self.assertNotIn("orbit_roomoff", json.dumps(technik))
        wlan = technik["orbit"]["card"]["custom_fields"]
        for key in ("n0", "n1"):
            self.assertEqual(wlan[key]["card"]["tap_action"], {"action": "more-info"})
            self.assertEqual(wlan[key]["card"]["hold_action"], {"action": "more-info"})
        self.assertEqual(wlan["n2"]["card"]["tap_action"], {"action": "toggle"})
        rechts = karten["homi"]["custom_fields"]["right"]["card"]["custom_fields"]["top"]["card"]["custom_fields"]
        self.assertEqual({f["card"]["entity"] for f in rechts.values() if f["card"]["template"] == "orbit_fav"},
                         {e["entity_id"] for e in self.bestand["entities"] if "liebling" in e["labels"]})

    def test_umbenannter_drucker_und_gleichnamiger_fremdsensor(self):
        for e in self.bestand["entities"]:
            if e["entity_id"] == "sensor.probe_drucker_a_druckstatus":
                e.update(entity_id="sensor.probe_auftrag", name="Auftrag", device_class="enum")
            elif e["entity_id"] == "sensor.probe_drucker_b_druckstatus":
                e.update(manufacturer="Beispiel", model="Messgerät")
        self.abbild.write_text(json.dumps(self.bestand), encoding="utf-8")
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.lokal.read_bytes())
        drucker = config["button_card_templates"]["orbit_layout"]["variables"]["printers"]
        self.assertEqual(set(drucker), {"sensor.probe_auftrag"})
        self.assertEqual(drucker["sensor.probe_auftrag"]["pause"], "button.probe_drucker_a_druck_pause")
        knoten = next(v for v in config["views"] if v["path"] == "werkstatt")
        felder = knoten["cards"][0]["custom_fields"]["orbit"]["card"]["custom_fields"]
        sensor = next(f["card"] for k, f in felder.items() if k.startswith("n")
                      and f["card"]["entity"] == "sensor.probe_drucker_b_druckstatus")
        self.assertEqual(sensor["tap_action"], {"action": "more-info"})
        self.assertEqual(sensor["hold_action"], {"action": "more-info"})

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

    def wetter_karten(self):
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.oeffentlich.read_bytes())
        karten = {v["path"]: v["cards"][0] for v in config["views"]}
        wetter = karten["wetter"]["custom_fields"]
        suche = wetter["sheet"]["card"]["custom_fields"]["c1"]["card"]
        return suche, wetter["homi"]["card"], karten["homi"]["custom_fields"]["orbit"]["card"]

    def test_wetter_hover_nur_mit_maus_und_ohne_auswahlfarbe(self):
        suche, _, _ = self.wetter_karten()
        css = suche["extra_styles"]
        start = css.index("@media (hover: hover) and (pointer: fine)")
        ende = css.index("\n}", start)
        self.assertNotIn(":hover", css[:start] + css[ende:])
        self.assertIn(":hover", css[start:ende])
        self.assertNotIn("--o-accent", css[start:ende])
        self.assertRegex(css, r"\.chip\[data-pressed\] \{[^}]*background: var\(--o-accent\)")
        self.assertRegex(css, r"\.chip\[data-pressed\] button \{[^}]*color: var\(--o-badge\)")

    @unittest.skipUnless(shutil.which("node"), "JavaScript-Probe braucht Node.js")
    def test_wetter_genau_ein_ort_auch_bei_verzoegerter_antwort(self):
        suche, _, _ = self.wetter_karten()
        chips = suche["custom_fields"]["chips"]
        # Lit-Ausdrücke und Klickfunktionen der generierten Karte mit simuliertem HA ausführen.
        probe = """
const assert = require('node:assert/strict');
const render = new Function('states', 'hass', 'html', 'localStorage', 'setTimeout', 'clearTimeout',
    require('node:fs').readFileSync(0, 'utf8'));
const html = (parts, ...values) => {
    if (!parts[0].includes('data-pressed')) return values;
    const [pressed, aria, select, name, remove] = values;
    assert.equal(pressed, aria);
    return {pressed, select, name, remove: remove && remove.at(-1)};
};
const state = {state: 'A'};
const storage = {getItem: () => JSON.stringify(['A', 'a', ' A ', ' B  B ', 'b b', 'C']), setItem() {}};
const calls = [];
const hass = {callService: (_, __, {value}) => new Promise((resolve, reject) => calls.push({value, reject}))};
let rows, timeout;
const card = {addEventListener() {}, _updateRefresh: draw};
function draw() {
    rows = render.call(card, {'input_text.wetter_ort': state}, hass, html, storage,
        fn => { timeout = fn; }, () => {}).find(Array.isArray);
}
function check(expected) {
    assert.deepEqual(rows.filter(row => row.pressed).map(row => row.name), [expected]);
}
function update(value, expected) {
    state.state = value;
    draw();
    check(expected);
}
const chip = name => rows.find(row => row.name === name);
(async () => {
    draw();
    check('A');
    assert.deepEqual(rows.map(row => row.name), ['Zuhause', 'A', 'B B', 'C']);
    chip('B B').select();
    check('B B');
    const oldTimeout = timeout;
    chip('C').select();
    check('C');
    oldTimeout();
    check('C');
    update('B B', 'C');
    update('C', 'C');
    chip('A').select();
    chip('B B').select();
    chip('A').select();
    update('A', 'A');
    update('B B', 'A');
    update('A', 'A');
    chip('C').select();
    update('D', 'D');  // Wechsel vom zweiten Tablet.
    chip('C').select();
    check('C');
    calls.at(-1).reject();
    await Promise.resolve();
    check('D');
    chip('B B').select();
    timeout();
    check('D');
    const oldCall = chip('C').select();
    chip('A').select();
    calls.at(-2).reject();
    await oldCall;
    check('A');
    chip('B B').remove();
    check('A');
    assert.equal(calls.at(-1).value, 'A');
    timeout();
    check('D');
    chip('D').remove();
    check('Zuhause');
    assert.equal(chip('D'), undefined);
    assert.equal(calls.at(-1).value, '');
    timeout();
    check('D');
    chip('Zuhause').select();
    update('', 'Zuhause');
    chip('A').select();
    update('unknown', 'Zuhause');
    chip('C').select();
    update('unavailable', 'Zuhause');
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
        ergebnis = subprocess.run(["node", "-e", probe], input=chips[3:-3], capture_output=True, encoding="utf-8")
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)

    def test_schirm_und_zubehoer_ohne_haende(self):
        _, szene, figur = self.wetter_karten()
        self.assertNotRegex(str(szene), r"\bwx-(?:grip|hand)\b")
        for karte, klasse in ((figur, "umbrella"), (szene, "wx-umbrella")):
            inhalt = str(karte["custom_fields"])
            self.assertIn(f'<g class="body"><g class="{klasse}"', inhalt)
            self.assertIn('d="M48-25V20"', inhalt)
            self.assertIn('cx="48" cy="-25"', inhalt)
            self.assertNotIn("M30 85q3.5", inhalt)
            self.assertNotIn("84q4-6 10", inhalt)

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
        ergebnis = self.generiere()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        config = json.loads(self.lokal.read_bytes())
        karten = {ansicht["path"]: ansicht["cards"][0] for ansicht in config["views"]}
        self.assertNotIn("orbit_empty", config["button_card_templates"])
        ausgewaehlt = [e for e in self.bestand["entities"] if "zeigen" in e["labels"]]
        anzahl_knoten = Counter(e["area_id"] for e in ausgewaehlt)
        self.assertEqual([p for p in karten if p in anzahl_knoten],
                         [a["area_id"] for a in self.bestand["areas"] if a["area_id"] in anzahl_knoten])
        for pfad, anzahl in anzahl_knoten.items():
            with self.subTest(pfad=pfad):
                orbit = karten[pfad]["custom_fields"]["orbit"]["card"]
                felder = orbit["custom_fields"]
                knoten = [name for name in felder if name.startswith("n")]
                self.assertEqual(knoten, [f"n{i}" for i in range(anzahl)])
                self.assertEqual({felder[n]["card"]["entity"] for n in knoten},
                                 {e["entity_id"] for e in ausgewaehlt if e["area_id"] == pfad})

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
                self.generator.write_text(quelltext.replace('"button_card_templates": vorlagen,',
                                          f'"button_card_templates": vorlagen, "probe": {wert!r},'), encoding="utf-8")
                ergebnis = self.generiere()
                self.assertEqual(ergebnis.returncode, 1, ergebnis.stderr)
                self.assertIn("vertraulichen Wert", ergebnis.stderr)
                self.assertNotIn(wert, ergebnis.stderr)
                self.assertEqual(self.oeffentlich.read_bytes(), b"vorheriger Stand")
                self.assertFalse(self.lokal.exists())


if __name__ == "__main__":
    unittest.main()
