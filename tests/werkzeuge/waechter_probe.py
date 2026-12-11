# -*- coding: utf-8 -*-
"""Offline-Probe der Wächter-Regeln (BUG-23). Schaltet nichts, braucht kein HA."""
import sys
sys.path.insert(0, sys.argv[1])
import waechter as w

print("== ist_halluzination")
for t in [
    " Untertitelung des ZDF, 2020", "Untertitel der Amara.org-Community", "Vielen Dank fürs Zuschauen!",
    " Schlafzimmer, Büro, Bad, Küche, Waschraum, Werkstatt an. Dyson, Luftbefeuchter,",
    "Licht im Schlafzimmer, Büro, Bad, Küche, Waschraum, Werkstatt an. Dyson, Luftbefeuchter",
    # neue Whisper-Ausgaben bei Stille seit dem neuen initial_prompt (gemessen 8.12. 08:10)
    " Homi, Saugi, Saros.", " Dyson, Sonos, Dyson, Sonos.", " Thank you.", "Homi, Saugi, Saros, Dyson, Sonos.",
    "Saugi, Saros.", "Homi.", "Dyson, Sonos.", "", " ... ", "Vielen Dank.", "Tschüss.", "Bis zum nächsten Mal.",
    # echte Befehle, die NICHT verworfen werden duerfen
    "Schalte das Licht im Büro an.", "Bürolichter aus", "Wie spät ist es?", "Wohnzimmer, Büro, Bad, Küche aus",
    "Mach Büro, Bad und Küche aus", "Saugi, fang an zu saugen", "Licht an", "Ja", "Stopp",
]:
    print("  %-5s %r" % (w.ist_halluzination(t), t))


def call(tool, **args):
    return {"function": {"name": tool, "arguments": args}}


print("== pruefe_werkzeuge")
faelle = [
    ("Tag: Bereich ohne Domain", [call("HassTurnOn", area="Schlafzimmer")], False),
    ("Tag: Bereich mit switch", [call("HassTurnOn", area="Bad", domain=["switch"])], False),
    ("Tag: Bereich aus, switch+light", [call("HassTurnOff", area="Bad", domain=["light", "switch"])], False),
    ("Tag: Kamera per Name", [call("HassTurnOff", name="Xiaomi Smart Camera C701")], False),
    ("Tag: Cami", [call("HassTurnOff", name="Cami")], False),
    ("Tag: Camira", [call("HassTurnOff", name="Camira")], False),
    ("Tag: Dock Moppwäsche", [call("HassTurnOn", name="Saros 20 Sonic Dock Moppwäsche")], False),
    ("Tag: Gast-WLAN", [call("HassTurnOff", name="Gast-WLAN")], False),
    ("Tag: Fire smoke alarm switch", [call("HassTurnOff", name="Fire smoke alarm switch")], False),
    ("Tag: Motion detection (ohne Kamera im Namen)", [call("HassTurnOff", name="Motion detection")], False),
    ("Tag: Human tracking", [call("HassTurnOff", name="Human tracking")], False),
    ("Tag: Mute", [call("HassTurnOn", name="Mute")], False),
    ("Tag: 4x Einschalten", [call("HassTurnOn", name="Büro"), call("HassTurnOn", name="Bad"), call("HassTurnOn", name="Küche"), call("HassTurnOn", name="Flur")], False),
    ("Tag: Saugroboter starten", [call("HassVacuumStart", name="Saugi")], False),
    ("Tag: beide Sauger starten", [call("HassVacuumStart", name="Saugi"), call("HassVacuumStart", name="Saros")], False),
    ("Tag: Dyson an", [call("HassTurnOn", name="Dyson")], False),
    ("Tag: Szene", [call("HassTurnOn", name="Schlafzimmer Hell")], False),
    ("Nacht: Licht Büro an", [call("HassTurnOn", area="Büro", domain=["light"])], True),
    ("Nacht: Nachtlicht an", [call("HassTurnOn", name="Schlafzimmer Nachtlicht")], True),
    ("Nacht: Licht aus", [call("HassTurnOff", area="Büro")], True),
    ("Nacht: Uhrzeit", [call("llm__GetDateTime")], True),
    ("Nacht: Zustand", [call("homeassistant__GetLiveContext", domain=["light"])], True),
    ("Nacht: Timer", [call("HassStartTimer", minutes=5)], True),
    ("Nacht: Saugroboter", [call("HassVacuumStart", name="Saugi")], True),
    ("Nacht: Helligkeit", [call("HassLightSet", name="Büro", brightness=30)], True),
    ("Nacht: Fernseher an", [call("HassTurnOn", name="Fernsi")], True),
    ("Nacht: Lautstärke", [call("HassSetVolume", name="Sonos", volume_level=80)], True),
    ("Nacht: Musik weiter", [call("HassMediaUnpause", name="Sonos")], True),
    ("Nacht: Kamera aus", [call("HassTurnOff", name="Cami")], True),
    ("Nacht: Dyson aus", [call("HassTurnOff", name="Dyson")], True),
]
for titel, calls, nacht in faelle:
    erlaubt, gesperrt = w.pruefe_werkzeuge(calls, nacht)
    e = ["%s%s" % (w._werkzeug(c)[0], w._werkzeug(c)[1]) for c in erlaubt]
    g = ["%s (%s)" % (w._werkzeug(c)[0], grund) for c, grund in gesperrt]
    print("  %-46s erlaubt=%s gesperrt=%s" % (titel, e, g))

print("== ohne_rueckfragen")
for t in ["Welches Licht meinst du?", "Das Licht ist aus. Soll ich noch etwas tun?", "Gute Nacht."]:
    print("  %r -> %r" % (t, w.ohne_rueckfragen(t)))
