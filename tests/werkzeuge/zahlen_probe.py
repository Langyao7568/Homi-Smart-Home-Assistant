# -*- coding: utf-8 -*-
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "werkzeuge"))
from lokal import lokaler_wert

sys.path.insert(0, sys.argv[1])
from zahlen_de import speak_numbers

ha_host = urlsplit(lokaler_wert("HA_URL")).hostname
tests = [
    "Es ist 1 Uhr.", "Es ist 1:05 Uhr.", "Es ist 13:05 Uhr.", "Um 7 Uhr klingelt der Wecker.", "Es ist 24:00 Uhr.",
    "Ich habe 1 Lampe eingeschaltet.", "Es ist 1 Lampe an.", "Noch 1 Minute.", "Der Timer läuft noch 1 Minute und 30 Sekunden.",
    "Es sind 21 Lampen.", "Es sind 101 Geräte.", "1001 Nacht", "Es ist 1 Grad kalt.", "Es sind 21.5 °C.", "Es sind 21,5°C.",
    "Temperatur: 7.5 Grad", "-0,5 °C", "Zwischen 18–20 Uhr", "Von 18:00 bis 20:30 Uhr", "Das kostet 5 €.", "Das kostet 4,99 €.",
    "10.000 Schritte", "Im 1. Stock", "Am 3. Advent", "Der 2. Drucker ist fertig.", "Heute ist Montag, der 7. Dezember 2026.",
    "Heute ist der 07.12.2026.", "Am 31.12. ist Silvester.", "2026-12-07", "Version 2026.12.0", ha_host,
    "Der Druck ist zu 87 % fertig, noch 1 h 12 min.", "Noch 2h 5min", "Wind 12 km/h aus Südwest", "Luftdruck 1013 hPa",
    "PM2.5 liegt bei 3 µg/m³", "CO2: 650 ppm", "Die Fläche ist 20 m² groß.", "5 kWh", "230 V", "Kanal 5 GHz", "2,4 GHz und 5 GHz",
    "Lautstärke 0.35", "Helligkeit: 30%", "3x täglich", "1/2", "Nr. 5", "ca. 20 Minuten", "Um 9:5 Uhr", "8:00", "Es ist 0:30 Uhr.",
    "1.000.000.000 Sterne", "Die Düse hat 220°C, das Bett 55°C.", "Raum 2.1", "Um 1 ist Schluss.", "Die 1 gewinnt.", "100", "1",
    "Saros 20 Sonic ist fertig.", "X1C_00M00A2B0808899 Druckraumbeleuchtung ist an.", "Hue white candle 1 und 2 sind aus.",
    "Es ist 23:15.", "Sonnenaufgang um 08:14 Uhr.", "+5 Grad", "5–7 Grad", "minus 3 bis -1 Grad", "-3 bis -1 °C",
]
for t in tests:
    print("%-55s -> %s" % (t, speak_numbers(t)))
