"""Vokabel-Hinweis aus HA-Namen (#82): Aufbau, Datei, Neuladen, Rückweg. Ohne HA und ohne Modell."""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np

import server
from hinweis import KOPF, Hinweisquelle, baue_hinweis, schreibe_hinweisdatei
from schutz import Ergebnis

BEREICHE = ["Büro", "Küche", "Bad", "Badezimmer", "Werkstatt"]
ENTITAETEN = [
    ("light.buro_buro", "Büro"),
    ("light.buro_hue_color_lamp_1", "Hue color lamp 1 Lampe 1"),
    ("light.waschraum", "Waschraum"),
    ("light.waschraum", "Warschraum"),  # Fehlhörung als Alias
    ("light.badezimmer", "Badlicht"),
    ("media_player.wohnzimmer_fernsi", "Fernsi (UE65RU7379UXZG) Fernsi"),
    ("sensor.dyson_temperatur", "Dyson Temperatur"),  # Sensor: kein Hinweis
    ("person.jemand", "Erika Muster"),  # Person: kein Hinweis
    ("switch.fritz_box_wlan", "FRITZ!Box 6591 Cable WLAN"),
    ("scene.buro_zocken", "Büro Zocken"),
]


def woerter(hinweis):
    return hinweis.rstrip(".").split(", ")


def test_aufbau():
    w = woerter(baue_hinweis(BEREICHE, ENTITAETEN, ohne=["Warschraum"]))
    assert tuple(w[:5]) == KOPF  # alter Kopf vorn, der Phantom-Schutz kennt ihn
    assert "Bürolicht" in w and "Badlicht" in w and "Waschraum" in w and "Fernsi" in w and "Zocken" in w
    assert "Küchenlicht" not in w  # Küche hat kein Licht
    assert "Warschraum" not in w  # Fehlhörung bleibt draußen
    for schrott in ("Hue", "Lampe", "UE65RU7379UXZG", "Temperatur", "Erika", "Muster", "FRITZ", "Cable", "WLAN"):
        assert schrott not in w
    assert len(w) == len({x.lower() for x in w})  # keine Doppelten
    assert w.index("Zocken") > w.index("Fernsi")  # Szenen zuletzt


def test_kuechenlicht_und_grenze():
    w = woerter(baue_hinweis(["Küche"], [("light.kuche_decke", "Küche Decke")]))
    assert "Küchenlicht" in w
    viele = [(f"light.raum{i}", f"Raumname{chr(65 + i % 26)}{chr(97 + i // 26)}") for i in range(100)]
    assert len(woerter(baue_hinweis([], viele, max_woerter=20))) == 20


def test_datei_schreiben_nur_bei_aenderung(tmp_path):
    p = tmp_path / "hinweis.txt"
    assert schreibe_hinweisdatei(p, "Homi, Büro.")
    assert not schreibe_hinweisdatei(p, "Homi, Büro.")
    assert schreibe_hinweisdatei(p, "Homi, Bad.")
    assert p.read_text(encoding="utf-8").strip() == "Homi, Bad."
    assert not list(tmp_path.glob("*.tmp"))


def test_quelle_neu_laden_und_rueckweg(tmp_path):
    p = tmp_path / "hinweis.txt"
    q = Hinweisquelle(p, "FEST")
    assert q.aktuell() == "FEST"  # keine Datei
    p.write_text("Homi, Büro.\n", encoding="utf-8")
    assert q.aktuell() == "Homi, Büro."
    p.write_text("Homi, Bad.\n", encoding="utf-8")
    os.utime(p, (time.time() + 5, time.time() + 5))
    assert q.aktuell() == "Homi, Bad."
    p.unlink()
    assert q.aktuell() == "FEST"  # Datei löschen = Rückweg ohne Neustart
    p.write_text("   \n", encoding="utf-8")
    assert q.aktuell() == "FEST"  # leere Datei = fester Hinweis


class MitPrompt:
    name = geraet = "gpu"

    def __init__(self):
        self.prompts = []

    def erkenne(self, audio, sprechdauer, prompt=None):
        self.prompts.append(prompt)
        return Ergebnis(text="ok", versuche=1)


def test_dienst_reicht_hinweis_weiter(tmp_path):
    import asyncio

    g, c = MitPrompt(), MitPrompt()
    p = tmp_path / "hinweis.txt"
    d = server.Dienst(gpu=g, lade_cpu=lambda: c, sprachpruefer=lambda a: 1.0,
                      hinweis=Hinweisquelle(p, server.PROMPT).aktuell)
    asyncio.run(d.erkenne(np.zeros(16000, np.float32)))
    p.write_text("Homi, Büro.", encoding="utf-8")
    asyncio.run(d.erkenne(np.zeros(16000, np.float32)))
    d.gpu_ok = False
    asyncio.run(d.erkenne(np.zeros(16000, np.float32)))
    assert g.prompts == [server.PROMPT, "Homi, Büro."]
    assert c.prompts == ["Homi, Büro."]  # CPU-Rückfall bekommt denselben Hinweis


def test_gpu_prozess_reicht_hinweis_durch():
    from gpu_prozess import GpuProzess

    g = GpuProzess("test:echo", "", zeitlimit_s=2, ladezeit_s=60)
    g.starten()
    try:
        assert g.erkenne(np.zeros(8000, np.float32), 0.5, "Homi, Büro.").text == "8000 Samples [Homi, Büro.]"
        assert g.erkenne(np.zeros(8000, np.float32), 0.5).text == "8000 Samples"
    finally:
        g.stoppen()
