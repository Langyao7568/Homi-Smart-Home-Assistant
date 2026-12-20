"""Erzeugt die Lovelace-Konfiguration fuer das Homi-Orbit-Dashboard (Entwurf E2).

Raeume kreisen um Homi, ein Raum fuehrt in eine Unteransicht, in der seine Geraete kreisen.
Ausgabe: dashboard-homi-orbit.json mit Platzhaltern, lokal/ mit echten Werten.
"""
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from html import escape, unescape
from pathlib import Path
from tempfile import NamedTemporaryFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "werkzeuge"))
from ha_bestand import BESTAND, DASHBOARD, FAVORIT
from zuhause import STANDARD_NAME, geschuetzte_ids, lade_zuhause, raumtyp_raten
from pruefe_oeffentlich import finde_befunde

BASE = "/dashboard-homi"

# ---------------------------------------------------------------- Gesichter / Symbole
def face(fill, eyes="dots", mouth="smile", shape="circle"):
    body = ('<rect x="3" y="8" width="42" height="30" rx="8" fill="%s"/>' % fill) if shape == "tv" else (
        '<circle cx="24" cy="24" r="22" fill="%s"/>' % fill)
    ey = {"dots": '<circle cx="17" cy="22" r="3" fill="#04121a"/><circle cx="31" cy="22" r="3" fill="#04121a"/>',
          "lines": '<path d="M14 22h6M28 22h6" stroke="#04121a" stroke-width="3" stroke-linecap="round"/>',
          "closed": '<path d="M14 22q3-3 6 0M28 22q3-3 6 0" stroke="#04121a" stroke-width="2.5" fill="none" stroke-linecap="round"/>'}[eyes]
    mo = {"smile": '<path d="M17 30q7 6 14 0" stroke="#04121a" stroke-width="2.5" fill="none" stroke-linecap="round"/>',
          "flat": '<path d="M18 31h12" stroke="#04121a" stroke-width="2.5" stroke-linecap="round"/>',
          "o": '<circle cx="24" cy="31" r="3" fill="none" stroke="#04121a" stroke-width="2.5"/>',
          "tv": '<path d="M18 29q6 4 12 0" stroke="#04121a" stroke-width="2.5" fill="none" stroke-linecap="round"/>'}[mouth]
    return '<svg viewBox="0 0 48 48" aria-hidden="true">%s%s%s</svg>' % (body, ey, mo)


def line_icon(paths):
    # {C} wird zur Laufzeit durch die Farbe ersetzt (aktiv = Akzent, sonst gedaempft)
    return '<svg viewBox="0 0 40 40" fill="none" aria-hidden="true">%s</svg>' % paths


F_TV = face("#f7d9d5", mouth="tv", shape="tv")
F_CAST = face("#f3dcf0", mouth="tv", shape="tv")
F_LIGHT = face("#fde7a8")
F_LIGHT2 = face("#fde7a8", eyes="closed")
F_VACUUM = face("#cde8d5")
F_SAROS = face("#d5e3f7", eyes="lines", mouth="flat")
F_SONOS = face("#e6dcf5", mouth="o")
F_CAM = face("#dfe6ea", mouth="o")
F_FAN = face("#d3eef2", mouth="o")
F_PRINTER = (
    '<svg viewBox="0 0 48 48" aria-hidden="true">'
    '<g fill="none" stroke="{C}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M7 11 15 5h24l3 5v27l-8 6M34 11l5-6M34 15l8-5"/>'
    '<rect x="6" y="11" width="29" height="32" rx="4" fill="var(--o-soft)"/>'
    '<path d="M11 17h19M18 17v4l2.5 2 2.5-2v-4M11 38h19M15 38l2-4h7l2 4M38.5 20v11"/>'
    '<path d="M18.5 29q2 2 4 0"/>'
    '<circle cx="15" cy="26" r="1.3" fill="{C}" stroke="none"/>'
    '<circle cx="26" cy="26" r="1.3" fill="{C}" stroke="none"/></g></svg>'
)

I_SOFA = line_icon('<path d="M6 22v-6a4 4 0 0 1 4-4h20a4 4 0 0 1 4 4v6M4 22h32v7H4zM8 29v4M32 29v4" stroke="{C}" stroke-width="2.2" stroke-linejoin="round"/>')
I_BED = line_icon('<path d="M5 30V10M5 22h30v8M35 30V22M9 22v-5h9v5" stroke="{C}" stroke-width="2.2" stroke-linejoin="round"/>')
I_POT = line_icon('<path d="M8 16h24v12a6 6 0 0 1-6 6H14a6 6 0 0 1-6-6zM4 18h4M32 18h4M14 10c0-2 2-2 2-4M20 10c0-2 2-2 2-4M26 10c0-2 2-2 2-4" stroke="{C}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
I_BATH = line_icon('<path d="M5 20h30v4a8 8 0 0 1-8 8H13a8 8 0 0 1-8-8zM10 20V9a3 3 0 0 1 6 0M12 32l-2 4M28 32l2 4" stroke="{C}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
I_GAME = line_icon('<path d="M12 14h16a7 7 0 0 1 7 7v3a5 5 0 0 1-9 3l-2-3h-8l-2 3a5 5 0 0 1-9-3v-3a7 7 0 0 1 7-7zM13 18v6M10 21h6" stroke="{C}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="26" cy="19.5" r="1.4" fill="{C}"/><circle cx="29" cy="23" r="1.4" fill="{C}"/>')
I_SUNSET = line_icon('<path d="M6 28h28M11 28a9 9 0 0 1 18 0M20 9v4M9 15l3 3M31 15l-3 3M13 33h14" stroke="{C}" stroke-width="2.2" stroke-linecap="round"/>')
I_DESK = line_icon('<path d="M8 34h24M14 34l4-14M18 20l-6-8 10-4 4 9zM22 17h8" stroke="{C}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
I_TECH = line_icon('<rect x="9" y="8" width="22" height="16" rx="3" stroke="{C}" stroke-width="2.2"/><path d="M14 30h12M20 24v6M15 14h10M15 18h6" stroke="{C}" stroke-width="2.2" stroke-linecap="round"/>')
I_TOOL = line_icon('<path d="M25 6a7 7 0 0 0-8 9L6 26l4 4 11-11a7 7 0 0 0 9-8l-4 4-4-1-1-4z" stroke="{C}" stroke-width="2.2" stroke-linejoin="round"/>')
I_WIFI = line_icon('<path d="M6 16a20 20 0 0 1 28 0M11 21a13 13 0 0 1 18 0M16 26a6 6 0 0 1 8 0" stroke="{C}" stroke-width="2.2" stroke-linecap="round"/><circle cx="20" cy="31" r="2" fill="{C}"/>')
I_SCENE = line_icon('<path d="M20 6l3.5 8.5L32 16l-6.5 5.5L27.5 31 20 26l-7.5 5 2-9.5L8 16l8.5-1.5z" stroke="{C}" stroke-width="2.2" stroke-linejoin="round"/>')
I_MOON = line_icon('<path d="M30 24A12 12 0 0 1 16 10a12 12 0 1 0 14 14z" stroke="{C}" stroke-width="2.2" stroke-linejoin="round"/>')
I_BOOK = line_icon('<path d="M6 10c5-2 10-2 14 1 4-3 9-3 14-1v20c-5-2-10-2-14 1-4-3-9-3-14-1zM20 11v20" stroke="{C}" stroke-width="2.2" stroke-linejoin="round"/>')
I_LEAF = line_icon('<path d="M8 32C8 18 18 8 32 8c0 14-10 24-24 24zM8 32l12-12" stroke="{C}" stroke-width="2.2" stroke-linecap="round"/>')
I_DIM = line_icon('<circle cx="20" cy="20" r="7" stroke="{C}" stroke-width="2.2"/><path d="M20 5v4M20 31v4M5 20h4M31 20h4" stroke="{C}" stroke-width="2.2" stroke-linecap="round"/>')
I_BACK = '<svg viewBox="0 0 22 22" fill="none" aria-hidden="true"><path d="M14 4l-7 7 7 7" stroke="var(--o-accent)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
I_WAVE = '<svg viewBox="0 0 28 28" fill="none" aria-hidden="true"><path d="M2 14h3M7 9v10M11 5v18M15 9v10M19 11v6M23 13v2" stroke="var(--o-accent)" stroke-width="2.2" stroke-linecap="round"/></svg>'
I_NIGHT = '<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><path d="M20 16A9 9 0 0 1 10 6a9 9 0 1 0 10 10z" stroke="var(--o-accent)" stroke-width="2"/></svg>'
I_POWER = '<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><path d="M13 3v8M7.5 6.5a8 8 0 1 0 11 0" stroke="var(--o-accent)" stroke-width="2" stroke-linecap="round"/></svg>'
I_VAC = '<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><circle cx="13" cy="13" r="9" stroke="var(--o-accent)" stroke-width="2"/><circle cx="13" cy="9" r="2" fill="var(--o-accent)"/></svg>'

MASCOT = ('<svg viewBox="0 0 96 96" role="img" aria-label="__ASSISTENT__">'
          '<path d="M48 6v10" stroke="#0e9aa7" stroke-width="3" stroke-linecap="round"/>'
          '<circle cx="48" cy="6" r="4" fill="#0e9aa7"/>'
          '<path d="M60 4q6 4 0 10M66 0q10 7 0 18" stroke="#0e9aa7" stroke-width="2.5" fill="none" stroke-linecap="round"/>'
          '<path class="dach" d="M14 44 L48 16 L82 44 Q86 48 82 50 L14 50 Q10 48 14 44 Z" fill="#0b6f78"/>'
          '<rect x="18" y="42" width="60" height="48" rx="16" fill="#0e9aa7"/>'
          '<ellipse cx="37" cy="62" rx="6" ry="7" fill="#04121a"/><ellipse cx="59" cy="62" rx="6" ry="7" fill="#04121a"/>'
          '<circle cx="39" cy="60" r="2" fill="#fff"/><circle cx="61" cy="60" r="2" fill="#fff"/>'
          '<path d="M41 75q7 6 14 0" stroke="#04121a" stroke-width="3" fill="none" stroke-linecap="round"/></svg>')

# Lebendiger Homi: Stimmung und Zubehör werden am SVG geschaltet.
VOICE_SENSOR = "sensor.hey_homi_voice_satellite"  # Kiosk Satellite: idle/listening/processing/responding
SPEAKING = "input_boolean.homi_spricht"  # an, solange die Antwort hörbar spielt (Automation homi_tablet_sprechsignal)
# Zweites Tablet (Schlafzimmer, Honor ELN2-W29). Jedes Tablet zeigt seinen eigenen Sprachzustand;
# erkannt am Gerätemodell im User-Agent, sonst (PC-Browser) gelten beide.
VOICE_SENSOR_2 = "sensor.homi_schlafzimmer_voice_satellite"
SPEAKING_2 = "input_boolean.homi_spricht_schlafzimmer"
VOICE_STATE_JS = (
    "const homiT2 = /ELN2-W29/.test(navigator.userAgent);"
    "const homiTabs = homiT2 ? [[" + json.dumps(VOICE_SENSOR_2) + ", " + json.dumps(SPEAKING_2) + "]]"
    " : /YLE-W09/.test(navigator.userAgent) ? [[" + json.dumps(VOICE_SENSOR) + ", " + json.dumps(SPEAKING) + "]]"
    " : [[" + json.dumps(VOICE_SENSOR) + ", " + json.dumps(SPEAKING) + "], [" + json.dumps(VOICE_SENSOR_2) + ", " + json.dumps(SPEAKING_2) + "]];"
    "const speaking = homiTabs.some(([, sp]) => states[sp]?.state === 'on');"
    "const voice = homiTabs.map(([v]) => states[v]).find((x) => x && x.state !== 'idle') ?? states[homiTabs[0][0]];"
)
VOICE_WATCH = [VOICE_SENSOR, SPEAKING, VOICE_SENSOR_2, SPEAKING_2]
AUFGEWACHT = "input_datetime.homi_aufgewacht"  # setzt automation.homi_wecker zur Weckzeit (Aufwach-Animation)
# Schlafzimmer-Tablet (2026-12-09): nachts Zipfelmütze, am Tag Sternendach. "Tag" = nach dem Wecker, bis wieder Modus "Nacht"
# ist (höchstens 16 h). Dieselbe Regel gilt für das große Gesicht und für die kleine Figur (Übersicht, Räume, Geräte).
VOICE_STATE_JS += (
    "const homiWake = Date.now() / 1000 - (states[" + json.dumps(AUFGEWACHT) + "]?.attributes?.timestamp ?? NaN);"
    "const homiHut = !homiT2 ? '' : homiWake >= 6 && homiWake < 16 * 3600"
    " && states['input_select.homi_modus']?.state !== 'Nacht' ? 'sterndach' : 'zipfel';"
)
VOICE_WATCH += [AUFGEWACHT, "input_select.homi_modus"]

# Zipfelmütze nur auf dem Schlafzimmer-Tablet (Entwurf design/preview/homi-zipfelmuetze.html, freigegeben 2026-12-08).
MUETZE_MASCOT = '<g class="zipfel-muetze"><path d="M17 44 48 19 79 44Z" fill="#2e3f86"/><path d="M45 21q11-8 21-3 6 3 7 11l-4 1q-1-6-5-8-6-3-14 3Z" fill="#2e3f86"/><circle cx="30" cy="38" r="1.2" fill="#ffe9a8"/><circle cx="46" cy="30" r="1.4" fill="#ffe9a8"/><circle cx="61" cy="36" r="1.2" fill="#ffe9a8"/><circle cx="62" cy="21" r="1.1" fill="#ffe9a8"/><rect x="15" y="40" width="66" height="7" rx="3.5" fill="#eef3ff"/><circle cx="71" cy="31" r="4" fill="#eef3ff"/></g>'
# Sternendach (Entwurf proben/schlafzimmer-tag.html, Vorschlag D): Dach im Mützenstoff mit Sternen, Antenne mit Bommel.
MUETZE_MASCOT += ('<g class="stern-dach"><path d="M14 44 L48 16 L82 44 Q86 48 82 50 L14 50 Q10 48 14 44 Z" fill="#2e3f86"/>'
                  '<rect x="11" y="44.5" width="74" height="6" rx="3" fill="#eef3ff"/>'
                  '<circle cx="30" cy="39" r="1.2" fill="#ffe9a8"/><circle cx="46" cy="29" r="1.4" fill="#ffe9a8"/><circle cx="61" cy="37" r="1.2" fill="#ffe9a8"/>'
                  '<circle cx="40" cy="37.5" r="1" fill="#ffe9a8"/><circle cx="52" cy="38.5" r="1" fill="#ffe9a8"/><circle class="bommel" cx="48" cy="6" r="4.3" fill="#eef3ff"/></g>')
MUETZE_FACE = '<svg class="tface-muetze" viewBox="0 0 1000 60" preserveAspectRatio="none" aria-hidden="true"><path class="stoff" d="M0 0H1000V36Q1000 46 990 46H10Q0 46 0 36Z"/><rect class="rand" x="0" y="34" width="1000" height="14" rx="7"/></svg><svg class="tface-zipfel" viewBox="0 0 200 170" aria-hidden="true"><path class="stoff" d="M0 0H200Q210 80 176 136L150 128Q170 76 124 52 78 36 0 40Z"/><circle class="stern" cx="70" cy="18" r="4.5"/><circle class="stern" cx="140" cy="24" r="4"/><circle class="stern" cx="186" cy="84" r="3.8"/><circle class="bommel" cx="163" cy="140" r="20"/></svg>'
MUETZE_CSS = """
.homi .zipfel-muetze { display: none; }
.homi.zipfel .zipfel-muetze { display: inline; }
.homi.zipfel .antenne-stab, .homi.zipfel .waves { display: none; }
/* 2026-12-09: Das Hausdach ist breiter als die Mütze und schaute darunter hervor; die Glühbirne schwebte ohne Antenne frei
   über dem Kopf (außerhalb des Kreises). Mit Mütze: Dach aus, Birne sitzt auf der Mützenspitze. */
.homi.zipfel .dach { display: none; }
.homi.zipfel .bulb { transform: translateY(20px); }
.homi .stern-dach { display: none; }
.homi.sterndach .stern-dach { display: inline; }
"""
MUETZE_FACE_CSS = """
.tface-muetze, .tface-zipfel { display: none; }
.tface-wrap.zipfel .tface-muetze { display: block; position: absolute; left: 0; top: 0; width: 100%; height: 8.5%; z-index: 3; }
.tface-wrap.zipfel .tface-zipfel { display: block; position: absolute; right: 2%; top: 0; width: 18%; z-index: 2; }
.tface-wrap.zipfel .tface-dach, .tface-wrap.zipfel .tface-ant { display: none; }
.tface-muetze .stoff, .tface-zipfel .stoff { fill: #2e3f86; }
.tface-muetze .rand, .tface-zipfel .bommel { fill: #eef3ff; }
.tface-zipfel .stern { fill: #ffe9a8; }
.tface-wrap.zipfel .tface-zipfel { transform-origin: 10% 0; animation: t-zipfel 6s ease-in-out infinite; }
@keyframes t-zipfel { 0%,100% { transform: rotate(0deg); } 50% { transform: rotate(2.5deg); } }
@media (prefers-reduced-motion: reduce) { .tface-wrap.zipfel .tface-zipfel { animation: none; } }
"""

# Bei Regen verlängert sich die Antenne bis zur Spitze des Schirms. Beide Figuren
# verwenden dieselbe Zeichnung im bewegten Körper, auch mit Mütze oder Sternendach.
WEATHER_MASCOT_UMBRELLA = (
    '<g class="umbrella" stroke="#264e6b" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M48-25V20" stroke="#0e9aa7" stroke-width="3"/>'
    '<circle cx="48" cy="-25" r="4" fill="#0e9aa7" stroke-width="1.5"/>'
    '<path d="M4 3C10-15 29-23 48-23S86-15 92 3Q81-5 70 3Q59-5 48 3Q37-5 26 3Q15-5 4 3Z"'
    ' fill="#95d5de" stroke-width="2"/>'
    '<path d="M26 3Q30-15 48-23V3Q37-5 26 3Z" fill="#c6edf0" stroke-width="1.5"/>'
    '<path d="M48-23Q66-15 70 3Q81-5 92 3C86-15 67-23 48-23Z" fill="#69afc7" stroke-width="1.5"/>'
    '</g>'
)

# In der Wetterszene liegt der Schirm im freien Himmel oberhalb des Figuren-SVG.
# Die kleine Figur braucht dafür Platz im Quadrat, einschließlich des Hüpfens.
MASCOT_VIEWBOX = """${accessories.includes('schirm') ? '-30 -51 156 156' : '0 0 96 96'}"""
MASCOT_ANIM = (
    '<svg viewBox=' + MASCOT_VIEWBOX + ' class="homi ${mood} ${accessories} ${reaction}" role="img" aria-label="__ASSISTENT__" style=${bulbStyle}>'
    '<g class="print-progress" fill="none" stroke-linecap="round">'
    '<circle cx="87" cy="65" r="8" stroke="var(--o-line)" stroke-width="2.5"/>'
    '<circle cx="87" cy="65" r="8" pathLength="100" transform="rotate(-90 87 65)"'
    ' stroke="var(--o-accent)" stroke-width="2.5" stroke-dasharray="var(--homi-print-progress, 0) 100"/>'
    '<path class="print-spark" d="M86 46v6m-3-3h6m4 5v4m-2-2h4" stroke="var(--o-accent)" stroke-width="1.5"/></g>'
    '<g class="reaction-body"><g class="body">'
    + WEATHER_MASCOT_UMBRELLA +
    '<g class="antenne-stab"><path d="M48 6v10" stroke="#0e9aa7" stroke-width="3" stroke-linecap="round"/>'
    '<circle cx="48" cy="6" r="4" fill="#0e9aa7"/></g>'
    '<g class="waves" fill="none" stroke="#0e9aa7" stroke-width="2.5" stroke-linecap="round"><path d="M60 4q6 4 0 10"/><path d="M66 0q10 7 0 18"/></g>'
    '<path class="dach" d="M14 44 L48 16 L82 44 Q86 48 82 50 L14 50 Q10 48 14 44 Z" fill="#0b6f78"/>'
    '<rect x="18" y="42" width="60" height="48" rx="16" fill="#0e9aa7"/>'
    '<ellipse class="tv-reflection" cx="48" cy="63" rx="22" ry="13" fill="#a3dcff"/>'
    + MUETZE_MASCOT +
    '<g class="face-default">'
    '<g class="brows" stroke="#04121a" stroke-width="2.5" stroke-linecap="round"><path d="M30 51l10 3"/><path d="M66 51l-10 3"/></g>'
    '<g class="eyes"><ellipse cx="37" cy="62" rx="6" ry="7" fill="#04121a"/><ellipse cx="59" cy="62" rx="6" ry="7" fill="#04121a"/>'
    '<g class="pupils"><circle cx="39" cy="60" r="2" fill="#fff"/><circle cx="61" cy="60" r="2" fill="#fff"/></g></g>'
    '<g class="lids" stroke="#04121a" stroke-width="3" stroke-linecap="round" fill="none"><path d="M31 63q6 4 12 0"/><path d="M53 63q6 4 12 0"/></g>'
    '<path class="mouth mouth-smile" d="M41 75q7 6 14 0" stroke="#04121a" stroke-width="3" fill="none" stroke-linecap="round"/>'
    '<path class="mouth mouth-flat" d="M42 78q6 -3 12 0" stroke="#04121a" stroke-width="3" fill="none" stroke-linecap="round"/>'
    '<ellipse class="mouth mouth-o" cx="48" cy="77" rx="3.2" ry="3.6" fill="#04121a"/></g>'
    '<g class="face-delight" fill="#04121a">'
    '<path d="M31 62q6-8 12 0m10 0q6-8 12 0" fill="none" stroke="#04121a" stroke-width="3" stroke-linecap="round"/>'
    '<path class="mouth" d="M40 74q8 3 16 0c-1 10-15 10-16 0Z"/></g>'
    '<g class="face-yawn" fill="#04121a">'
    '<path d="M31 62q6 5 12 0m10 0q6 5 12 0" fill="none" stroke="#04121a" stroke-width="3" stroke-linecap="round"/>'
    '<ellipse class="mouth" cx="48" cy="76" rx="5" ry="6"/></g>'
    '<circle cx="28" cy="73" r="4" fill="#f4a3a3"/><circle cx="68" cy="73" r="4" fill="#f4a3a3"/>'
    '<g class="glasses" fill="#12323d" stroke="#d4f4f3" stroke-width="1.5">'
    '<path d="M41 59q7-4 14 0m-26-1-5-3m43 3 5-3" fill="none" stroke="#12323d" stroke-width="2"/>'
    '<rect x="28" y="55" width="17" height="13" rx="4"/><rect x="51" y="55" width="17" height="13" rx="4"/>'
    '<path d="m31 62 4-4m19 4 4-4" stroke="#7eaeb5" stroke-linecap="round"/></g>'
    '<g class="scarf" fill="#f2b25c" stroke="#b87738" stroke-width="1.4" stroke-linejoin="round">'
    '<path d="M61 84q5-2 10 0l6 14-7 3Z"/><path d="M19 81q28 3 58-2l-1 8q-28 7-56 2Z"/>'
    '<path d="m28 83 1 7m7-7 1 8m28-9 2 7" stroke="#ffe0a6"/></g>'
    '<g class="popcorn">'
    '<g stroke="#e7b958" stroke-width=".8" stroke-linejoin="round">'
    '<path d="M38 81c-2-2 0-4 2-4 0-2 4-2 5 0 2-1 4 1 3 4Z" fill="#fff2bd"/>'
    '<path d="M43 81c-1-2 1-4 3-4 0-2 4-3 5 0 2-1 4 2 2 4Z" fill="#fffaf0"/>'
    '<path d="M51 81c-1-2 1-4 3-3 1-2 4-2 4 0 2 0 3 2 1 3Z" fill="#ffe6a0"/>'
    '<path class="popcorn-hop" d="M53 80c-2-1-1-3 1-3 0-2 3-2 4 0 2 0 2 3 0 3-1 2-4 2-5 0Z" fill="#fff2bd"/></g>'
    '<path d="M36.5 81h23l-2.7 11q-.4 2-2.4 2H41.6q-2 0-2.4-2Z" fill="#fff4e8"/>'
    '<path d="M38 81h4.5l1 13h-2q-1.9 0-2.3-2Zm7.8 0h4.4l-.3 13h-3.8Zm7.7 0H58l-1.2 11q-.4 2-2.3 2h-2Z" fill="#ef5b5e"/>'
    '<path d="M36.5 81h23l-2.7 11q-.4 2-2.4 2H41.6q-2 0-2.4-2Z" fill="none" stroke="#a83b50" stroke-width="1"/>'
    '<path d="M36.5 81h23" stroke="#fffaf0" stroke-width="1.4" stroke-linecap="round"/></g>'
    '<g class="sleep-mask">'
    '<path d="M25 49h-4m50 0h4" stroke="#413769" stroke-width="2.6" stroke-linecap="round"/>'
    '<path d="M32 42h32c5 0 8 3 8 7s-3 6-7 6h-8c-4 0-5-3-9-3s-5 3-9 3h-8c-4 0-7-2-7-6s3-7 8-7Z"'
    ' fill="#8778c7" stroke="#413769" stroke-width="1.3"/>'
    '<path d="M31 45h34" stroke="#b7a9ec" stroke-width="1.1" stroke-linecap="round"/>'
    '<path d="M32 49q4 4 8 0m16 0q4 4 8 0" fill="none" stroke="#f1e8ff" stroke-width="1.3" stroke-linecap="round"/></g>'
    '<g class="chef-hat" stroke="#9bb6bd" stroke-width="1.5" stroke-linejoin="round">'
    '<path d="M30 33l-2-9c-10-4-4-16 5-15 2-9 17-11 22-2 10-4 18 7 11 14l-2 12Z" fill="#f3f6f2"/>'
    '<path d="M30 28q17-4 35-1l-1 6q-17-2-34 2Z" fill="#d7e9e9"/>'
    '<path d="M37 18l2 7m10-9v8m9-7-1 7" fill="none" stroke-linecap="round"/></g>'
    '<g class="towel" stroke="#82b8bc" stroke-width="1.4" stroke-linejoin="round">'
    '<path d="M11 45q5-18 25-26 13-5 26 6l5 8q-8-4-16-2Q28 33 24 48l-4 34-13-5Z" fill="#d2efea"/>'
    '<path d="M14 49q3-11 9-16m-12 37 10 4m-11 0 10 4" fill="none" stroke-linecap="round"/></g>'
    '<g class="helmet" stroke="#b87b2c" stroke-width="1.6" stroke-linejoin="round">'
    '<path d="M20 36c1-14 11-22 26-22s26 8 28 21l5 1v6H15v-6Z" fill="#ffc76c"/>'
    '<path d="M39 32l2-19q6-3 12 0l2 19m-34 4h52" fill="none" stroke-linecap="round"/></g>'
    '<g class="wrench" transform="translate(0 62) scale(.72)">'
    '<path d="M25 6a7 7 0 0 0-8 9L6 26l4 4 11-11a7 7 0 0 0 9-8l-4 4-4-1-1-4Z"'
    ' fill="#b9ccd4" stroke="#3b6373" stroke-width="2" stroke-linejoin="round"/></g>'
    '<g class="headset" stroke="#294550" stroke-width="3" stroke-linecap="round">'
    '<path d="M18 57v-6a30 30 0 0 1 60 0v8m0 8v4q0 7-10 7h-5" fill="none"/>'
    '<rect x="13" y="52" width="9" height="16" rx="4" fill="#7ccad0"/>'
    '<rect x="74" y="52" width="9" height="16" rx="4" fill="#7ccad0"/>'
    '<path d="M61 78h5" stroke-width="5"/></g>'
    '<g class="office-glasses" fill="none" stroke="#173e54" stroke-width="2.3" stroke-linecap="round">'
    '<rect x="27" y="55" width="19" height="14" rx="4"/><rect x="50" y="55" width="19" height="14" rx="4"/>'
    '<path d="M46 60q2-2 4 0M27 58l-5-3m47 3 5-3"/></g>'
    '<g class="keyboard">'
    '<rect x="29" y="85" width="38" height="10" rx="3" fill="#294550" stroke="#b9dcdf" stroke-width="1.2"/>'
    '<path class="keys-left" d="M34 89h2m2 0h2m-5 3h6" stroke="#c3e9e8" stroke-width="1.3" stroke-linecap="round"/>'
    '<path class="keys-right" d="M53 89h2m2 0h2m-5 3h6" stroke="#c3e9e8" stroke-width="1.3" stroke-linecap="round"/></g></g></g>'
    '<g class="bubbles" fill="#c6f4f4" fill-opacity=".26" stroke="#70c8d2" stroke-width="1.4">'
    '<circle cx="82" cy="39" r="6"/><circle cx="88" cy="26" r="4"/><circle cx="76" cy="19" r="3"/></g>'
    '<g class="dust" fill="#9fb2b8"><circle cx="16" cy="88" r="4"/><circle cx="22" cy="91" r="3"/><circle cx="12" cy="92" r="3.5"/></g>'
    '<text class="z" x="74" y="34" font-weight="600" font-size="13" style="fill:var(--o-accent)">z</text>'
    '<text class="z z2" x="80" y="26" font-weight="600" font-size="10" style="fill:var(--o-accent)">z</text>'
    '<text class="z z3" x="84" y="20" font-weight="600" font-size="8" style="fill:var(--o-accent)">z</text>'
    '<g class="sleep-sky" stroke="#b38154" stroke-width=".8" stroke-linejoin="round">'
    '<path d="M23 29l1.2 3.8L28 34l-3.8 1.2L23 39l-1.2-3.8L18 34l3.8-1.2Z" fill="#ffdc8a"/>'
    '<path d="M78 35.5a5 5 0 0 1-5.5-6 5 5 0 1 0 5.5 6Z" fill="#ffcf79"/></g>'
    '<circle class="warn" cx="84" cy="80" r="6" fill="#e0782f" opacity="0"/>'
    '<g class="bulb"><circle class="bulb-glow" cx="48" cy="-14" r="13"/>'
    '<path class="bulb-light" d="M45-7c0-2-4-4-4-8a7 7 0 1 1 14 0c0 4-4 6-4 8Z" stroke-width="1.5"/>'
    '<path d="M45-5h6m-5 3h4" fill="none" stroke="#7f98a3" stroke-width="1.5" stroke-linecap="round"/></g>'
    '<path class="moon" d="M29 2a9 9 0 0 1-9-10A9 9 0 1 0 29 2Z" fill="#ffcf79" stroke="#dc9b56" stroke-width="1.2"/>'
    '<g class="brise" fill="none" stroke="#8fd3dc" stroke-width="2" stroke-linecap="round">'
    '<path d="M5 47q6-3 12 0"/><path d="M3 57q7-3 14 0"/><path d="M6 67q5-3 10 0"/></g>'
    '<g class="denk" fill="#c6f4f4" stroke="#0e9aa7" stroke-width="1.4">'
    '<circle cx="74" cy="30" r="2.6"/><circle cx="81" cy="22" r="3.6"/><circle cx="89" cy="12" r="4.8"/></g>'
    '<g class="notes" style="fill:var(--o-accent)" font-family="system-ui,sans-serif" font-weight="700">'
    '<text x="76" y="28" font-size="16">♪</text><text x="88" y="17" font-size="19">♫</text></g></svg>'
)

ANIM_CSS = MUETZE_CSS + """
.ellipsis:has(.homi) { overflow: visible; }
.homi { display: block; width: 100%; height: auto; overflow: visible; }
.homi .body, .homi .eyes, .homi .mouth, .homi .waves path, .homi .z, .homi .dust circle, .homi .pupils,
.homi .reaction-body, .homi .notes text, .homi .brise path { transform-box: fill-box; transform-origin: center; }
.homi .lids, .homi .brows, .homi .z, .homi .dust, .homi .mouth-flat, .homi .mouth-o,
.homi .bulb, .homi .moon, .homi .notes, .homi .brise, .homi .face-delight, .homi .face-yawn,
.homi .scarf, .homi .glasses, .homi .chef-hat, .homi .towel, .homi .bubbles,
.homi .helmet, .homi .wrench, .homi .headset, .homi .office-glasses, .homi .keyboard { opacity: 0; }
.homi.raum-kueche .chef-hat,
.homi.raum-bad .towel, .homi.raum-bad .bubbles, .homi.raum-werkstatt .helmet, .homi.raum-werkstatt .wrench,
.homi.raum-technik .headset, .homi.raum-buero .office-glasses, .homi.tippt .keyboard { opacity: 1; }
.homi .print-progress { display: none; }
.homi.raum-werkstatt.druckt .wrench { opacity: 0; }
.homi.druckt .pupils { transform: translateX(3px); }
.homi.druckt .eyes { transform: scale(1.12); }
.homi.druckt .mouth-smile { opacity: 0; }
.homi.druckt .mouth-o { opacity: 1; }
.homi.druck-detail.druckt .print-progress { display: block; }
.homi.druckt .print-spark { animation: h-zeichen 2.8s ease-in-out infinite; }
.homi.druck-fertig .face-default { opacity: 0; }
.homi.druck-fertig .face-delight { opacity: 1; }
.homi-frame { position: relative; width: 100%; aspect-ratio: 1; }
.homi-print-confetti { position: absolute; inset: 0; width: 100%; overflow: visible; pointer-events: none;
    animation: h-druckjubel 1.5s ease-out both; }
.homi-frame:not(.druck-detail) .homi-print-confetti .extra { display: none; }
@keyframes h-druckjubel {
    0% { opacity: 0; transform: translateY(3px) scale(.8); }
    22% { opacity: 1; transform: translateY(-4px) scale(1); }
    65% { opacity: 1; }
    100% { opacity: 0; transform: translateY(-9px) scale(1.04); }
}
.homi.raum-homi { transform: translateY(7%); }
.homi .popcorn, .homi .tv-reflection, .homi .sleep-mask, .homi .sleep-sky, .homi .z3 { display: none; }
.homi.raum-wohnzimmer .popcorn, .homi.raum-wohnzimmer.fernsehen .tv-reflection,
.homi.raum-schlafzimmer .sleep-mask, .homi.raum-schlafzimmer:not(.schlaf) .sleep-sky,
.homi.raum-schlafzimmer.schlaf .z3 { display: inline; }
.homi.raum-wohnzimmer .mouth { transform: translateY(-6px) scale(.8); }
.homi.raum-wohnzimmer.fernsehen .eyes { transform: scale(1.13); }
.homi.raum-wohnzimmer.fernsehen .tv-reflection { opacity: .24; filter: blur(2.5px); animation: h-tv 3.8s ease-in-out infinite; }
.homi .popcorn-hop { opacity: 0; transform-box: fill-box; transform-origin: center; }
.homi.raum-wohnzimmer.fernsehen .popcorn-hop { animation: h-popcorn 5.2s ease-in-out infinite; }
.homi.raum-schlafzimmer .sleep-sky { animation: h-schweben 4.8s ease-in-out infinite; }
.homi.tippt .eyes { transform: scaleY(.88); }
.homi.tippt .pupils { transform: translateY(2px); }
.homi.tippt .keys-left { animation: h-taste .9s ease-in-out infinite; }
.homi.tippt .keys-right { animation: h-taste .9s ease-in-out .45s infinite; }
.homi.raum-bad .bubbles circle { animation: h-blase 3.2s ease-in-out infinite; }
.homi.raum-bad .bubbles circle:nth-child(2) { animation-delay: .6s; }
.homi.raum-bad .bubbles circle:nth-child(3) { animation-delay: 1.2s; }
.homi.raum-homi.saugen .pupils { transform: translate(-3px, 2px); }
.homi.ruhe .body { animation: h-atmen 4.5s ease-in-out infinite; }
.homi.ruhe .eyes { animation: h-blinzeln 5.5s infinite; }
.homi.ruhe .waves path { opacity: .25; }
.homi.aktiv .body { animation: h-atmen 3.5s ease-in-out infinite; }
.homi.aktiv .waves path:nth-child(1) { animation: h-funk 1.6s ease-out infinite; }
.homi.aktiv .waves path:nth-child(2) { animation: h-funk 1.6s ease-out .3s infinite; }
.homi.aktiv .pupils { animation: h-schauen 6s ease-in-out infinite; }
.homi.aktiv .eyes { animation: h-blinzeln 4.5s infinite 1s; }
/* Fester Drehpunkt des Saug-Wackelns, unabhängig von den Zubehörgrenzen. */
.homi.saugen .body {
    transform-box: view-box;
    transform-origin: 39.29px 51.08px;
    animation: h-wackeln .9s ease-in-out infinite;
}
.homi.saugen .dust { opacity: 1; }
.homi.saugen .dust circle:nth-child(1) { animation: h-staub 1.4s ease-out infinite; }
.homi.saugen .dust circle:nth-child(2) { animation: h-staub 1.4s ease-out .45s infinite; }
.homi.saugen .dust circle:nth-child(3) { animation: h-staub 1.4s ease-out .9s infinite; }
.homi.saugen .waves path { animation: h-funk 1.2s ease-out infinite; }
.homi.schlaf .body { animation: h-atmen 6s ease-in-out infinite; }
.homi.schlaf .eyes, .homi.schlaf .mouth-smile, .homi.schlaf .waves path { opacity: 0; }
.homi.schlaf .lids { opacity: 1; }
.homi.schlaf .mouth-o { opacity: 1; animation: h-schnarch 6s ease-in-out infinite; }
.homi.schlaf .z { animation: h-zett 4s ease-out infinite; }
.homi.schlaf .z.z2 { animation-delay: 2s; }
.homi.raum-schlafzimmer.schlaf .sleep-mask { transform: translateY(13px); }
.homi.raum-schlafzimmer.schlaf .lids { opacity: 0; }
.homi.raum-schlafzimmer.schlaf .mouth-o { animation: none; transform: scale(.82, .44); }
.homi.raum-schlafzimmer.schlaf .face-default, .homi.raum-schlafzimmer.schlaf .face-delight,
.homi.raum-schlafzimmer.schlaf .face-yawn, .homi.raum-schlafzimmer.schlaf .reaction-body { animation: none; }
.homi.raum-schlafzimmer.schlaf .z.z2 { animation-delay: -1.3s; }
.homi.raum-schlafzimmer.schlaf .z.z3 { animation-delay: -2.6s; }
.homi.hoeren .body { animation: h-atmen 2.4s ease-in-out infinite; }
.homi.hoeren .eyes { transform: scale(1.18); }
.homi.hoeren .waves path:nth-child(1) { animation: h-hoer 1s ease-in-out infinite; }
.homi.hoeren .waves path:nth-child(2) { animation: h-hoer 1s ease-in-out .2s infinite; }
.homi.hoeren .mouth-smile { opacity: 0; }
.homi.hoeren .mouth-o { opacity: 1; }
.homi .denk { opacity: 0; }
.homi .denk circle { transform-box: fill-box; transform-origin: center; }
.homi.stimme .sleep-mask, .homi.stimme .z, .homi.stimme .lids, .homi.stimme .warn,
.homi.stimme .brows, .homi.stimme .mouth-flat, .homi.stimme .notes { opacity: 0; display: none; }
.homi.stimme .eyes { opacity: 1; }
.homi.denkt .body { animation: h-atmen 3s ease-in-out infinite; }
.homi.denkt .pupils { transform: translate(2px, -3px); }
.homi.denkt .mouth-smile { opacity: 0; }
.homi.denkt .mouth-flat { opacity: 1; display: inline; }
.homi.denkt .denk { opacity: 1; }
.homi.denkt .denk circle { animation: h-denk 1.2s ease-in-out infinite both; }
.homi.denkt .denk circle:nth-child(2) { animation-delay: .2s; }
.homi.denkt .denk circle:nth-child(3) { animation-delay: .4s; }
.homi.spricht .body { animation: h-atmen 2.8s ease-in-out infinite; }
.homi.spricht .mouth-smile { opacity: 0; }
.homi.spricht .mouth-o { opacity: 1; animation: h-sprechen .32s ease-in-out infinite alternate; }
.homi.spricht .waves path:nth-child(1) { animation: h-funk 1s ease-out infinite; }
.homi.spricht .waves path:nth-child(2) { animation: h-funk 1s ease-out .25s infinite; }
.homi.sorge .body { animation: h-zucken 3s ease-in-out infinite; }
.homi.sorge .brows, .homi.sorge .mouth-flat { opacity: 1; }
.homi.sorge .mouth-smile, .homi.sorge .waves path { opacity: 0; }
.homi.sorge .warn { animation: h-warn 1.6s ease-in-out infinite; }
.homi .umbrella, .homi.schirm :is(.antenne-stab, .waves, .bulb, .stern-dach .bommel) { display: none; }
.homi.schirm .umbrella { display: inline; }
.homi.schirm:is(.birne-an, .licht-an) .umbrella circle {
    fill: var(--homi-reaction-fill, var(--homi-bulb-fill, #ffd26e));
    filter: drop-shadow(0 0 2px var(--homi-bulb-glow, #ffce71));
}
.homi.schirm .moon { transform: translate(-13px, -10px); }
.homi.schal .scarf, .homi.sonnenbrille .glasses,
.homi.birne .bulb, .homi.musik .notes, .homi.musik-start .notes { opacity: 1; }
.homi .bulb {
    --bulb-fill: var(--homi-bulb-fill, #ffd26e);
    --bulb-glow: var(--homi-bulb-glow, #ffce71);
    --bulb-stroke: var(--homi-bulb-stroke, #e3a650);
    --bulb-level: var(--homi-bulb-level, 0);
}
.homi .bulb-light { fill: #a4b5bc; stroke: #728b95; transition: fill .4s ease, stroke .4s ease; }
.homi .bulb-glow { fill: var(--bulb-glow); opacity: var(--bulb-level); filter: blur(2px); transition: fill .4s ease, opacity .4s ease; }
.homi.birne-an .bulb-light, .homi.licht-an .bulb-light { fill: var(--bulb-fill); stroke: var(--bulb-stroke); }
.homi.birne-an .bulb { opacity: calc(.4 + .6 * var(--bulb-level)); }
.homi.licht-an.birne-an .bulb { animation: h-birnenfarbe 1.8s linear; }
.homi.licht-an:not(.birne-an) .bulb-glow { opacity: .8; }
.homi.licht-an .reaction-body { animation: h-huepfen .85s ease-in-out both; }
.homi.licht-an:not(.birne-an) .bulb, .homi.licht-aus .moon { animation: h-zeichen 1.8s ease-in-out both; }
.homi.licht-an .face-delight, .homi.licht-aus .face-yawn { animation: h-zeichen 1.8s ease-in-out both; }
.homi.licht-an .face-default, .homi.licht-aus .face-default { animation: h-gesicht 1.8s ease-in-out both; }
.homi.brise .brise { opacity: .9; }
.homi.brise .brise path { animation: h-brise 2.6s ease-in-out infinite both; }
.homi.brise .brise path:nth-child(2) { animation-delay: .5s; }
.homi.brise .brise path:nth-child(3) { animation-delay: 1s; }
.homi.musik .notes text { animation: h-noten 2.4s ease-out infinite both; }
.homi.musik .notes text:nth-child(2) { animation-delay: 1.2s; }
.homi.raum-schlafzimmer.schlaf.musik .notes { transform: translate(-26px, -10px); }
.homi.musik-start .notes text { animation: h-noten 1.6s ease-out both; }
.homi.musik-start .notes text:nth-child(2) { animation-delay: .35s; }
@keyframes h-atmen { 0%,100% { transform: translateY(0) scaleY(1); } 50% { transform: translateY(-2px) scaleY(1.02); } }
@keyframes h-blinzeln { 0%,92%,100% { transform: scaleY(1); } 95% { transform: scaleY(.1); } }
@keyframes h-funk { 0% { opacity: 0; transform: translate(-3px,3px) scale(.7); } 30% { opacity: 1; } 100% { opacity: 0; transform: translate(3px,-3px) scale(1.15); } }
@keyframes h-schauen { 0%,20%,100% { transform: translateX(0); } 30%,50% { transform: translateX(2.5px); } 60%,80% { transform: translateX(-2.5px); } }
@keyframes h-wackeln { 0%,100% { transform: rotate(-3deg); } 50% { transform: rotate(3deg) translateY(-1px); } }
@keyframes h-staub { 0% { opacity: .8; transform: translate(0,0) scale(.5); } 100% { opacity: 0; transform: translate(-14px,-6px) scale(1.4); } }
@keyframes h-zett { 0% { opacity: 0; transform: translate(0,0) scale(.6); } 25% { opacity: 1; } 100% { opacity: 0; transform: translate(10px,-22px) scale(1.2); } }
@keyframes h-schnarch { 0%,100% { transform: scale(.8); } 50% { transform: scale(1.15); } }
@keyframes h-hoer { 0%,100% { opacity: .35; transform: scale(.9); } 50% { opacity: 1; transform: scale(1.2); } }
@keyframes h-denk { 0%,100% { opacity: .35; transform: scale(.8); } 50% { opacity: 1; transform: scale(1.1); } }
@keyframes h-sprechen { from { transform: scale(1.1, .35); } to { transform: scale(1.25, 1.25); } }
@keyframes h-zucken { 0%,86%,100% { transform: translateX(0); } 89% { transform: translateX(-2px); } 92% { transform: translateX(2px); } 95% { transform: translateX(-1px); } }
@keyframes h-warn { 0%,100% { opacity: .35; } 50% { opacity: 1; } }
@keyframes h-huepfen { 0%,100% { transform: translateY(0); } 38% { transform: translateY(-10px); } 72% { transform: translateY(2px); } }
@keyframes h-birnenfarbe {
    from, to {
        --bulb-fill: var(--homi-reaction-fill, var(--homi-bulb-fill, #ffd26e));
        --bulb-glow: var(--homi-reaction-glow, var(--homi-bulb-glow, #ffce71));
        --bulb-stroke: var(--homi-reaction-stroke, var(--homi-bulb-stroke, #e3a650));
        --bulb-level: var(--homi-reaction-level, var(--homi-bulb-level, 0));
    }
}
@keyframes h-zeichen { 0%,100% { opacity: 0; } 12%,72% { opacity: 1; } }
@keyframes h-gesicht { 0%,100% { opacity: 1; } 12%,72% { opacity: 0; } }
@keyframes h-brise { 0%,100% { opacity: .25; transform: translateX(-2px); } 50% { opacity: 1; transform: translateX(3px); } }
@keyframes h-noten { 0% { opacity: 0; transform: translateY(6px); } 24% { opacity: 1; } 100% { opacity: 0; transform: translateY(-12px); } }
@keyframes h-tv {
    0%,100% { opacity: .24; } 18%,73% { opacity: .17; } 40%,83% { opacity: .36; } 54% { opacity: .22; }
}
@keyframes h-popcorn {
    0%,36%,100% { opacity: 0; transform: translate(0,0) rotate(0); }
    39%,46% { opacity: 1; }
    44% { transform: translate(9px,-10px) rotate(18deg); }
    53% { opacity: 0; transform: translate(11px,3px) rotate(38deg); }
}
@keyframes h-schweben { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-2px); } }
@keyframes h-taste { 0%,60%,100% { opacity: 1; transform: translateY(0); } 28% { opacity: .55; transform: translateY(1.5px); } }
@keyframes h-blase { 0%,100% { opacity: .9; transform: translateY(1px); } 55% { opacity: .55; transform: translateY(-5px); } }
@media (prefers-reduced-motion: reduce) {
    .homi * { animation: none !important; }
    .homi-print-confetti { display: none; animation: none; }
    .homi .bulb-light, .homi .bulb-glow { transition: none; }
    .homi.licht-an.birne-an .bulb { animation: h-birnenfarbe 1.8s linear !important; }
    .homi.raum-homi.schlaf .z, .homi.raum-homi.sorge .warn { opacity: 1; }
    .homi.licht-an:not(.birne-an) .bulb, .homi.licht-aus .moon, .homi.musik-start .notes text {
        animation: h-zeichen 1.8s ease-in-out both !important;
    }
}
"""

WEATHER_ENTITY = "weather.home"
WEATHER_STATE_JS = (
    "const weather = states[" + json.dumps(WEATHER_ENTITY) + "];"
    "const weatherAttrs = ['unavailable', 'unknown'].includes(weather?.state) ? {} : (weather?.attributes ?? {});"
    "const {temperature, temperature_unit} = weatherAttrs;"
    "const temperatureC = !Number.isFinite(temperature) ? NaN : temperature_unit === '°F' ? (temperature - 32) * 5 / 9 : "
    "temperature_unit === 'K' ? temperature - 273.15 : temperature;"
    "const rainy = ['rainy', 'pouring', 'lightning-rainy'].includes(weather?.state);"
)

BULB_STYLE_JS = """
        const kelvinToRgb = (kelvin) => {
            // Tanner-Helland, mit leicht kühlerer Bildschirmdarstellung oberhalb von 4000 K.
            const cool = kelvin + Math.max(0, kelvin - 4000) * .12;
            const t = Math.max(1000, Math.min(40000, cool)) / 100;
            const green = t <= 66 ? 99.4708025861 * Math.log(t) - 161.1195681661
                : 288.1221695283 * (t - 60) ** -.0755148492;
            const red = t <= 66 ? 255 : Math.min(green, 329.698727446 * (t - 60) ** -.1332047592);
            const blue = t >= 66 ? 255 : t <= 19 ? 0 : 138.5177312231 * Math.log(t - 10) - 305.0447927307;
            return [red, green, blue].map((channel) => Math.round(Math.max(0, Math.min(255, channel))));
        };
        const bulbStyleFor = (light, property = '--homi-bulb') => {
            if (light?.state !== 'on') return '';
            const {brightness, color_mode, color_temp_kelvin, rgb_color} = light.attributes ?? {};
            const level = Number.isFinite(brightness) ? Math.max(0, Math.min(1, brightness / 255)) : 1;
            let rgb;
            if (color_mode === 'color_temp' && Number.isFinite(color_temp_kelvin) && color_temp_kelvin > 0) {
                rgb = kelvinToRgb(color_temp_kelvin);
            } else if (color_mode !== 'brightness' && color_mode !== 'onoff' && Array.isArray(rgb_color)
                && rgb_color.length === 3 && rgb_color.every((channel) => Number.isFinite(channel) && channel >= 0 && channel <= 255)) {
                rgb = rgb_color;
            }
            const color = rgb ? `rgb(${rgb.join(',')})` : '#ffd26e';
            const stroke = rgb ? `rgb(${rgb.map((channel) => Math.round(channel * .7)).join(',')})` : '#e3a650';
            return `${property}-level:${level};${property}-fill:${color};${property}-glow:${rgb ? color : '#ffce71'};${property}-stroke:${stroke};`;
        };
"""

# button-card kompiliert den Ausdruck bei jeder Auswertung neu. Lit braucht dieselbe Vorlage für Übergänge.
RENDER_MASCOT_JS = (
    "const renderMascot = this.homiRenderMascot ??= (mood, accessories, reaction, bulbStyle) => html`"
    + MASCOT_ANIM + "`;"
    # Sprachassistent auf dem Tablet: Homi hört zu, denkt nach oder spricht statt der Grundstimmung.
    + VOICE_STATE_JS
    + "const voiceMood = speaking ? 'spricht stimme' : {listening: 'hoeren stimme', processing: 'denkt stimme', responding: 'denkt stimme'}"
    + "[voice?.state];"
    + "const mascot = renderMascot(voiceMood ?? mood, homiHut ? `${accessories} ${homiHut}` : accessories, voiceMood ? '' : reaction, bulbStyle);"
)

# Homi fährt auf dem Sauger mit (Entwurf design/preview/homi-saugt.html, 2026-12-08).
# Nur auf Sauger-Geräteseiten bei Zustand cleaning. Homi ist dieselbe Figur wie sonst (renderMascot),
# daher bleiben Aussehen, Stimmungen und Mundbewegung beim Sprechen gleich; nur der Sauger kommt dazu.
RIDE_ROBOT_SVG = (
    '<svg class="ride-robot" viewBox="0 0 120 46" aria-hidden="true">'
    '<ellipse cx="60" cy="43.5" rx="54" ry="2.5" fill="#000" opacity=".25"/>'
    '<g class="ride-dust" fill="#9fb2b8"><circle cx="3" cy="38" r="3"/><circle cx="-1" cy="34" r="2"/><circle cx="5" cy="31" r="1.6"/></g>'
    '<g class="ride-rad"><circle cx="60" cy="39" r="4" fill="#2b3237"/><path d="M60 36v6M57 39h6" stroke="#6b7a80" stroke-width="1"/></g>'
    '<path d="M5 25q0-11 14-11h82q14 0 14 11v4q0 10-12 10H17q-12 0-12-10Z" fill="#eef2f3"/>'
    '<path d="M5 29h110q0 10-12 10H17Q5 39 5 29Z" fill="#c9d3d6"/>'
    '<path d="M14 16.5q4-2.5 9-2.5h74q5 0 9 2.5" stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
    '<path d="M6 22.5h108M95 22.5V38.8" stroke="#b7c3c7" stroke-width=".8" fill="none"/>'
    '<rect x="100" y="25" width="10" height="3.5" rx="1.75" fill="#2f3a40"/>'
    '<path d="M70 15v-4q0-2.5 3-2.5h12q3 0 3 2.5v4Z" fill="#eef2f3"/>'
    '<rect x="70.6" y="11.2" width="16.8" height="1.8" fill="#2f3a40"/>'
    '<circle class="ride-laser" cx="85" cy="12.1" r=".7" fill="#ff6b5b"/>'
    '<g class="ride-buerste"><path d="M108 41l6-2M108 41l5 3M108 41l2-5" stroke="#8a9ca1" stroke-width="1.2" stroke-linecap="round"/></g>'
    '</svg>'
)
RIDE_JS = (
    "if (states[id]?.state === 'cleaning') {"
    " const ride = this.homiRenderRide ??= (m) => html`<div class=\"ride-stage\"><div class=\"ride-floor\"></div>"
    "<div class=\"ride-rig\"><div class=\"ride-wenden\"><div class=\"ride-homi\">${m}</div>" + RIDE_ROBOT_SVG
    + "</div></div></div>`; return ride(mascot); }"
)
RIDE_CSS = """
.ride-stage { position: relative; width: 100%; aspect-ratio: 1; }
.ride-floor { position: absolute; left: -30%; right: -30%; top: 95%; height: 2px; background: var(--o-line); border-radius: 2px; }
.ride-rig { position: absolute; left: 50%; top: 8%; width: 110%; transform: translateX(-50%); animation: ride-fahren 9s ease-in-out infinite; }
.ride-wenden { animation: ride-wenden 9s step-end infinite; }
.ride-homi { position: relative; z-index: 1; width: 60%; margin-left: 5%; }
.ride-homi .homi .dust { display: none; }
.ride-robot { position: relative; display: block; width: 100%; height: auto; overflow: visible; margin-top: -15.8%; }
.ride-rad { animation: ride-drehen .6s linear infinite; transform-box: fill-box; transform-origin: center; }
.ride-buerste { animation: ride-drehen .35s linear infinite; transform-box: fill-box; transform-origin: 0 50%; }
.ride-laser { animation: ride-blinken 1.2s ease-in-out infinite; }
.ride-dust circle { opacity: 0; transform-box: fill-box; transform-origin: center; animation: ride-staub 1.1s ease-out infinite; }
.ride-dust circle:nth-child(2) { animation-delay: .35s; }
.ride-dust circle:nth-child(3) { animation-delay: .7s; }
@keyframes ride-fahren { 0%,100% { transform: translateX(-72%); } 50% { transform: translateX(-28%); } }
@keyframes ride-wenden { 0% { transform: scaleX(1); } 50% { transform: scaleX(-1); } }
@keyframes ride-drehen { to { transform: rotate(360deg); } }
@keyframes ride-blinken { 50% { opacity: .25; } }
@keyframes ride-staub { 0% { opacity: .8; transform: translate(0,0) scale(1); } 100% { opacity: 0; transform: translate(-10px,-5px) scale(.3); } }
@media (prefers-reduced-motion: reduce) { .ride-stage * { animation: none !important; } }
"""

# Das Maskottchen schaut gespannt in den Drucker (Entwurf proben/drucker.html, freigegeben 2026-12-09).
# Nur auf Drucker-Geräteseiten, solange gedruckt wird bzw. bis 30 min nach Druckende. Homi ist dieselbe Figur wie sonst
# (renderMascot, ohne Arme); der Drucker ist frei gezeichnet (Kasten, Glastür, Spulenkasten). --p = Fortschritt 0..1.
DRUCK_SVG = (
    '<svg class="druck-drucker" viewBox="0 0 84 118" aria-hidden="true"><defs><clipPath id="druck-kammer"><rect x="9" y="36" width="66" height="60" rx="3"/></clipPath></defs><ellipse cx="42" cy="115.500" rx="40" ry="2.200" fill="#000" opacity=".25"/><path d="M70 9q9.500 0 9.500 9v8" fill="none" stroke="#9fb2b8" stroke-width="1.300" opacity=".7"/><rect x="9" y="4" width="66" height="21" rx="5" fill="#33424a" stroke="#1c272c" stroke-width="1"/><g class="spule aktiv"><circle cx="20.5" cy="14.500" r="6" fill="#f2b25c"/><path d="M20.5 9.200v10.600M15.2 14.500h10.600" stroke="#1c272c" stroke-width="1" opacity=".3"/><circle cx="20.5" cy="14.500" r="2.300" fill="#1c272c"/></g><g class="spule"><circle cx="34.8" cy="14.500" r="6" fill="#ef5b5e"/><path d="M34.8 9.200v10.600M29.5 14.500h10.600" stroke="#1c272c" stroke-width="1" opacity=".3"/><circle cx="34.8" cy="14.500" r="2.300" fill="#1c272c"/></g><g class="spule"><circle cx="49.2" cy="14.500" r="6" fill="#eef3ff"/><path d="M49.2 9.200v10.600M43.9 14.500h10.600" stroke="#1c272c" stroke-width="1" opacity=".3"/><circle cx="49.2" cy="14.500" r="2.300" fill="#1c272c"/></g><g class="spule"><circle cx="63.5" cy="14.500" r="6" fill="#65cfcb"/><path d="M63.5 9.200v10.600M58.2 14.500h10.600" stroke="#1c272c" stroke-width="1" opacity=".3"/><circle cx="63.5" cy="14.500" r="2.300" fill="#1c272c"/></g><rect x="12" y="6.500" width="60" height="14" rx="4" fill="#5fd6df" opacity=".13"/><path d="M15 9.500h22" stroke="#fff" stroke-width="1.200" stroke-linecap="round" opacity=".18"/><rect x="8" y="113" width="10" height="2.600" rx="1" fill="#1c272c"/><rect x="66" y="113" width="10" height="2.600" rx="1" fill="#1c272c"/><rect x="2" y="24" width="80" height="89" rx="7" fill="#4b5b63" stroke="#1c272c" stroke-width="1.200"/><path d="M5 30.500h74" stroke="#6a7c85" stroke-width="1" stroke-linecap="round"/><rect x="6" y="33" width="72" height="66" rx="5" fill="#26333a"/><rect x="9" y="36" width="66" height="60" rx="3" fill="#0d1a20"/><g clip-path="url(#druck-kammer)"><rect class="licht" x="9" y="36" width="66" height="60" fill="#65cfcb" opacity=".12"/><rect class="led" x="12" y="37" width="60" height="1.600" rx=".8" fill="#d9fffb" opacity=".85"/><path d="M14 40v56M70 40v56" stroke="#3a4950" stroke-width="1.600"/><g class="bett"><rect x="16" y="54.500" width="52" height="3" rx="1" fill="#8b9ba2"/><rect x="21" y="57.500" width="42" height="2.200" fill="#56666e"/><g class="teil"><path d="M42 20.500v4" stroke="#d98f3a" stroke-width="1.600" stroke-linecap="round"/><path d="M28.500 36.500 42 23.500 55.500 36.500Q57 38.500 55 39H29Q27 38.500 28.500 36.500Z" fill="#d98f3a"/><path d="M31 37h22v12.500q0 5-5 5H36q-5 0-5-5Z" fill="#f2b25c"/><path d="M31.500 40.500h21M31.500 43.500h21M31.500 46.500h21M31.500 49.500h21M33 52.500h18M33.500 33.500h17M37 30.500h10" stroke="#b87738" stroke-width=".5" opacity=".45"/><circle cx="38" cy="45" r="1.400" fill="#7a4f1c"/><circle cx="46" cy="45" r="1.400" fill="#7a4f1c"/><path d="M39.500 49.500q2.500 2 5 0" fill="none" stroke="#7a4f1c" stroke-width=".9" stroke-linecap="round"/></g></g><rect x="11" y="43" width="62" height="2.400" rx="1.200" fill="#6a7c85"/><g class="kopf"><rect x="36" y="39.500" width="12" height="11" rx="2.200" fill="#dfe7e9" stroke="#1c272c" stroke-width=".8"/><circle cx="42" cy="44.500" r="2.600" fill="#33424a"/><path d="M40 50.500h4l-1.200 3.200h-1.600Z" fill="#e39d45"/><circle class="glut" cx="42" cy="54.200" r="1.600" fill="#ffd26e"/></g><g class="glanz" fill="#ffe9a8"><path d="M24.5 58.6Q24.5 62 27.9 62Q24.5 62 24.5 65.4Q24.5 62 21.1 62Q24.5 62 24.5 58.6Z"/><path d="M60 69Q60 72 63 72Q60 72 60 75Q60 72 57 72Q60 72 60 69Z"/><path d="M52 47.6Q52 50 54.4 50Q52 50 52 52.4Q52 50 49.6 50Q52 50 52 47.6Z"/></g><path d="M14 62 31 39M21 68 44 39" stroke="#fff" stroke-width="2.600" opacity=".06" stroke-linecap="round"/></g><rect x="75.800" y="56" width="2" height="16" rx="1" fill="#8b9ba2"/><rect x="57" y="101.500" width="18" height="8" rx="1.800" fill="#0d1a20" stroke="#65cfcb" stroke-width=".8"/><rect x="59.500" y="104.600" width="13" height="1.800" rx=".9" fill="#65cfcb" opacity=".25"/><rect class="balken" x="59.500" y="104.600" width="13" height="1.800" rx=".9" fill="#65cfcb"/><path class="haken" d="M62.500 105.500l2.400 2.200 4.600-4.600" fill="none" stroke="#7dffb0" stroke-width="1.500" stroke-linecap="round" stroke-linejoin="round"/><circle class="status" cx="10" cy="105.500" r="1.500" fill="#65cfcb"/></svg>'
)
DRUCK_JS = (
    "const druckFertig = !print.active && Boolean(recentFinish(id, 30));"
    "if (print.active || druckFertig) {"
    " const szene = this.homiRenderDruck ??= (m, cls, p) => html`<div class=\"druck-stage ${cls}\" style=\"--p:${p}\">"
    "<div class=\"druck-boden\"></div>" + DRUCK_SVG + "<div class=\"druck-homi\">${m}</div></div>`;"
    " return renderFrame(szene(mascot, druckFertig ? 'fertig' : print.status === 'pause' ? '' : 'druckt',"
    " druckFertig ? 1 : (print.progress ?? 0) / 100), celebratePrints([id], 'geraet', 30), true); }"
)
DRUCK_CSS = """
/* ===== Drucker-Szene (Entwurf 2026-12-09): das Maskottchen schaut gespannt in den Drucker. --p = Fortschritt 0..1 ===== */
.druck-stage { position: relative; width: 100%; aspect-ratio: 1; --p: 0; }
.druck-boden { position: absolute; left: -22%; right: -22%; top: 95.6%; height: 2px; background: var(--o-line, #24424a); border-radius: 2px; }
.druck-drucker { position: absolute; right: -10%; bottom: 3%; width: 60%; height: auto; overflow: visible; }
.druck-homi { position: absolute; left: 0%; bottom: 4.5%; width: 64%; z-index: 1; transform-origin: 50% 92%; transform: rotate(9deg); }
.druck-homi .homi .print-progress { display: none !important; }
.druck-drucker * { transform-box: fill-box; transform-origin: center; }
.druck-drucker .bett { transform: translateY(calc(var(--p) * 34px)); transition: transform 1s linear; }
.druck-drucker .teil { clip-path: inset(calc((1 - var(--p)) * 100%) -2px -2px -2px); }
.druck-drucker .balken { transform-origin: left center; transform: scaleX(var(--p)); transition: transform 1s linear; }
.druck-drucker .haken, .druck-drucker .glanz { opacity: 0; }
/* druckt: Druckkopf fährt, das Maskottchen beugt sich vor, wippt, Pupillen folgen dem Kopf (gleiche Dauer = gleicher Takt) */
.druck-stage.druckt .druck-homi { animation: druck-wippen 1.2s ease-in-out infinite; }
.druck-stage.druckt .homi .pupils { animation: druck-blick 2.4s ease-in-out infinite alternate; }
.druck-stage.druckt .kopf { animation: druck-kopf 2.4s ease-in-out infinite alternate; }
.druck-stage.druckt .glut { animation: druck-glut .45s ease-in-out infinite alternate; }
.druck-stage.druckt .spule.aktiv { animation: druck-drehen 5s linear infinite; }
.druck-stage.druckt .led { animation: druck-glut 2.4s ease-in-out infinite alternate; }
@keyframes druck-wippen { 0%, 100% { transform: rotate(9deg); } 50% { transform: rotate(10.500deg) translateY(-2.500%); } }
@keyframes druck-blick { from { transform: translate(2px, 1.200px); } to { transform: translate(4.600px, 1.200px); } }
@keyframes druck-kopf { from { transform: translateX(-13px); } to { transform: translateX(13px); } }
@keyframes druck-glut { from { opacity: .45; } to { opacity: 1; } }
@keyframes druck-drehen { to { transform: rotate(360deg); } }
/* fertig: Teil komplett, Kopf geparkt, grünes Licht, das Maskottchen freut sich und hüpft */
.druck-stage.fertig { --p: 1; }
.druck-stage.fertig .druck-homi { left: -12%; transform: none; animation: druck-freude 1s ease-in-out infinite; }
.druck-stage.fertig .kopf { transform: translateX(-24px); }
.druck-stage.fertig .glut, .druck-stage.fertig .balken { opacity: 0; }
.druck-stage.fertig .haken { opacity: 1; }
.druck-stage.fertig .licht { fill: #7dffb0; opacity: .17; } .druck-stage.fertig .status { fill: #7dffb0; }
.druck-stage.fertig .glanz { opacity: 1; }
.druck-stage.fertig .glanz path { animation: druck-glanz 1.6s ease-in-out infinite; }
.druck-stage.fertig .glanz path:nth-child(2) { animation-delay: .5s; } .druck-stage.fertig .glanz path:nth-child(3) { animation-delay: 1s; }
@keyframes druck-freude { 0%, 100% { transform: translateY(0) scale(1.02, .98); } 45% { transform: translateY(-7%) scale(.99, 1.02); } }
@keyframes druck-glanz { 0%, 100% { opacity: .25; transform: scale(.6) rotate(-15deg); } 50% { opacity: 1; transform: scale(1.15) rotate(10deg); } }
@media (prefers-reduced-motion: reduce) { .druck-stage, .druck-stage * { animation: none !important; } }
"""

PRINT_FINISH_JS = """
        const recentFinish = (id, minutes) => {
            if (printer(id).status !== 'finish') return;
            const timestamp = states[id]?.last_changed;
            const age = Date.now() - Date.parse(timestamp);
            if (age >= 0 && age < minutes * 60000) return timestamp;
        };
        const celebratePrints = (ids, scope, minutes) => {
            const seen = this.homiSeenPrints ??= new Map();
            let celebrate = false;
            for (const id of ids) {
                const timestamp = recentFinish(id, minutes);
                if (!timestamp || seen.get(id) === timestamp) continue;
                seen.set(id, timestamp);
                const key = `homi:druck-fertig:${scope}:${id}`;
                try {
                    if (sessionStorage.getItem(key) === timestamp) continue;
                    sessionStorage.setItem(key, timestamp);
                } catch (_) {
                    // Auch ohne Browser-Speicher pro Karteninstanz nur einmal jubeln.
                }
                celebrate = true;
            }
            if (celebrate) {
                this.homiPrintBurst = this.homiPrintBurst === 0 ? 1 : 0;
                this.homiPrintBurstUntil = Date.now() + 1500;
            }
            if (!(this.homiPrintBurstUntil > Date.now())) return '';
            const renderConfetti = this.homiRenderConfetti ??= () => html`<svg class="homi-print-confetti" viewBox="0 0 96 96" aria-hidden="true">
                <path d="M13 18v12m-6-6h12m60 3v10m-5-5h10" fill="none" stroke="var(--o-accent)"
                      stroke-width="2.5" stroke-linecap="round"/>
                <path class="extra" d="m28 10 4 5m52-1-3 5M7 47l5-3m77 2 4 3" fill="none"
                      stroke="#ffc76c" stroke-width="3" stroke-linecap="round"/>
                <circle cx="70" cy="9" r="2" fill="var(--o-ok)"/>
                <circle class="extra" cx="20" cy="42" r="2.5" fill="var(--o-ok)"/>
            </svg>`;
            // Stabile Lit-Position, auch wenn zugleich eine Lichtreaktion das Maskottchen-SVG austauscht.
            const renderBurst = this.homiRenderBurst ??= [
                (svg) => html`${svg}`,
                (svg) => html`${svg}`,
            ];
            return renderBurst[this.homiPrintBurst](renderConfetti());
        };
"""

RENDER_PRINT_FRAME_JS = """
        const renderFrame = this.homiRenderFrame ??= (content, burst, detail) =>
            html`<div class=${detail ? 'homi-frame druck-detail' : 'homi-frame'}>${content}${burst}</div>`;
"""


def mood_center_js(assistent, all_ents, watch_ents, room_type=None, printer_ents=(), air_quality=()):
    """Behält die Grundstimmung bei und zeigt die jüngste Reaktion einmal pro Zustandswechsel."""
    # Lit setzt den Hinweis als Text ein, die Knotennamen sind bereits für HTML maskiert.
    names = {eid: unescape(name) for eid, name in watch_ents.items()}
    state = (
        ACTIVE_JS
        + "const all = " + json.dumps(all_ents) + "; const names = " + json.dumps(names) + ";"
        + """
        const modus = states['input_select.homi_modus']?.state;
        const night = modus === 'Nacht' || (modus !== 'Tag' && states['sun.sun']?.state === 'below_horizon');
        const watch = Object.keys(names);
        const offline = watch.filter((id) => !states[id] || ['unavailable', 'offline'].includes(states[id].state))
            .map((id) => names[id]);
        const prob = offline.length > 0;
        const summary = offline.length > 3
            ? `${offline.slice(0, 2).join(', ')} und ${offline.length - 2} weitere` : offline.join(', ');
        const hint = prob ? html`<span class="homi-offline">Nicht erreichbar: ${summary}</span>` : '';
        const lights = all.filter((id) => id.startsWith('light.')).map((id) => states[id]);
        const lightsOn = lights.filter((light) => light?.state === 'on');
        const bulb = lightsOn.length ? 'birne birne-an' : '';
        """
    )
    if room_type is None:
        state += WEATHER_STATE_JS + """
        const reactToMusic = true;
        const vac = all.some((id) => id.startsWith('vacuum.') && act(id));
        const mood = vac ? 'saugen' : prob ? 'sorge' : night ? 'schlaf' : all.some(act) ? 'aktiv' : 'ruhe';
        const accessories = [temperatureC < 3 ? 'schal' : '', rainy ? 'schirm' : '', bulb].join(' ');
        """
    else:
        state += "const airQuality = " + json.dumps(air_quality) + ";"
        state += "const room = " + json.dumps(room_type) + ";" + """
        const reactToMusic = false;
        const media = all.filter((id) => id.startsWith('media_player.'));
        const playing = room === 'schlafzimmer' && media.some((id) => states[id]?.state === 'playing');
        const breeze = all.some((id) => id.startsWith('fan.') && states[id]?.state === 'on');
        const accessories = ['raum-homi', 'raum-' + room, bulb, playing ? 'musik' : '', breeze ? 'brise' : ''].join(' ');
        const badAir = airQuality.some((id) => ['poor', 'very_poor', 'extremely_poor', 'severe']
            .includes(states[id]?.state));
        let mood = prob ? 'sorge' : all.some(act) ? 'aktiv' : 'ruhe';
        if (room === 'wohnzimmer') {
            mood = media.some(act) ? 'fernsehen' : prob ? 'sorge' : 'ruhe';
        } else if (room === 'schlafzimmer') {
            if (night || (!lightsOn.length && lights.some((light) => light?.state === 'off'))) mood = 'schlaf';
            else if (badAir) mood = 'sorge';
            else if (playing) mood = 'hoeren';
        } else if (room === 'kueche' || room === 'bad') {
            if (all.some((id) => id.startsWith('vacuum.') && states[id]?.state === 'cleaning')) mood = 'saugen';
        } else if (room === 'buero') {
            mood = lightsOn.length ? 'tippt' : 'ruhe';
        } else if (room === 'werkstatt' && all.some((id) => isPrinter(id) && act(id))) {
            mood = 'druckt';
        }
        """
    print_burst = ""
    if printer_ents:
        print_burst = PRINT_FINISH_JS + RENDER_PRINT_FRAME_JS
        center = "return renderFrame(center, celebratePrints(" + json.dumps(printer_ents) + ", 'uebersicht', 10), false);"
    else:
        center = 'return center;'
    return (
        "[[[ " + state + BULB_STYLE_JS + """
        const timestampMs = (timestamp) => {
            const ms = Date.parse(timestamp);
            // HA-Zeitstempel können feiner als die Millisekunden von Date.parse sein.
            const fraction = timestamp?.match(/[.][0-9]{3}([0-9]+)/)?.[1];
            return Number.isFinite(ms) ? ms + (fraction ? Number(`0.${fraction}`) : 0) : -Infinity;
        };
        const now = Date.now();
        const seen = this.homiSeenChanges ??= new Map();
        let latest;
        for (const id of watch) {
            const state = states[id];
            const timestamp = state?.last_changed;
            if (!timestamp || seen.get(id) === timestamp) continue;
            seen.set(id, timestamp);
            const changed = timestampMs(timestamp);
            if (!(changed > now - 10000 && changed < now + 1)) continue;
            let effect;
            if (id.startsWith('light.')) {
                if (state.state === 'on') effect = 'licht-an';
                else if (state.state === 'off') effect = 'licht-aus';
            } else if (reactToMusic && id.startsWith('media_player.') && state.state === 'playing') {
                effect = 'musik-start';
            }
            if (effect && (!latest || changed > latest.changed)) latest = {changed, effect, id};
        }
        if (latest) {
            this.homiReaction = {...latest, alternate: !this.homiReaction?.alternate};
        }
        const reaction = this.homiReaction?.changed > now - 10000 ? this.homiReaction.effect : '';
        const updatedAt = (light) => Math.max(timestampMs(light.last_updated), timestampMs(light.last_changed));
        const light = lightsOn.reduce((latest, candidate) =>
            !latest || updatedAt(candidate) > updatedAt(latest) ? candidate : latest, undefined);
        const reactionLight = reaction === 'licht-an' ? states[this.homiReaction.id] : undefined;
        const bulbStyle = bulbStyleFor(light) + bulbStyleFor(reactionLight, '--homi-reaction');
        """
        + mit_name(RENDER_MASCOT_JS, assistent)
        # Zwei statische Lit-Templates tauschen das SVG nur bei einem neuen Ereignis aus.
        + """
        const renderCenter = this.homiRenderCenter ??= [
            (mascot, hint) => html`<div style="width:100%;aspect-ratio:1">${mascot}${hint}</div>`,
            (mascot, hint) => html`<div style="width:100%;aspect-ratio:1">${mascot}${hint}</div>`,
        ];
        const center = renderCenter[Number(Boolean(this.homiReaction?.alternate))](mascot, hint);
        """ + print_burst + center + " ]]]"
    )


def detail_mood_js(assistent, dev=None):
    """Zeigt Homis passenden Zustand für das Gerät oder das Wetter."""
    if dev is None:
        body = WEATHER_STATE_JS + """
        const mood = 'ruhe';
        const accessories = [
            temperatureC < 3 ? 'schal' : '',
            rainy ? 'schirm' : '',
            weather?.state === 'sunny' && temperatureC > 20 ? 'sonnenbrille' : '',
        ].join(' ');
        const bulbStyle = '';
        """
    elif dev["kind"] == "printer":
        return ("[[[ " + PRINTER_STATE_JS + PRINT_FINISH_JS + "const id = " + json.dumps(dev["e"]) + ";" + """
        const print = printer(id);
        const mood = print.status === 'error' ? 'sorge' : print.active ? 'druckt'
            : recentFinish(id, 30) ? 'druck-fertig' : 'ruhe';
        const accessories = 'raum-werkstatt druck-detail';
        const reaction = '';
        const bulbStyle = `--homi-print-progress:${print.progress ?? 0};`;
        """ + mit_name(RENDER_MASCOT_JS, assistent) + RENDER_PRINT_FRAME_JS + DRUCK_JS + "return renderFrame(mascot, celebratePrints([id], 'geraet', 30), true); ]]]")
    else:
        body = ACTIVE_JS + "const id = " + json.dumps(dev["e"]) + "; const kind = " + json.dumps(dev["kind"]) + ";" + BULB_STYLE_JS + """
        const device = states[id];
        const state = device?.state;
        const lightOn = kind === 'light' && state === 'on';
        const bulbStyle = lightOn ? bulbStyleFor(device) : '';
        const accessories = kind === 'light' ? (lightOn ? 'birne birne-an' : 'birne')
            : (kind === 'media' || kind === 'tv') && state === 'playing' ? 'musik'
            : kind === 'fan' && state === 'on' ? 'brise' : '';
        const mood = !device || state === 'unavailable' ? 'sorge'
            : kind === 'vacuum' && act(id) ? 'saugen'
            : act(id) ? 'aktiv' : 'ruhe';
        """
    ride = RIDE_JS if dev is not None and dev["kind"] == "vacuum" else ""
    return "[[[ " + body + "const reaction = ''; " + mit_name(RENDER_MASCOT_JS, assistent) + ride + "return mascot; ]]]"


# ---------------------------------------------------------------- Raeume und Geraete
RAUMSYMBOLE = {
    "wohnzimmer": I_SOFA, "schlafzimmer": I_BED, "kueche": I_POT, "bad": I_BATH,
    "werkstatt": I_TOOL, "technik": I_TECH, "buero": I_DESK, "sonstiges": I_SCENE,
}

# Darstellung, keine Regel. Der Szenenname bestimmt Orbit-Symbol und Reihenfolge.
SZENENSYMBOLE = {
    "film": I_DIM, "gemütlich": I_SOFA, "lesen": I_BOOK, "gedimmt": I_DIM,
    "entspannen": I_LEAF, "nachtlicht": I_MOON, "arbeiten": I_DESK, "zocken": I_GAME,
    "feierabend": I_SUNSET,
}


def lade_bestand(pfad=None):
    pfad = Path(pfad or os.environ.get("HOMI_HA_BESTAND") or BESTAND)
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise SystemExit("HA-Abbild fehlt. Bitte zuerst mit werkzeuge/ha_bestand.py "
                         "erzeugen oder HOMI_HA_BESTAND setzen.") from None
    except (OSError, ValueError):
        raise SystemExit("Das HA-Abbild konnte nicht gelesen werden.") from None
    try:
        for gruppe, key in (("areas", "area_id"), ("labels", "label_id"), ("entities", "entity_id")):
            eintraege = daten[gruppe]
            if not isinstance(eintraege, list) or len({e[key] for e in eintraege}) != len(eintraege):
                raise ValueError
            for e in eintraege:
                if not all(isinstance(e[k], str) and e[k] for k in (key, "name")):
                    raise ValueError
        for e in daten["entities"]:
            if (not re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z0-9_]+", e["entity_id"])
                    or e["domain"] != e["entity_id"].split(".")[0]
                    or not isinstance(e["labels"], list)
                    or any(e.get(k) is not None and not isinstance(e[k], str)
                           for k in ("device_name", "registry_name"))
                    or not isinstance(e.get("is_group", False), bool)
                    or not isinstance(e.get("aliases", []), list)
                    or not all(isinstance(a, str) and a.strip() for a in e.get("aliases", []))):
                raise ValueError
    except (ValueError, KeyError, TypeError):
        raise SystemExit("Ungültiges HA-Abbild. Bitte mit werkzeuge/ha_bestand.py neu erzeugen.") from None
    return daten


def lade_beschreibung():
    try:
        return lade_zuhause()
    except FileNotFoundError:
        return None
    except ValueError as fehler:
        raise SystemExit(f"Fehler in der Zuhause-Beschreibung: {fehler}") from None
    except OSError:
        raise SystemExit("Die Zuhause-Beschreibung konnte nicht gelesen werden.") from None


def bereiche_sortieren(bereiche, raeume):
    """Erst die angegebenen Bereiche, dann die übrigen in HA-Reihenfolge."""
    zugeordnet = set()
    for raum in raeume:
        treffer = [b for b in bereiche if b["area_id"] == raum.bereich]
        if not treffer:
            treffer = [b for b in bereiche if b["name"].casefold() == raum.bereich.casefold()]
        if len(treffer) > 1 or (treffer and treffer[0]["area_id"] in zugeordnet):
            raise SystemExit("Mehrdeutige oder doppelte Bereichszuordnung in [[raeume]].")
        if treffer:
            zugeordnet.add(treffer[0]["area_id"])
            yield treffer[0], raum.typ
    for bereich in bereiche:
        if bereich["area_id"] not in zugeordnet:
            yield bereich, raumtyp_raten(bereich["name"])


def geraetefamilie(e):
    return f"{e.get('manufacturer') or ''} {e.get('model') or ''}".casefold()


def ist_drucker(e):
    return bool(re.search(r"bambu|(?:^| )x[12][ -]?(?:carbon|c|d)\b", geraetefamilie(e)))


def zubehoer(art, familie, weitere):
    """Nur Entitäten desselben HA-Geräts für Detailkarten verknüpfen."""
    teile = {}
    if art == "printer":
        rollen = {
            "sensor": ("aktueller_arbeitsschritt", "druckfortschritt", "name_der_aufgabe", "verbleibende_zeit",
                       "endzeit", "aktuelle_schicht", "gesamtzahl_der_schichten", "temperatur_der_duse",
                       "zieltemperatur_der_duse", "druckbetttemperatur", "zieltemperatur_vom_druckbett"),
            "binary_sensor": ("online", "druckfehler", "hms_fehler"),
            "light": ("druckraumbeleuchtung",), "image": ("titelbild",), "camera": ("kamera",),
        }
        for e in weitere:
            if e["domain"] == "button":
                for befehl, muster in (("pause", r"pause|pausieren|anhalten"), ("resume", r"resume|fortsetzen"),
                                       ("stop", r"stop|abbrechen|beenden")):
                    if re.search(r"_(?:" + muster + r")(?:_|$)", e["entity_id"]):
                        teile[befehl] = e["entity_id"]
    elif art == "fan" and "dyson" in familie:
        rollen = {
            "sensor": ("temperatur", "luftfeuchtigkeit", "luftqualitatskategorie", "pm2_5", "hepa_filter_lebensdauer"),
            "binary_sensor": ("fehler_wasserstand", "filterwechsel"),
            "switch": ("nachtmodus",),
        }
        for e in weitere:
            if e["domain"] == "humidifier":
                teile["befeuchten"] = e["entity_id"]
    elif art == "vacuum":
        rollen = {"sensor": ("batterie", "battery")}
    else:
        return teile
    for e in weitere:
        for rolle in rollen.get(e["domain"], ()):
            if e["entity_id"].endswith("_" + rolle):
                teile[rolle] = e["entity_id"]
        if e["domain"] == "sensor":
            klasse = e.get("device_class")
            if art == "vacuum" and klasse == "battery":
                teile.setdefault("batterie", e["entity_id"])
            if art == "fan" and klasse in ("temperature", "humidity", "pm25"):
                rolle = {"temperature": "temperatur", "humidity": "luftfeuchtigkeit", "pm25": "pm2_5"}[klasse]
                teile.setdefault(rolle, e["entity_id"])
    return teile


def anzeigetext(name):
    # Die Button-Card wertet dreifache Klammern als JavaScript aus.
    return escape(name, quote=False).replace("[[[", "&#91;&#91;&#91;")


def mit_name(vorlage, name):
    """Name in HTML einfügen, auch innerhalb von JavaScript-Template-Literalen."""
    html = escape(name).replace("[[[", "&#91;&#91;&#91;")
    html = html.replace("\\", "&#92;").replace("`", "&#96;").replace("$", "&#36;")
    return vorlage.replace("__ASSISTENT__", html)


def ist_druckerknoten(e):
    if e["domain"] != "sensor" or not ist_drucker(e):
        return False
    kennung = " ".join((e["entity_id"], geraetefamilie(e), e["name"]))
    return e.get("device_class") == "enum" or bool(re.search(r"druckstatus|print[_ ]status", kennung, re.I))


def ist_lichtgruppe(e):
    # Hue-Räume haben auch ohne Mitgliederliste ein eigenes Gerätemodell.
    modell = (e.get("model") or "").strip().casefold()
    return (e.get("is_group") or modell == "hue room"
            or (modell == "room" and bool(re.search(r"\b(signify|philips|hue)\b", geraetefamilie(e)))))


def anzeigename(e, raum):
    """Unformatierter Knotenname für Dashboard und Namensabgleich."""
    name = (e.get("registry_name") or e["name"]).strip()
    geraet = (e.get("device_name") or "").strip()
    if geraet and ist_druckerknoten(e):
        name = geraet
    elif geraet and e["domain"] == "switch":
        # Kameras liefern je nach Sprache unterschiedliche technische Zusätze.
        zusatz = r"(?:camera\s+control\s+)?(?:switch|schalter)[ -]+status|na\s+na"
        if re.fullmatch(rf"(?:{re.escape(geraet)}\s+)?(?:{zusatz})", name, re.I):
            name = geraet
    if raum and name.casefold() == raum.casefold() and e["domain"] == "light":
        return "Alle" if ist_lichtgruppe(e) else "Licht"
    if raum and name[:len(raum) + 1].casefold() == raum.casefold() + " ":
        return name[len(raum):].lstrip()
    return name


def geraeteknoten(e, weitere, raum, geschuetzt=()):
    eid, art = e["entity_id"], e["domain"]
    familie = geraetefamilie(e)
    kennung = " ".join((eid, familie, e["name"])).casefold()
    dev = {"e": eid, "name": anzeigetext(anzeigename(e, raum))}
    if art == "media_player":
        cast = "chromecast" in familie
        fernseher = not cast and (e.get("device_class") == "tv" or "television" in familie)
        art = "tv" if fernseher else "media"
        dev["rang"] = int(cast)
        dev["face"] = F_TV if fernseher else F_CAST if cast else F_SONOS
    elif ist_druckerknoten(e):
        art = "printer"
        dev["face"] = F_PRINTER
    elif art == "fan":
        dev.update(face=F_FAN, dyson="dyson" in familie)
    elif art == "vacuum":
        dev["auswahl"] = "saros" in kennung
        dev["face"] = F_SAROS if dev["auswahl"] else F_VACUUM
    elif art == "light":
        dev["face"] = F_LIGHT
    elif art == "switch" and re.search(r"wlan|wi-fi|wifi", kennung):
        dev["icon"] = I_WIFI
    elif art == "switch" and re.search(r"camera|kamera|chuangmi|c01a01|c701", kennung):
        dev["face"] = F_CAM
    else:
        dev["icon"] = I_SCENE if art == "scene" else I_TECH
        if art not in ("scene", "switch"):
            art = "info"

    dev["kind"] = art
    dev["parts"] = zubehoer(art, familie, weitere)
    if art == "scene":
        szene = dev["name"].casefold().replace("_", " ").split()
        if szene and szene[-1] in SZENENSYMBOLE:
            dev.update(icon=SZENENSYMBOLE[szene[-1]], rang=list(SZENENSYMBOLE).index(szene[-1]))
    if eid in geschuetzt:
        dev.update(safe=True, rang=geschuetzt.index(eid))
    return dev


def raumklima(entitaeten):
    # Keine Düsen-, Bett- oder sonstigen Druckertemperaturen als Raumklima.
    messwerte = defaultdict(dict)
    for e in entitaeten:
        klasse = e.get("device_class")
        if e["domain"] == "sensor" and klasse in ("temperature", "humidity") and not ist_drucker(e):
            messwerte[e.get("device_id")].setdefault(klasse, e["entity_id"])
    if not messwerte:
        return []
    paar = max(messwerte.values(), key=len)
    return [paar.get("temperature"), paar.get("humidity")]


def eindeutig(basis, verwendet):
    wert = basis
    index = 1
    while wert in verwendet:
        index += 1
        wert = f"{basis}-{index}"
    verwendet.add(wert)
    return wert


def dashboard_daten(bestand, beschreibung, regeln=None):
    geschuetzt = geschuetzte_ids(regeln, bestand["entities"])
    label = {l["label_id"]: l["name"] for l in bestand["labels"]}
    raumnamen = {b["area_id"]: b["name"] for b in bestand["areas"]}
    pro_geraet = defaultdict(list)
    pro_bereich = defaultdict(list)
    auswahl = defaultdict(list)
    favoriten = []
    for e in bestand["entities"]:
        if e.get("device_id"):
            pro_geraet[e["device_id"]].append(e)
        pro_bereich[e.get("area_id")].append(e)

    for e in bestand["entities"]:
        marken = {label.get(lid) for lid in e["labels"]}
        if not marken.intersection((DASHBOARD, FAVORIT)):
            continue
        dev = geraeteknoten(e, pro_geraet.get(e.get("device_id"), []), raumnamen.get(e.get("area_id")), geschuetzt)
        if DASHBOARD in marken:
            auswahl[e.get("area_id")].append(dev)
        if FAVORIT in marken:
            favoriten.append(dev)

    rooms = []
    schluessel = set()
    reihenfolge = ("tv", "vacuum", "light", "fan", "media", "switch", "printer", "scene", "info")
    for bereich, typ in bereiche_sortieren(bestand["areas"], beschreibung):
        bid = bereich["area_id"]
        devs = auswahl[bid]
        if not devs:
            continue
        # Stabile Plätze auch bei neuer Alias-Reihenfolge oder umbenannten Geräten.
        devs.sort(key=lambda d: (reihenfolge.index(d["kind"]), d.get("rang", 100),
                                 d["e"] if d["kind"] in ("light", "switch", "printer") else ""))
        lampen = [d for d in devs if d["kind"] == "light"]
        for lampe in lampen[1::2]:
            lampe["face"] = F_LIGHT2
        rooms.append({"key": eindeutig(typ, schluessel), "typ": typ, "name": anzeigetext(bereich["name"]),
                      "icon": RAUMSYMBOLE[typ], "devices": devs, "climate": raumklima(pro_bereich[bid])})
    favoriten.sort(key=lambda d: reihenfolge.index(d["kind"]))
    return rooms, favoriten


def platzhalter(rooms, favoriten):
    """Private Eingaben vor der Bildung von Pfaden, HTML und JavaScript ersetzen."""
    ids = {}
    zaehler = Counter()

    def ersetzen(eid):
        if not eid:
            return None
        if eid not in ids:
            domain = eid.split(".")[0]
            zaehler[domain] += 1
            name = "SAUGER" if domain == "vacuum" and zaehler[domain] == 1 else f"GERAET_{zaehler[domain]}"
            ids[eid] = f"{domain}.{name}"
        return ids[eid]

    for nummer, room in enumerate(rooms, 1):
        typ = room["typ"]
        room["name"] = {"kueche": "Küche", "buero": "Büro", "sonstiges": f"Raum {nummer}"}.get(typ, typ.title())
        if room["key"] != typ and typ != "sonstiges":
            room["name"] += " " + room["key"].split("-")[-1]
        room["climate"] = [ersetzen(eid) for eid in room["climate"]]
    # Favoriten können auf denselben Knoten wie der Raum verweisen.
    knoten = {d["e"]: d for r in rooms for d in r["devices"]}
    knoten.update({d["e"]: d for d in favoriten})
    for nummer, dev in enumerate(knoten.values(), 1):
        dev["name"] = f"Gerät {nummer}"
        dev["e"] = ersetzen(dev["e"])
        dev["parts"] = {rolle: ersetzen(eid) for rolle, eid in dev["parts"].items()}

# ---------------------------------------------------------------- Hilfen
# Orbit-Koordinatensystem 608 x 744, Zentrum 304/372
CX, CY, RX, RY = 304, 372, 228, 262
GEAR_SIZE = "36px"


def positions(n):
    pts = []
    for i in range(n):
        a = -math.pi / 2 + i * 2 * math.pi / n
        pts.append([round(CX + RX * math.cos(a), 1), round(CY + RY * math.sin(a), 1)])
    return pts


PRINTER_STATE_JS = """
    const isPrinter = (id) => Boolean(variables.printers?.[id]);
    const printEntity = (id, suffix) => states[variables.printers?.[id]?.[suffix]];
    const printAvailable = (entity) => Boolean(entity?.state && !['unknown', 'unavailable', 'offline'].includes(entity.state));
    const printNumber = (entity) => {
        if (!printAvailable(entity) || !String(entity.state).trim()) return null;
        const n = Number(entity.state);
        return Number.isFinite(n) ? n : null;
    };
    const printer = (id) => {
        const job = states[id];
        const online = printEntity(id, 'online');
        const failed = ['failed', 'error'].includes(job?.state)
            || ['druckfehler', 'hms_fehler'].some((suffix) => printEntity(id, suffix)?.state === 'on');
        const step = printEntity(id, 'aktueller_arbeitsschritt');
        const working = ['running', 'prepare', 'pause'].includes(job?.state)
            || (printAvailable(step) && step.state !== 'idle');
        const status = (online && online.state !== 'on') || !printAvailable(job) ? 'offline' : failed ? 'error'
            : working ? (job.state === 'pause' ? 'pause' : 'running') : job.state === 'finish' ? 'finish' : 'idle';
        const raw = printNumber(printEntity(id, 'druckfortschritt'));
        const progress = raw === null ? null : Math.round(Math.max(0, Math.min(100, raw)));
        return {status, progress, active: status === 'running' || status === 'pause'};
    };
    const printPercent = (progress) => progress === null ? '' : `${progress} %`;
    const printStatus = {offline: 'Offline', error: 'Fehler', finish: 'Fertig', idle: 'Bereit', pause: 'Pausiert', running: 'Druckt'};
"""

ACTIVE_JS = (
    PRINTER_STATE_JS +
    "const act=(id)=>{if(isPrinter(id))return printer(id).active;const s=states[id];if(!s)return false;const v=s.state;const d=id.split('.')[0];"
    "if(d==='light'||d==='switch'||d==='fan'||d==='humidifier')return v==='on';"
    "if(d==='media_player')return ['on','playing','buffering'].includes(v);"
    "if(d==='vacuum')return ['cleaning','returning'].includes(v);return false;};"
)

STATUS_JS = (
    "const word=(id)=>{if(isPrinter(id)){const p=printer(id);return (p.active && printPercent(p.progress)) || printStatus[p.status];}"
    "const s=states[id];if(!s||s.state==='unavailable')return 'Offline';const v=s.state;const d=id.split('.')[0];"
    "if(d==='light'){if(v!=='on')return 'Aus';const b=s.attributes.brightness;return Number.isFinite(b)?Math.round(b*100/255)+' %':'An';}"
    "if(d==='switch')return v==='on'?'An':'Aus';"
    "if(d==='fan'){if(v!=='on')return 'Aus';const hu=states[variables.humidifiers?.[id]];return hu?.state==='on'?'Befeuchtet':hu?'Reinigt':'An';}"
    "if(d==='scene')return 'Szene';"
    "if(d==='vacuum')return ({docked:'Station',cleaning:'Saugt',returning:'Fährt zurück',paused:'Pause',idle:'Bereit',error:'Fehler'})[v]||v;"
    "if(d==='media_player')return ({on:'An',playing:'Spielt',paused:'Pause',idle:'Bereit',off:'Aus',standby:'Standby',buffering:'Lädt'})[v]||v;"
    "return v;};"
)

LAYOUT_STYLES = (
    ":host, #aspect-ratio { display: block !important; height: 100%; }\n"
    "#container > div { min-width: 0; min-height: 0; }\n"
)


def s(px):
    return "calc(%spx * var(--o-s, 1))" % px


def font_size(px):
    return "max(12px, %s)" % s(px)


def tablet_portrait(css, *, auch_schmal=False):
    # Im schmalen Querformat lassen die beiden Seitenspalten zu wenig Platz für die Orbit-Mitte.
    schmal = ", (max-width: 940px)" if auch_schmal else ""
    return "@media (aspect-ratio < 1 / 1)" + schmal + " {\n@container (700px < width <= 1000px) {\n" + css + "\n}\n}\n"


SINGLE_LINE = [{"white-space": "nowrap"}, {"overflow": "hidden"}, {"text-overflow": "ellipsis"}, {"max-width": "100%"}]


def tap_for(dev):
    k, e = dev["kind"], dev["e"]
    if dev.get("safe"):
        return {"action": "more-info"}
    if k == "printer" and "path" in dev:
        return navigate(dev["path"])
    if k in ("light", "switch", "tv", "fan"):
        return {"action": "toggle"}
    if k == "scene":
        return {"action": "perform-action", "perform_action": "scene.turn_on", "target": {"entity_id": e}}
    return {"action": "more-info"}


def navigate(path):
    return {"action": "navigate", "navigation_path": "%s/%s" % (BASE, path)}


def has_detail(dev):
    return dev["kind"] not in ("scene", "info") and not dev.get("safe")


def geraetepfad(dev):
    name = dev["name"].lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    return "geraet-" + (re.sub(r"[^a-z0-9]+", "-", name).strip("-") or "detail")


def node_card(dev, top=False):
    face_html = dev.get("face") or dev["icon"]
    card = {
        "type": "custom:button-card",
        "template": "orbit_node",
        "entity": dev["e"],
        "tap_action": tap_for(dev),
        "hold_action": navigate(dev["path"]) if has_detail(dev) else {"action": "more-info"},
        "variables": {"face": face_html, "label": dev["name"], "top": top},
    }
    if dev["kind"] == "printer":
        card["triggers_update"] = "all"
    return card


def room_node(room, top=False):
    ents = [d["e"] for d in room["devices"] if d["kind"] != "scene"]
    return {
        "type": "custom:button-card",
        "template": "orbit_room_node",
        "tap_action": {"action": "navigate", "navigation_path": "%s/%s" % (BASE, room["key"])},
        "variables": {"icon": room["icon"], "label": room["name"], "ents": ents, "top": top},
    }


def orbit_card(nodes, slot_ents, center_js, gear_devices=(), center_width=s(130)):
    pts = positions(len(nodes))
    custom_fields = {}
    field_styles = {}
    for i, card in enumerate(nodes):
        key = "n%d" % i
        custom_fields[key] = {"card": card, "do_not_eval": True}
        x, y = pts[i]
        left, top = "%.2f%%" % (x / 608 * 100), "%.2f%%" % (y / 744 * 100)
        is_top = i == 0
        width = s(150)
        if i < len(gear_devices):
            width = "min(%s, %.2f%%)" % (width, min(x, 608 - x) / CX * 100)
        field_styles[key] = [
            {"position": "absolute"},
            {"left": left},
            {"top": top},
            {"transform": "translate(-50%%, %s)" % (("calc(-100%% + %s)" % s(42)) if is_top else ("calc(-1 * %s)" % s(42)))},
            {"width": width},
            {"z-index": "2"},
        ]
        if i < len(gear_devices) and has_detail(gear_devices[i]):
            dev = gear_devices[i]
            gear = "gear%d" % i
            # Geschwisterkarten: Der Ereignispfad des Rädchens enthält den Geräteknoten nicht.
            custom_fields[gear] = {"card": {
                "type": "custom:button-card", "template": "orbit_gear",
                "name": "%s einstellen" % dev["name"], "tooltip": "%s einstellen" % dev["name"],
                "tap_action": navigate(dev["path"]),
            }}
            gear_left = "min(calc(%s + %s), calc(100%% - %s))" % (left, s(22), GEAR_SIZE)
            gear_top = "calc(%s - var(--o-gear-offset, %s))" % (top, s(45))
            field_styles[gear] = [{"position": "absolute"}, {"left": gear_left},
                                  {"top": gear_top}, {"z-index": "3"}]
    if nodes:
        custom_fields["rings"] = (
            "[[[ " + ACTIVE_JS +
            "const P=%s;const slots=%s;let lines='';" % (json.dumps(pts), json.dumps(slot_ents)) +
            "slots.forEach((ents,i)=>{if(!ents||!ents.length)return;const [x,y]=P[i];const dx=x-304,dy=y-372,L=Math.hypot(dx,dy),ux=dx/L,uy=dy/L;"
            "const x1=304+ux*98,y1=372+uy*98,x2=x-ux*54,y2=y-uy*54;const on=ents.some(act);"
            "lines+=on?`<line x1='${x1}' y1='${y1}' x2='${x2}' y2='${y2}' style='stroke:var(--o-accent);stroke-width:2.5'/><circle cx='${(x1+x2)/2}' cy='${(y1+y2)/2}' r='4' style='fill:var(--o-accent)'/>`"
            ":`<line x1='${x1}' y1='${y1}' x2='${x2}' y2='${y2}' style='stroke:var(--o-line);stroke-width:1.5;stroke-dasharray:4 6'/>`;});"
            "return `<svg viewBox='0 0 608 744' width='100%' height='100%' preserveAspectRatio='xMidYMid meet'>"
            "<circle cx='304' cy='372' r='250' style='fill:none;stroke:var(--o-line);stroke-width:1.5;stroke-dasharray:3 7'/>"
            "<circle cx='304' cy='372' r='165' style='fill:none;stroke:var(--o-line);stroke-width:1'/>"
            "<circle cx='304' cy='372' r='94' style='fill:var(--o-core);stroke:var(--o-accent);stroke-width:1.5'/>${lines}</svg>`; ]]]"
        )
        field_styles["rings"] = [{"position": "absolute"}, {"inset": "0"}, {"z-index": "1"}]
    custom_fields["center"] = center_js
    field_styles["center"] = [{"position": "absolute"}, {"left": "50%"}, {"top": "50%"},
                              {"transform": "translate(-50%, -50%)"}, {"width": center_width}, {"z-index": "2"}]
    # Abstand der seitlichen Knoten abzüglich ihrer Breite bzw. des nach innen ragenden Rädchens.
    seite = min((abs(x - CX) for x, y in pts if abs(y - CY) <= RY / 2), default=CX)
    return {
        "type": "custom:button-card",
        "template": "orbit_ring",
        "custom_fields": custom_fields,
        "styles": {"custom_fields": field_styles},
        "extra_styles": LAYOUT_STYLES + ANIM_CSS + """
#container { container-type: inline-size; }
#center:has(.homi-offline) { max-width: 23%%; }
.homi-offline {
  position: relative; left: 50%%; transform: translateX(-50%%); pointer-events: none;
  width: max-content; max-width: calc(%.2fcqw - max(%s, 2 * (%s + %s)) - 4px);
  display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 4; overflow: hidden;
  white-space: normal; overflow-wrap: anywhere; text-wrap: balance; text-align: center;
  color: var(--o-muted); background: var(--o-bg); font: 500 clamp(12px, 2.4cqw, %s)/1.15 var(--o-mono);
}
""" % (seite / CX * 100, s(150), s(22), GEAR_SIZE, s(14)),
    }


def action_card(script, label, icon):
    return {
        "type": "custom:button-card", "template": "orbit_action", "entity": script, "name": label,
        "tap_action": {"action": "perform-action", "perform_action": "script.turn_on", "target": {"entity_id": script}},
        "custom_fields": {"ic": icon},
    }


def fav_card(dev):
    return {"type": "custom:button-card", "template": "orbit_fav", "entity": dev["e"], "name": dev["name"],
            "tap_action": tap_for(dev), "hold_action": {"action": "more-info"},
            "variables": {"face": dev.get("face") or dev["icon"]}}


VOICE = {"type": "custom:button-card", "template": "orbit_voice"}

# ---------------------------------------------------------------- Templates
templates = {
    "orbit_layout": {
        "show_icon": False, "show_name": False, "show_state": False, "show_label": False,
        "disable_kbd": True, "tap_action": {"action": "none"},
        "styles": {
            "card": [{"background": "transparent"}, {"border": "0"}, {"border-radius": "0"}, {"box-shadow": "none"},
                     {"height": "100%"}, {"padding": "0"}, {"cursor": "default"}, {"overflow": "visible"}],
            "grid": [{"box-sizing": "border-box"}, {"height": "100%"}],
        },
        "extra_styles": LAYOUT_STYLES,
    },
    "orbit_screen": {
        "template": "orbit_layout",
        "entity": "sun.sun",
        "triggers_update": ["sun.sun", "input_select.homi_modus"],
        "variables": {"handy": "'orbit' 'left' 'right'", "portrait": "'clock clock' 'orbit orbit' 'left right'"},
        "styles": {
            "card": [{"background": "var(--o-bg)"},
                     {"color": "var(--o-text)"}, {"font-family": "var(--o-font)"},
                     {"height": "calc(100dvh - var(--safe-area-inset-top, 0px) - var(--safe-area-inset-bottom, 0px))"},
                     {"min-height": "620px"}],
            "grid": [{"grid-template-areas": "'left orbit right'"},
                     {"grid-template-columns": "%s minmax(0, 1fr) %s" % (s(280), s(280))},
                     {"grid-template-rows": "minmax(0, 1fr)"},
                     {"gap": s(24)}, {"padding": "%s %s" % (s(28), s(32))}],
        },
        "extra_styles": (
            "[[[ const modus = states['input_select.homi_modus']?.state;\n"
            "const night = modus === 'Nacht' || (modus !== 'Tag' && entity?.state === 'below_horizon');\n"
            "const p = night ? {bg:'#0f2a33',glass:'rgba(255,255,255,0.05)',line:'rgba(120,200,210,0.22)',text:'#e8f6f8',muted:'#96aeb9',accent:'#5cc6cd',soft:'rgba(92,198,205,0.10)',roof:'#2aa9b0',core:'rgba(92,198,205,0.07)',glow:'rgba(92,198,205,0.18)',ok:'#7fd3a4',badge:'#0f2a33'}\n"
            "  : {bg:'#eaf1f4',glass:'rgba(255,255,255,0.82)',line:'rgba(14,154,167,0.25)',text:'#0d2430',muted:'#5a7380',accent:'#0aa3ae',soft:'rgba(10,163,174,0.08)',roof:'#077a83',core:'rgba(10,163,174,0.06)',glow:'rgba(10,163,174,0.14)',ok:'#13a865',badge:'#ffffff'};\n"
            "const vars = Object.entries(p).map(([k,v]) => `--o-${k}: ${v};`).join(' ');\n"
            "return `:host, #aspect-ratio { display: block !important; height: 100%; }\n#container > div { min-width: 0; min-height: 0; }\n:host { container-type: inline-size; ${vars} --o-font: 'Space Grotesk', system-ui, sans-serif; --o-mono: 'Space Grotesk', system-ui, sans-serif; --o-s: 1; }\n"
            "#card { --ha-font-size-xs: " + font_size(14) + "; --ha-font-size-s: var(--ha-font-size-xs); }\n"
            "@container (min-width: 1380px) { #card { --o-s: 1.15; } }\n"
            "@container (min-width: 1680px) { #card { --o-s: 1.3; } }\n"
            "@container (max-width: 1100px) { #card { --o-s: 0.88; } }\n"
            # Auf dem Handy gehören Uhr und Schnellknöpfe weiterhin zum selben Block.
            "@container (max-width: 700px) {\n"
            " #card { --o-s: 0.7; height: auto !important; min-height: 100dvh !important; }\n"
            " #container { grid-template-areas: ${variables.handy} !important; grid-template-columns: minmax(0, 1fr) !important;"
            " grid-template-rows: auto !important; padding: 12px 14px 28px !important; gap: 22px !important; height: auto !important; }\n"
            " #container:has(> #clock) { row-gap: 0 !important; }\n"
            " #clock, #clock ~ #right { margin-top: 22px; }\n"
            " #orbit { width: 100%; aspect-ratio: 608 / 744; height: auto; }\n"
            " #container:not(:has(> #clock)) > #orbit { padding-block: clamp(0px, calc((400px - 100cqw) / 4), 10px); }\n"
            "}\n"
            "@container (max-width: 380px) { #card { --o-s: 0.64; --o-gear-offset: " + s(32) + "; } }\n"
            + tablet_portrait("""
 #card:has(#orbit) {
   height: auto !important;
   min-height: calc(100dvh - var(--safe-area-inset-top, 0px) - var(--safe-area-inset-bottom, 0px)) !important;
 }
 #container:has(> #orbit) {
   grid-template-areas: ${variables.portrait} !important;
   grid-template-columns: minmax(0, 1fr) !important;
   grid-template-rows: auto !important;
   gap: 22px !important; height: auto !important; align-items: start;
 }
 #container:has(> #clock) { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
 #clock ~ #left { align-self: start !important; margin-top: 0 !important; }
 #orbit { width: min(100%, 640px); aspect-ratio: 1; justify-self: center; }
 /* Ringgrafik und Knoten behalten dasselbe 608-zu-744-Koordinatensystem. */
 #orbit > button-card { width: calc(100% * 608 / 744); margin-inline: auto; }
""", auch_schmal=True) + "`; ]]]"
        ),
    },
    "orbit_column": {
        "template": "orbit_layout",
        "styles": {"grid": [{"grid-template-areas": "'top' 'mid' 'bottom'"},
                            {"grid-template-columns": "minmax(0, 1fr)"},
                            {"grid-template-rows": "auto minmax(0, 1fr) auto"}, {"gap": s(14)}]},
    },
    "orbit_ring": {
        "triggers_update": "all",
        "template": "orbit_layout",
        "styles": {"card": [{"position": "relative"}, {"height": "100%"}, {"aspect-ratio": "608 / 744"},
                            {"max-width": "100%"}, {"margin": "0 auto"}],
                   "grid": [{"display": "block"}, {"position": "relative"}, {"height": "100%"}]},
    },
    "orbit_node_base": {
        "show_icon": False, "show_name": False,
        "styles": {
            "card": [{"background": "none"}, {"border": "0"}, {"box-shadow": "none"}, {"padding": "0"},
                     {"overflow": "visible"}, {"color": "var(--o-text)"}, {"font-family": "var(--o-font)"}],
            "grid": [{"grid-template-areas": "[[[ return variables.top ? `'status' 'title' 'face'` : `'face' 'title' 'status'`; ]]]"},
                     {"grid-template-columns": "minmax(0, 1fr)"}, {"justify-items": "center"}, {"row-gap": s(5)}],
            "custom_fields": {
                "title": [{"font": "600 %s/1.15 var(--o-font)" % font_size(17)}] + SINGLE_LINE,
                "status": [{"font": "500 %s/1.2 var(--o-mono)" % font_size(14)}] + SINGLE_LINE,
            },
        },
        "extra_styles": (
            ".face { position: relative; width: %s; height: %s; border-radius: 50%%; box-sizing: border-box;"
            " display: flex; align-items: center; justify-content: center; background: var(--o-glass); border: 1px solid var(--o-line); }\n"
            ".face.on { border: 2px solid var(--o-accent); }\n"
            ".face svg { width: 58%%; height: 58%%; display: block; }\n"
            ".badge { position: absolute; right: -4px; top: -4px; min-width: %s; height: %s; padding: 0 6px; box-sizing: border-box;"
            " border-radius: 999px; background: var(--o-accent); color: var(--o-badge); font: 600 %s/%s var(--o-mono); text-align: center; }\n"
        ) % (s(84), s(84), s(26), s(26), font_size(14), s(26)),
    },
    "orbit_node": {
        "template": "orbit_node_base",
        "variables": {"face": "", "label": "", "top": False},
        "custom_fields": {
            "face": "[[[ " + ACTIVE_JS + "const on = act(entity?.entity_id); return `<div class='face ${on ? 'on' : ''}'>${variables.face.replaceAll('{C}', on ? 'var(--o-accent)' : 'var(--o-muted)')}</div>`; ]]]",
            "title": "[[[ return variables.label; ]]]",
            "status": "[[[ " + STATUS_JS + ACTIVE_JS + "const id = entity?.entity_id; return `<span style='color:${act(id) ? 'var(--o-accent)' : 'var(--o-muted)'}'>${word(id)}</span>`; ]]]",
        },
    },
    "orbit_gear": {
        "icon": "mdi:cog-outline", "show_name": False,
        "styles": {
            "card": [{"height": GEAR_SIZE}, {"width": GEAR_SIZE}, {"padding": "0"}, {"border-radius": "50%"},
                     {"background": "var(--o-glass)"}, {"border": "1px solid var(--o-line)"}, {"box-shadow": "none"}],
            "grid": [{"grid-template-areas": "'i'"}, {"grid-template-columns": "1fr"}, {"grid-template-rows": "1fr"}],
            "img_cell": [{"width": "22px"}, {"height": "22px"}],
            "icon": [{"width": "22px"}, {"height": "22px"}, {"color": "var(--o-accent)"}],
        },
        "extra_styles": "#card:focus-visible { outline: 2px solid var(--o-accent); outline-offset: 2px; }",
    },
    "orbit_room_node": {
        "triggers_update": "all",
        "template": "orbit_node_base",
        "variables": {"icon": "", "label": "", "ents": [], "top": False},
        "custom_fields": {
            "face": "[[[ " + ACTIVE_JS + "const n = variables.ents.filter((id)=>{const m=states[id]?.attributes?.entity_id;return !(Array.isArray(m)&&m.some((x)=>variables.ents.includes(x)));}).filter(act).length; const c = n ? 'var(--o-accent)' : 'var(--o-muted)'; return `<div class='face ${n ? 'on' : ''}'>${variables.icon.replaceAll('{C}', c)}${n ? `<span class='badge'>${n}</span>` : ''}</div>`; ]]]",
            "title": "[[[ return variables.label; ]]]",
            "status": "[[[ " + ACTIVE_JS + """
                const active = variables.ents.filter((id)=>{const m=states[id]?.attributes?.entity_id;return !(Array.isArray(m)&&m.some((x)=>variables.ents.includes(x)));}).filter(act);
                const prints = active.filter(isPrinter).map((id) => printPercent(printer(id).progress)).filter(Boolean);
                const off = variables.ents.length && variables.ents.every((id) =>
                    isPrinter(id) ? printer(id).status === 'offline' : !states[id] || states[id].state === 'unavailable');
                const label = active.some(isPrinter) ? ['druckt', prints.join(' · ')].filter(Boolean).join(' ')
                    : active.length ? active.length + ' an' : off ? 'Offline' : 'Ruhig';
                return `<span style='color:${active.length ? 'var(--o-accent)' : 'var(--o-muted)'}'>${label}</span>`;
            ]]]""",
        },
    },
    "orbit_action": {
        "show_icon": False,
        "styles": {
            "card": [{"height": s(92)}, {"border-radius": s(22)}, {"border": "1px solid var(--o-line)"},
                     {"background": "var(--o-glass)"}, {"color": "var(--o-text)"}, {"box-shadow": "none"}, {"padding": "0"}],
            "grid": [{"grid-template-areas": "'ic' 'n'"}, {"grid-template-rows": "auto auto"}, {"align-content": "center"}, {"row-gap": s(8)}],
            "name": [{"font": "600 %s/1.1 var(--o-font)" % font_size(16)}],
            "custom_fields": {"ic": [{"width": s(26)}, {"height": s(26)}, {"justify-self": "center"}]},
        },
        "extra_styles": "#ic svg { width: 100%; height: 100%; display: block; }",
    },
    "orbit_fav": {
        "show_icon": False,
        "variables": {"face": ""},
        "custom_fields": {
            "f": "[[[ return variables.face.replaceAll('{C}', 'var(--o-accent)'); ]]]",
            "st": "[[[ " + STATUS_JS + ACTIVE_JS + "const id = entity?.entity_id; return `<span style='color:${act(id) ? 'var(--o-accent)' : 'var(--o-muted)'}'>${word(id)}</span>`; ]]]",
        },
        "styles": {
            "card": [{"height": s(58)}, {"border-radius": s(18)}, {"padding": "0 %s" % s(14)}, {"background": "var(--o-glass)"},
                     {"border": "[[[ " + ACTIVE_JS + "return act(entity?.entity_id) ? '1px solid var(--o-accent)' : '1px solid var(--o-line)'; ]]]"},
                     {"color": "var(--o-text)"}, {"box-shadow": "none"}],
            "grid": [{"grid-template-areas": "'f n st'"}, {"grid-template-columns": "%s minmax(0, 1fr) auto" % s(30)},
                     {"column-gap": s(10)}, {"align-items": "center"}],
            "name": [{"justify-self": "start"}, {"font": "500 %s/1.2 var(--o-font)" % font_size(16)}] + SINGLE_LINE,
            "custom_fields": {"f": [{"width": s(30)}, {"height": s(30)}], "st": [{"font": "500 %s/1 var(--o-mono)" % font_size(14)}]},
        },
        "extra_styles": "#f svg { width: 100%; height: 100%; display: block; }",
    },
    "orbit_voice": {
        "show_icon": False, "show_name": True,
        "tap_action": {"action": "assist", "start_listening": True},
        "custom_fields": {"w": "<div class='ring'>%s</div>" % I_WAVE},
        "styles": {
            "card": [{"background": "none"}, {"border": "0"}, {"box-shadow": "none"}, {"padding": "0"}, {"overflow": "visible"},
                     {"color": "var(--o-text)"}],
            "grid": [{"grid-template-areas": "'w' 'n'"}, {"justify-items": "center"}, {"row-gap": s(14)}],
            "name": [{"font": "600 %s/1 var(--o-font)" % font_size(17)}],
        },
        "extra_styles": (".ring { width: %s; height: %s; border-radius: 50%%; border: 2px solid var(--o-accent); background: var(--o-soft);"
                         " display: flex; align-items: center; justify-content: center; }\n"
                         ".ring svg { width: 36%%; height: 36%%; }") % (s(160), s(160)),
    },
    "orbit_back": {
        "show_icon": False, "name": "Alle Räume",
        "tap_action": {"action": "navigate", "navigation_path": "%s/homi" % BASE},
        "custom_fields": {"b": I_BACK},
        "styles": {
            "card": [{"height": s(48)}, {"width": "fit-content"}, {"padding": "0 %s 0 %s" % (s(18), s(12))}, {"border-radius": "999px"},
                     {"border": "1px solid var(--o-line)"}, {"background": "var(--o-glass)"}, {"color": "var(--o-text)"}, {"box-shadow": "none"}],
            "grid": [{"grid-template-areas": "'b n'"}, {"grid-template-columns": "%s auto" % s(22)}, {"column-gap": s(8)}, {"align-items": "center"}],
            "name": [{"font": "600 %s/1 var(--o-font)" % font_size(15)}],
            "custom_fields": {"b": [{"width": s(22)}, {"height": s(22)}]},
        },
        "extra_styles": "#b svg { width: 100%; height: 100%; display: block; }",
    },
    "orbit_bubble": {
        "triggers_update": "all",
        "template": "orbit_layout",
        "variables": {"ents": []},
        "custom_fields": {
            "m": "<div style='width:44px;height:44px'>%s</div>" % MASCOT,
            "t": "[[[ " + ACTIVE_JS + "const n = variables.ents.filter((id)=>{const m=states[id]?.attributes?.entity_id;return !(Array.isArray(m)&&m.some((x)=>variables.ents.includes(x)));}).filter(act).length; return n ? (n === 1 ? 'Hier läuft gerade etwas.' : `Hier sind ${n} Geräte aktiv.`) : 'Alles ruhig hier.'; ]]]",
        },
        "styles": {
            "card": [{"height": "auto"}, {"padding": "%s %s" % (s(12), s(14))}, {"border-radius": s(20)}, {"background": "var(--o-glass)"},
                     {"border": "1px solid var(--o-line)"}],
            "grid": [{"grid-template-areas": "'m t'"}, {"grid-template-columns": "44px minmax(0, 1fr)"}, {"column-gap": s(12)},
                     {"align-items": "center"}, {"height": "auto"}],
            "custom_fields": {"t": [{"justify-self": "start"}, {"text-align": "left"}, {"white-space": "normal"},
                                    {"font": "400 16px/1.3 var(--o-font)"}, {"color": "var(--o-text)"}]},
        },
    },
    "orbit_roomhead": {
        "triggers_update": "all",
        "template": "orbit_layout",
        "variables": {"label": "", "ents": [], "climate": []},
        "custom_fields": {
            "k": "[[[ " + ACTIVE_JS + "const n = variables.ents.filter((id)=>{const m=states[id]?.attributes?.entity_id;return !(Array.isArray(m)&&m.some((x)=>variables.ents.includes(x)));}).filter(act).length; const base = n ? (n === 1 ? '1 Gerät an' : `${n} Geräte an`) : 'Alles aus';"
                 "const num = (id) => { const v = Number(states[id]?.state); return states[id] && String(states[id].state).trim() !== '' && Number.isFinite(v) ? v : null; };"
                 "const [t, h] = (variables.climate || []).map(num);"
                 "const clima = [t !== null && t !== undefined ? t.toLocaleString('de-DE', {maximumFractionDigits: 1}) + ' °C' : '',"
                 " h !== null && h !== undefined ? Math.round(h) + ' % Luftfeuchte' : ''];"
                 "const pills = [base, ...clima].filter(Boolean).map(label => `<span>${label}</span>`).join('');"
                 "return `<div class='room-stats'>${pills}</div>`; ]]]",
            "h": "[[[ return variables.label; ]]]",
        },
        "styles": {
            "card": [{"height": "auto"}],
            "grid": [{"grid-template-areas": "'h' 'k'"}, {"grid-template-columns": "minmax(0, 1fr)"},
                     {"justify-items": "start"}, {"row-gap": "12px"}, {"height": "auto"}],
            "custom_fields": {
                "k": [{"justify-self": "stretch"}, {"white-space": "normal"}, {"text-align": "left"}],
                "h": [{"font": "600 clamp(30px, 14cqi, 44px)/1 var(--o-font)"}, {"color": "var(--o-text)"},
                      {"white-space": "nowrap"}, {"overflow": "visible"}, {"text-align": "left"}],
            },
        },
        "extra_styles": """
#container { container-type: inline-size; }
.room-stats { display: flex; flex-wrap: wrap; gap: 6px; }
.room-stats span { padding: 6px 10px; border-radius: 999px; background: var(--o-soft);
    color: var(--o-text); font: 500 14px/1.3 var(--o-font); }
""",
    },
    "orbit_active": {
        "triggers_update": "all",
        "template": "orbit_layout",
        "variables": {"items": []},
        "custom_fields": {
            "h": "Gerade an",
            "l": "[[[ " + ACTIVE_JS + """
                const on = variables.items.filter((item) => act(item.e));
                if (!on.length) return `<div class='row'><span>Alles aus</span><span class='r'>__ASSISTENT__ ruht</span></div>`;
                const ordered = [...on.filter((item) => isPrinter(item.e)), ...on.filter((item) => !isPrinter(item.e))];
                const rows = ordered.slice(0, 5).map(({e, n, r}) => {
                    const progress = isPrinter(e) ? printPercent(printer(e).progress) : '';
                    const label = isPrinter(e) ? n + ' druckt' + (progress ? ', ' + progress : '') : n;
                    return `<div class='row'><span>${label}</span><span class='r'>${r}</span></div>`;
                }).join('');
                return rows + (on.length > 5 ? `<div class='row more'>und ${on.length - 5} weitere</div>` : '');
            ]]]""",
        },
        "styles": {
            "card": [{"height": "auto"}, {"padding": "%s %s" % (s(12), s(14))}, {"border-radius": s(20)}, {"background": "var(--o-glass)"},
                     {"border": "1px solid var(--o-line)"}],
            "grid": [{"grid-template-areas": "'h' 'l'"}, {"grid-template-columns": "minmax(0, 1fr)"}, {"row-gap": s(6)}, {"height": "auto"}],
            "custom_fields": {"h": [{"justify-self": "start"}, {"font": "600 %s/1.2 var(--o-font)" % font_size(14)}, {"color": "var(--o-text)"}],
                              "l": [{"justify-self": "stretch"}, {"text-align": "left"}]},
        },
        "extra_styles": (".row { display: flex; justify-content: space-between; gap: 8px; padding: %s 0; border-top: 1px solid var(--o-line);"
                         " font: 500 %s/1.2 var(--o-font); color: var(--o-text); }\n"
                         ".row span:first-child { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }\n"
                         ".row .r, .row.more { color: var(--o-muted); font-size: %s; }") % (s(7), font_size(16), font_size(14)),
    },
    "orbit_roomoff": {
        "show_icon": False,
        "variables": {
            "toggles": [], "lamps": [],
            "any_on": """[[[
                const values = variables.toggles.map(id => states[id]?.state);
                return values.some(value => ['on', 'playing', 'buffering'].includes(value));
            ]]]""",
        },
        "name": "[[[ return variables.any_on ? 'Raum aus' : variables.lamps.length ? 'Raum an' : 'Alles aus'; ]]]",
        "tap_action": {
            "action": "[[[ return variables.any_on || variables.lamps.length ? 'perform-action' : 'none'; ]]]",
            "perform_action": "[[[ return variables.any_on ? 'homeassistant.turn_off' : 'homeassistant.turn_on'; ]]]",
            "target": {
                "entity_id": "[[[ return variables.any_on ? variables.toggles.join(', ') : variables.lamps.join(', '); ]]]",
            },
        },
        "custom_fields": {"ic": I_POWER.replace("var(--o-accent)", "currentColor")},
        "styles": {
            # Eine Breite in styles.card setzt am button-card-Host max-width: fit-content.
            "card": [{"height": s(64)}, {"min-height": "56px"}, {"padding": "0"}, {"box-sizing": "border-box"}, {"border-radius": s(22)},
                     {"border": "1px solid var(--o-line)"}, {"box-shadow": "none"},
                     {"background": "[[[ return variables.any_on ? 'var(--o-accent)' : 'var(--o-glass)'; ]]]"},
                     {"color": "[[[ return variables.any_on ? 'var(--o-badge)' : variables.lamps.length ? 'var(--o-text)' : 'var(--o-muted)'; ]]]"}],
            "grid": [{"grid-template-areas": "'ic n'"}, {"grid-template-columns": "%s auto" % s(22)}, {"justify-content": "center"},
                     {"column-gap": s(10)}, {"align-items": "center"}],
            "name": [{"font": "600 %s/1 var(--o-font)" % font_size(16)}],
            "custom_fields": {"ic": [{"width": s(22)}, {"height": s(22)}]},
        },
        "extra_styles": (":host { display: block; width: 100%; }\n"
                         "#aspect-ratio { display: block !important; }\n"
                         "#ic svg { width: 100%; height: 100%; display: block; }"),
    },
}

WEATHER_LABELS = {
    "clear-night": "Klare Nacht", "cloudy": "Bewölkt", "fog": "Nebel", "hail": "Hagel",
    "lightning": "Gewitter", "lightning-rainy": "Gewitter mit Regen", "partlycloudy": "Teilweise bewölkt",
    "pouring": "Starkregen", "rainy": "Regen", "snowy": "Schnee", "snowy-rainy": "Schneeregen",
    "sunny": "Sonnig", "windy": "Windig", "windy-variant": "Windig", "exceptional": "Unwetter",
}

WEATHER_CLOUD = "M10 25a6 6 0 0 1-1-12 9 9 0 0 1 17-2 7 7 0 1 1 3 14"
WEATHER_WIND = "M5 15h21a4 4 0 1 0-4-4M7 21h25a4 4 0 1 1-4 4M5 27h13a4 4 0 1 1-4 4"
WEATHER_FLAKE = "M20 28v8m-3.5-6 7 4m0-4-7 4"
WEATHER_PATHS = {
    "cloudy": WEATHER_CLOUD + "H10",
    "partlycloudy": "M11 21a7 7 0 1 1 11-9M13 3v3M5 8l2 2M23 7l-2 2M3 16h3"
                    "M12 30a5 5 0 0 1 0-10 8 8 0 0 1 15-2 6 6 0 1 1 3 12z",
    "rainy": WEATHER_CLOUD + "H10m5 4-2 5m9-5-2 5m9-5-2 5",
    "pouring": WEATHER_CLOUD + "H10m3 3-3 7m9-7-3 7m9-7-3 7m9-7-3 7",
    "snowy": WEATHER_CLOUD + "H10" + WEATHER_FLAKE + "M9 32h1m20 0h1",
    "snowy-rainy": WEATHER_CLOUD + "H10" + WEATHER_FLAKE + "M13 29l-2 5m18-5-2 5",
    "fog": WEATHER_CLOUD + "H10M7 30h25M11 35h18",
    "windy": WEATHER_WIND,
    "windy-variant": WEATHER_WIND,
    "lightning": WEATHER_CLOUD + "h-5m-8 0h-6M21 21l-5 8h6l-3 7 8-10h-6z",
    "lightning-rainy": WEATHER_CLOUD + "h-5m-8 0h-6M21 21l-5 8h6l-3 7 8-10h-6zM12 29l-2 5m22-5-2 5",
    "hail": WEATHER_CLOUD + "H10m4 7a2 2 0 1 0 4 0 2 2 0 0 0-4 0zm11 0a2 2 0 1 0 4 0 2 2 0 0 0-4 0z",
}
WEATHER_ICONS = {
    "sunny": I_DIM.replace("{C}", "var(--o-accent)"),
    "clear-night": I_MOON.replace("{C}", "var(--o-accent)"),
    **{state: line_icon('<path d="%s" stroke="var(--o-accent)" stroke-width="2.2" '
                        'stroke-linecap="round" stroke-linejoin="round"/>' % path)
       for state, path in WEATHER_PATHS.items()},
}

CLOCK = {
    "type": "custom:button-card", "template": "orbit_layout", "update_timer": "5s",
    "styles": {
        "card": [{"height": "auto"}],
        "grid": [{"grid-template-areas": "'display'"}, {"grid-template-columns": "minmax(0, 1fr)"}, {"height": "auto"}],
        "custom_fields": {"display": [{"text-align": "left"}]},
    },
    "custom_fields": {"display": """[[[
        const now = new Date();
        const clock = now.toLocaleTimeString('de-DE', {hour: '2-digit', minute: '2-digit'});
        const days = ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'];
        const months = ['Jan', 'Feb', 'März', 'Apr', 'Mai', 'Juni', 'Juli', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'];
        const date = `${days[now.getDay()]}, ${now.getDate()}. ${months[now.getMonth()]}`;
        return html`<h1>${clock}</h1><p>${date}</p>`;
    ]]]"""},
    "extra_styles": """
#display p { margin: 0; color: var(--o-muted); font: 400 %s/1.4 var(--o-font); }
#display h1 { margin: 0 0 6px; color: var(--o-text); font: 500 %s/0.95 var(--o-font); letter-spacing: -3px; }
""" % (font_size(16), font_size(84)),
}


def clock_card():
    icons = ", ".join(json.dumps(state) + ": html`" + icon + "`" for state, icon in WEATHER_ICONS.items())
    weather = (
        "[[[ const {temperature, temperature_unit} = entity?.attributes ?? {};"
        "if (!Number.isFinite(temperature)) return '';"
        "const icons = {" + icons + "};"
        "const labels = " + json.dumps({**WEATHER_LABELS, "lightning-rainy": "Gewitter"}, ensure_ascii=False) + ";"
        "const state = entity.state;"
        "const icon = Object.hasOwn(icons, state) ? icons[state] : icons.cloudy;"
        "const label = Object.hasOwn(labels, state) ? labels[state] : state;"
        "const rounded = Math.round(temperature);"
        # Wie das bisherige Jinja round() rundet die Anzeige bei .5 zur geraden Zahl.
        "const degrees = rounded % 2 !== 0 && rounded - temperature === .5 ? rounded - 1 : rounded;"
        "return html`<div class=\"clock-weather\">${icon}"
        "<span class=\"clock-temperature\">${degrees} ${temperature_unit || '°C'}</span>"
        "<span class=\"clock-condition\">${label}</span></div>`; ]]]"
    )
    return {
        "type": "custom:button-card", "template": "orbit_layout", "entity": WEATHER_ENTITY,
        "name": "Wetter öffnen", "tooltip": "Wetter öffnen", "disable_kbd": False,
        "tap_action": navigate("wetter"),
        "styles": {
            "card": [{"height": "auto"}, {"cursor": "pointer"}],
            "grid": [{"grid-template-areas": "'clock' 'weather'"}, {"grid-template-columns": "minmax(0, 1fr)"},
                     {"height": "auto"}],
            "custom_fields": {
                "clock": [{"pointer-events": "none"}],
                "weather": [{"pointer-events": "none"}, {"height": s(29)}, {"margin-top": "14px"}],
            },
        },
        "extra_styles": """
#card:focus-visible { outline: 2px solid var(--o-accent); outline-offset: 4px; }
.clock-weather { display: flex; align-items: center; gap: 8px; height: 100%%; text-align: left;
  white-space: nowrap; color: var(--o-text); font: 600 %s/1.2 var(--o-font); }
.clock-weather svg { width: calc(26px * var(--o-s, 1)); height: calc(26px * var(--o-s, 1)); flex: none; }
.clock-temperature { flex: none; }
.clock-condition { min-width: 0; overflow: hidden; text-overflow: ellipsis;
  color: var(--o-muted); font: 400 clamp(14px, %s, 16px)/1.2 var(--o-font); }
""" % (font_size(24), s(16)),
        "custom_fields": {"clock": {"card": CLOCK, "do_not_eval": True}, "weather": weather},
    }


I_MODE = ("[[[ const m = states['input_select.homi_modus']?.state; "
          "if (m === 'Tag') return `<svg viewBox='0 0 26 26' fill='none'><circle cx='13' cy='13' r='5' stroke='var(--o-accent)' stroke-width='2'/><path d='M13 2v3M13 21v3M2 13h3M21 13h3M5 5l2 2M19 19l2 2M5 21l2-2M19 7l2-2' stroke='var(--o-accent)' stroke-width='2' stroke-linecap='round'/></svg>`; "
          "if (m === 'Nacht') return `<svg viewBox='0 0 26 26' fill='none'><path d='M20 16A9 9 0 0 1 10 6a9 9 0 1 0 10 10z' stroke='var(--o-accent)' stroke-width='2'/></svg>`; "
          "return `<svg viewBox='0 0 26 26' fill='none'><circle cx='13' cy='13' r='9' stroke='var(--o-accent)' stroke-width='2'/><path d='M13 4a9 9 0 0 1 0 18z' fill='var(--o-accent)'/></svg>`; ]]]")


SZENEN_LINKS = [
    ("scene.schlafzimmer_hell", "Hell",
     '<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><circle cx="13" cy="13" r="5" stroke="var(--o-accent)" stroke-width="2"/><path d="M13 2v3M13 21v3M2 13h3M21 13h3" stroke="var(--o-accent)" stroke-width="2" stroke-linecap="round"/></svg>'),
    ("scene.schlafzimmer_entspannen", "Entspannen",
     '<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><path d="M4 17q9-8 18 0M6 21h14" stroke="var(--o-accent)" stroke-width="2" stroke-linecap="round"/></svg>'),
    ("scene.schlafzimmer_lesen", "Lesen",
     '<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><path d="M4 7q4.5-2 9 1 4.5-3 9-1v13q-4.5-2-9 1-4.5-3-9-1ZM13 8v13" stroke="var(--o-accent)" stroke-width="2" stroke-linejoin="round"/></svg>'),
    ("scene.schlafzimmer_nachtlicht", "Nachtlicht",
     '<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><circle cx="13" cy="15" r="6" stroke="var(--o-accent)" stroke-width="2"/><path d="M13 3v4" stroke="var(--o-accent)" stroke-width="2" stroke-linecap="round"/></svg>'),
]

FLAT_ACTION_STYLES = {
    "card": [{"height": s(60)}, {"border-radius": s(18)}, {"padding": "0 %s" % s(7)}],
    "grid": [{"grid-template-areas": "'ic n' 'ic sub'"}, {"grid-template-columns": "%s minmax(0, 1fr)" % s(20)},
             {"grid-template-rows": "auto auto"}, {"column-gap": s(6)}, {"row-gap": s(2)}, {"align-content": "center"}],
    "name": [{"justify-self": "start"}, {"text-align": "left"}] + SINGLE_LINE,
    "custom_fields": {"ic": [{"width": s(20)}, {"height": s(20)}, {"justify-self": "start"}],
                      "sub": [{"justify-self": "start"}, {"font": "400 %s/1.1 var(--o-font)" % font_size(14)},
                              {"color": "var(--o-muted)"}] + SINGLE_LINE},
}


# Büro-Tablet (Büro und Wohnzimmer ohne Tür) und PC: andere vier Knöpfe als das Schlafzimmer-Tablet.
SZENEN_BUERO = [
    ("scene.buro_arbeiten", "Arbeiten", "Büro", I_DESK),
    ("scene.wohnzimmer_film", "Film", "Wohnzimmer", I_DIM),
    ("scene.wohnzimmer_gemutlich", "Gemütlich", "Wohnzimmer", I_SOFA),
]
# 2026-12-09: Zeile 5 (Plätze i/j). Büro-Tablet: Zocken + Feierabend. Schlafzimmer-Tablet: Gedimmt auf i,
# j bleibt dort leer (unsichtbar), weil es keine weitere Schlafzimmer-Szene gibt.
SZENEN_BUERO_2 = [
    ("scene.buro_zocken", "Zocken", "Büro", I_GAME),
    ("scene.buro_feierabend", "Feierabend", "Büro", I_SUNSET),
]
I_GEDIMMT_KLEIN = ('<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><circle cx="13" cy="13" r="5" stroke="var(--o-accent)" stroke-width="2"/>'
                   '<path d="M13 4v2M13 20v2M4 13h2M20 13h2" stroke="var(--o-accent)" stroke-width="2" stroke-linecap="round" opacity=".5"/></svg>')
T2_JS = "/ELN2-W29/.test(navigator.userAgent)"


def scene_card(scene, label, icon, sub="Schlafzimmer"):
    return {
        "type": "custom:button-card", "template": "orbit_action", "entity": scene, "name": label,
        "tap_action": {"action": "perform-action", "perform_action": "scene.turn_on", "target": {"entity_id": scene}},
        "custom_fields": {"ic": icon.replace("{C}", "var(--o-accent)"), "sub": sub},
    }


def actions_grid(rooms, regeln):
    modus = {
        "type": "custom:button-card", "template": "orbit_action", "entity": "input_select.homi_modus",
        "name": "Modus",
        "tap_action": {"action": "perform-action", "perform_action": "input_select.select_next",
                       "target": {"entity_id": "input_select.homi_modus"}},
        "custom_fields": {"ic": I_MODE, "sub": "[[[ return states['input_select.homi_modus']?.state ?? ''; ]]]"},
    }
    alles_aus = action_card("script.homi_alle_schlafen", "Alles aus", I_POWER)
    schutz = regeln.geschuetzte_entitaeten if regeln else ()
    if regeln and (regeln.alles_aus_domaenen != ("light",) or any(e.startswith("light.") for e in schutz)):
        # Das bisherige HA-Skript schaltet alle Lichter. Abweichende Ziele explizit aufzählen.
        ziele = [d["e"] for r in rooms for d in r["devices"]
                 if not d.get("safe") and d["e"].split(".")[0] in regeln.alles_aus_domaenen]
        alles_aus.pop("entity")
        alles_aus["tap_action"] = ({"action": "perform-action", "perform_action": "homeassistant.turn_off",
                                    "target": {"entity_id": ziele}} if ziele else {"action": "none"})
    saugen = action_card("script.homi_jetzt_saugen", "Saugen", I_VAC)
    gute_nacht = action_card("script.homi_gute_nacht", "Gute Nacht", I_NIGHT)
    szenen = [scene_card(e, n, i) for e, n, i in SZENEN_LINKS]
    szenen += [scene_card("scene.schlafzimmer_gedimmt", "Gedimmt", I_GEDIMMT_KLEIN),
               scene_card("scene.schlafzimmer_gedimmt", "", "")]
    buero = [(e, n, sub, i.replace("{C}", "var(--o-accent)"), "scene.turn_on") for e, n, sub, i in SZENEN_BUERO]
    lichter = [e for e in ("light.wohnzimmer_wohnzimmer_1", "light.wohnzimmer_wohnzimmer_2") if e not in schutz]
    buero.append((lichter, "Licht aus", "Wohnzimmer", I_POWER, "light.turn_off"))
    buero += [(e, n, sub, i.replace("{C}", "var(--o-accent)"), "scene.turn_on") for e, n, sub, i in SZENEN_BUERO_2]

    def wahl(schlafzimmer, standard):
        return "[[[ return %s ? %s : %s; ]]]" % (
            T2_JS, json.dumps(schlafzimmer, ensure_ascii=False), json.dumps(standard, ensure_ascii=False),
        )

    for card, (e, n, sub, ic, act) in zip(szenen, buero):
        card["name"] = wahl(card["name"], n)
        card["custom_fields"] = {"ic": wahl(card["custom_fields"]["ic"], ic), "sub": wahl("Schlafzimmer", sub)}
        card["tap_action"] = {"action": "perform-action", "perform_action": wahl("scene.turn_on", act),
                              "target": {"entity_id": wahl(card["entity"], e)}}
        if not e:
            card["tap_action"]["action"] = wahl("perform-action", "none")

    flat_styles = {**FLAT_ACTION_STYLES, "card": FLAT_ACTION_STYLES["card"] + [
        {"min-height": "56px"}, {"box-sizing": "border-box"},
    ]}
    for card in (alles_aus, saugen, modus, gute_nacht, *szenen):
        card["styles"] = flat_styles

    wecker, timer = time_shortcuts()
    arbeiten, film, gemuetlich, licht, zocken, feierabend = szenen
    # Derselbe Knopf schaltet je nach Gerät das Licht aus oder aktiviert die Szene Nachtlicht.
    cards = {
        "schnell": label_card("Schnell"), "wecker": wecker, "timer": timer,
        "alles_aus": alles_aus, "saugen": saugen, "modus": modus, "licht_aus": licht,
        "szenen": label_card("Szenen"), "gute_nacht": gute_nacht, "arbeiten": arbeiten,
        "film": film, "gemuetlich": gemuetlich, "nachtlicht": licht, "zocken": zocken, "feierabend": feierabend,
    }
    anfang = "'schnell schnell' 'wecker timer' 'alles_aus saugen'"
    szenenzeilen = "'szenen szenen' 'gute_nacht arbeiten' 'film gemuetlich'"
    areas = wahl(
        f"{anfang} 'modus .' {szenenzeilen} 'nachtlicht zocken'",
        f"{anfang} 'modus licht_aus' {szenenzeilen} 'zocken feierabend'",
    )
    return {
        "type": "custom:button-card", "template": "orbit_layout",
        "styles": {"card": [{"height": "auto"}],
                   "grid": [{"grid-template-areas": areas}, {"grid-template-columns": "repeat(2, minmax(0, 1fr))"},
                            {"gap": s(8)}, {"height": "auto"}],
                   "custom_fields": {
                       "szenen": [{"margin-top": s(4)}],
                       "licht_aus": [{"display": wahl("none", "block")}],
                       "nachtlicht": [{"display": wahl("block", "none")}],
                       "feierabend": [{"display": wahl("none", "block")}],
                   }},
        "custom_fields": {key: {"card": card, "do_not_eval": True} for key, card in cards.items()},
    }


I_GUESTS = ('<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><circle cx="9" cy="9" r="3.5" stroke="var(--o-accent)" stroke-width="2"/>'
            '<circle cx="18" cy="10" r="3" stroke="var(--o-accent)" stroke-width="2"/><path d="M3 21a6 6 0 0 1 12 0M14 20a5 5 0 0 1 9 0" '
            'stroke="var(--o-accent)" stroke-width="2" stroke-linecap="round"/></svg>')


def gaeste_card():
    """Gäste-Modus (2026-12-09): pausiert Saugen, „Alle weg – Licht aus“ und Homis Ansagen (Dyson-aus entfällt seit 2026-12-09 abends)."""
    return {
        "type": "custom:button-card", "template": "orbit_action", "entity": "input_boolean.homi_gaeste",
        "name": "Gäste-Modus",
        "tap_action": {"action": "perform-action", "perform_action": "input_boolean.toggle",
                       "target": {"entity_id": "input_boolean.homi_gaeste"}},
        "hold_action": {"action": "more-info"},
        "custom_fields": {"ic": I_GUESTS,
                          "sub": "[[[ return entity?.state === 'on' ? 'An: Saugen und Ansagen pausiert' : 'Aus'; ]]]"},
        "styles": {**FLAT_ACTION_STYLES,
                   "card": FLAT_ACTION_STYLES["card"] + [
                       {"border": "[[[ return entity?.state === 'on' ? '1px solid var(--o-accent)' : ''; ]]]"}]},
    }


I_CART = ('<svg viewBox="0 0 26 26" fill="none" aria-hidden="true"><path d="M3 4h3l2.4 11.2a1.5 1.5 0 0 0 1.5 1.2h9.2a1.5 1.5 0 0 0 1.5-1.1L22.5 8H7.2" '
          'stroke="var(--o-accent)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="10.5" cy="21" r="1.6" fill="var(--o-accent)"/>'
          '<circle cx="18.5" cy="21" r="1.6" fill="var(--o-accent)"/></svg>')
EINKAUF = "todo.einkaufsliste"


def einkauf_card():
    """Einkaufsliste (2026-12-09, B): Kern-Integration Einkaufsliste; Tippen öffnet die Liste."""
    return {
        "type": "custom:button-card", "template": "orbit_action", "entity": EINKAUF, "name": "Einkaufsliste",
        "tap_action": {"action": "navigate", "navigation_path": "%s/einkauf" % BASE},
        "hold_action": {"action": "more-info"},
        "custom_fields": {"ic": I_CART,
                          "sub": "[[[ const n = parseInt(states['%s']?.state, 10); return isNaN(n) ? '' : n === 0 ? 'Leer' : n === 1 ? '1 Sache offen' : n + ' Sachen offen'; ]]]" % EINKAUF},
        "styles": FLAT_ACTION_STYLES,
    }


def column(top, mid, bottom):
    cf = {}
    if top is not None:
        cf["top"] = {"card": top}
    if mid is not None:
        cf["mid"] = {"card": mid}
    if bottom is not None:
        cf["bottom"] = {"card": bottom}
    return {"type": "custom:button-card", "template": "orbit_column", "custom_fields": cf}


def stack(cards, gap=10):
    cf = {"c%d" % i: {"card": c} for i, c in enumerate(cards)}
    areas = " ".join("'c%d'" % i for i in range(len(cards)))
    return {"type": "custom:button-card", "template": "orbit_layout",
            "styles": {"card": [{"height": "auto"}],
                       "grid": [{"grid-template-areas": areas}, {"grid-template-columns": "minmax(0, 1fr)"},
                                {"row-gap": s(gap)}, {"height": "auto"}]},
            "custom_fields": cf}


def screen(left, orbit, right):
    return {"type": "custom:button-card", "template": "orbit_screen",
            "custom_fields": {"left": {"card": left}, "orbit": {"card": orbit, "do_not_eval": True}, "right": {"card": right}}}


def service_action(entity, service, data=None):
    action = {"action": "perform-action", "perform_action": service, "target": {"entity_id": entity}}
    if data is not None:
        action["data"] = data
    return action


FULL_WIDTH_FIELD = [{"width": "100%"}, {"min-width": "0"}, {"justify-self": "stretch"}, {"align-self": "stretch"}]
NATIVE_CARD_STYLES = [
    {"--ha-card-background": "transparent"}, {"--card-background-color": "transparent"},
    {"--ha-card-border-width": "0"}, {"--ha-card-box-shadow": "none"},
    {"--primary-text-color": "var(--o-text)"}, {"--secondary-text-color": "var(--o-muted)"},
]


def detail_sheet(cards):
    sheet = stack(cards, gap=16)
    for field in sheet["custom_fields"].values():
        field["do_not_eval"] = True
    sheet["styles"]["custom_fields"] = {key: FULL_WIDTH_FIELD for key in sheet["custom_fields"]}
    sheet["styles"]["card"] += [
        {"padding": "clamp(16px, 3vw, 24px)"}, {"border-radius": "28px"}, {"border": "1px solid var(--o-line)"},
        {"background": "var(--o-glass)"}, {"backdrop-filter": "blur(18px)"},
        {"color": "var(--o-text)"}, {"font-family": "var(--o-font)"},
    ]
    return sheet


def detail_head(name, subtitle, icon):
    return {
        "type": "custom:button-card", "template": "orbit_layout",
        "styles": {
            "card": [{"height": "auto"}],
            "grid": [{"grid-template-areas": "'head'"}, {"height": "auto"}],
            "custom_fields": {"head": [{"text-align": "left"}, {"white-space": "normal"}]},
        },
        "custom_fields": {"head": (
            '<div class="detail-head"><div class="detail-face">%s</div>'
            '<div><h1>%s</h1><p>%s</p></div></div>' % (icon, name, subtitle)
        )},
        "extra_styles": """
.detail-head { display: flex; align-items: center; gap: 14px; }
.detail-face { display: grid; place-items: center; flex: none; width: 56px; height: 56px; border-radius: 18px; background: var(--o-soft); color: var(--o-accent); }
.detail-face svg, .detail-face ha-icon { display: block; width: 34px; height: 34px; --mdc-icon-size: 34px; }
.detail-head h1, .detail-head p { margin: 0; }
.detail-head h1 { font: 600 22px/1.2 var(--o-font); color: var(--o-text); }
.detail-head p { margin-top: 3px; font: 400 14px/1.35 var(--o-font); color: var(--o-muted); }
""",
    }


def detail_screen(assistent, back_name, back_path, sheet, dev=None, columns="minmax(0, 1fr) minmax(0, 520px)"):
    back = {"type": "custom:button-card", "template": "orbit_back", "name": back_name,
            "tap_action": navigate(back_path)}
    mascot = {
        "type": "custom:button-card", "template": "orbit_layout",
        "entity": dev["e"] if dev is not None else WEATHER_ENTITY,
        "styles": {
            "card": [{"height": "auto"}, {"aspect-ratio": "1"}, {"max-width": "440px"}, {"margin": "auto"},
                     {"background": "radial-gradient(circle, var(--o-core) 0 34%, var(--o-line) 34% 34.4%, transparent 34.4% 54%, var(--o-line) 54% 54.3%, transparent 54.3%)"}],
            "grid": [{"grid-template-areas": "'mascot'"}, {"place-items": "center"}],
            "custom_fields": {"mascot": [{"width": "var(--o-mascot-width, clamp(104px, 51%, 224px))"}, {"overflow": "visible"}]},
        },
        "custom_fields": {"mascot": detail_mood_js(assistent, dev)},
        "extra_styles": ANIM_CSS + (RIDE_CSS if dev is not None and dev["kind"] == "vacuum" else "")
                        + (DRUCK_CSS if dev is not None and dev["kind"] == "printer" else ""),
        "triggers_update": [dev["e"] if dev is not None else WEATHER_ENTITY] + VOICE_WATCH,
    }
    if dev is not None and dev["kind"] == "printer":
        mascot["update_timer"] = "1s"
        mascot["triggers_update"] = "all"
    return {
        "type": "custom:button-card", "template": "orbit_screen",
        "styles": {
            "card": [{"min-height": "calc(100dvh - var(--safe-area-inset-top, 0px) - var(--safe-area-inset-bottom, 0px))"}],
            "grid": [{"grid-template-areas": "'back back' 'homi sheet'"},
                     {"grid-template-columns": columns},
                     {"grid-template-rows": "auto minmax(0, 1fr)"}, {"align-items": "center"},
                     {"padding": "clamp(16px, 3vw, 32px)"}, {"gap": "clamp(12px, 2vw, 24px)"}],
            "custom_fields": {
                "back": [{"align-self": "start"}, {"justify-self": "start"}],
                "sheet": [{"width": "100%"}, {"min-width": "0"}, {"--vertical-stack-card-gap": "8px"}],
            },
        },
        "custom_fields": {
            "back": {"card": back},
            "homi": {"card": mascot, "do_not_eval": True},
            "sheet": {"card": sheet, "do_not_eval": True},
        },
        "extra_styles": """[[[
const family = 'Homi Space Grotesk';
if (typeof FontFace === 'function' && document.fonts && !Array.from(document.fonts).some(face => face.family === family)) {
    const source = 'url(https://raw.githubusercontent.com/google/fonts/main/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf)';
    document.fonts.add(new FontFace(family, source, {weight: '300 700', display: 'swap'}));
}
return `
:host { --o-font: 'Homi Space Grotesk', 'Space Grotesk', system-ui, sans-serif; --o-mono: var(--o-font); }
/* Die verschachtelten Button-Cards bringen 100 % Höhe aus ihrer Vorlage mit. */
#homi, #sheet { height: fit-content; }
@container (width > 720px) {
    #sheet { max-height: 100%; overflow-y: auto; overscroll-behavior-y: contain; border-radius: 28px; }
}
@container (max-width: 720px) {
    #card { height: auto !important; }
    #container { grid-template-areas: 'back homi' 'sheet sheet' !important;
                 grid-template-columns: minmax(0, 1fr) minmax(120px, 40%) !important;
                 grid-template-rows: auto 1fr !important; height: auto !important; min-height: inherit; }
    #homi { max-width: 180px; justify-self: end; width: 100%; }
    #sheet { align-self: start; }
}
""" + tablet_portrait("""
    #card { height: auto !important; }
    #container { grid-template-areas: 'back' 'homi' 'sheet' !important;
                 grid-template-columns: minmax(0, 1fr) !important;
                 grid-template-rows: auto !important; height: auto !important; align-content: start; }
    #homi { width: 100%; max-width: 200px; justify-self: center; --o-mascot-width: 100%; }
    #sheet { max-width: 640px; justify-self: center; max-height: none; overflow-y: auto; }
""") + "`; ]]]",
    }


def label_card(text):
    return {"type": "custom:button-card", "template": "orbit_layout", "custom_fields": {"t": text},
            "styles": {"card": [{"height": "auto"}], "grid": [{"grid-template-areas": "'t'"}, {"height": "auto"}],
                       "custom_fields": {"t": [{"justify-self": "start"}, {"font": "500 %s/1 var(--o-mono)" % font_size(14)},
                                              {"letter-spacing": "2px"}, {"color": "var(--o-muted)"}]}}}


WEATHER_PLACE_ENTITY = "input_text.wetter_ort"
WEATHER_PLACE_JS = "const placeEntity = " + json.dumps(WEATHER_PLACE_ENTITY) + ";\n" + r"""
        const placeState = states[placeEntity]?.state ?? '';
        const cleanPlace = (name) => {
            const value = name.trim().replace(/\s+/g, ' ').normalize();
            return ['unknown', 'unavailable'].includes(value) ? '' : value;
        };
        const placeQuery = cleanPlace(placeState);
        const placeKey = (name) => name.toLocaleLowerCase('de');
"""

WMO_WEATHER_JS = """
        // Open-Meteo: https://open-meteo.com/en/docs#weather_variable_documentation
        const wmoCondition = (code, isDay, windSpeed) => {
            if (windSpeed > 40) return 'windy';
            switch (code) {
                case 0: return isDay === 0 ? 'clear-night' : 'sunny';
                case 1: case 2: return 'partlycloudy';
                case 3: return 'cloudy';
                case 45: case 48: return 'fog';
                case 51: case 53: case 55: case 61: case 63: case 80: case 81: return 'rainy';
                case 65: case 82: return 'pouring';
                case 56: case 57: case 66: case 67: return 'snowy-rainy';
                case 71: case 73: case 75: case 77: case 85: case 86: return 'snowy';
                case 95: return 'lightning';
                case 97: return 'lightning-rainy';
                case 96: case 99: return 'hail';
                default: return '';
            }
        };
"""

REMOTE_WEATHER_JS = WEATHER_PLACE_JS + WMO_WEATHER_JS + """
        const readWeather = async (query) => {
            const getJson = async (endpoint, params) => {
                const url = new URL(endpoint);
                url.search = new URLSearchParams(params);
                const response = await fetch(url, {
                    credentials: 'omit', referrerPolicy: 'no-referrer', signal: AbortSignal.timeout(10000),
                });
                if (!response.ok) throw new Error('Open-Meteo');
                return response.json();
            };
            const geocoding = await getJson('https://geocoding-api.open-meteo.com/v1/search', {
                name: query, count: 1, language: 'de',
            });
            const location = geocoding.results?.[0];
            if (!location) return {status: 'not-found'};
            const {latitude, longitude, name, country} = location;
            const forecast = await getJson('https://api.open-meteo.com/v1/forecast', {
                latitude, longitude, current: 'temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code,is_day',
                hourly: 'temperature_2m,weather_code',
                daily: 'weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max',
                timezone: 'auto', forecast_days: 5,
            });
            if (!forecast.current?.time || !forecast.hourly?.time || !forecast.daily?.time) {
                throw new Error('Unvollständige Wetterdaten');
            }
            return {status: 'ready', name: [name, country].filter(Boolean).join(', ') || query, forecast};
        };

        const getPlaceWeather = () => {
            if (!placeQuery) {
                this.homiWeatherEntry = undefined;
                return undefined;
            }
            const cache = window.homiWeatherCache ??= new Map();
            const key = placeKey(placeQuery);
            let entry = cache.get(key);
            if (!entry || entry.expiresAt <= Date.now()) {
                for (const [cachedKey, cached] of cache) {
                    if (cached.expiresAt <= Date.now()) cache.delete(cachedKey);
                }
                entry = {status: 'loading', expiresAt: Infinity};
                cache.set(key, entry);
                entry.pending = readWeather(placeQuery)
                    .catch(() => ({status: 'offline'}))
                    .then((result) => {
                        Object.assign(entry, result, {
                            expiresAt: Date.now() + (result.status === 'offline' ? 60000 : 15 * 60000),
                        });
                        delete entry.pending;
                    });
            }
            if (this.homiWeatherEntry !== entry) {
                this.homiWeatherEntry = entry;
                entry.pending?.then(() => {
                    if (this.isConnected && this.homiWeatherEntry === entry) {
                        // Der Timer-Refresh von button-card 7.1.1 wird von shouldUpdate akzeptiert.
                        this._updateRefresh();
                    }
                });
            }
            return entry;
        };
        const placeWeather = getPlaceWeather();
"""

WEATHER_SEARCH_JS = WEATHER_PLACE_JS + """
        if (!this.homiWeatherEnter) {
            this.homiWeatherEnter = true;
            this.addEventListener('keydown', (event) => {
                if (event.key !== 'Enter' || event.isComposing) return;
                const path = event.composedPath();
                if (!path.some((element) => element.localName === 'hui-input-text-entity-row')) return;
                const input = path.find((element) => element.localName === 'input');
                if (!input) return;
                event.preventDefault();
                // Die native Entities-Zeile speichert bei change, das beim Verlassen des Felds ausgelöst wird.
                input.blur();
            }, true);
        }

        const historyKey = 'homi:wetter-orte';
        const savePlaces = (places) => {
            this.homiRecentWeatherPlaces = places;
            try {
                localStorage.setItem(historyKey, JSON.stringify(places));
            } catch (_) {
                // Ohne Browser-Speicher gilt der Verlauf nur für diese Karteninstanz.
            }
        };
        if (!this.homiRecentWeatherPlaces) {
            const places = new Map();
            try {
                const stored = JSON.parse(localStorage.getItem(historyKey) ?? '[]');
                for (const entry of Array.isArray(stored) ? stored : []) {
                    const name = typeof entry === 'string' ? cleanPlace(entry) : '';
                    if (name && !places.has(placeKey(name))) places.set(placeKey(name), name);
                    if (places.size === 4) break;
                }
            } catch (_) {
                // Die Ortssuche funktioniert auch bei gesperrtem oder ungültigem Browser-Speicher.
            }
            this.homiRecentWeatherPlaces = [...places.values()];
        }

        const confirmed = placeKey(placeQuery);
        const selection = this.homiWeatherSelection ??= {state: placeState, pending: []};
        const pending = selection.pending;
        if (placeState !== selection.state) {
            // Bei A → B → A quittiert das erste A nur den ersten Tipp. Ein fremder
            // Wert (z. B. vom zweiten Tablet) ersetzt die ganze lokale Auswahl.
            selection.state = placeState;
            const index = pending.findIndex(request => request.key === confirmed);
            if (index < 0 || (!placeQuery && placeState)) pending.length = 0;
            else pending.splice(0, index + 1);
            if (!pending.length) clearTimeout(selection.timer);
        }
        // Während der Auswahl weder die Knöpfe verschieben noch gelöschte Orte wieder einfügen.
        const recent = this.homiRecentWeatherPlaces;
        if (!pending.length && placeQuery && recent[0] !== placeQuery) {
            savePlaces([placeQuery, ...recent.filter((name) => placeKey(name) !== confirmed)].slice(0, 4));
        }
        const selectedKey = () => pending.at(-1)?.key ?? confirmed;
        const select = async (name) => {
            const request = {key: placeKey(name)};
            pending.push(request);
            const revert = () => {
                if (pending.at(-1) !== request) return;
                clearTimeout(selection.timer);
                pending.length = 0;
                this._updateRefresh();
            };
            clearTimeout(selection.timer);
            selection.timer = setTimeout(revert, 3000);
            this._updateRefresh();
            try {
                await hass.callService('input_text', 'set_value', {entity_id: placeEntity, value: name});
            } catch (_) {
                revert();
                const index = pending.indexOf(request);
                if (index >= 0) pending.splice(index, 1);
            }
        };
        // Ort löschen (×): aus der Liste dieses Geräts entfernen; war er gerade gewählt, zurück auf Zuhause.
        const remove = (name) => {
            const key = placeKey(name);
            savePlaces(this.homiRecentWeatherPlaces.filter((place) => placeKey(place) !== key));
            if (selectedKey() === key) select('');
            else this._updateRefresh();
        };
        // BUG-47: Der Tipp-Handler von button-card ruft auf der ganzen Karte bei touchend preventDefault() auf;
        // auf Touch-Geräten kommt dann kein click bei den Chips an. Touch- und Maus-Ereignisse hier abfangen.
        const keepTouch = (event) => event.stopPropagation();
        const renderChips = this.homiRenderWeatherChips ??= (places, current, onSelect, onRemove) => html`
            <div class="weather-chips" role="group" aria-label="Wetterorte"
                @touchstart=${keepTouch} @touchend=${keepTouch} @touchcancel=${keepTouch}
                @mousedown=${keepTouch} @click=${keepTouch}>
                ${['', ...places].map((name) => html`
                    <span class="chip" ?data-pressed=${placeKey(name) === current}>
                        <button type="button" class="ort" aria-pressed=${placeKey(name) === current}
                            @click=${() => onSelect(name)}>${name || 'Zuhause'}</button>
                        ${name ? html`<button type="button" class="weg" aria-label=${name + ' löschen'} title=${name + ' löschen'}
                            @click=${() => onRemove(name)}>×</button>` : ''}
                    </span>
                `)}
            </div>`;
        return renderChips(this.homiRecentWeatherPlaces, selectedKey(), select, remove);
"""


# ha-input verwendet für Text und Feldfläche eigene Variablen.
ORBIT_INPUT_STYLE = """
ha-input {
  --wa-form-control-value-color: var(--o-text);
  --ha-color-neutral-60: var(--o-muted);
  --ha-color-border-neutral-loud: var(--o-line);
  --ha-color-form-background: transparent;
  --ha-color-form-background-hover: var(--o-soft);
  --ha-color-form-background-disabled: transparent;
}
"""


def weather_search():
    search = {
        "type": "entities", "show_header_toggle": False,
        "entities": [{"entity": WEATHER_PLACE_ENTITY, "name": "Ort eingeben", "icon": "mdi:magnify"}],
        "card_mod": {"style": {
            ".": """
ha-card { background: var(--o-soft); border: 1px solid var(--o-line); border-radius: 18px; box-shadow: none;
  --primary-text-color: var(--o-text); --secondary-text-color: var(--o-muted); --state-icon-color: var(--o-accent);
  --primary-color: var(--o-accent); font-family: var(--o-font); }
ha-card:focus-within { border-color: var(--o-accent); }
ha-card .card-content { padding: 5px 12px; }
""",
            "hui-input-text-entity-row $": {
                # Die Entitätszeile setzt ihren lokalisierten Platzhalter fest. Im leeren Feld
                # übernimmt die native Beschriftung diese Rolle, beim Fokus rückt sie nach oben.
                ".": """
ha-input, ha-textfield { flex: 1; min-width: 0; --mdc-text-field-fill-color: transparent; }
ha-input::part(wa-input)::placeholder { opacity: 0; }
""" + ORBIT_INPUT_STYLE,
                "ha-input $": {"wa-input $": """
:host(:not(:focus-within)) [part~="label"]:has(+ [part~="base"] > input:placeholder-shown) {
  padding-top: var(--ha-space-5) !important;
  font-size: var(--ha-font-size-m) !important;
}
"""},
            },
        }},
    }
    return {
        "type": "custom:button-card", "template": "orbit_layout", "entity": WEATHER_PLACE_ENTITY,
        "styles": {
            "card": [{"height": "auto"}],
            "grid": [{"display": "flex"}, {"flex-wrap": "wrap"}, {"align-items": "center"}, {"gap": "8px"}],
            "custom_fields": {
                "search": [{"flex": "1 1 190px"}, {"min-width": "0"}, {"min-height": "60px"},
                           {"pointer-events": "auto"}] + NATIVE_CARD_STYLES,
                "chips": [{"flex": "0 1 auto"}, {"min-width": "0"}, {"pointer-events": "auto"}],
            },
        },
        "custom_fields": {
            "search": {"card": {"type": "vertical-stack", "cards": [search]}},
            "chips": "[[[ " + WEATHER_SEARCH_JS + " ]]]",
        },
        "extra_styles": """
.weather-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.weather-chips .chip { display: inline-flex; align-items: stretch; max-width: 100%; min-height: 36px;
  border: 1px solid var(--o-line); border-radius: 999px; background: var(--o-soft); }
.weather-chips .chip[data-pressed] { background: var(--o-accent); border-color: var(--o-accent); }
.weather-chips .chip[data-pressed] button { color: var(--o-badge); }
.weather-chips button { min-width: 0; overflow-wrap: anywhere; cursor: pointer; border: 0; border-radius: 999px;
  background: transparent; color: var(--o-text); padding: 5px 12px; font: 500 14px/1.2 var(--o-font); }
.weather-chips .chip:has(.weg) .ort { padding-right: 4px; }
.weather-chips .weg { min-width: 36px; padding: 0 12px 0 6px; color: var(--o-muted); font-size: 18px; line-height: 1; }
@media (hover: hover) and (pointer: fine) {
  .weather-chips .chip:not([data-pressed]):hover { border-color: var(--o-muted); }
  .weather-chips .weg:hover { text-decoration: underline; }
}
.weather-chips button:focus-visible { outline: 2px solid var(--o-accent); outline-offset: 2px; }
""",
    }


SELECTED_WEATHER_JS = REMOTE_WEATHER_JS + """
        const homeWeather = states['weather.home'];
        const homeAvailable = homeWeather && !['unknown', 'unavailable'].includes(homeWeather.state);
        const current = placeWeather?.forecast?.current;
        const condition = placeQuery
            ? wmoCondition(current?.weather_code, current?.is_day, current?.wind_speed_10m)
            : homeAvailable ? homeWeather.state : '';
        const readings = placeQuery ? {
            temperature: current?.temperature_2m,
            temperature_unit: '°C',
            apparent_temperature: current?.apparent_temperature,
            wind_speed: current?.wind_speed_10m,
            wind_speed_unit: 'km/h',
            humidity: current?.relative_humidity_2m,
        } : homeAvailable ? (homeWeather.attributes ?? {}) : {};
        const unit = readings.temperature_unit ?? hass.config?.unit_system?.temperature ?? '°C';
        const feels = Number.isFinite(readings.apparent_temperature) ? readings.apparent_temperature : readings.temperature;
        const temperatureC = !Number.isFinite(feels) ? NaN : unit === '°F' ? (feels - 32) * 5 / 9
            : unit === 'K' ? feels - 273.15 : feels;
"""


def weather_details_js(assistent):
    laden = json.dumps(f"{assistent} schaut nach …", ensure_ascii=False)
    fehler = json.dumps(f"{assistent} erreicht den Wetterdienst gerade nicht. Versuch es später erneut.",
                        ensure_ascii=False)
    tipp = mit_name("__ASSISTENT__ meint", assistent)
    return """
        const format = new Intl.NumberFormat('de-DE', {maximumFractionDigits: 1});
        const degrees = (value) => Number.isFinite(value) ? `${format.format(value)}°` : '–';
        const weekday = new Intl.DateTimeFormat('de-DE', {weekday: 'short', day: 'numeric', month: 'numeric', timeZone: 'UTC'});
        const placeName = placeWeather?.name ?? (placeQuery || 'Zuhause');
        if (placeWeather && placeWeather.status !== 'ready') {
            const messages = {
                loading: [""" + laden + """, `Wetter für ${placeName} wird geladen.`],
                'not-found': ['Ort nicht gefunden', 'Versuch es mit dem Ortsnamen oder der Postleitzahl.'],
                offline: ['Kein Internet', """ + fehler + """],
            };
            const [title, message] = messages[placeWeather.status];
            return html`<div class="weather-message" role="status"><b>${title}</b><p>${message}</p></div>`;
        }

        const forecastIcon = (state) => Object.hasOwn(icons, state) ? icons[state] : icons.cloudy;
        const temp = readings.temperature;
        const details = [
            ['Gefühlt', readings.apparent_temperature, unit],
            ['Wind', readings.wind_speed, readings.wind_speed_unit ?? ''],
            ['Luftfeuchte', readings.humidity, '%'],
        ].filter(([, value]) => Number.isFinite(value));
        const tips = {
            'clear-night': 'Schau nach den Sternen, wenn du noch wach bist.',
            cloudy: 'Bei dem Wolkendach ist ein Spaziergang trotzdem drin.',
            fog: 'Bei Nebel lieber gut sichtbar unterwegs sein.',
            hail: 'Warte drinnen, bis der Hagel vorbei ist.',
            lightning: 'Warte das Gewitter drinnen ab.',
            'lightning-rainy': 'Warte das Gewitter drinnen ab.',
            partlycloudy: 'Zwischen den Wolken ist Platz für eine Runde frische Luft.',
            pouring: 'Für den Starkregen sind Schirm und feste Schuhe gut.',
            rainy: 'Nimm einen Schirm mit.',
            snowy: 'Mütze und Schal halten dich beim Spaziergang warm.',
            'snowy-rainy': 'Warme, wasserdichte Schuhe lohnen sich.',
            windy: 'Halte draußen deine Mütze fest.',
            'windy-variant': 'Halte draußen deine Mütze fest.',
            exceptional: 'Schau vor dem Rausgehen auf die Wetterwarnungen.',
        };
        let tip = tips[condition] ?? '';
        if (Number.isFinite(temperatureC)) {
            if (!tip && condition === 'sunny' && temperatureC > 20) tip = 'Perfektes Wetter zum Lüften.';
            if (temperatureC < 3 && !['snowy', 'snowy-rainy'].includes(condition)) {
                tip = [tip, 'Zieh dir einen Schal an.'].filter(Boolean).join(' ');
            } else if (temperatureC > 25) {
                tip = [tip, 'Zeit für ein Eis und ein Glas Wasser.'].filter(Boolean).join(' ');
            }
            if (!tip) tip = 'Ein guter Moment für frische Luft.';
        }

        const renderForecast = (forecast) => {
            const {current, hourly, daily} = forecast;
            const upcoming = hourly.time.findIndex((time) => time > current.time);
            const hours = upcoming < 0 ? [] : hourly.time.slice(upcoming, upcoming + 6);
            return html`
                <section class="weather-forecast">
                    <h3>Nächste Stunden</h3>
                    <ul class="weather-hours">
                        ${hours.map((time, index) => {
                            const i = upcoming + index;
                            const code = hourly.weather_code[i];
                            const state = wmoCondition(code);
                            // Die Stundenserie enthält keinen Tag/Nacht-Wert. Klarer Himmel bleibt daher neutral.
                            const label = code === 0 ? 'Klar' : labels[state] ?? 'Wetter unbekannt';
                            return html`<li>
                                <span>${time.slice(11, 16)}</span>
                                <span class="weather-hour-icon" title=${label}>
                                    ${code === 0 ? html`<span class="weather-clear" aria-hidden="true"></span>` : forecastIcon(state)}
                                    <span class="weather-sr">${label}</span>
                                </span>
                                <b>${degrees(hourly.temperature_2m[i])}</b>
                            </li>`;
                        })}
                    </ul>
                </section>
                <section class="weather-forecast">
                    <h3>Nächste Tage</h3>
                    <ul class="weather-days">
                        ${daily.time.slice(0, 5).map((date, i) => {
                            const state = wmoCondition(daily.weather_code[i]);
                            const low = degrees(daily.temperature_2m_min[i]);
                            const high = degrees(daily.temperature_2m_max[i]);
                            const rain = daily.precipitation_probability_max[i];
                            return html`<li>
                                <span>${weekday.format(new Date(date + 'T12:00:00Z'))}</span>
                                <span title=${labels[state] ?? 'Wetter unbekannt'}>${forecastIcon(state)}
                                    <span class="weather-sr">${labels[state] ?? 'Wetter unbekannt'}</span>
                                </span>
                                <span aria-label=${`Tiefsttemperatur ${low}, Höchsttemperatur ${high}`}>${low} / <b>${high}</b></span>
                                <span aria-label=${Number.isFinite(rain) ? `Niederschlagswahrscheinlichkeit ${rain} Prozent` : 'Kein Niederschlagswert'}>
                                    ${Number.isFinite(rain) ? `${rain} %` : '–'}
                                </span>
                            </li>`;
                        })}
                    </ul>
                </section>
                <p class="weather-source"><a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Wetterdaten von Open-Meteo</a></p>`;
        };
        return html`<div class=${placeWeather ? 'wx-split mit-vorhersage' : 'wx-split'}><div>
            <h2 class="weather-location">${placeName}</h2>
            <div class="weather-now">
                ${Number.isFinite(temp) ? html`<strong>${format.format(temp)}<small> ${unit}</small></strong>` : ''}
                <div><b>${labels[condition] ?? 'Wetterdaten nicht verfügbar'}</b>
                    ${details.map(([label, value, suffix]) => html`<span>${label} ${format.format(value)} ${suffix}</span>`)}
                </div>
            </div>
            ${tip ? html`<p class="weather-tip"><b>""" + tipp + """${placeQuery ? ' · ' + placeName : ''}</b><br>${tip}</p>` : ''}
            </div>${placeWeather ? html`<div>${renderForecast(placeWeather.forecast)}</div>` : ''}</div>`;
"""


def current_weather(assistent):
    icons = ", ".join(json.dumps(state) + ": html`" + icon + "`" for state, icon in WEATHER_ICONS.items())
    return {
        "type": "custom:button-card", "template": "orbit_layout", "entity": WEATHER_PLACE_ENTITY,
        "triggers_update": [WEATHER_ENTITY],
        "styles": {
            "card": [{"height": "auto"}],
            "grid": [{"grid-template-areas": "[[[ " + WEATHER_PLACE_JS
                      + """return placeQuery ? "'current'" : "'current home'"; ]]]"""},
                     {"grid-template-columns": "[[[ " + WEATHER_PLACE_JS
                      + """return placeQuery ? 'minmax(0, 1fr)' : 'minmax(0, 1fr) minmax(0, 1fr)'; ]]]"""},
                     {"height": "auto"}, {"gap": "12px 20px"}, {"align-items": "start"}],
            "custom_fields": {
                "current": FULL_WIDTH_FIELD + [{"text-align": "left"}, {"white-space": "normal"}],
                "home": FULL_WIDTH_FIELD + [{"display": "[[[ " + WEATHER_PLACE_JS + "return placeQuery ? 'none' : 'block'; ]]]"}],
            },
        },
        "custom_fields": {
            "current": ("[[[ " + SELECTED_WEATHER_JS + "const labels = " + json.dumps(WEATHER_LABELS, ensure_ascii=False)
                        + "; const icons = {" + icons + "};" + weather_details_js(assistent) + " ]]]"),
            "home": {"card": stack([forecast_section("Nächste Stunden", "hourly"),
                                    forecast_section("Nächste Tage", "daily")], gap=10), "do_not_eval": True},
        },
        "extra_styles": """
:host { container-type: inline-size; }
@container (max-width: 599px) {
  #container { grid-template-areas: 'current' 'home' !important; grid-template-columns: minmax(0, 1fr) !important; }
}
.wx-split { display: block; }
@container (min-width: 600px) {
  .wx-split.mit-vorhersage { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 0 20px; align-items: start; }
  .wx-split.mit-vorhersage .weather-forecast:first-child { margin-top: 0; }
}
.weather-location { margin: 0 0 10px; color: var(--o-text); font: 600 18px/1.25 var(--o-font); overflow-wrap: anywhere; }
.weather-now { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 18px; }
.weather-now strong { font: 500 clamp(44px, 6vw, 64px)/1 var(--o-font); letter-spacing: -.05em; color: var(--o-text); }
.weather-now strong small { font-size: .38em; letter-spacing: 0; vertical-align: super; }
.weather-now b { color: var(--o-text); font-weight: 600; }
.weather-now span { display: block; color: var(--o-muted); font: 400 14px/1.45 var(--o-font); }
.weather-tip, .weather-message { margin: 12px 0 0; padding: 12px 16px; border-radius: 18px;
  background: var(--o-soft); color: var(--o-text); font: 400 15px/1.45 var(--o-font); overflow-wrap: anywhere; }
.weather-tip b, .weather-message b { color: var(--o-accent); font-weight: 600; }
.weather-message { margin: 0; }
.weather-message p { margin: 3px 0 0; }
.weather-forecast { container-type: inline-size; margin-top: 10px; font: 400 14px/1.35 var(--o-font); }
.weather-forecast h3 { margin: 0 0 6px; color: var(--o-muted); font: 500 14px/1.35 var(--o-font); }
.weather-forecast ul { margin: 0; padding: 8px; list-style: none; border-radius: 18px; background: var(--o-soft); }
.weather-forecast svg { display: block; margin: auto; width: 25px; height: 25px; }
.weather-hours { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 8px 2px; }
@container (max-width: 340px) {
  .weather-hours { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
.weather-hours li { display: grid; justify-items: center; align-content: start; gap: 3px; color: var(--o-muted); }
.weather-hours b, .weather-days b { color: var(--o-text); font-weight: 600; }
.weather-hour-icon { display: block; min-height: 25px; }
.weather-clear { display: block; width: 8px; height: 8px; margin: 8.5px; border-radius: 50%;
  border: 1px solid var(--o-accent); box-sizing: border-box; }
.weather-days li { display: grid; grid-template-columns: minmax(0, 1.2fr) 28px minmax(60px, 1fr) 42px;
  align-items: center; column-gap: 4px; padding: 5px 3px; color: var(--o-muted); }
.weather-days li + li { border-top: 1px solid var(--o-line); }
.weather-days li > span:nth-child(n+3) { text-align: right; white-space: nowrap; }
.weather-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
.weather-source { margin: 10px 0 0; font: 400 14px/1.4 var(--o-font); }
.weather-source a { color: var(--o-muted); pointer-events: auto; }
""",
    }


def forecast_section(label, forecast_type):
    forecast = {
        "type": "weather-forecast", "entity": WEATHER_ENTITY, "forecast_type": forecast_type,
        "show_current": False, "show_forecast": True, "tap_action": {"action": "none"},
    }
    section = stack([label_card(label), forecast], gap=6)
    section["styles"]["custom_fields"] = {"c1": FULL_WIDTH_FIELD + NATIVE_CARD_STYLES + [
        {"min-height": "96px"}, {"background": "var(--o-soft)"}, {"border-radius": "18px"},
        {"--ha-card-border-radius": "18px"},
        {"font-family": "var(--o-font)"},
    ]}
    return section


# ---------------------------------------------------------------- Homi-Wetterszenen
WEATHER_SCENE_STATES = (
    "sunny", "clear-night", "partlycloudy", "cloudy", "rainy", "pouring", "snowy",
    "snowy-rainy", "windy", "fog", "lightning", "lightning-rainy", "hail",
)

# Die Vorschau und die Karte benutzen dieselben SVGs und dieselben Animationen.
def weather_particles(positions, artwork, group):
    return '<g class="%s">%s</g>' % (group, "".join(
        '<g transform="translate(%s %s)"><g style="--phase:%sms">%s</g></g>' % (
            x, y, -137 * index, artwork
        )
        for index, (x, y) in enumerate(positions)
    ))


WEATHER_SCENE_SKY = """<svg class="wx-sky" viewBox="0 0 200 200" aria-hidden="true">
    <path d="M0 153q29-21 56-3t58 0 86-5v55H0Z" fill="var(--wx-far)"/>
    <path d="M0 171q41-19 76 0t59-1 65-10v40H0Z" fill="var(--wx-near)"/>
    <ellipse cx="101" cy="177" rx="43" ry="7" fill="#072c39" opacity=".14"/>
    <g class="wx-sun" fill="#ffd675">
      <circle cx="127" cy="49" r="32" opacity=".27"/>
      <circle cx="127" cy="49" r="21"/>
      <path class="wx-rays" d="M127 16v8m0 50v8M94 49h8m50 0h8M104 26l6 6m34 34 6 6m-46 0 6-6m34-34 6-6"
            fill="none" stroke="#ffe0a0" stroke-width="2.7" stroke-linecap="round"/>
    </g>
    <g class="wx-night" fill="#ffebbc">
      <circle cx="127" cy="48" r="30" opacity=".12"/>
      <path d="M132 28a22 22 0 1 0 15 31 21 21 0 0 1-15-31Z"/>
      <path class="wx-star" d="M55 47l1 5 5 1-5 1-1 5-1-5-5-1 5-1Z"/>
      <path class="wx-star" d="M83 29l1.5 3.5L88 34l-3.5 1.5L83 39l-1.5-3.5L78 34l3.5-1.5Z"/>
      <path class="wx-star" d="M162 74l1 4 4 1-4 1-1 4-1-4-4-1 4-1Z"/>
      <circle class="wx-star" cx="73" cy="74" r="1.8"/>
      <circle class="wx-star" cx="97" cy="57" r="1.5"/>
    </g>
    <g class="wx-clouds">
      <path class="wx-cloud-back" d="M73 40a10 10 0 0 1 12-10c5-12 21-14 29-3 10-5 25 3 21 15q-2 5-9 5H83q-8 0-10-7Z"/>
      <path class="wx-cloud-third" d="M136 79a7 7 0 0 1 9-7c4-8 17-11 23-3 10-2 17 4 17 10q0 7-8 7h-33q-8 0-8-7Z"/>
      <path class="wx-cloud-front" d="M23 67a12 12 0 0 1 12-10 18 18 0 0 1 33-4c12-3 25 2 25 13q0 10-11 10H36q-12 0-13-9Z"/>
    </g>
    <g class="wx-puddle">
      <ellipse cx="89" cy="178" rx="48" ry="10" fill="#78bed1" opacity=".75"/>
      <ellipse cx="73" cy="178" rx="12" ry="3" fill="none" stroke="#c0e8ed" class="wx-ripple"/>
      <ellipse cx="118" cy="174" rx="11" ry="2.8" fill="none" stroke="#c0e8ed" class="wx-ripple"/>
    </g>
    <g class="wx-snowbank">
      <path d="M25 181q9-9 26-9 10-15 25-8 14-13 30-3 15-2 26 10 20-3 31 11-68 17-138-1Z" fill="#eaf7f9"/>
      <path d="M44 181q14-3 28-2m49 4q16 0 24-2" stroke="#9cd1df" stroke-width="2" fill="none" stroke-linecap="round"/>
    </g>
    <g class="wx-gusts" fill="none" stroke="#e0f6f1" stroke-width="2" stroke-linecap="round" opacity=".7">
      <path d="M24 50h32q7 0 7-5t-7-5m57 32h40q9 0 9-5t-7-4M7 118h36m111 4h27"/>
    </g>
    <g class="wx-storm">
      <circle cx="151" cy="76" r="34" fill="#ffdfa0" class="wx-flash"/>
      <path d="m151 57-10 18h10l-6 17 18-21h-11l7-14Z" fill="#ebcc91" class="wx-bolt"/>
    </g>
    <g class="wx-fog-back" fill="none" stroke="#ecf7f2" stroke-width="13" stroke-linecap="round" opacity=".48">
      <path d="M-45 63q28-13 58 0t56 0 61 2 62 1 62-2"/>
      <path d="M-45 110q31-13 61 0t56 0 58 1 62-2 62 0"/>
    </g>
""" + weather_particles(
    [(16, 55), (23, 118), (39, 84), (54, 127), (67, 87), (94, 43), (107, 67), (133, 87),
     (147, 112), (161, 98), (173, 135), (184, 70)],
    '<path d="m0 0-4 8"/>', "wx-rain",
) + weather_particles(
    [(11, 144), (28, 67), (35, 155), (49, 104), (77, 121), (92, 83), (118, 72),
     (143, 49), (156, 80), (166, 112), (177, 82), (192, 106)],
    '<path d="m0 0-5 11"/>', "wx-downpour",
) + weather_particles(
    [(30, 65), (35, 119), (51, 96), (69, 53), (87, 47), (104, 73), (123, 51),
     (139, 94), (154, 123), (169, 82), (180, 110)],
    '<path d="M0-4v8m-3.5-6 7 4m-7 0 7-4"/>', "wx-flakes",
) + weather_particles(
    [(32, 132), (48, 78), (71, 107), (137, 64), (153, 101), (168, 126), (184, 84)],
    '<circle r="2.6"/>', "wx-ice",
) + weather_particles(
    [(38, 67), (83, 36), (138, 59), (177, 95), (51, 127), (149, 139), (118, 26)],
    '<path d="M0 1q8-11 17-3-7 9-17 3Z"/><path d="m-2 3 13-4" stroke="#4d6b49" fill="none"/>',
    "wx-leaves",
) + "</svg>"

WEATHER_SCENE_FOREGROUND = """<svg class="wx-fog-front" viewBox="0 0 200 200" aria-hidden="true">
    <path d="M-42 150q33 12 60 0t64 1 59 0 58 0 45-3" stroke="#ecf7f2" stroke-width="15"
          fill="none" stroke-linecap="round" opacity=".38"/>
</svg>"""

WEATHER_MASCOT_ACCESSORIES = """<g class="wx-hat" stroke="#77495f" stroke-width="1.5" stroke-linejoin="round">
    <circle cx="48" cy="13" r="5" fill="#f3b4ba"/>
    <path d="M29 36q1-19 19-20 17 0 20 19Z" fill="#d783a2"/>
    <path d="M43 32q0-9 5-16m7 17q0-9-4-16" fill="none" stroke="#f3b4ba"/>
    <path d="M27 33q21-4 43-1l-1 7q-20-2-41 2Z" fill="#f3b4ba"/>
</g>
<g class="wx-hot">
    <path d="M70 46q7 8 4 11-2 3-6 1-3-2 2-12Z" fill="#b5ecf5" stroke="#327c94" stroke-width="1"/>
    <g transform="translate(-68 4) rotate(-13 78 79)">
      <path d="M79 78v13" stroke="#b37c4a" stroke-width="3" stroke-linecap="round"/>
      <path d="M73 74v-8a6 6 0 0 1 12 0v8q0 4-3 4h-6q-3 0-3-4Z" fill="#f5a078" stroke="#ac5c50" stroke-width="1.25"/>
      <path d="M77 67v6" stroke="#ffdab6" stroke-width="1.5" stroke-linecap="round"/>
    </g>
</g>"""

WEATHER_MASCOT = (
    MASCOT_ANIM
    .replace(MASCOT_VIEWBOX, '"0 0 96 96"')
    .replace('${mood} ${accessories} ${reaction}', 'wx-mascot')
    .replace(' style=${bulbStyle}', '')
    .replace('class="umbrella"', 'class="wx-umbrella"')
    .replace('<g class="antenne-stab">', '<g class="wx-antenna"><g class="antenne-stab">')
    .replace('<g class="waves"', '</g><g class="waves"')
    .replace('<g class="popcorn">', WEATHER_MASCOT_ACCESSORIES + '<g class="popcorn">')
)

WEATHER_SCENE_MARKUP = WEATHER_SCENE_SKY + WEATHER_MASCOT + WEATHER_SCENE_FOREGROUND
WEATHER_SCENE_JS = (
    "const renderWeatherScene = this.homiRenderWeatherScene ??= (condition, temperatureC) => {"
    "const known = " + json.dumps(WEATHER_SCENE_STATES) + ";"
    "const aliases = {'windy-variant': 'windy', 'exceptional': 'lightning-rainy'};"
    "const state = aliases[condition] ?? condition;"
    "const thermal = temperatureC < 3 ? ' cold' : temperatureC > 25 ? ' hot' : '';"
    "return html`<div class=${'weather-scene ' + (known.includes(state) ? state : '') + thermal}>"
    + WEATHER_SCENE_MARKUP + "</div>`;};"
)

WEATHER_SCENE_CSS = """
.weather-scene {
    --wx-top: #b7dcdf; --wx-bottom: #e3f2e7; --wx-far: #a3cec6; --wx-near: #8abbb4;
    --wx-cloud: #f0f8f2; --wx-cloud-back: #d7edeb; --wx-rain-speed: 1.5s;
    position: relative; isolation: isolate; overflow: hidden; border-radius: 50%;
    width: 100%; aspect-ratio: 1; background: linear-gradient(160deg, var(--wx-top), var(--wx-bottom));
    box-shadow: inset 0 0 0 1px #daf5ef55;
}
.weather-scene.sunny { --wx-top: #8ecbd9; --wx-bottom: #f9e9a8; --wx-far: #a7cfab; --wx-near: #8abf9e; }
.weather-scene.clear-night { --wx-top: #182b55; --wx-bottom: #3a647e; --wx-far: #2a536d; --wx-near: #25465e; }
.weather-scene.partlycloudy { --wx-top: #90bfce; --wx-bottom: #e0eee0; }
.weather-scene.cloudy { --wx-top: #668e9f; --wx-bottom: #b9d1cc; --wx-cloud: #d4e4e6; --wx-cloud-back: #a4bec4; }
.weather-scene:is(.rainy, .pouring, .lightning, .lightning-rainy, .hail) {
    --wx-top: #496d8b; --wx-bottom: #9cc1c6; --wx-far: #7aa4ae; --wx-near: #688f9d;
    --wx-cloud: #a6c1cc; --wx-cloud-back: #789aaf;
}
.weather-scene:is(.pouring, .lightning, .lightning-rainy, .hail) {
    --wx-top: #34516e; --wx-bottom: #80a9b5; --wx-rain-speed: .8s;
}
.weather-scene:is(.snowy, .snowy-rainy) {
    --wx-top: #739cbd; --wx-bottom: #d5edf1; --wx-far: #b2d8e4; --wx-near: #c0e0e9;
}
.weather-scene.windy { --wx-top: #7db8b7; --wx-bottom: #c4dfb1; --wx-far: #9ac3a0; --wx-near: #7ca889; }
.weather-scene.fog { --wx-top: #82a6a8; --wx-bottom: #d9e7de; --wx-far: #a9c7bc; --wx-near: #aec8bd; }
.weather-scene .wx-sky, .weather-scene .wx-fog-front { position: absolute; inset: 0; width: 100%; height: 100%; }
.weather-scene .wx-mascot { position: absolute; inset: 36% 21% auto; width: 58%; }
/* Auch beim Zusammenzucken bleibt das Schalende im Kreis. */
.weather-scene.cold:is(.rainy, .pouring, .lightning, .lightning-rainy, .hail) .wx-mascot { top: 34%; }
.weather-scene :is(.wx-sun, .wx-night, .wx-clouds, .wx-cloud-third, .wx-puddle, .wx-snowbank,
    .wx-gusts, .wx-storm, .wx-fog-back, .wx-fog-front, .wx-rain, .wx-downpour, .wx-flakes, .wx-ice,
    .wx-leaves, .wx-umbrella, .wx-hat, .wx-hot) { display: none; }
.weather-scene:is(.rainy, .pouring, .lightning, .lightning-rainy, .hail) :is(.wx-antenna, .waves) { display: none; }
.weather-scene.sunny .wx-sun, .weather-scene.partlycloudy .wx-sun,
.weather-scene.clear-night .wx-night,
.weather-scene:is(.partlycloudy, .cloudy, .rainy, .pouring, .snowy, .snowy-rainy, .lightning, .lightning-rainy, .hail) .wx-clouds,
.weather-scene:is(.cloudy, .pouring, .lightning, .lightning-rainy, .hail) .wx-cloud-third,
.weather-scene:is(.rainy, .pouring, .lightning, .lightning-rainy, .hail) :is(.wx-rain, .wx-puddle, .wx-umbrella),
.weather-scene.snowy-rainy .wx-rain, .weather-scene:is(.pouring, .lightning-rainy) .wx-downpour,
.weather-scene:is(.snowy, .snowy-rainy) :is(.wx-flakes, .wx-hat, .wx-snowbank),
.weather-scene.windy :is(.wx-leaves, .wx-gusts), .weather-scene.hail .wx-ice,
.weather-scene:is(.lightning, .lightning-rainy, .hail) .wx-storm,
.weather-scene.fog :is(.wx-fog-back, .wx-fog-front), .weather-scene.hot .wx-hot { display: inline; }
.weather-scene.partlycloudy .wx-sun { opacity: .8; }
.weather-scene:is(.sunny, .partlycloudy) .wx-rays { transform-origin: 127px 49px; animation: wx-spin 22s linear infinite; }
.weather-scene.clear-night .wx-star { animation: wx-twinkle 4s ease-in-out infinite alternate; }
.weather-scene .wx-star:nth-child(3n) { animation-delay: -1.6s; }
.weather-scene .wx-star:nth-child(3n+1) { animation-delay: -3.1s; }
.weather-scene .wx-cloud-back, .weather-scene .wx-cloud-third { fill: var(--wx-cloud-back); }
.weather-scene .wx-cloud-front { fill: var(--wx-cloud); --wx-cloud-duration: 11s; --wx-cloud-delay: -4s; }
.weather-scene:is(.partlycloudy, .cloudy, .rainy, .pouring, .snowy, .snowy-rainy, .lightning, .lightning-rainy, .hail)
    :is(.wx-cloud-back, .wx-cloud-front) {
    animation: wx-cloud var(--wx-cloud-duration, 14s) ease-in-out var(--wx-cloud-delay, 0s) infinite alternate;
}
.weather-scene:is(.cloudy, .pouring, .lightning, .lightning-rainy, .hail) .wx-cloud-third {
    animation: wx-cloud 17s ease-in-out -2s infinite alternate-reverse;
}
.weather-scene :is(.wx-rain, .wx-downpour) { stroke: #c8eff5; stroke-width: 1.9; stroke-linecap: round; opacity: .8; }
.weather-scene:is(.rainy, .pouring, .snowy-rainy, .lightning, .lightning-rainy, .hail) .wx-rain > g > g,
.weather-scene:is(.pouring, .lightning-rainy) .wx-downpour > g > g {
    animation: wx-fall var(--wx-rain-speed) linear var(--phase) infinite;
}
.weather-scene:is(.rainy, .pouring, .lightning, .lightning-rainy, .hail) .wx-ripple {
    transform-box: fill-box; transform-origin: center; animation: wx-ripple 2s ease-out infinite;
}
.weather-scene .wx-ripple:last-child { animation-delay: -1s; }
.weather-scene .wx-flakes { fill: none; stroke: #f2fdff; stroke-width: 1.5; stroke-linecap: round; }
.weather-scene:is(.snowy, .snowy-rainy) .wx-flakes > g > g { animation: wx-snow 4.2s ease-in-out calc(var(--phase) * 2.4) infinite; }
.weather-scene .wx-ice { fill: #def6fa; }
.weather-scene.hail .wx-ice > g > g { animation: wx-fall .95s linear var(--phase) infinite; }
.weather-scene .wx-leaves { fill: #e5b16b; }
.weather-scene .wx-leaves > g:nth-child(2n) { fill: #adc46e; }
.weather-scene.windy .wx-leaves > g > g { animation: wx-leaf 1.9s linear calc(var(--phase) * 1.8) infinite; }
.weather-scene.fog :is(.wx-fog-back, .wx-fog-front) path { animation: wx-cloud 9s ease-in-out -1s infinite alternate; }
.weather-scene.fog .wx-fog-front path { animation-direction: alternate-reverse; }
.weather-scene:is(.lightning, .lightning-rainy, .hail) .wx-flash { opacity: .06; animation: wx-flash 6s ease-in-out infinite; }
.weather-scene:is(.lightning, .lightning-rainy, .hail) .wx-bolt { opacity: .62; animation: wx-bolt 6s ease-in-out infinite; }
.weather-scene .homi .waves { opacity: .3; }
.weather-scene.sunny .homi .glasses, .weather-scene:is(.cold, .snowy, .snowy-rainy) .homi .scarf { opacity: 1; }
.weather-scene.sunny .homi .body { animation: wx-bob 3s ease-in-out infinite; }
.weather-scene.clear-night .homi .body { animation: h-atmen 6s ease-in-out infinite; }
.weather-scene.clear-night .homi .eyes { transform: scaleY(.42); }
.weather-scene:is(.partlycloudy, .cloudy) .homi .pupils { transform: translate(-2px, -1.5px); animation: wx-look 9s ease-in-out infinite; }
.weather-scene.pouring .homi :is(.brows, .mouth-flat) { opacity: 1; }
.weather-scene.pouring .homi .mouth-smile { opacity: 0; }
.weather-scene:is(.snowy, .snowy-rainy) .homi .face-default { opacity: 0; }
.weather-scene:is(.snowy, .snowy-rainy) .homi .face-delight { opacity: 1; }
.weather-scene:is(.snowy, .snowy-rainy) .homi .body { animation: wx-bob 3.8s ease-in-out infinite; }
.weather-scene.windy .homi .body { transform: rotate(-12deg) translateX(-2px); }
.weather-scene.windy .homi .wx-antenna {
    transform-box: view-box; transform-origin: 48px 16px; animation: wx-antenna .65s ease-in-out infinite;
}
.weather-scene.fog .homi .eyes { animation: h-blinzeln 3.8s infinite; }
.weather-scene:is(.lightning, .lightning-rainy, .hail) .homi .body { animation: wx-flinch 6s ease-in-out infinite; }
.weather-scene:is(.lightning, .lightning-rainy, .hail) .homi .mouth-smile { opacity: 0; }
.weather-scene:is(.lightning, .lightning-rainy, .hail) .homi .mouth-o { opacity: 1; }
@keyframes wx-spin { to { transform: rotate(360deg); } }
@keyframes wx-twinkle { from { opacity: .35; } to { opacity: 1; } }
@keyframes wx-cloud { from { transform: translateX(-10px); } to { transform: translateX(11px); } }
@keyframes wx-fall {
    from { transform: translate(26px, -140px); }
    to { transform: translate(-29px, 140px); }
}
@keyframes wx-snow {
    0% { transform: translate(7px, -125px); }
    50% { transform: translate(-10px, 0); }
    100% { transform: translate(13px, 125px); }
}
@keyframes wx-ripple {
    from { transform: scale(.3); opacity: .85; }
    to { transform: scale(1.25); opacity: 0; }
}
@keyframes wx-leaf {
    from { transform: translate(-200px, 13px) rotate(25deg); }
    to { transform: translate(200px, -18px) rotate(-35deg); }
}
@keyframes wx-bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-2px) rotate(1.3deg); } }
@keyframes wx-look {
    0%, 100% { transform: translate(-2px, -1.5px); }
    50% { transform: translate(2px, -1.5px); }
}
@keyframes wx-antenna { 0%, 100% { transform: rotate(-24deg); } 50% { transform: rotate(29deg); } }
@keyframes wx-flash { 0%, 12%, 100% { opacity: .06; } 4% { opacity: .24; } }
@keyframes wx-bolt { 0%, 12%, 100% { opacity: .48; } 4% { opacity: .86; } }
@keyframes wx-flinch {
    0%, 13%, 100% { transform: translate(0); }
    4% { transform: translate(2px, 1px) rotate(3deg); }
    8% { transform: translate(-1px, -1px) rotate(-1deg); }
}
.weather-scene.static * { animation: none !important; }
@media (prefers-reduced-motion: reduce) {
    .weather-scene * { animation: none !important; }
}
"""


def write_weather_scene_preview(path, assistent):
    markup = mit_name(WEATHER_SCENE_MARKUP, assistent)
    examples = []
    for state in WEATHER_SCENE_STATES:
        temperature = {"sunny": 27, "clear-night": 1, "snowy": -3, "snowy-rainy": 2}.get(state, 12)
        thermal = " cold" if temperature < 3 else " hot" if temperature > 25 else ""
        scene = f"weather-scene {state}{thermal}"
        examples.append(
            f'<section><h2>{WEATHER_LABELS[state]} <small>{temperature} °C</small></h2><div class="pair">'
            f'<figure><div class="{scene} static">{markup}</div><figcaption>Statisch</figcaption></figure>'
            f'<figure><div class="{scene}">{markup}</div><figcaption>Animiert</figcaption></figure>'
            '</div></section>'
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        """<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>""" + escape(assistent) + """ · Wetterszenen</title>
<style>
:root { color-scheme: dark; background: #101e28; color: #e4f3f2; font: 16px system-ui, sans-serif; --o-accent: #65cfcb; }
body { max-width: 1450px; margin: auto; padding: 28px clamp(14px, 3vw, 40px); }
h1 { margin: 0 0 24px; font-size: clamp(24px, 4vw, 36px); }
main { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr)); gap: 16px; }
section { min-width: 0; padding: 16px; border: 1px solid #33515b; border-radius: 18px; background: #182d38; }
h2 { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 8px; margin: 0 0 12px; font-size: 16px; }
h2 small, figcaption { color: #acd0d1; font-size: 13px; font-weight: 400; }
.pair { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
figure { display: grid; gap: 8px; margin: 0; text-align: center; }
""" + ANIM_CSS + WEATHER_SCENE_CSS + """
</style>
</head>
<body>
<h1>""" + escape(assistent) + """ in allen Wetterlagen</h1>
<main>
""" + "\n".join(examples) + """
</main>
</body>
</html>
""",
        encoding="utf-8",
    )


# ---------------------------------------------------------------- Gerätefenster
DEVICE_OFFLINE_JS = "const offline = !entity || ['unknown','unavailable'].includes(entity.state);"
MEDIA_SWITCH_JS = DEVICE_OFFLINE_JS + """
const features = entity?.attributes?.supported_features ?? 0;
const power = Boolean(features & 384); // TURN_ON (128) und TURN_OFF (256)
const playing = entity?.state === 'playing';
const on = !offline && (power ? !['off','standby'].includes(entity.state) : playing);
const required = power ? (on ? 256 : 128) : (playing ? 1 : 16384); // TURN_OFF / TURN_ON oder PAUSE / PLAY
const enabled = !offline && Boolean(features & required);
const service = power ? (on ? 'media_player.turn_off' : 'media_player.turn_on') : 'media_player.media_play_pause';
"""


def media_switch_action(entity):
    action = service_action(entity, "[[[ " + MEDIA_SWITCH_JS + "return service; ]]]")
    action["action"] = "[[[ " + MEDIA_SWITCH_JS + "return enabled ? 'perform-action' : 'none'; ]]]"
    return action


def device_switch(dev, *, label_prefix=""):
    entity = dev["e"]
    media = dev["kind"] in ("media", "tv")
    if media:
        code = MEDIA_SWITCH_JS
        label = "(power ? (on ? 'An' : 'Aus') : (on ? 'Wiedergabe läuft' : 'Wiedergabe'))"
        action = media_switch_action(entity)
    else:
        code = DEVICE_OFFLINE_JS + "const on = entity?.state === 'on'; const enabled = !offline;"
        label = "(on ? 'An' : 'Aus')"
        action = {"action": "[[[ " + DEVICE_OFFLINE_JS + "return offline ? 'none' : 'toggle'; ]]]"}
    return {
        "type": "custom:button-card", "entity": entity, "tap_action": action,
        "name": "[[[ " + code + "return " + json.dumps(label_prefix) + " + (offline ? 'Offline' : " + label + "); ]]]",
        "icon": "[[[ " + code + "return on ? 'mdi:toggle-switch' : 'mdi:toggle-switch-off-outline'; ]]]",
        "styles": {
            "card": [{"min-height": "54px"}, {"padding": "6px 12px 6px 16px"}, {"border-radius": "18px"},
                     {"background": "var(--o-soft)"}, {"border": "0"}, {"box-shadow": "none"}, {"color": "var(--o-text)"},
                     {"opacity": "[[[ " + code + "return enabled ? 1 : 0.6; ]]]"}],
            "grid": [{"grid-template-areas": "'n i'"}, {"grid-template-columns": "minmax(0, 1fr) 52px"}],
            "name": [{"justify-self": "start"}, {"font": "500 15px/1.2 var(--o-font)"}],
            "icon": [{"width": "48px"}, {"color": "[[[ " + code + "return on ? 'var(--o-accent)' : 'var(--o-muted)'; ]]]"}],
        },
    }


SLIDER_DISPLAY = {
    "light-brightness": ("mdi:brightness-6", "brightness", 100 / 255, "%"),
    "light-color-temp": ("mdi:thermometer", "color_temp_kelvin", 1, "K"),
    "media-player-volume-slider": ("mdi:volume-high", "volume_level", 100, "%"),
    "fan-speed": ("mdi:fan", "percentage", 1, "%"),
    "target-humidity": ("mdi:water-percent", "humidity", 1, "%"),
}


def slider_heading(entity, name, feature):
    icon, attribute, scale, unit = SLIDER_DISPLAY[feature]
    label = "[[[ " + DEVICE_OFFLINE_JS + """
if (offline) return '';
if (['off', 'standby'].includes(entity.state)) return 'aus';
const value = entity.attributes?.[%s];
return Number.isFinite(value) ? Math.round(value * %s) + %s : '';
]]]""" % (json.dumps(attribute), scale, json.dumps(" " + unit))
    return {
        "type": "custom:button-card", "template": "orbit_layout", "entity": entity,
        "name": name, "icon": icon, "label": label, "show_name": True, "show_icon": True, "show_label": True,
        "styles": {
            "card": [{"height": "auto"}, {"color": "var(--o-text)"}],
            "grid": [{"grid-template-areas": "'i n l'"}, {"grid-template-columns": "20px minmax(0, 1fr) max-content"},
                     {"grid-template-rows": "auto"}, {"column-gap": "8px"}, {"height": "auto"}],
            "img_cell": [{"width": "20px"}, {"height": "20px"}, {"align-self": "center"}],
            "icon": [{"width": "20px"}, {"color": "var(--o-accent)"}],
            "name": [{"justify-self": "start"}, {"align-self": "center"}, {"text-align": "left"},
                     {"white-space": "normal"}, {"overflow-wrap": "anywhere"}, {"font": "600 15px/1.2 var(--o-font)"}],
            "label": [{"justify-self": "end"}, {"align-self": "center"}, {"font": "500 14px/1.2 var(--o-font)"},
                      {"color": "var(--o-muted)"}, {"font-variant-numeric": "tabular-nums"}],
        },
    }


def device_tile(entity, name, feature):
    height = 48 if feature == "light-color-temp" else 56
    slider = {"type": feature}
    if feature == "media-player-volume-slider":
        slider["show_mute_button"] = False
    # Farbtemperatur behält den nativen Verlauf der Spur.
    track_style = ":host ha-control-slider { --control-slider-inset-shadow: inset 0 0 0 1px var(--o-line); }"
    if feature != "light-color-temp":
        track_style += """
        :host ha-control-slider {
          --control-slider-background: var(--o-soft);
          --control-slider-background-opacity: 1;
        }
        """
    tile = {
        "type": "tile", "entity": entity, "name": name, "hide_state": True, "color": "var(--o-accent)",
        "show_entity_picture": False, "features_position": "bottom",
        "tap_action": {"action": "none"}, "icon_tap_action": {"action": "none"},
        "features": [slider],
        "card_mod": {"style": {
            ".": """
            :host { display: block; width: 100%%; min-width: 0; }
            ha-card {
              width: 100%%;
              --ha-card-background: transparent;
              --ha-card-border-width: 0px;
              --ha-card-box-shadow: none;
              --ha-card-features-border-radius: 999px;
              --primary-text-color: var(--o-text);
              --secondary-text-color: var(--o-muted);
              --clear-background-color: var(--o-bg);
              font-family: var(--o-font);
            }
            /* Die Slots liegen im Tile-Shadow-Root und lassen sich ohne weiteren Einstieg ausblenden. */
            ha-tile-container { --row-height: 0px; }
            ha-tile-container > ha-tile-icon[slot="icon"],
            ha-tile-container > ha-tile-info[slot="info"] { display: none !important; }
            ha-card hui-card-features {
              padding: 0;
              --feature-color: var(--o-accent);
              --feature-height: %dpx;
            }
            """ % height,
            "ha-tile-container $": ".row > .content { display: none !important; }",
            "hui-card-features $": {"hui-card-feature $": {f"hui-{feature}-card-feature $": track_style}},
        }},
    }
    # Der native Stack erzeugt den hui-card-Container für card-mod.
    slider_stack = {"type": "vertical-stack", "cards": [tile]}
    control = stack([slider_heading(entity, name, feature), slider_stack], gap=8)
    control["custom_fields"]["c0"]["do_not_eval"] = True
    control["styles"]["custom_fields"] = {"c1": FULL_WIDTH_FIELD + NATIVE_CARD_STYLES + [{"min-height": f"{height}px"}]}
    return control


def device_button(entity, name, icon, service, *, primary=False):
    return {
        "type": "custom:button-card", "entity": entity, "name": name, "icon": icon, "show_icon": icon is not None,
        "tap_action": service_action(entity, service),
        "styles": {
            "card": [{"min-height": "66px"}, {"padding": "9px 5px"}, {"border-radius": "16px"}, {"box-shadow": "none"},
                     {"border": "1px solid " + ("var(--o-accent)" if primary else "var(--o-line)")},
                     {"background": "var(--o-accent)" if primary else "transparent"},
                     {"color": "#03161a" if primary else "var(--o-text)"}],
            "grid": [{"grid-template-areas": "'i' 'n'"}, {"grid-template-rows": "24px auto"}, {"row-gap": "4px"}],
            "icon": [{"width": "24px"}, {"color": "inherit"}],
            "name": [{"white-space": "normal"}, {"font": ("700" if primary else "500") + " 14px/1.15 var(--o-font)"}],
        },
    }


def device_control_row(fields, *, entity=None, compact=False, gap=8):
    """Die Felder sind eine Karten-Gruppe oder ein JS-Template für eine dynamische Gruppe."""
    row = {
        "type": "custom:button-card", "template": "orbit_layout", "custom_fields": fields,
        "styles": {"card": [{"height": "auto"}],
                   "grid": [{"display": "flex"}, {"flex-wrap": "wrap"}, {"gap": "%dpx" % gap}, {"height": "auto"}]},
        "extra_styles": LAYOUT_STYLES + (
            "#container > div { flex: %s; max-width: 100%%; }\n" % ("0 0 auto" if compact else "1 1 88px")
            + "#container > #heading { flex: 0 0 100%; text-align: left; color: var(--o-muted); font: 500 14px/1.3 var(--o-font); }"
        ),
    }
    if entity:
        row["entity"] = entity
    return row


def device_button_row(entity, commands, domain):
    fields = {"b%d" % i: {"card": device_button(entity, name, icon, domain + "." + service, primary=primary),
                          "do_not_eval": True}
              for i, (name, icon, service, primary) in enumerate(commands)}
    return device_control_row(fields)


def device_chips(entity, label, list_attribute, state_attribute, service, labels=None, limit=None, *, allowed_only=False):
    button = {
        "type": "custom:button-card", "entity": entity, "show_icon": False,
        "tap_action": service_action(entity, service),
        "styles": {
            "card": [{"min-height": "40px"}, {"padding": "7px 13px"}, {"border-radius": "999px"},
                     {"border": "1px solid var(--o-line)"}, {"box-shadow": "none"}],
            "name": [{"white-space": "normal"}, {"font": "500 14px/1.2 var(--o-font)"}],
        },
    }
    if allowed_only:
        visible = "Object.keys(labels).filter(value => choices.includes(value))"
    else:
        choices = "choices.slice(0, %d)" % limit if limit else "choices"
        visible = choices + ".filter(value => typeof value === 'string' && value.length)"
    fields = "[[[\n" + """
const attr = entity?.attributes ?? {};
const choices = attr[%s];
if (!Array.isArray(choices) || !choices.length) return {};
const labels = %s;
const visible = %s;
if (!visible.length) return {};
const fields = {heading: %s};
for (const [index, value] of visible.entries()) {
    const config = %s;
    const label = Object.hasOwn(labels, value) ? labels[value] : value;
    // Button-Card rendert Namen als HTML und wertet eckige Template-Klammern aus.
    config.name = label.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('[', '&#91;');
    config.tap_action.data = {[%s]: '[[[ return ' + JSON.stringify(value) + '; ]]]'};
    const selected = attr[%s] === value;
    config.styles.card.push({background: selected ? 'var(--o-accent)' : 'var(--o-glass)'},
                            {color: selected ? '#08282d' : 'var(--o-text)'});
    fields['option' + index] = {card: config};
}
return fields;
""" % (json.dumps(list_attribute), json.dumps(labels or {}), visible,
       json.dumps(label), json.dumps(button), json.dumps(state_attribute), json.dumps(state_attribute)) + "]]]"
    return device_control_row(fields, entity=entity, compact=True)


LIGHT_COLORS = (
    ("Bernstein", "#ffb35c", 32, 64), ("Koralle", "#ff7a6b", 6, 58),
    ("Rosa", "#ff6fb5", 331, 56), ("Violett", "#a98bff", 256, 45),
    ("Blau", "#5c9dff", 216, 64), ("Türkis", "#5cc6cd", 184, 55),
    ("Mint", "#7fd3a4", 147, 40), ("Weiß", "#ffffff", 0, 0),
)


def light_color_controls(entity):
    fields = {"heading": "Farbe"}
    for i, (label, color, hue, saturation) in enumerate(LIGHT_COLORS):
        button = {
            "type": "custom:button-card", "entity": entity, "name": label, "tooltip": label,
            "show_icon": False,
            "tap_action": service_action(entity, "light.turn_on", {"hs_color": [hue, saturation]}),
            "styles": {
                "card": [{"width": "38px"}, {"height": "38px"}, {"padding": "0"}, {"border-radius": "50%"},
                         {"background": color}, {"box-shadow": "none"}, {"border": "[[[ "
                          "const hs = entity?.attributes?.hs_color;"
                          "const [h,s] = Array.isArray(hs) ? hs : [0,-100];"
                          "const delta = Math.abs(h - %d);"
                          "const selected = entity?.state === 'on' && Math.abs(s - %d) < 8 && (%d === 0 || Math.min(delta, 360 - delta) < 5);"
                          "return selected ? '2px solid var(--o-text)' : '1px solid var(--o-line)'; ]]]" % (hue, saturation, saturation)}],
                "name": [{"position": "absolute"}, {"width": "1px"}, {"height": "1px"}, {"clip-path": "inset(50%)"}],
            },
        }
        fields["color%d" % i] = {"card": button, "do_not_eval": True}
    return device_control_row(fields, compact=True)


def device_light_controls(entity, brightness_only):
    brightness = device_tile(entity, "Helligkeit", "light-brightness")
    if brightness_only:
        return brightness
    fields = "[[[\n" + """
const modes = entity?.attributes?.supported_color_modes;
const fields = {brightness: {card: %s}};
if (Array.isArray(modes)) {
    if (modes.includes('color_temp')) fields.temperature = {card: %s};
    if (modes.includes('hs') || modes.includes('xy')) fields.colors = {card: %s};
}
return fields;
""" % (json.dumps(brightness), json.dumps(device_tile(entity, "Lichtfarbe", "light-color-temp")),
       json.dumps(light_color_controls(entity))) + "]]]"
    return {
        "type": "custom:button-card", "entity": entity, "template": "orbit_layout", "custom_fields": fields,
        "styles": {"card": [{"height": "auto"}], "grid": [{"height": "auto"}, {"display": "flex"},
                   {"flex-direction": "column"}, {"gap": "16px"}],
                   "custom_fields": {key: FULL_WIDTH_FIELD for key in ("brightness", "temperature", "colors")}},
    }


DEVICE_STATUS_CSS = """
.device-status { display: flex; align-items: center; gap: 12px; padding: 12px 14px; text-align: left;
  border-radius: 18px; background: var(--o-soft); color: var(--o-text); font: 500 15px/1.3 var(--o-font); }
.device-status .cover { display: grid; place-items: center; flex: 0 0 50px; height: 50px; border-radius: 12px;
  background: linear-gradient(135deg, var(--o-accent), #7fd3a4); color: #0d2430; }
.device-status .state { display: block; color: var(--o-muted); font-size: 14px; }
.device-status .status-dot { flex: 0 0 9px; height: 9px; border-radius: 50%; background: var(--o-muted); }
.device-status .status-dot.cleaning, .device-status .status-dot.docked { background: var(--o-ok); }
"""


def device_status(entity, *, vacuum=False, battery_id=None):
    if vacuum:
        battery = ("states[" + json.dumps(battery_id) + "]?.state ?? " if battery_id else "")
        battery += "entity?.attributes?.battery_level ?? entity?.attributes?.battery"
        content = """
const battery = %s;
const level = typeof battery === 'number' || (typeof battery === 'string' && battery.trim()) ? Number(battery) : NaN;
const charge = Number.isFinite(level) && level >= 0 && level <= 100 ? ' · Akku ' + Math.round(level) + ' %%' : '';
const status = offline ? 'Offline' : (entity.state === 'docked' ? 'In der Station' : word(entity.entity_id));
return html`<div class="device-status"><i class=${'status-dot ' + (entity?.state ?? '')}></i><span>${status}${charge}</span></div>`;
""" % battery
    else:
        content = """
const attr = entity?.attributes ?? {};
const title = attr.media_title || attr.media_series_title || attr.app_name || attr.source;
const status = offline ? 'Offline' : word(entity.entity_id);
return html`<div class="device-status"><span class="cover" aria-hidden="true"><ha-icon icon="mdi:music-note"></ha-icon></span>
  <div>${title ? html`<b>${title}</b><span class="state">${status}</span>` : status}</div></div>`;
"""
    return {
        "type": "custom:button-card", "template": "orbit_layout", "entity": entity,
        "custom_fields": {"status": "[[[ " + PRINTER_STATE_JS + STATUS_JS + DEVICE_OFFLINE_JS + content + "]]]"},
        "styles": {"card": [{"height": "auto"}], "grid": [{"grid-template-areas": "'status'"}, {"height": "auto"}],
                   "custom_fields": {"status": [{"white-space": "normal"}]}},
        "extra_styles": LAYOUT_STYLES + DEVICE_STATUS_CSS,
    }


def printer_media(dev):
    camera = dev["parts"].get("kamera")
    cover = dev["parts"].get("titelbild")
    content = "[[[ " + PRINTER_STATE_JS + """
        const camera = %s;
        const cover = %s;
        const cameraOn = printAvailable(states[camera]);
        const coverOn = printAvailable(states[cover]);
        if (!cameraOn && !coverOn) return {media: html`<div class="print-placeholder">
            <ha-icon icon="mdi:video-off-outline" aria-hidden="true"></ha-icon><span>Keine Kamera</span></div>`};
        const card = {type: 'picture-entity', entity: cameraOn ? camera : cover, aspect_ratio: '16x9',
            show_name: false, show_state: false, tap_action: {action: 'none'}, hold_action: {action: 'none'}};
        if (cameraOn) Object.assign(card, {camera_image: camera, camera_view: 'live'});
        return {media: {card}};
    ]]]""" % (json.dumps(camera), json.dumps(cover))
    return {
        "type": "custom:button-card", "template": "orbit_layout", "triggers_update": [e for e in (camera, cover) if e],
        "custom_fields": content,
        "styles": {"card": [{"height": "auto"}],
                   "grid": [{"grid-template-areas": "'media'"}, {"height": "auto"}],
                   "custom_fields": {"media": FULL_WIDTH_FIELD}},
        "extra_styles": LAYOUT_STYLES + """
#media { overflow: hidden; border-radius: 18px; background: var(--o-soft);
    --ha-card-border-width: 0px; --ha-card-box-shadow: none; }
.print-placeholder { display: grid; place-content: center; justify-items: center; gap: 8px; aspect-ratio: 16 / 9;
    color: var(--o-muted); font: 500 15px/1.3 var(--o-font); }
""",
    }


def printer_job(dev):
    content = "[[[ " + PRINTER_STATE_JS + """
        const id = entity?.entity_id ?? variables.status_entity;
        const print = printer(id);
        const sensor = (suffix) => printEntity(id, suffix);
        const task = sensor('name_der_aufgabe');
        const remaining = sensor('verbleibende_zeit');
        const unit = remaining?.attributes?.unit_of_measurement;
        const value = printNumber(remaining);
        const factors = {ms: 1 / 60000, s: 1 / 60, h: 60, d: 1440, wk: 10080};
        // Bambu meldet Minuten nativ. HA kann die Dauer in einer gewählten Einheit ausgeben.
        const minutes = value === null || value < 0 ? null : value * (factors[unit] ?? 1);
        const rounded = Math.round(minutes);
        const duration = minutes === null ? '—' : `${rounded >= 60 ? Math.floor(rounded / 60) + ' h ' : ''}${rounded % 60} min`;
        let end = Date.parse(sensor('endzeit')?.state);
        if (!Number.isFinite(end) && print.status === 'running' && minutes > 0) {
            const updated = Date.parse(remaining?.last_updated);
            end = (Number.isFinite(updated) ? updated : Date.now()) + minutes * 60000;
        }
        const endLabel = print.active && end > Date.now() ? new Intl.DateTimeFormat('de-DE', {
            timeZone: hass.config?.time_zone, day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit',
        }).format(end) : '—';
        const format = (n) => n === null ? '—' : n.toLocaleString('de-DE', {maximumFractionDigits: 1});
        const temperature = (suffix) => {
            const reading = sensor(suffix);
            const value = printNumber(reading);
            if (value === null) return '—';
            const unit = reading.attributes?.unit_of_measurement;
            return format(unit === '°F' ? (value - 32) * 5 / 9 : unit === 'K' ? value - 273.15 : value);
        };
        const progress = printPercent(print.progress) || '—';
        return html`<section class="print-job">
            <div class="print-task"><span>Aufgabe</span><strong>${printAvailable(task) ? task.state : '—'}</strong></div>
            <div class="print-track" role="progressbar" aria-label="Druckfortschritt"
                 aria-valuenow=${print.progress ?? undefined} aria-valuetext=${print.progress === null ? 'Unbekannt' : progress}>
                <div class="print-fill" style=${`width:${print.progress ?? 0}%`}></div><b>${progress}</b>
            </div>
            <dl>
                <div><dt>Status</dt><dd>${printStatus[print.status]}</dd></div>
                <div><dt>Schicht</dt><dd>${format(printNumber(sensor('aktuelle_schicht')))} / ${format(printNumber(sensor('gesamtzahl_der_schichten')))}</dd></div>
                <div><dt>Restzeit</dt><dd>${duration}</dd></div>
                <div><dt>Voraussichtliches Ende</dt><dd>${endLabel}</dd></div>
                <div><dt>Düse</dt><dd>${temperature('temperatur_der_duse')} / ${temperature('zieltemperatur_der_duse')} °C</dd></div>
                <div><dt>Bett</dt><dd>${temperature('druckbetttemperatur')} / ${temperature('zieltemperatur_vom_druckbett')} °C</dd></div>
            </dl>
        </section>`;
    ]]]"""
    return {
        "type": "custom:button-card", "template": "orbit_layout", "entity": dev["e"], "triggers_update": "all",
        "variables": {"status_entity": dev["e"]}, "custom_fields": {"job": content},
        "styles": {"card": [{"height": "auto"}], "grid": [{"grid-template-areas": "'job'"}, {"height": "auto"}],
                   "custom_fields": {"job": FULL_WIDTH_FIELD + [{"white-space": "normal"}]}},
        "extra_styles": LAYOUT_STYLES + """
.print-job { display: grid; gap: 12px; text-align: left; color: var(--o-text); font: 500 15px/1.3 var(--o-font); }
.print-task { display: grid; gap: 2px; overflow-wrap: anywhere; }
.print-task span, .print-job dt { color: var(--o-muted); font-size: 14px; }
.print-task strong { font-weight: 600; }
.print-track { display: grid; place-items: center; position: relative; overflow: hidden; isolation: isolate;
    min-height: 36px; border-radius: 999px; background: var(--o-soft); border: 1px solid var(--o-line); }
.print-track b { padding: 2px 8px; border-radius: 999px; background: var(--o-bg); }
.print-fill { position: absolute; inset: 0 auto 0 0; z-index: -1; border-radius: inherit;
    background: var(--o-accent); transition: width .3s ease; }
.print-job dl { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 8px; margin: 0; }
.print-job dl div { padding: 7px 10px; border-radius: 12px; background: var(--o-soft); }
.print-job dd { margin: 2px 0 0; }
@media (prefers-reduced-motion: reduce) { .print-fill { transition: none; } }
""",
    }


def printer_buttons(dev):
    buttons = {}
    for key, name, icon in (("pause", "Pause", "mdi:pause"), ("resume", "Weiter", "mdi:play"),
                            ("stop", "Abbrechen", "mdi:stop")):
        if key not in dev["parts"]:
            continue
        card = device_button(dev["parts"][key], name, icon, "button.press")
        if key == "stop":
            card["tap_action"]["confirmation"] = {"text": "Druck auf %s abbrechen?" % dev["name"]}
        buttons[key] = {"card": card, "do_not_eval": True}
    return device_control_row(buttons) if buttons else None


def air_panel(dev, room_type):
    """Luftwerte und Pflegehinweise des Dyson."""
    content = "[[[ " + """
        const parts = %s;
        const st = (suffix) => states[parts[suffix]];
        const ok = (e) => e && !['unknown', 'unavailable', ''].includes(String(e.state).trim());
        const num = (suffix, digits = 0) => { const e = st(suffix); const v = Number(e?.state);
            return ok(e) && Number.isFinite(v) ? v.toLocaleString('de-DE', {maximumFractionDigits: digits}) : '—'; };
        const quality = {good: 'Gut', fair: 'Mittel', poor: 'Schlecht', very_poor: 'Sehr schlecht',
                         extremely_poor: 'Extrem schlecht', severe: 'Kritisch'}[st('luftqualitatskategorie')?.state] ?? '—';
        const humidity = Number(st('luftfeuchtigkeit')?.state);
        const sleepHint = !%s || !Number.isFinite(humidity) ? '' : humidity < 40 ? 'Zu trocken zum Schlafen'
            : humidity > 60 ? 'Zu feucht zum Schlafen' : 'Gut zum Schlafen';
        const hints = [];
        if (st('fehler_wasserstand')?.state === 'on') hints.push('Wassertank auffüllen');
        if (st('filterwechsel')?.state === 'on') hints.push(`Filter wechseln (${num('hepa_filter_lebensdauer')} %%)`);
        return html`<section class="air">
            <dl>
                <div><dt>Temperatur</dt><dd>${num('temperatur', 1)} °C</dd></div>
                <div><dt>Luftfeuchte</dt><dd>${num('luftfeuchtigkeit')} %%<small>${sleepHint}</small></dd></div>
                <div><dt>Luftqualität</dt><dd>${quality}</dd></div>
                <div><dt>Feinstaub PM2,5</dt><dd>${num('pm2_5')} µg/m³</dd></div>
            </dl>
            <div class="hints">${hints.map((hint) => html`<p class="hint"><ha-icon icon="mdi:alert-circle-outline"></ha-icon><span>${hint}</span></p>`)}</div>
        </section>`;
    ]]]""" % (json.dumps(dev["parts"]), json.dumps(room_type == "schlafzimmer"))
    return {
        "type": "custom:button-card", "template": "orbit_layout", "entity": dev["e"], "triggers_update": "all",
        "custom_fields": {"air": content},
        "styles": {"card": [{"height": "auto"}], "grid": [{"grid-template-areas": "'air'"}, {"height": "auto"}],
                   "custom_fields": {"air": FULL_WIDTH_FIELD + [{"white-space": "normal"}]}},
        "extra_styles": LAYOUT_STYLES + """
.air { display: grid; gap: 8px; text-align: left; color: var(--o-text); font: 500 15px/1.3 var(--o-font); }
.air dl { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin: 0; }
@container (max-width: 420px) { .air dl { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.air dl div { min-width: 0; padding: 7px 10px; border-radius: 14px; background: var(--o-soft); }
.air dt { color: var(--o-muted); font-size: 14px; }
.air dd { margin: 2px 0 0; font-size: 17px; font-weight: 600; overflow-wrap: anywhere; }
.air dd small { display: block; font-size: 14px; font-weight: 500; color: var(--o-muted); }
.air .hints { display: flex; flex-wrap: wrap; gap: 8px; }
.air .hints:empty { display: none; }
.air .hint { flex: 1 1 auto; display: flex; align-items: center; justify-content: flex-start; text-align: left; gap: 8px; margin: 0; padding: 6px 12px; font-size: 14px; border-radius: 14px;
    border: 1px solid #e3a650; color: var(--o-text); }
.air .hint ha-icon { flex: 0 0 auto; color: #e3a650; --mdc-icon-size: 20px; }
.air .hint span { flex: 1 1 auto; text-align: left; }
""",
    }


def half_row(cards, *, gap=8):
    """Karten zweispaltig nebeneinander."""
    row = device_control_row({"c%d" % i: {"card": card, "do_not_eval": True} for i, card in enumerate(cards)}, gap=gap)
    row["extra_styles"] = row["extra_styles"].replace("flex: 1 1 88px", "flex: 1 1 calc(50%% - %dpx)" % gap)
    return row


def device_panel(room, dev):
    entity, kind = dev["e"], dev["kind"]
    icon = dev.get("face") or dev["icon"]
    parts = dev["parts"]
    cards = [detail_head(dev["name"], room["name"], icon.replace("{C}", "var(--o-accent)"))]
    if kind == "printer":
        cards.extend([printer_media(dev), printer_job(dev)])
        if "druckraumbeleuchtung" in parts:
            light = {"e": parts["druckraumbeleuchtung"], "kind": "light"}
            cards.append(device_switch(light, label_prefix="Druckraumlicht · "))
        buttons = printer_buttons(dev)
        if buttons:
            cards.append(buttons)
        return detail_sheet(cards)
    if kind not in ("vacuum", "fan"):
        cards.append(device_switch(dev))
    if kind == "light":
        cards.append(device_light_controls(entity, brightness_only=room["typ"] == "schlafzimmer"))
    elif kind == "media":
        cards.extend([device_status(entity), device_tile(entity, "Lautstärke", "media-player-volume-slider"),
                      device_button_row(entity, [
                          ("Zurück", "mdi:skip-previous", "media_previous_track", False),
                          ("[[[ return entity?.state === 'playing' ? 'Pause' : 'Abspielen'; ]]]",
                           "[[[ return entity?.state === 'playing' ? 'mdi:pause' : 'mdi:play'; ]]]", "media_play_pause", True),
                          ("Weiter", "mdi:skip-next", "media_next_track", False),
                      ], "media_player")])
    elif kind == "tv":
        cards.extend([device_tile(entity, "Lautstärke", "media-player-volume-slider"),
                      device_chips(entity, "Quelle", "source_list", "source", "media_player.select_source", limit=5),
                      device_button_row(entity, [("Abspielen", "mdi:play", "media_play", False),
                                                 ("Pause", "mdi:pause", "media_pause", False)], "media_player")])
    elif kind == "fan" and not dev["dyson"]:
        cards.extend([device_switch(dev), device_tile(entity, "Stärke", "fan-speed")])
    elif kind == "fan":
        # Kompakt in zwei Spalten, damit die Seite bei 1280x800 ohne Scrollen passt.
        humidifier = parts.get("befeuchten")
        oscillate = device_switch(dev, label_prefix="Schwenken · ")
        oscillate["name"] = "[[[ return 'Schwenken · ' + (entity?.attributes?.oscillating ? 'An' : 'Aus'); ]]]"
        oscillate["icon"] = "[[[ return entity?.attributes?.oscillating ? 'mdi:toggle-switch' : 'mdi:toggle-switch-off-outline'; ]]]"
        oscillate["styles"]["icon"][1] = {"color": "[[[ return entity?.attributes?.oscillating ? 'var(--o-accent)' : 'var(--o-muted)'; ]]]"}
        oscillate["tap_action"] = service_action(entity, "fan.oscillate",
                                                 {"oscillating": "[[[ return !entity?.attributes?.oscillating; ]]]"})
        switches = [device_switch(dev, label_prefix=dev["name"] + " · ")]
        regler = [device_tile(entity, "Stärke", "fan-speed")]
        if humidifier:
            switches.append(device_switch({"e": humidifier, "kind": "switch"}, label_prefix="Befeuchten · "))
            regler.append(device_tile(humidifier, "Ziel-Luftfeuchte", "target-humidity"))
        if "nachtmodus" in parts:
            switches.append(device_switch({"e": parts["nachtmodus"], "kind": "switch"}, label_prefix="Nachtmodus · "))
        switches.append(oscillate)
        cards.extend([
            air_panel(dev, room["typ"]), half_row(regler, gap=16),
            half_row(switches),
            device_chips(entity, "Modus", "preset_modes", "preset_mode", "fan.set_preset_mode",
                         {"auto": "Automatisch", "manual": "Manuell"}),
        ])
    elif kind == "vacuum":
        cards.extend([device_status(entity, vacuum=True, battery_id=parts.get("batterie") or parts.get("battery")),
                      device_button_row(entity, [("Saugen", "mdi:play", "start", True),
                                                 ("Pause", "mdi:pause", "pause", False),
                                                 ("Zur Station", "mdi:home-outline", "return_to_base", False)], "vacuum"),
                      device_chips(entity, "Saugstärke", "fan_speed_list", "fan_speed", "vacuum.set_fan_speed",
                                   {"quiet": "Leise", "balanced": "Normal", "turbo": "Turbo", "max": "Max", "smart_mode": "Smart"},
                                   allowed_only=dev.get("auswahl", False)),
                      device_button_row(entity, [("Finden", "mdi:map-marker-outline", "locate", False),
                                                 ("Stopp", "mdi:stop", "stop", False)], "vacuum")])
    return detail_sheet(cards)


# ---------------------------------------------------------------- Ansichten
WECKZEIT = "input_datetime.homi_weckzeit"
WECKER_AKTIV = "input_boolean.homi_wecker_aktiv"
WECKER_WIEDERHOLEN = "input_select.homi_wecker_wiederholen"  # Issue 61: Einmal/Werktags/Täglich
TABLET_TIMER = "timer.homi_tablet_timer"  # Neu, braucht Freigabe.

TIME_FORMAT_JS = r"""
const twoDigits = (number) => String(number).padStart(2, '0');
const formatClock = (minutes) => `${twoDigits(Math.floor(minutes / 60))}:${twoDigits(minutes % 60)}`;
"""

ALARM_STATE_JS = TIME_FORMAT_JS + """
const timeEntity = '""" + WECKZEIT + """';
const activeEntity = '""" + WECKER_AKTIV + """';
const readMinutes = (state) => {
    const time = /^([01]\\d|2[0-3]):([0-5]\\d)(?::[0-5]\\d)?$/.exec(state ?? '');
    return time ? Number(time[1]) * 60 + Number(time[2]) : null;
};
const minutes = readMinutes(states[timeEntity]?.state);
const repeatEntity = '""" + WECKER_WIEDERHOLEN + """';
const alarm = states[activeEntity]?.state;
const repeat = states[repeatEntity]?.state;
const repeatSuffix = {Werktags: ' · werktags', 'Täglich': ' · täglich'}[repeat] ?? '';
const alarmStatus = alarm === 'off' ? 'kein Wecker' : alarm === 'on' && minutes !== null
    ? `Wecker um ${formatClock(minutes)}${repeatSuffix}` : 'Wecker nicht verfügbar';
"""

TIME_ACTION_JS = """
// Die inneren Buttons brauchen den nativen Klick, auch wenn button-card touchend verarbeitet.
const stopOuterAction = (event) => event.stopPropagation();
const queueAction = (event, action) => {
    stopOuterAction(event);
    this.homiTimeActions = (this.homiTimeActions ?? Promise.resolve()).then(action).catch(() => {
        // Home Assistant meldet Dienstfehler. Der nächste Tipper bleibt möglich.
    });
};
"""

ALARM_WHEEL_JS = """
function createAlarmWheel(panel, trigger, readPart, savePart) {
    const wheel = panel.querySelector('.homi-alarm-wheel');
    const part = trigger.dataset.alarmPart;
    const size = Number(wheel.getAttribute('aria-valuemax')) + 1;
    const middle = 2 * size;
    const rows = Array.from({length: 5 * size}, (_, index) => {
        const row = document.createElement('span');
        row.dataset.index = index;
        row.setAttribute('aria-hidden', 'true');
        row.textContent = twoDigits(index % size);
        return row;
    });
    wheel.replaceChildren(...rows);

    let index = 0;
    let changeEvent = null;
    let timeout;
    let touching = false;
    const rowHeight = () => rows[0].offsetHeight;
    const highlight = (next) => {
        rows[index].classList.remove('selected');
        index = next;
        rows[index].classList.add('selected');
        wheel.setAttribute('aria-valuenow', index % size);
        wheel.setAttribute('aria-valuetext', rows[index].textContent);
    };
    const center = (next) => {
        highlight(next);
        wheel.scrollTop = index * rowHeight();
    };
    const commit = () => {
        clearTimeout(timeout);
        const event = changeEvent;
        changeEvent = null;
        if (!event || !panel.isConnected) return;
        const value = index % size;
        // Beim Zurücksetzen bleibt dieselbe Folge im sichtbaren Ausschnitt.
        if (!panel.hidden && index !== middle + value) center(middle + value);
        savePart(event, part, value);
    };
    const postpone = () => {
        clearTimeout(timeout);
        if (changeEvent && !touching) timeout = setTimeout(commit, 400);
    };
    const choose = (next, event) => {
        center(next);
        changeEvent = event;
        postpone();
    };
    const readScroll = (event) => {
        const height = rowHeight();
        if (panel.hidden || !height) return;
        const next = Math.max(0, Math.min(rows.length - 1, Math.round(wheel.scrollTop / height)));
        if (next !== index) {
            highlight(next);
            changeEvent = event;
        }
        postpone();
    };
    const endTouch = () => {
        touching = false;
        postpone();
    };
    const close = (event) => {
        readScroll(event);
        panel.hidden = true;
        trigger.setAttribute('aria-expanded', 'false');
        if (touching) endTouch();
    };

    wheel.addEventListener('scroll', readScroll);
    wheel.addEventListener('touchstart', () => {
        touching = true;
        clearTimeout(timeout);
    }, {passive: true});
    wheel.addEventListener('touchend', endTouch, {passive: true});
    wheel.addEventListener('touchcancel', endTouch, {passive: true});
    wheel.addEventListener('click', (event) => {
        event.stopPropagation();
        if (event.target.dataset.index !== undefined) choose(Number(event.target.dataset.index), event);
    });
    wheel.addEventListener('keydown', (event) => {
        const steps = {ArrowUp: -1, ArrowDown: 1};
        const value = index % size;
        const next = event.key === 'Home' ? 0 : event.key === 'End' ? size - 1 : value + steps[event.key];
        if (!Number.isFinite(next)) return;
        event.preventDefault();
        event.stopPropagation();
        choose(middle + (next + size) % size, event);
    });
    panel.querySelector('button').addEventListener('click', (event) => {
        event.stopPropagation();
        close(event);
        commit();
        trigger.focus({preventScroll: true});
    });

    // Eine bestätigte Änderung darf nur ein ruhendes, unbenutztes Rad nachführen.
    new MutationObserver(() => {
        if (panel.hidden || touching || changeEvent) return;
        const value = readPart(part);
        if (value !== null && value !== index % size && wheel.scrollTop === index * rowHeight()) {
            center(middle + value);
        }
    }).observe(trigger, {attributes: true, attributeFilter: ['aria-label']});

    return {
        close,
        open(value) {
            if (panel.hidden) {
                panel.hidden = false;
                center(middle + (changeEvent ? index % size : value));
                trigger.setAttribute('aria-expanded', 'true');
            }
            wheel.focus({preventScroll: true});
        },
    };
}

function openAlarmWheel(event, readPart, savePart) {
    event.stopPropagation();
    const trigger = event.currentTarget;
    const value = readPart(trigger.dataset.alarmPart);
    if (value === null) return;
    for (const panel of trigger.closest('.homi-alarm').querySelectorAll('[data-alarm-picker]')) {
        if (panel.dataset.alarmPicker === trigger.dataset.alarmPart) {
            const picker = panel.homiAlarmWheel ??= createAlarmWheel(panel, trigger, readPart, savePart);
            picker.open(value);
        } else if (!panel.hidden) {
            panel.homiAlarmWheel.close(event);
        }
    }
}
"""

ALARM_CONTROLS_JS = ALARM_STATE_JS + TIME_ACTION_JS + ALARM_WHEEL_JS + """
this.homiAlarmHass = hass;
const currentHass = () => this.hass ?? this.homiAlarmHass;
const partValue = (minutes, part) => part === 'hour' ? Math.floor(minutes / 60) : minutes % 60;
const readPart = (part) => {
    const current = readMinutes(currentHass().states[timeEntity]?.state);
    return current === null ? null : partValue(current, part);
};
const savePart = (event, part, value) => queueAction(event, async () => {
    const connection = currentHass();
    const current = connection.states[timeEntity];
    const confirmed = readMinutes(current?.state);
    if (confirmed === null) return;
    // Schnelle Änderungen bauen auf dem letzten Auftrag auf, bis HA ihn per Kontext bestätigt.
    const edits = this.homiAlarmEdits ??= {seen: null, pending: []};
    if (edits.seen !== current) {
        const acknowledged = edits.pending.findIndex((edit) => edit.context === current.context?.id);
        edits.pending = acknowledged < 0 ? [] : edits.pending.slice(acknowledged + 1);
        edits.seen = current;
    }
    const previous = edits.pending.at(-1);
    const base = previous?.minutes ?? confirmed;
    const next = part === 'hour' ? value * 60 + partValue(base, 'minute') : partValue(base, 'hour') * 60 + value;
    const time = formatClock(next) + ':00';
    if (time === (previous?.time ?? current.state)) return;
    const response = await connection.callService('input_datetime', 'set_datetime', {entity_id: timeEntity, time});
    if (response?.context?.id) edits.pending.push({context: response.context.id, minutes: next, time});
});
const setAlarm = (event, enable) => queueAction(event, () => {
    const connection = currentHass();
    const active = connection.states[activeEntity]?.state;
    if (!['on', 'off'].includes(active) || (enable && readMinutes(connection.states[timeEntity]?.state) === null)) return;
    return connection.callService('input_boolean', enable ? 'turn_on' : 'turn_off', {entity_id: activeEntity});
});
const repeatOptions = ['Einmal', 'Werktags', 'Täglich'];
const canRepeat = repeatOptions.includes(repeat);
const setRepeat = (event, option) => queueAction(event, () => {
    const connection = currentHass();
    if (!repeatOptions.includes(connection.states[repeatEntity]?.state)) return;
    return connection.callService('input_select', 'select_option', {entity_id: repeatEntity, option});
});
const editTime = (event) => openAlarmWheel(event, readPart, savePart);
const digit = (part) => minutes === null ? '––' : twoDigits(partValue(minutes, part));
const canSwitch = ['on', 'off'].includes(alarm);
// Die gleiche Lit-Vorlage hält die DOM-Knoten des Rads bei HA-Aktualisierungen fest.
const renderAlarm = this.homiRenderAlarm ??= ({digit, alarmStatus, alarm, minutes, canSwitch, editTime, setAlarm,
    repeat, canRepeat, repeatOptions, setRepeat}) =>
    html`<div class="homi-time-controls homi-alarm" @touchstart=${stopOuterAction} @touchend=${stopOuterAction}
    @touchcancel=${stopOuterAction} @mousedown=${stopOuterAction}>
    <div class="homi-time-readout">
        <div class="homi-time-value homi-alarm-digits" role="group" aria-label="Weckzeit">
            <button type="button" data-alarm-part="hour" aria-label=${'Stunde ' + digit('hour')}
                aria-controls="alarm-hour-picker" aria-expanded="false" ?disabled=${minutes === null}
                @click=${editTime}>${digit('hour')}</button>
            <span aria-hidden="true">:</span>
            <button type="button" data-alarm-part="minute" aria-label=${'Minute ' + digit('minute')}
                aria-controls="alarm-minute-picker" aria-expanded="false" ?disabled=${minutes === null}
                @click=${editTime}>${digit('minute')}</button>
        </div>
        <p role="status">${alarmStatus}</p>
    </div>
    <div id="alarm-hour-picker" class="homi-alarm-picker" data-alarm-picker="hour" hidden>
        <div class="homi-alarm-wheel" tabindex="0" role="spinbutton" aria-label="Stunde" aria-valuemin="0" aria-valuemax="23"></div>
        <button type="button">Fertig</button>
    </div>
    <div id="alarm-minute-picker" class="homi-alarm-picker" data-alarm-picker="minute" hidden>
        <div class="homi-alarm-wheel" tabindex="0" role="spinbutton" aria-label="Minute" aria-valuemin="0" aria-valuemax="59"></div>
        <button type="button">Fertig</button>
    </div>
    <div class="homi-time-grid two" role="group" aria-label="Wecker An oder Aus">
        <button type="button" aria-pressed=${alarm === 'off'} ?disabled=${!canSwitch}
            @click=${(event) => setAlarm(event, false)}>Aus</button>
        <button type="button" aria-pressed=${alarm === 'on'} ?disabled=${!canSwitch || minutes === null}
            @click=${(event) => setAlarm(event, true)}>An</button>
    </div>
    ${canRepeat ? html`<div class="homi-time-group">
        <span id="alarm-repeat-label">Wiederholen</span>
        <div class="homi-time-grid three" role="group" aria-labelledby="alarm-repeat-label">
            ${repeatOptions.map((option) => html`<button type="button" aria-pressed=${repeat === option}
                @click=${(event) => setRepeat(event, option)}>${option}</button>`)}
        </div></div>` : ''}</div>`;
return renderAlarm({digit, alarmStatus, alarm, minutes, canSwitch, editTime, setAlarm,
    repeat, canRepeat, repeatOptions, setRepeat});
"""

TIMER_CONTROLS_JS = TIME_FORMAT_JS + TIME_ACTION_JS + """
const timerEntity = '""" + TABLET_TIMER + """';
const timer = states[timerEntity];
const available = ['idle', 'active', 'paused'].includes(timer?.state);
const canCancel = ['active', 'paused'].includes(timer?.state);
const presetDuration = String(timer?.attributes?.duration ?? '').split(':').reduce((total, part) => total * 60 + Number(part), 0);
let seconds = NaN;
if (timer?.state === 'active') {
    const end = Date.parse(timer.attributes?.finishes_at);
    if (Number.isFinite(end) && localStorage.getItem('homiTimerEnd') !== String(end)) localStorage.setItem('homiTimerEnd', String(end));
    seconds = Math.max(0, Math.ceil((end - Date.now()) / 1000));
} else if (timer?.state === 'paused') {
    const remaining = /^(\\d+):([0-5]\\d):([0-5]\\d)$/.exec(timer.attributes?.remaining ?? '');
    if (remaining) seconds = Number(remaining[1]) * 3600 + Number(remaining[2]) * 60 + Number(remaining[3]);
}
const rest = Number.isFinite(seconds) ? formatClock(seconds) : '––:––';
const status = !timer ? 'Timer-Helfer fehlt' : !available ? 'Timer nicht verfügbar' : timer.state === 'paused'
    ? 'Timer pausiert' : timer.state === 'idle' ? 'kein Timer' : seconds === 0 ? 'Timer abgelaufen' : 'Timer läuft';
const startTimer = (event, minutes) => queueAction(event, () => {
    if (!['idle', 'active', 'paused'].includes(states[timerEntity]?.state)) return;
    return hass.callService('timer', 'start', {entity_id: timerEntity, duration: `00:${twoDigits(minutes)}:00`});
});
const cancelTimer = (event) => queueAction(event, () => {
    if (!['active', 'paused'].includes(states[timerEntity]?.state)) return;
    localStorage.setItem('homiTimerEnd', '0');
    return hass.callService('timer', 'cancel', {entity_id: timerEntity});
});
return html`<div class="homi-time-controls" @touchstart=${stopOuterAction} @touchend=${stopOuterAction}
    @touchcancel=${stopOuterAction} @mousedown=${stopOuterAction}>
    <div class="homi-time-readout">
        <span>Restzeit</span>
        <div class="homi-time-value" role="timer" aria-label="Restzeit">${rest}</div>
        <p role="status">${status}</p>
    </div>
    <div class="homi-time-grid presets" role="group" aria-label="Timer-Schnellwahl">
        ${[1, 3, 5, 10, 15, 30].map((minutes) => html`<button type="button" ?disabled=${!available}
            ?data-current=${canCancel && presetDuration === minutes * 60}
            @click=${(event) => startTimer(event, minutes)}>${minutes} min</button>`)}
    </div>
    <button type="button" ?disabled=${!canCancel} @click=${cancelTimer}>Abbrechen</button></div>`;
"""

TIME_CONTROLS_CSS = """
.homi-time-controls { display: grid; gap: 14px; }
.homi-time-readout { text-align: center; padding: 2px 0 6px; }
.homi-time-value { color: var(--o-text); font: 600 clamp(54px, 12vw, 82px)/1 var(--o-font); font-variant-numeric: tabular-nums; }
.homi-time-readout p { margin: 6px 0 0; color: var(--o-accent); font: 700 20px/1.3 var(--o-font); }
.homi-time-readout > span, .homi-time-group > span {
    display: block; color: var(--o-muted); font: 500 14px/1.3 var(--o-font);
}
.homi-time-group > span { margin-bottom: 6px; text-align: left; }
.homi-time-grid { display: grid; gap: 8px; }
.homi-time-grid.two { grid-template-columns: repeat(2, minmax(64px, 1fr)); }
.homi-time-grid.minutes { grid-template-columns: repeat(4, minmax(64px, 1fr)); }
.homi-time-grid.presets, .homi-time-grid.three { grid-template-columns: repeat(3, minmax(64px, 1fr)); }
#controls button {
    min-width: 64px; min-height: 64px; width: 100%; box-sizing: border-box; padding: 6px;
    border: 1px solid var(--o-line); border-radius: 999px; background: var(--o-soft); color: var(--o-text);
    font: 700 19px/1.2 var(--o-font); cursor: pointer; touch-action: manipulation;
}
#controls button:is([aria-pressed='true'], [data-current], :active):not(:disabled) {
    background: var(--o-accent); border-color: var(--o-accent); color: var(--o-badge);
}
#controls button:active:not(:disabled) { box-shadow: inset 0 0 0 2px currentColor; }
#controls button:focus-visible { outline: 2px solid var(--o-accent); outline-offset: 2px; }
#controls button:disabled { color: var(--o-muted); cursor: default; }
@container (max-width: 350px) {
    .homi-time-grid.minutes { grid-template-columns: repeat(2, minmax(64px, 1fr)); }
}
"""


ALARM_WHEEL_CSS = """
.homi-alarm-digits { display: flex; justify-content: center; align-items: center; gap: 4px; }
#controls .homi-alarm-digits button { width: auto; min-width: 1.55em; padding: 2px 6px; font: inherit; }
#controls .homi-alarm-digits button[aria-expanded='true'] { border-color: var(--o-accent); }
.homi-alarm-picker { display: grid; gap: 8px; width: min(100%, 240px); margin-inline: auto; }
.homi-alarm-picker[hidden] { display: none; }
.homi-alarm-wheel {
    --row-height: 64px;
    box-sizing: border-box;
    height: calc(3 * var(--row-height)); padding-block: var(--row-height);
    overflow-y: auto; overscroll-behavior-y: contain; scroll-snap-type: y mandatory;
    scrollbar-width: none; touch-action: pan-y; user-select: none;
    border-radius: 16px; background: var(--o-soft); box-shadow: inset 0 0 0 1px var(--o-line);
}
.homi-alarm-wheel::-webkit-scrollbar { display: none; }
.homi-alarm-wheel:focus-visible { outline: 2px solid var(--o-accent); outline-offset: 2px; }
.homi-alarm-wheel > span {
    display: grid; place-items: center; height: var(--row-height); scroll-snap-align: center;
    color: var(--o-muted); font: 600 26px/1 var(--o-font); font-variant-numeric: tabular-nums; cursor: pointer;
}
.homi-alarm-wheel > .selected {
    border-radius: 999px; background: var(--o-accent); color: var(--o-badge); font-size: 32px;
}
"""


def time_controls(js, entities, *, countdown=False, extra_styles=""):
    card = {
        "type": "custom:button-card", "template": "orbit_layout", "triggers_update": entities,
        "styles": {"card": [{"height": "auto"}],
                   "grid": [{"grid-template-areas": "'controls'"}, {"grid-template-columns": "minmax(0, 1fr)"}],
                   "custom_fields": {"controls": FULL_WIDTH_FIELD + [{"pointer-events": "auto"}, {"white-space": "normal"}]}},
        "custom_fields": {"controls": "[[[ " + js + " ]]]"},
        "extra_styles": TIME_CONTROLS_CSS + extra_styles,
    }
    if countdown:
        card["update_timer"] = "1s"
    return card


def time_shortcuts():
    alarm_label = "[[[ const homiT2 = " + T2_JS + ";" + ALARM_STATE_JS + "return homiT2 ? alarmStatus : 'Wecker'; ]]]"

    def shortcut(path, label, icon):
        return {
            "type": "custom:button-card", "template": "orbit_action", "name": label, "disable_kbd": False,
            "tap_action": navigate(path),
            "custom_fields": {"ic": '<ha-icon icon="%s" aria-hidden="true"></ha-icon>' % icon},
            "styles": {"card": [{"height": "auto"}, {"min-height": "64px"}, {"min-width": "64px"}, {"padding": "4px"},
                                {"pointer-events": "auto"}],
                       "grid": [{"row-gap": "4px"}],
                       "name": [{"font": "600 %s/1.15 var(--o-font)" % font_size(16)}, {"white-space": "normal"},
                                {"overflow-wrap": "anywhere"}]},
            "extra_styles": "#ic { color: var(--o-accent); --mdc-icon-size: 22px; }"
                            "#card:focus-visible { outline: 2px solid var(--o-accent); outline-offset: 2px; }",
        }

    alarm = shortcut("wecker", alarm_label, "mdi:alarm")
    alarm["triggers_update"] = [WECKZEIT, WECKER_AKTIV, WECKER_WIEDERHOLEN]
    return alarm, shortcut("timer", "Timer", "mdi:timer-outline")


def time_view(assistent, name, path, icon, controls):
    heading = detail_head(name, "", '<ha-icon icon="%s" aria-hidden="true"></ha-icon>' % icon)
    heading["extra_styles"] += ".detail-head p:empty { display: none; }"
    sheet = detail_sheet([heading, controls])
    screen_card = detail_screen(assistent, "Übersicht", "homi", sheet)
    back = screen_card["custom_fields"]["back"]["card"]
    back["disable_kbd"] = False
    back["styles"] = {"card": [{"height": "64px"}, {"min-width": "64px"}, {"pointer-events": "auto"}]}
    return {"title": name, "path": path, "type": "panel", "subview": True,
            "back_path": "%s/homi" % BASE, "cards": [screen_card]}


def watched_entities(devices):
    # Offline-Kameras und Drucker sollen Homis allgemeine Problemstimmung nicht auslösen.
    return {d["e"]: d["name"] for d in devices if d["kind"] not in ("scene", "printer") and d.get("face") != F_CAM}


def aktiv_text(dev):
    # In „Gerade an“ fehlt bei reinen Positions- und Mengenangaben das Lampensymbol.
    name = dev["name"]
    if dev["kind"] == "light":
        if name.casefold() == "alle":
            return f"{name} Lampen"
        if name.casefold() in ("links", "mitte", "rechts"):
            return f"Lampe {name}"
    return name


def overview_view(assistent, rooms, favoriten, drucker, regeln):
    nodes = [room_node(r, top=(i == 0)) for i, r in enumerate(rooms)]
    slots = [[d["e"] for d in r["devices"] if d["kind"] != "scene"] for r in rooms]
    all_ents = [e for sl in slots for e in sl if e not in drucker]
    watch = watched_entities(d for r in rooms for d in r["devices"])
    orbit = orbit_card(nodes, slots, mood_center_js(assistent, all_ents, watch, printer_ents=drucker))
    left = actions_grid(rooms, regeln)
    items = [{"e": d["e"], "n": aktiv_text(d), "r": r["name"]}
             for r in rooms for d in r["devices"] if d["kind"] != "scene" and not d.get("safe")]
    active = {"type": "custom:button-card", "template": "orbit_active", "variables": {"items": items}}
    # Einkaufsliste + Gäste-Modus (2026-12-09): Karten werten ihre Vorlagen selbst aus (sonst fehlt `entity`).
    unten_rechts = stack([einkauf_card(), gaeste_card()])
    for feld in unten_rechts["custom_fields"].values():
        feld["do_not_eval"] = True
    right = column(stack([label_card("Favoriten")] + [fav_card(f) for f in favoriten] + [active]), None,
                   unten_rechts)
    screen_card = screen(left, orbit, right)
    screen_card["custom_fields"] = {"clock": {"card": clock_card(), "do_not_eval": True}, **screen_card["custom_fields"]}
    screen_card["custom_fields"]["left"]["do_not_eval"] = True
    screen_card["variables"] = {"handy": "'orbit' 'clock' 'left' 'right'"}
    # Die beiden freien Zeilen halten Uhr und Schnellknöpfe gemeinsam vertikal zentriert.
    screen_card["styles"] = {
        "grid": [{"grid-template-areas": "'. orbit right' 'clock orbit right' 'left orbit right' '. orbit right'"},
                 {"grid-template-rows": "minmax(0, 1fr) auto auto minmax(0, 1fr)"}, {"row-gap": "0"}],
        "custom_fields": {"clock": [{"align-self": "start"}], "left": [{"align-self": "stretch"}, {"margin-top": s(14)}]},
    }
    return {"title": assistent, "path": "homi", "type": "panel", "cards": [screen_card]}


def room_view(assistent, room):
    devs = room["devices"]
    nodes = [node_card(d, top=(i == 0)) for i, d in enumerate(devs)]
    slots = [[d["e"]] if d["kind"] != "scene" else [] for d in devs]
    ents = [d["e"] for d in devs if d["kind"] != "scene"]
    luft = [d["parts"]["luftqualitatskategorie"] for d in devs if "luftqualitatskategorie" in d["parts"]]
    center = mood_center_js(assistent, ents, watched_entities(devs), room_type=room["typ"], air_quality=luft)
    orbit = orbit_card(nodes, slots, center, gear_devices=devs, center_width="min(%s, 24%%)" % s(106))
    toggles = [] if room["typ"] == "technik" else [d["e"] for d in devs if d["kind"] in ("light", "switch", "tv", "media") and not d.get("safe")]
    head = {"type": "custom:button-card", "template": "orbit_roomhead",
            "variables": {"label": room["name"], "ents": ents, "climate": room.get("climate", [])}}
    left = column(stack([{"type": "custom:button-card", "template": "orbit_back"}, head], gap=18), None, None)
    lamps = [d["e"] for d in devs if d["kind"] == "light" and not d.get("safe") and d["e"] in toggles]
    off = {"type": "custom:button-card", "template": "orbit_roomoff",
           "triggers_update": toggles, "variables": {"toggles": toggles, "lamps": lamps}}
    bubble = {"type": "custom:button-card", "template": "orbit_bubble", "variables": {"ents": ents}}
    room_controls = stack([bubble, off] if toggles else [bubble], gap=12)
    room_controls["styles"]["custom_fields"] = {key: FULL_WIDTH_FIELD for key in room_controls["custom_fields"]}
    right = column(room_controls, None, None)
    right["styles"] = {"custom_fields": {"top": FULL_WIDTH_FIELD}}
    screen_card = screen(left, orbit, right)
    screen_card["variables"] = {"handy": "'left' 'orbit' 'right'", "portrait": "'left' 'orbit' 'right'"}
    return {"title": room["name"], "path": room["key"], "type": "panel", "subview": True,
            "back_path": "%s/homi" % BASE, "cards": [screen_card]}


def device_view(assistent, room, dev):
    return {"title": dev["name"], "path": dev["path"], "type": "panel", "subview": True,
            "back_path": "%s/%s" % (BASE, room["key"]),
            "cards": [detail_screen(assistent, room["name"], room["key"], device_panel(room, dev), dev)]}


def weather_view(assistent):
    heading = detail_head("Wetter", "", '<ha-icon icon="mdi:weather-partly-cloudy" aria-hidden="true"></ha-icon>')
    heading["extra_styles"] += ".detail-head p:empty { display: none; }"
    sheet = detail_sheet([heading, weather_search(), current_weather(assistent)])
    # Homi-Spalte schmal, Blatt breit für zwei Wetterspalten.
    sheet["styles"]["grid"] = [g for g in sheet["styles"]["grid"] if "row-gap" not in g] + [{"row-gap": "10px"}]
    sheet["styles"]["card"] = [c for c in sheet["styles"]["card"] if "padding" not in c] + [{"padding": "clamp(14px, 2vw, 20px)"}]
    screen_card = detail_screen(assistent, "Übersicht", "homi", sheet, columns="minmax(0, 0.62fr) minmax(0, 1.5fr)")
    mascot = screen_card["custom_fields"]["homi"]["card"]
    mascot["entity"] = WEATHER_PLACE_ENTITY
    mascot["triggers_update"] = [WEATHER_ENTITY] + VOICE_WATCH
    mascot["styles"]["custom_fields"]["mascot"] = [{"width": "var(--o-mascot-width, 48%)"}]
    mascot["custom_fields"]["mascot"] = ("[[[ " + SELECTED_WEATHER_JS + mit_name(WEATHER_SCENE_JS, assistent)
                                          + "return renderWeatherScene(condition, temperatureC); ]]]")
    mascot["extra_styles"] += WEATHER_SCENE_CSS
    return {"title": "Wetter", "path": "wetter", "type": "panel", "subview": True,
            "back_path": "%s/homi" % BASE, "cards": [screen_card]}


# Zusatzobjekte der Gesichts-Animationen (Entwürfe proben/gute-nacht.html, drucker-fertig.html, musik.html, sauger.html,
# leerlauf.html; freigegeben 2026-12-09). Ohne Auslöser unsichtbar. Fragezeichen, Funkeln, Timer-Ring und Glocke sind für
# "nicht verstanden", Begrüßung und Timer vorbereitet (proben/*.html), haben aber noch keinen Auslöser.
FACE_EXTRAS = (
    '<g class="frage" fill="#c6f4f4" stroke="#04121a" stroke-width=".9" paint-order="stroke" font-family="system-ui,sans-serif" font-weight="800"><text x="123" y="33" font-size="21">?</text></g><g class="funkeln" fill="#ffe9a8"><path d="M20 42Q20 47 25 47Q20 47 20 52Q20 47 15 47Q20 47 20 42Z"/><path d="M140 39.5Q140 45 145.5 45Q140 45 140 50.5Q140 45 134.5 45Q140 45 140 39.5Z"/><path d="M119 17Q119 21 123 21Q119 21 119 25Q119 21 115 21Q119 21 119 17Z"/><path d="M27 78.4Q27 82 30.6 82Q27 82 27 85.6Q27 82 23.4 82Q27 82 27 78.4Z"/><path d="M135 76Q135 80 139 80Q135 80 135 84Q135 80 131 80Q135 80 135 76Z"/></g><g class="uhr"><path class="bahn" d="M130 19a9 9 0 1 1 0 18a9 9 0 1 1 0-18"/><path class="rest" pathLength="100" d="M130 19a9 9 0 1 1 0 18a9 9 0 1 1 0-18"/><text class="zeit" x="130" y="30.4" text-anchor="middle">${tzeit}</text></g><g class="klang" fill="none" stroke="#ffe9a8" stroke-width="2" stroke-linecap="round"><path d="M117 22q-4 6 0 12"/><path d="M143 22q4 6 0 12"/></g><g class="glocke"><path d="M120.5 34q3.2-2.4 3.2-8.6a6.3 6.3 0 0 1 12.6 0q0 6.200 3.2 8.6Z" fill="#ffe9a8" stroke="#04121a" stroke-width="1.2" stroke-linejoin="round"/><circle cx="130" cy="36.200" r="2" fill="#04121a"/><circle cx="130" cy="18.600" r="1.5" fill="#04121a"/></g><g class="konfetti"><rect x="24" y="8" width="4" height="2.4" rx=".8" fill="#ffe9a8" style="--d:0s;--dx:6px;--r:300deg"/><rect x="36" y="8" width="3" height="1.8" rx=".8" fill="#ef5b5e" style="--d:0.5s;--dx:-5px;--r:-260deg"/><rect x="47" y="8" width="4" height="2.4" rx=".8" fill="#c6f4f4" style="--d:0.15s;--dx:4px;--r:220deg"/><rect x="58" y="8" width="3" height="1.8" rx=".8" fill="#f2b25c" style="--d:0.9s;--dx:-3px;--r:340deg"/><rect x="69" y="8" width="4" height="2.4" rx=".8" fill="#eef3ff" style="--d:0.35s;--dx:5px;--r:-300deg"/><rect x="80" y="8" width="3" height="1.8" rx=".8" fill="#ffe9a8" style="--d:1.2s;--dx:-6px;--r:250deg"/><rect x="91" y="8" width="4" height="2.4" rx=".8" fill="#ef5b5e" style="--d:0.1s;--dx:3px;--r:320deg"/><rect x="102" y="8" width="3" height="1.8" rx=".8" fill="#c6f4f4" style="--d:0.7s;--dx:-4px;--r:-240deg"/><rect x="113" y="8" width="4" height="2.4" rx=".8" fill="#f6a7ad" style="--d:0.25s;--dx:6px;--r:280deg"/><rect x="124" y="8" width="3" height="1.8" rx=".8" fill="#f2b25c" style="--d:1s;--dx:-5px;--r:-330deg"/><rect x="135" y="8" width="4" height="2.4" rx=".8" fill="#eef3ff" style="--d:0.55s;--dx:3px;--r:260deg"/><rect x="30" y="8" width="3" height="1.8" rx=".8" fill="#f6a7ad" style="--d:1.5s;--dx:4px;--r:-280deg"/><rect x="64" y="8" width="4" height="2.4" rx=".8" fill="#ffe9a8" style="--d:1.7s;--dx:-4px;--r:300deg"/><rect x="97" y="8" width="3" height="1.8" rx=".8" fill="#eef3ff" style="--d:1.9s;--dx:5px;--r:-250deg"/><rect x="128" y="8" width="4" height="2.4" rx=".8" fill="#ef5b5e" style="--d:1.6s;--dx:-3px;--r:310deg"/><rect x="75" y="8" width="3" height="1.8" rx=".8" fill="#c6f4f4" style="--d:2.2s;--dx:4px;--r:270deg"/></g><g class="noten" fill="#c6f4f4"><g transform="translate(18 85) scale(1.1)"><g class="n"><ellipse cx="0" cy="0" rx="3" ry="2.2"/><path d="M2.4 -.6V-11q4.2 1 5 5.4" fill="none" stroke="#c6f4f4" stroke-width="1.7" stroke-linecap="round"/></g></g><g transform="translate(128 34) scale(1.2)"><g class="n"><ellipse cx="0" cy="0" rx="3" ry="2.2"/><ellipse cx="9" cy="-2" rx="3" ry="2.2"/><path d="M2.4 -.6V-11.5L11.4 -13.5V-2.6" fill="none" stroke="#c6f4f4" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/></g></g><g transform="translate(136 58) scale(0.95)"><g class="n"><ellipse cx="0" cy="0" rx="3" ry="2.2"/><path d="M2.4 -.6V-11q4.2 1 5 5.4" fill="none" stroke="#c6f4f4" stroke-width="1.7" stroke-linecap="round"/></g></g></g><g class="sauger"><g transform="translate(80 88)"><g class="fahrt"><g class="staub" fill="#c6f4f4"><circle cx="-13" cy="-1" r="1.6"/><circle cx="13" cy="-1" r="1.6"/><circle cx="-15" cy="-3.500" r="1.200"/><circle cx="15" cy="-3.500" r="1.200"/></g><rect x="-11" y="-5" width="22" height="6" rx="3" fill="#12323d" stroke="#04121a" stroke-width=".8"/><rect x="-3.500" y="-7.200" width="7" height="2.800" rx="1.400" fill="#5fd6df" stroke="#04121a" stroke-width=".7"/><circle class="lampe" cx="7.500" cy="-2" r="1" fill="#7dffb0"/></g></g></g>'
)

FACE_SVG = (
    '<svg class="tface ${mood}" viewBox="16 14 128 78" preserveAspectRatio="xMidYMid meet" role="img" aria-label="__ASSISTENT__">'
    '<g class="denk" fill="#c6f4f4" stroke="#04121a" stroke-width=".8">'
    '<circle cx="124" cy="31" r="2"/><circle cx="130" cy="25" r="2.8"/><circle cx="138" cy="18" r="3.8"/></g>'
    '<g class="zz" fill="#c6f4f4" font-family="system-ui,sans-serif" font-weight="700">'
    '<text x="122" y="26" font-size="9">z</text><text x="130" y="18" font-size="7">z</text><text x="137" y="11" font-size="5">z</text></g>'
    '<g class="eyes-all"><g class="eye-l"><ellipse class="ball" cx="56" cy="44" rx="12" ry="14"/>'
    '<circle class="glint" cx="60" cy="39" r="3.6"/><circle class="glint2" cx="52" cy="50" r="1.6"/></g>'
    '<g class="eye-r"><ellipse class="ball" cx="104" cy="44" rx="12" ry="14"/>'
    '<circle class="glint" cx="108" cy="39" r="3.6"/><circle class="glint2" cx="100" cy="50" r="1.6"/></g></g>'
    '<g class="happy" fill="none" stroke="#04121a" stroke-width="4" stroke-linecap="round">'
    '<path d="M45 47q11-14 22 0"/><path d="M93 47q11-14 22 0"/></g>'
    '<g class="closed" fill="none" stroke="#04121a" stroke-width="4" stroke-linecap="round">'
    '<path d="M45 46q11 8 22 0"/><path d="M93 46q11 8 22 0"/></g>'
    '<circle class="cheek" cx="36" cy="63" r="7.5"/><circle class="cheek" cx="124" cy="63" r="7.5"/>'
    '<path class="m smile" d="M70 67q10 9 20 0" fill="none" stroke="#04121a" stroke-width="4" stroke-linecap="round"/>'
    '<path class="m flat" d="M72 70q8 -3 16 0" fill="none" stroke="#04121a" stroke-width="3.5" stroke-linecap="round"/>'
    '<ellipse class="m oh" cx="80" cy="70" rx="4" ry="4.6"/>'
    '<path class="m grin" d="M68 65q12 4 24 0c-1 12-23 12-24 0Z"/>'
    '<path class="m hmm" d="M76 71q6 1.5 12-2.5" fill="none" stroke="#04121a" stroke-width="3.5" stroke-linecap="round"/>'
    '<path class="m talk" d="M70 66q10 3 20 0c-1 9-19 9-20 0Z"/>'
    + FACE_EXTRAS +
    '<g class="glasses"><path d="M68 42q12-5 24 0M41 40l-6-3m90 3 6-3" fill="none" stroke="#12323d" stroke-width="3" stroke-linecap="round"/>'
    '<rect x="41" y="31" width="30" height="24" rx="8" fill="#12323d"/><rect x="89" y="31" width="30" height="24" rx="8" fill="#12323d"/>'
    '<path d="M47 41l7-6m42 6 7-6" stroke="#7eaeb5" stroke-width="2" stroke-linecap="round"/></g>'
    '</svg>'
)

FACE_CSS = MUETZE_FACE_CSS + """
:host { --t-body: #0e9aa7; --t-deep: #0b6f78; --t-roof: #0b6f78; --t-ink: #04121a; --o-font: 'Space Grotesk', system-ui, sans-serif; }
.tface-wrap { position: relative; width: 100%; height: 100%; overflow: hidden;
  background: radial-gradient(120% 95% at 50% 42%, var(--t-body) 0%, var(--t-body) 55%, var(--t-deep) 100%); }
.tface-wrap.nacht { --t-body: #0b6f78; --t-deep: #063f45; --t-roof: #052f34; }
.tface-wrap.nacht .cheek { fill: #ff9fb0; opacity: .6; }
.tface-wrap.nacht .tface-dach { --t-roof-edge: #031f23; }
.tface-dach { position: absolute; left: 0; top: 0; width: 100%; height: 10%; overflow: visible; }
.tface-dach .eave { fill: var(--t-roof); }
.tface-dach .eave-edge { fill: var(--t-roof-edge, #095a62); }
.tface-dach .eave-shadow { fill: #04121a; opacity: .12; }
.tface-ant { position: absolute; left: 50%; top: .8%; height: 6%; transform: translateX(-50%); overflow: visible; }
.tface-ant .stick { stroke: #5fd6df; stroke-width: 3; stroke-linecap: round; }
.tface-ant .ball { fill: #5fd6df; }
.tface-ant .wave { fill: none; stroke: #5fd6df; stroke-width: 2.6; stroke-linecap: round; transform-box: fill-box; transform-origin: left center; }
.tface-ant .wave { animation: t-funk 2.4s ease-out infinite; }
.tface-ant .wave.w2 { animation-delay: .5s; }
.tface-ant .wave.l { transform-origin: right center; }
.tface-wrap.hoeren .tface-ant .wave { animation-duration: .9s; }
.tface-wrap.spricht .tface-ant .wave { animation-duration: 1.2s; }
.tface-wrap.schlaf .tface-ant .wave { animation: none; opacity: .15; }
@keyframes t-funk { 0% { opacity: 0; transform: scale(.7); } 30% { opacity: 1; } 100% { opacity: 0; transform: scale(1.15); } }
.tface-schal { position: absolute; left: 0; bottom: 0; width: 100%; height: 17%; overflow: visible; display: none; }
.tface-wrap.schal .tface-schal { display: block; }
.tface-schal .band, .tface-schal .zipfel, .tface-schal .knopf { fill: #f2b25c; stroke: #b87738; stroke-width: 3; stroke-linejoin: round; }
.tface-schal .rippe { fill: none; stroke: #e39d45; stroke-width: 4; stroke-dasharray: 2 14; stroke-linecap: round; }
.tface-schal .streifen { fill: none; stroke: #ef5b5e; stroke-width: 12; }
.tface-schal .zstreifen { stroke: #ef5b5e; stroke-width: 10; }
.tface-schal .franse { stroke: #e39d45; stroke-width: 6; stroke-linecap: round; }
.tface-schal .knopf { fill: #f5bd6c; }
.tface-schal .falte { fill: none; stroke: #b87738; stroke-width: 3; stroke-linecap: round; opacity: .7; }
.tface .glasses { display: none; }
.tface-wrap.sonnenbrille .tface .glasses { display: inline; }
.tface-wrap.sonnenbrille .tface .glint, .tface-wrap.sonnenbrille .tface .glint2 { opacity: 0; }
.tface { position: absolute; inset: 11% 3% 13%; width: 94%; height: 76%; overflow: visible; }
.tface * { transform-box: fill-box; transform-origin: center; }
.tface .ball { fill: var(--t-ink); }
.tface .glint, .tface .glint2 { fill: #fff; }
.tface .cheek { fill: #f6a7ad; opacity: .75; }
.tface .oh, .tface .grin { fill: var(--t-ink); }
.tface .happy, .tface .closed, .tface .flat, .tface .oh, .tface .grin, .tface .hmm, .tface .talk, .tface .denk, .tface .zz { opacity: 0; }
.tface .talk { fill: var(--t-ink); transform-origin: center top; }
.tface .eyes-all { animation: t-blink 5.2s infinite; }
.tface .glint, .tface .glint2 { animation: t-look 11s ease-in-out infinite; }
.tface.hoeren .ball { transform: scale(1.12); }
.tface.hoeren .smile { opacity: 0; } .tface.hoeren .oh { opacity: 1; transform: scale(.7); }
.tface.hoeren .eyes-all { animation: t-lausch 1.4s ease-in-out infinite; }
.tface.denkt .glint, .tface.denkt .glint2 { animation: none; transform: translate(3px, -4px); }
.tface.denkt .eyes-all { animation: none; transform: translateY(-1.5px); }
.tface.denkt .smile { opacity: 0; } .tface.denkt .hmm { opacity: 1; }
.tface.denkt .denk { opacity: 1; }
.tface.denkt .denk circle { animation: t-denk 1.2s ease-in-out infinite both; }
.tface.denkt .denk circle:nth-child(2) { animation-delay: .2s; }
.tface.denkt .denk circle:nth-child(3) { animation-delay: .4s; }
.tface.spricht .smile { opacity: 0; } .tface.spricht .talk { opacity: 1; animation: t-sprech .22s ease-in-out infinite alternate; }
.tface.tschuess .eyes-all { opacity: 0; animation: none; } .tface.tschuess .happy { opacity: 1; }
.tface.tschuess .smile { opacity: 0; } .tface.tschuess .grin { opacity: 1; }
.tface.tschuess .cheek { animation: t-glow 1.2s ease-in-out infinite alternate; }
.tface.schlaf .eyes-all { opacity: 0; animation: none; } .tface.schlaf .closed { opacity: 1; }
.tface.schlaf .smile { opacity: 0; } .tface.schlaf .oh { opacity: .9; animation: t-schnarch 5s ease-in-out infinite; }
.tface.schlaf .zz { opacity: 1; } .tface.schlaf .zz text { animation: t-zett 4s ease-out infinite both; }
.tface.schlaf .zz text:nth-child(2) { animation-delay: 1.3s; } .tface.schlaf .zz text:nth-child(3) { animation-delay: 2.6s; }
@keyframes t-blink { 0%, 93%, 100% { transform: scaleY(1); } 96% { transform: scaleY(.08); } }
@keyframes t-look { 0%, 30%, 100% { transform: translate(0, 0); } 38%, 52% { transform: translate(3px, 1px); } 60%, 74% { transform: translate(-3px, 1px); } }
@keyframes t-lausch { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-1.5px); } }
@keyframes t-denk { 0%, 100% { opacity: .35; transform: scale(.8); } 50% { opacity: 1; transform: scale(1.1); } }
@keyframes t-sprech { from { transform: scaleY(.25); } to { transform: scaleY(1); } }
@keyframes t-schnarch { 0%, 100% { transform: scale(.7); } 50% { transform: scale(1.05); } }
@keyframes t-zett { 0% { opacity: 0; transform: translate(0, 0) scale(.6); } 25% { opacity: 1; } 100% { opacity: 0; transform: translate(6px, -12px) scale(1.2); } }
@keyframes t-glow { from { opacity: .7; } to { opacity: 1; } }
.tface-info { position: absolute; left: 3.5%; top: 13%; text-align: left; }
.tface-clock { color: #fff; font: 700 clamp(28px, 6vh, 60px)/1 var(--o-font); letter-spacing: -.02em; }
.tface-date, .tface-weather { color: rgba(255, 255, 255, .88); }
.tface-date { margin-top: .6vh; font: 500 clamp(15px, 2.6vh, 26px)/1.2 var(--o-font); }
.tface-weather { margin-top: .4vh; font: 600 clamp(16px, 3vh, 30px)/1.2 var(--o-font); }
.tface-wrap.nacht .tface-clock { color: rgba(255, 255, 255, .64); }
.tface-wrap.nacht :is(.tface-date, .tface-weather) { color: rgba(255, 255, 255, .58); }
.tface-problem { position: absolute; left: 50%; bottom: 21%; transform: translateX(-50%); max-width: 88%;
  padding: .7em 1.2em; border-radius: 999px; background: rgba(4, 18, 26, .82); color: #ffd28a; text-align: center;
  font: 600 clamp(15px, 2.6vh, 26px)/1.25 var(--o-font); }
.tface-problem[hidden], .tface-care[hidden] { display: none; }
.tface-care, .tface-jubel { padding: .55em 1.2em; border-radius: 999px; background: rgba(4, 18, 26, .82); color: #ffe9a8; }
.tface-care { position: absolute; left: 50%; bottom: max(16px, 6%); transform: translateX(-50%);
  box-sizing: border-box; width: max-content; max-width: 90%; text-align: center; white-space: normal; overflow-wrap: anywhere;
  font: 600 clamp(16px, 2.6vh, 26px)/1.25 var(--o-font); }
.tface.sorge .smile { opacity: 0; } .tface.sorge .flat { opacity: 1; }
.tface.sorge .glint, .tface.sorge .glint2 { animation: none; transform: translate(0, 1.5px); }
/* Aufwachen (Wecker, 6 s): z verblassen, gähnen + strecken, Augen gehen blinzelnd auf, Zipfelmütze fliegt weg, dann fröhlich. */
.tface.aufwachen { transform-origin: 50% 85%; animation: t-strecken 6s ease-in-out both; }
.tface.aufwachen .smile { opacity: 0; }
.tface.aufwachen .zz { animation: t-wach-zz 6s ease-out both; }
.tface.aufwachen .closed { animation: t-wach-zu 6s ease-in-out both; }
.tface.aufwachen .eyes-all { animation: t-wach-augen 6s ease-in-out both; }
.tface.aufwachen .oh { animation: t-gaehnen 6s ease-in-out both; }
.tface.aufwachen .happy { animation: t-wach-froh 6s ease-out both; }
.tface.aufwachen .grin { animation: t-wach-froh 6s ease-out both; }
.tface.aufwachen .cheek { animation: t-wach-wangen 6s ease-in-out both; }
.tface-wrap.aufwachen .tface-muetze { animation: t-muetze-ab 6s ease-in both; }
.tface-wrap.aufwachen .tface-zipfel { animation: t-zipfel-ab 6s ease-in both; }
.tface-wrap.wach .tface-dach, .tface-wrap.wach .tface-ant { animation: t-einblenden 1.2s ease-out both; }
@keyframes t-strecken { 0%, 10% { transform: none; } 22%, 34% { transform: translateY(-3%) scale(1.04, 1.08); }
  44% { transform: translateY(1%) scale(1.02, .97); } 52%, 100% { transform: none; } }
@keyframes t-wach-zz { 0% { opacity: 1; } 15%, 100% { opacity: 0; } }
@keyframes t-wach-zu { 0%, 42% { opacity: 1; } 48%, 100% { opacity: 0; } }
@keyframes t-wach-augen { 0%, 42% { opacity: 0; transform: scaleY(.1); } 50% { opacity: 1; transform: scaleY(.45); }
  55% { transform: scaleY(.1); } 63%, 72% { opacity: 1; transform: scaleY(1); } 78%, 100% { opacity: 0; transform: scaleY(1); } }
@keyframes t-gaehnen { 0%, 6% { opacity: .9; transform: scale(.7); } 18%, 32% { opacity: 1; transform: scale(1.9, 2.4); }
  42% { opacity: 1; transform: scale(.7); } 47%, 100% { opacity: 0; transform: scale(.7); } }
@keyframes t-wach-froh { 0%, 74% { opacity: 0; } 80%, 100% { opacity: 1; } }
@keyframes t-wach-wangen { 0%, 70% { opacity: .5; } 82%, 100% { opacity: 1; } }
@keyframes t-muetze-ab { 0%, 52% { transform: none; opacity: 1; } 60% { transform: translateY(-25%) rotate(-1.5deg); }
  74%, 100% { transform: translateY(-260%); opacity: 0; } }
@keyframes t-zipfel-ab { 0%, 50% { transform: none; opacity: 1; } 60% { transform: rotate(-20deg); }
  76%, 100% { transform: translate(40%, -120%) rotate(35deg); opacity: 0; } }
@keyframes t-einblenden { from { opacity: 0; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .tface * { animation: none !important; } }
"""

FACE_CSS += """
/* ===== Neue Gesichts-Animationen (Entwurf 2026-12-09). Zusatzobjekte sind ohne Auslöser unsichtbar. ===== */
.tface .frage, .tface .funkeln, .tface .uhr, .tface .glocke, .tface .klang, .tface .konfetti, .tface .noten, .tface .sauger { opacity: 0; }
.tface-jubel { display: none; }

/* --- 1 Gute Nacht (6 s, Stimmung "gutenacht"): gähnen, Augen fallen zu, Zipfelmütze fliegt auf, dann z. --- */
.tface.gutenacht { transform-origin: 50% 85%; animation: t-gn-sinken 6s ease-in-out both; }
.tface.gutenacht .smile { animation: t-gn-laecheln 6s ease-in-out both; }
.tface.gutenacht .oh { animation: t-gn-gaehnen 6s ease-in-out both; }
.tface.gutenacht .eyes-all { animation: t-gn-augen 6s ease-in-out both; }
.tface.gutenacht .closed { animation: t-gn-zu 6s ease-in-out both; }
.tface.gutenacht .zz { animation: t-gn-zz 6s ease-out both; }
.tface-wrap.zipfel.gutenacht .tface-muetze { animation: t-muetze-auf 6s ease-out both; }
.tface-wrap.zipfel.gutenacht .tface-zipfel { animation: t-zipfel-auf 6s ease-out both; }
.tface-wrap.zipfel.gutenacht .tface-dach, .tface-wrap.zipfel.gutenacht .tface-ant { display: block; animation: t-gn-dach 6s ease-in both; }
.tface-wrap.gutenacht .tface-ant .wave { animation: none; opacity: .15; }
@keyframes t-gn-sinken { 0%, 12% { transform: none; } 24%, 34% { transform: translateY(-2%) scale(1.03, 1.06); }
  46%, 62% { transform: none; } 76% { transform: translateY(1.5%) scale(1.01, .975); } 100% { transform: none; } }
@keyframes t-gn-laecheln { 0%, 10% { opacity: 1; } 15%, 46% { opacity: 0; } 51%, 78% { opacity: 1; } 84%, 100% { opacity: 0; } }
@keyframes t-gn-gaehnen { 0%, 10% { opacity: 0; transform: scale(.7); } 15% { opacity: 1; transform: scale(.8); }
  24%, 36% { opacity: 1; transform: scale(1.9, 2.4); } 46% { opacity: 1; transform: scale(.7); } 50%, 80% { opacity: 0; transform: scale(.7); }
  88%, 100% { opacity: .9; transform: scale(.7); } }
@keyframes t-gn-augen { 0%, 12% { opacity: 1; transform: scaleY(1); } 24%, 36% { opacity: 1; transform: scaleY(.35); }
  46% { transform: scaleY(1); } 55% { transform: scaleY(.5); } 60% { transform: scaleY(.85); } 68% { opacity: 1; transform: scaleY(.3); }
  73% { opacity: 1; transform: scaleY(.08); } 75%, 100% { opacity: 0; transform: scaleY(.08); } }
@keyframes t-gn-zu { 0%, 72% { opacity: 0; } 75%, 100% { opacity: 1; } }
@keyframes t-gn-zz { 0%, 84% { opacity: 0; } 94%, 100% { opacity: 1; } }
@keyframes t-muetze-auf { 0%, 40% { transform: translateY(-260%); opacity: 0; } 42% { transform: translateY(-260%); opacity: 1; }
  56% { transform: translateY(14%); opacity: 1; } 62% { transform: translateY(-8%); } 68%, 100% { transform: none; opacity: 1; } }
@keyframes t-zipfel-auf { 0%, 42% { transform: translate(40%, -120%) rotate(35deg); opacity: 0; } 57% { transform: rotate(-16deg); opacity: 1; }
  65% { transform: rotate(9deg); } 73% { transform: rotate(-4deg); } 82%, 100% { transform: none; opacity: 1; } }
@keyframes t-gn-dach { 0%, 46% { opacity: 1; } 58%, 100% { opacity: 0; } }

/* --- 2 Nicht verstanden (4 s, Stimmung "fragend"): Kopf schief, ein Auge kneift, Fragezeichen wackelt. --- */
.tface.fragend { transform-origin: 50% 85%; animation: t-fr-kopf 4s ease-in-out both; }
.tface.fragend .smile { opacity: 0; } .tface.fragend .hmm { opacity: 1; }
.tface.fragend .eyes-all { animation: none; }
.tface.fragend .eye-l { animation: t-fr-kneifen 4s ease-in-out both; }
.tface.fragend .eye-r { animation: t-fr-gross 4s ease-in-out both; }
.tface.fragend .glint, .tface.fragend .glint2 { animation: t-fr-blick 4s ease-in-out both; }
.tface.fragend .frage { transform-origin: 50% 100%; animation: t-fr-zeichen 4s ease-in-out both; }
@keyframes t-fr-kopf { 0%, 6% { transform: none; } 16% { transform: rotate(-5deg); } 30% { transform: rotate(-3.5deg); }
  44%, 72% { transform: rotate(-4.5deg); } 86%, 100% { transform: none; } }
@keyframes t-fr-kneifen { 0%, 8% { transform: scaleY(1); } 18%, 72% { transform: scaleY(.68); } 84%, 100% { transform: scaleY(1); } }
@keyframes t-fr-gross { 0%, 8% { transform: scale(1); } 18%, 72% { transform: scale(1.1); } 84%, 100% { transform: scale(1); } }
@keyframes t-fr-blick { 0%, 8% { transform: none; } 18%, 72% { transform: translate(3px, -3.5px); } 84%, 100% { transform: none; } }
@keyframes t-fr-zeichen { 0%, 10% { opacity: 0; transform: scale(.2); } 20% { opacity: 1; transform: scale(1.25) rotate(-10deg); }
  29% { opacity: 1; transform: scale(1) rotate(8deg); } 40% { transform: rotate(-7deg); } 52% { transform: rotate(5deg); }
  64%, 76% { opacity: 1; transform: rotate(0deg); } 90%, 100% { opacity: 0; transform: scale(.8) translateY(-4px); } }

/* --- 3 Begrüßung (5 s, Stimmung "hallo"): kurz überrascht, zwei Hüpfer, strahlen, Antenne winkt, Funkeln. --- */
.tface.hallo { transform-origin: 50% 90%; animation: t-ha-huepfen 5s ease-in-out both; }
.tface.hallo .smile { animation: t-ha-ende 5s ease-out both; }
.tface.hallo .oh { animation: t-ha-oh 5s ease-out both; }
.tface.hallo .eyes-all { animation: t-ha-augen 5s ease-out both; }
.tface.hallo .happy, .tface.hallo .grin { animation: t-ha-froh 5s ease-out both; }
.tface.hallo .cheek { animation: t-glow .6s ease-in-out 8 alternate; }
.tface.hallo .funkeln { opacity: 1; }
.tface.hallo .funkeln path { animation: t-ha-stern 5s ease-in-out both; }
.tface.hallo .funkeln path:nth-child(2) { animation-delay: .25s; } .tface.hallo .funkeln path:nth-child(3) { animation-delay: .5s; }
.tface.hallo .funkeln path:nth-child(4) { animation-delay: .4s; } .tface.hallo .funkeln path:nth-child(5) { animation-delay: .15s; }
.tface-wrap.hallo .tface-ant { transform-origin: 50% 100%; animation: t-ha-winken 5s ease-in-out both; }
.tface-wrap.hallo .tface-ant .wave { animation-duration: .7s; }
@keyframes t-ha-huepfen { 0%, 8% { transform: none; } 13% { transform: translateY(1.5%) scale(1.03, .95); }
  21% { transform: translateY(-7%) scale(.98, 1.04); } 29% { transform: translateY(1%) scale(1.03, .96); }
  37% { transform: translateY(-5%) scale(.99, 1.03); } 45% { transform: translateY(.6%) scale(1.02, .98); } 52%, 100% { transform: none; } }
@keyframes t-ha-oh { 0% { opacity: 0; transform: scale(.7); } 3%, 10% { opacity: 1; transform: scale(1.3); } 14%, 100% { opacity: 0; transform: scale(1); } }
@keyframes t-ha-augen { 0% { opacity: 1; transform: scale(1); } 3%, 10% { opacity: 1; transform: scale(1.14); } 14%, 80% { opacity: 0; transform: scale(1); }
  88%, 100% { opacity: 1; transform: scale(1); } }
@keyframes t-ha-froh { 0%, 11% { opacity: 0; } 14%, 80% { opacity: 1; } 88%, 100% { opacity: 0; } }
@keyframes t-ha-ende { 0% { opacity: 1; } 3%, 82% { opacity: 0; } 90%, 100% { opacity: 1; } }
@keyframes t-ha-stern { 0%, 14% { opacity: 0; transform: scale(0) rotate(-30deg); } 24% { opacity: 1; transform: scale(1.25) rotate(0deg); }
  36% { opacity: .55; transform: scale(.8) rotate(12deg); } 48% { opacity: 1; transform: scale(1.1) rotate(0deg); }
  62% { opacity: .6; transform: scale(.85) rotate(-10deg); } 72% { opacity: 1; transform: scale(1); } 84%, 100% { opacity: 0; transform: scale(.3); } }
@keyframes t-ha-winken { 0%, 12%, 76%, 100% { transform: translateX(-50%) rotate(0deg); } 20%, 36%, 52%, 68% { transform: translateX(-50%) rotate(18deg); }
  28%, 44%, 60% { transform: translateX(-50%) rotate(-18deg); } }

/* --- 4a Timer läuft (Zusatz "timer"): Ring läuft ab (--t-rest = 0..100, verbrauchter Anteil), das Maskottchen schielt gelegentlich hin. --- */
.tface-wrap.timer .tface .uhr { opacity: 1; }
.tface .uhr .bahn { fill: rgba(4, 18, 26, .16); stroke: rgba(4, 18, 26, .3); stroke-width: 2.6; }
.tface .uhr .rest { fill: none; stroke: #ffe9a8; stroke-width: 2.6; stroke-linecap: round; stroke-dasharray: 100;
  stroke-dashoffset: var(--t-rest, 0); transition: stroke-dashoffset 1s linear; }
.tface .uhr .zeit { fill: #eafcfc; font: 700 5.6px system-ui, sans-serif; }
.tface-wrap.timer .tface.ruhe .glint, .tface-wrap.timer .tface.ruhe .glint2 { animation: t-ti-blick 9s ease-in-out infinite; }
@keyframes t-ti-blick { 0%, 55%, 100% { transform: none; } 63%, 85% { transform: translate(4px, -3.5px); } }
/* --- 4b Timer abgelaufen (Stimmung "klingelt", bis quittiert / max. 60 s): Glocke läutet, das Maskottchen rüttelt. --- */
.tface.klingelt { transform-origin: 50% 85%; animation: t-kl-ruetteln .42s ease-in-out infinite; }
.tface.klingelt .uhr { opacity: 0 !important; }
.tface.klingelt .ball { transform: scale(1.12); }
.tface.klingelt .eyes-all { animation: none; }
.tface.klingelt .glint, .tface.klingelt .glint2 { animation: none; transform: translate(3.5px, -3px); }
.tface.klingelt .smile { opacity: 0; } .tface.klingelt .oh { opacity: 1; animation: t-kl-mund .42s ease-in-out infinite alternate; }
.tface.klingelt .glocke { opacity: 1; transform-origin: 50% 0; animation: t-kl-glocke .21s ease-in-out infinite alternate; }
.tface.klingelt .klang { opacity: 1; }
.tface.klingelt .klang path { animation: t-kl-klang .84s ease-out infinite; }
.tface.klingelt .klang path:nth-child(2) { animation-delay: .42s; }
@keyframes t-kl-ruetteln { 0%, 100% { transform: rotate(-1.4deg); } 50% { transform: rotate(1.4deg); } }
@keyframes t-kl-mund { from { transform: scale(.9); } to { transform: scale(1.35); } }
@keyframes t-kl-glocke { from { transform: rotate(-22deg); } to { transform: rotate(22deg); } }
@keyframes t-kl-klang { 0% { opacity: 0; transform: scale(.6); } 35% { opacity: 1; } 100% { opacity: 0; transform: scale(1.5); } }

/* --- 5 Drucker fertig (5 s, Stimmung "jubel"): drei Freudensprünge, Konfetti, Hinweis-Pille. --- */
.tface.jubel { transform-origin: 50% 90%; animation: t-ju-sprung 5s ease-in-out both; }
.tface.jubel .eyes-all { opacity: 0; animation: none; } .tface.jubel .happy { opacity: 1; }
.tface.jubel .smile { opacity: 0; } .tface.jubel .grin { opacity: 1; }
.tface.jubel .cheek { animation: t-glow .6s ease-in-out infinite alternate; }
.tface.jubel .konfetti { opacity: 1; }
.tface.jubel .konfetti rect { animation: t-ju-konfetti 2.7s cubic-bezier(.3, .1, .7, .6) var(--d, 0s) both; }
.tface-wrap.jubel .tface-jubel { display: block; position: absolute; left: 50%; bottom: 21%;
  white-space: nowrap; font: 600 clamp(15px, 2.6vh, 26px)/1.25 var(--o-font);
  animation: t-ju-pille 5s ease-out both; }
@keyframes t-ju-sprung { 0% { transform: none; } 5% { transform: translateY(1.5%) scale(1.03, .95); } 12% { transform: translateY(-8%) scale(.98, 1.05); }
  19% { transform: translateY(1%) scale(1.03, .96); } 26% { transform: translateY(-6%) scale(.99, 1.03); } 33% { transform: translateY(1%) scale(1.02, .97); }
  40% { transform: translateY(-4%); } 47%, 100% { transform: none; } }
@keyframes t-ju-konfetti { 0% { opacity: 0; transform: translate(0, 0) rotate(0deg); } 8% { opacity: 1; }
  82% { opacity: 1; } 100% { opacity: 0; transform: translate(var(--dx, 4px), 86px) rotate(var(--r, 300deg)); } }
@keyframes t-ju-pille { 0%, 6% { opacity: 0; transform: translateX(-50%) translateY(40%) scale(.9); } 14% { opacity: 1; transform: translateX(-50%) scale(1.04); }
  20%, 86% { opacity: 1; transform: translateX(-50%); } 100% { opacity: 0; transform: translateX(-50%) translateY(20%); } }

/* --- 6 Musik läuft (Zusatz "musik", Dauerschleife): das Maskottchen wippt, Noten steigen auf. --- */
.tface-wrap.musik .tface .noten { opacity: 1; }
.tface-wrap.musik .tface .noten .n { animation: t-mu-note 3s ease-out infinite both; }
.tface-wrap.musik .tface .noten g:nth-child(2) .n { animation-delay: 1s; } .tface-wrap.musik .tface .noten g:nth-child(3) .n { animation-delay: 2s; }
.tface-wrap.musik .tface.ruhe { transform-origin: 50% 90%; animation: t-mu-wippen 2.4s ease-in-out infinite; }
.tface-wrap.musik .tface.ruhe .cheek { opacity: 1; }
.tface-wrap.musik .tface-ant .wave { animation-duration: 1.2s; }
@keyframes t-mu-wippen { 0%, 100% { transform: rotate(-2.2deg); } 25%, 75% { transform: translateY(-1.6%); } 50% { transform: rotate(2.2deg); } }
@keyframes t-mu-note { 0% { opacity: 0; transform: translate(0, 5px) rotate(-10deg); } 18% { opacity: 1; }
  70% { opacity: 1; } 100% { opacity: 0; transform: translate(3px, -13px) rotate(12deg); } }

/* --- 7 Sauger unterwegs (Zusatz "saugt", Dauerschleife): Mini-Sauger fährt unten entlang, das Maskottchen schaut hinterher. --- */
.tface-wrap.saugt .tface .sauger { opacity: 1; }
.tface-wrap.saugt .tface .sauger .fahrt { animation: t-sa-fahrt 7s ease-in-out infinite alternate; }
.tface-wrap.saugt .tface .sauger .lampe { animation: t-sa-lampe 1.2s ease-in-out infinite; }
.tface-wrap.saugt .tface .sauger .staub circle { animation: t-sa-staub 1.1s ease-out infinite; }
.tface-wrap.saugt .tface .sauger .staub circle:nth-child(n+3) { animation-delay: .55s; }
.tface-wrap.saugt .tface.ruhe .glint, .tface-wrap.saugt .tface.ruhe .glint2 { animation: t-sa-blick 7s ease-in-out infinite alternate; }
@keyframes t-sa-fahrt { from { transform: translateX(-50px); } to { transform: translateX(50px); } }
@keyframes t-sa-blick { from { transform: translate(-4px, 3.5px); } to { transform: translate(4px, 3.5px); } }
@keyframes t-sa-lampe { 50% { opacity: .25; } }
@keyframes t-sa-staub { 0% { opacity: .85; transform: scale(.5); } 100% { opacity: 0; transform: translateY(-4px) scale(1.7); } }

/* --- 8 Leerlauf-Gesten (Zusatz zur Stimmung "ruhe"): g-zwinkern 1,8 s, g-umschauen 3,6 s, g-gaehnen 3,6 s. --- */
.tface.g-zwinkern .eyes-all { animation: none; }
.tface.g-zwinkern .eye-r { animation: t-ge-zwinkern 1.8s ease-in-out both; }
.tface.g-zwinkern .cheek { animation: t-ge-wange 1.8s ease-in-out both; }
.tface.g-zwinkern .smile { transform-origin: 50% 0; animation: t-ge-schmunzeln 1.8s ease-in-out both; }
@keyframes t-ge-zwinkern { 0%, 15% { transform: scaleY(1); } 30%, 62% { transform: scaleY(.1); } 80%, 100% { transform: scaleY(1); } }
@keyframes t-ge-wange { 0%, 15%, 85%, 100% { opacity: .75; } 30%, 62% { opacity: 1; } }
@keyframes t-ge-schmunzeln { 0%, 15%, 85%, 100% { transform: none; } 30%, 62% { transform: scale(1.18, 1.3); } }
.tface.g-umschauen .eyes-all { animation: t-ge-kopf 3.6s ease-in-out both; }
.tface.g-umschauen .glint, .tface.g-umschauen .glint2 { animation: t-ge-umschauen 3.6s ease-in-out both; }
@keyframes t-ge-umschauen { 0%, 6% { transform: none; } 18%, 34% { transform: translate(-4.5px, 1px); } 48%, 64% { transform: translate(4.5px, 1px); }
  76%, 84% { transform: translate(0, -4px); } 94%, 100% { transform: none; } }
@keyframes t-ge-kopf { 0%, 6% { transform: none; } 18%, 34% { transform: translateX(-2px); } 48%, 64% { transform: translateX(2px); }
  76%, 84% { transform: translateY(-1px); } 94%, 100% { transform: none; } }
.tface.g-gaehnen { transform-origin: 50% 85%; animation: t-ge-recken 3.6s ease-in-out both; }
.tface.g-gaehnen .smile { animation: t-ge-mund-weg 3.6s ease-in-out both; }
.tface.g-gaehnen .oh { animation: t-ge-gaehnen 3.6s ease-in-out both; }
.tface.g-gaehnen .eyes-all { animation: t-ge-muede 3.6s ease-in-out both; }
@keyframes t-ge-recken { 0%, 15% { transform: none; } 35%, 55% { transform: translateY(-1.5%) scale(1.02, 1.04); } 75%, 100% { transform: none; } }
@keyframes t-ge-mund-weg { 0%, 10% { opacity: 1; } 16%, 76% { opacity: 0; } 84%, 100% { opacity: 1; } }
@keyframes t-ge-gaehnen { 0%, 10% { opacity: 0; transform: scale(.7); } 16% { opacity: 1; transform: scale(.8); } 34%, 56% { opacity: 1; transform: scale(1.8, 2.3); }
  74% { opacity: 1; transform: scale(.7); } 80%, 100% { opacity: 0; transform: scale(.7); } }
@keyframes t-ge-muede { 0%, 12% { transform: scaleY(1); } 32%, 58% { transform: scaleY(.3); } 76%, 100% { transform: scaleY(1); } }
@media (prefers-reduced-motion: reduce) { .tface-wrap *, .tface-wrap .tface { animation: none !important; } }
"""

# Sternendach im großen Gesicht (Schlafzimmer-Tablet am Tag). Beim "Gute Nacht" bleibt es sichtbar, bis die Mütze draufsitzt.
FACE_CSS += """
.tface-sterne { display: none; }
.tface-wrap.sterndach { --t-roof: #2e3f86; }
.tface-wrap.sterndach .tface-dach .eave-edge { fill: #eef3ff; }
.tface-wrap.sterndach .tface-sterne { display: block; position: absolute; left: 0; top: 0; width: 100%; height: 6.2%; pointer-events: none;
  background: radial-gradient(circle, #ffe9a8 0 .32vh, transparent .4vh) 0 30% / 13% 100%,
              radial-gradient(circle, #ffe9a8 0 .24vh, transparent .32vh) 6% 75% / 17% 100%; }
.tface-wrap.sterndach .tface-ant .stick { stroke: #eef3ff; } .tface-wrap.sterndach .tface-ant .ball { fill: #eef3ff; }
.tface-wrap.sterndach .tface-ant .wave { stroke: #c9d3ff; }
.tface-wrap.zipfel.gutenacht .tface-sterne { animation: t-gn-dach 6s ease-in both; }
.tface-wrap.wach .tface-sterne { animation: t-einblenden 1.2s ease-out both; }
"""


def face_daten(devices):
    """Störungen, Pflegehinweise und Auslöser der Gesichtsanimationen."""
    hints = {}
    for dev in devices:
        for rolle, hinweis in (("fehler_wasserstand", "Wassertank auffüllen"), ("filterwechsel", "Filter wechseln")):
            if rolle in dev["parts"]:
                hints[dev["parts"][rolle]] = f"{dev['name']}: {hinweis}"
    return {
        "watch": watched_entities(devices),
        "hints": hints,
        "print_names": {d["e"]: d["name"] for d in devices if d["kind"] == "printer"},
        "media": sorted(d["e"] for d in devices if d["kind"] == "media"),
        "vacuums": sorted(d["e"] for d in devices if d["kind"] == "vacuum"),
    }


FACE_JS = (
    "[[[ const modus = states['input_select.homi_modus']?.state;"
    "const night = modus === 'Nacht' || (modus !== 'Tag' && states['sun.sun']?.state === 'below_horizon');"
    + VOICE_STATE_JS +
    "const sinceVoice = Date.now() - Date.parse(voice?.last_changed);"
    "const bye = voice?.state === 'idle' && sinceVoice >= 0 && sinceVoice < 8000;"
    # Schlafen nur im Modus "Nacht" (Gute-Nacht-Knopf); sonst schaut Homi dich an.
    # Wecker (2026-12-09): input_datetime.homi_aufgewacht = Weckmoment. 0-6 s Aufwach-Animation (Mütze fliegt ab,
    # gähnen, strecken, Augen auf), 6-14 s fröhlich; danach bleibt die Zipfelmütze ab, bis wieder Modus "Nacht" ist (max. 16 h).
    "const wakeTs = states[" + json.dumps(AUFGEWACHT) + "]?.attributes?.timestamp;"
    "const sinceWake = Number.isFinite(wakeTs) ? Date.now() / 1000 - wakeTs : Infinity;"
    "const waking = sinceWake >= 0 && sinceWake < 6;"
    "const justAwake = sinceWake >= 6 && sinceWake < 14;"
    "const capOff = sinceWake >= 6 && sinceWake < 16 * 3600 && modus !== 'Nacht';"
    # Neue Animationen (2026-12-09), alle ohne neue Helfer:
    # Gute Nacht = die ersten 6 s nach dem Wechsel in den Modus "Nacht"; Drucker fertig = 6 s nach Druckende (nicht nachts);
    # Musik / Sauger = Dauerzusatz, solange ein Mediaplayer spielt bzw. ein Sauger reinigt (nicht nachts);
    # Leerlauf-Gesten = alle 40 s ein Zeitfenster, Geste per Pseudozufall, nur im ruhigen Zustand am Tag.
    "const sinceNight = (Date.now() - Date.parse(states['input_select.homi_modus']?.last_changed)) / 1000;"
    "const dozing = modus === 'Nacht' && sinceNight > -3 && sinceNight < 6;"
    "const jubel = modus === 'Nacht' ? '' : (Object.entries(variables.print_names).find(([id]) => states[id]?.state === 'finish'"
    " && Math.abs(Date.now() - Date.parse(states[id].last_changed)) < 6000)?.[1] ?? '');"
    "const playing = modus !== 'Nacht' && variables.media.some((id) => states[id]?.state === 'playing');"
    "const cleaning = modus !== 'Nacht' && variables.vacuums.some((id) => states[id]?.state === 'cleaning');"
    # Tablet-Timer (Issue #61): Ring läuft mit, nach dem Ablauf klingelt Homi 5 s. Ob der Timer abgelaufen oder abgebrochen
    # wurde, erkennt die Seite selbst: Sie merkt sich das Ende, solange der Timer läuft (kein zusätzlicher Helfer nötig).
    # Der Glockenton kommt aus WebAudio, die Glocke bleibt im Ruhemodus stumm und die Ansage kommt aus der Automation.
    "const tm = states[" + json.dumps(TABLET_TIMER) + "];"
    "const tEnd = tm?.state === 'active' ? Date.parse(tm.attributes?.finishes_at) : NaN;"
    # Gemerkt wird im localStorage: Die Timer-Kachel schreibt denselben Wert, und er übersteht den Wechsel zur Gesicht-Seite
    # (die Ansage-Automation schaltet beim Ablauf dorthin) auch dann, wenn die Seite dabei neu lädt.
    "const tMerk = Number(localStorage.getItem('homiTimerEnd')) || 0;"
    "if (Number.isFinite(tEnd)) { if (tEnd !== tMerk) localStorage.setItem('homiTimerEnd', String(tEnd)); }"
    "else if (tMerk && (tm?.state !== 'idle' || Date.now() < tMerk - 1500 || Date.now() - tMerk > 60000)) localStorage.setItem('homiTimerEnd', '0');"
    "const ringing = tm?.state === 'idle' && tMerk > 0 && Date.now() >= tMerk - 1500 && Date.now() - tMerk < 5000;"
    "try { if (ringing && !homiT2 && __RUHEMODUS_BEDINGUNG__window.homiBellFor !== tMerk) { window.homiBellFor = tMerk; const ac = window.homiAudio ??= new (window.AudioContext || window.webkitAudioContext)(); ac.resume?.()?.catch(() => {}); const rest = Math.max(0.5, (tMerk + 5000 - Date.now()) / 1000); const start = ac.currentTime + 0.05; for (let offset = 0; offset + 0.05 <= rest - 0.3; offset += 0.55) { const at = start + offset; for (const [frequency, peak] of [[1318.5, 0.22], [1975.5, 0.10], [2637, 0.05]]) { const oscillator = ac.createOscillator(); const gain = ac.createGain(); oscillator.type = 'sine'; oscillator.frequency.value = frequency; gain.gain.setValueAtTime(0.0001, at); gain.gain.exponentialRampToValueAtTime(peak, at + 0.01); gain.gain.exponentialRampToValueAtTime(0.0001, at + 0.5); oscillator.connect(gain); gain.connect(ac.destination); oscillator.start(at); oscillator.stop(at + 0.55); } } } } catch {}"
    "const tDur = (tm?.attributes?.duration ?? '').split(':').reduce((a, b) => a * 60 + Number(b), 0);"
    "const tLeft = Number.isFinite(tEnd) ? Math.max(0, Math.round((tEnd - Date.now()) / 1000)) : 0;"
    "const tzeit = Number.isFinite(tEnd) ? Math.floor(tLeft / 60) + ':' + String(tLeft % 60).padStart(2, '0') : '';"
    "const tstyle = Number.isFinite(tEnd) && tDur > 0 ? '--t-rest:' + Math.min(100, Math.max(0, 100 - 100 * tLeft / tDur)).toFixed(1) : '';"
    "const mood = waking ? 'aufwachen' : dozing ? 'gutenacht' : (speaking ? 'spricht' : {listening: 'hoeren', processing: 'denkt', responding: 'denkt'}[voice?.state])"
    " ?? (ringing ? 'klingelt' : jubel ? 'jubel' : bye || justAwake ? 'tschuess' : modus === 'Nacht' ? 'schlaf' : 'ruhe');"
    "const busy = speaking || (voice?.state ?? 'idle') !== 'idle';"
    "const watch = variables.watch;"
    "const hints = variables.hints;"
    "const offline = Object.entries(watch).filter(([id]) => !states[id] || ['unavailable', 'offline'].includes(states[id].state))"
    ".map(([, name]) => name + ' offline');"
    # Störungen (offline): besorgter Blick + auffälliger Hinweis. Pflege (Dyson): ruhiges Schild, nachts aus.
    "const shorten = (list) => list.length > 3 ? list.slice(0, 3).join(' · ') + ' · +' + (list.length - 3) : list.join(' · ');"
    "const problem = shorten(offline);"
    "const care = night ? '' : Object.entries(hints).filter(([id]) => states[id]?.state === 'on').map(([, text]) => text).join(' · ');"
    "const moodCalm = mood === 'ruhe' && problem ? 'sorge' : mood;"
    "const [geste, gesteDauer] = [['g-zwinkern', 1.8], ['g-umschauen', 3.6], ['g-gaehnen', 3.6], ['', 0], ['', 0]]"
    "[(Math.imul(Math.floor(Date.now() / 40000), 2654435761) >>> 0) % 5];"
    # +1 s: die Karte rendert im Sekundentakt, die Klasse muss die ganze Geste über gesetzt bleiben.
    "const moodNow = moodCalm === 'ruhe' && !night && geste && (Date.now() % 40000) / 1000 < gesteDauer + 1 ? 'ruhe ' + geste : moodCalm;"
    "const w = states[" + json.dumps(WEATHER_ENTITY) + "];"
    "const labels = " + json.dumps(WEATHER_LABELS, ensure_ascii=False) + ";"
    "const t = w?.attributes?.temperature;"
    "const weather = Number.isFinite(t) ? `${Math.round(t)} °C · ${labels[w.state] ?? w.state}` : '';"
    "const now = new Date();"
    "const clock = now.toLocaleTimeString('de-DE', {hour: '2-digit', minute: '2-digit'});"
    "const date = now.toLocaleDateString('de-DE', {weekday: 'long', day: 'numeric', month: 'long'});"
    "const render = this.homiRenderFace ??= (mood, wrap, busy, clock, date, weather, problem, care, jubel, tzeit, tstyle) => html`<div class=${wrap} style=${tstyle}>"
    + MUETZE_FACE.replace('"', '\\"') +
    "<svg class=\"tface-dach\" viewBox=\"0 0 1000 60\" preserveAspectRatio=\"none\" aria-hidden=\"true\">"
    "<rect class=\"eave-shadow\" x=\"0\" y=\"44\" width=\"1000\" height=\"10\"/>"
    "<path class=\"eave\" d=\"M0 0H1000V36Q1000 46 990 46H10Q0 46 0 36Z\"/>"
    "<rect class=\"eave-edge\" x=\"0\" y=\"38\" width=\"1000\" height=\"8\"/></svg><div class=\"tface-sterne\"></div>"
    "<svg class=\"tface-ant\" viewBox=\"0 0 60 40\" aria-hidden=\"true\">"
    "<path class=\"stick\" d=\"M30 36V14\"/><circle class=\"ball\" cx=\"30\" cy=\"9\" r=\"6\"/>"
    "<path class=\"wave\" d=\"M41 4q6 5 0 12\"/><path class=\"wave w2\" d=\"M47 0q10 9 0 20\"/>"
    "<path class=\"wave l\" d=\"M19 4q-6 5 0 12\"/><path class=\"wave l w2\" d=\"M13 0q-10 9 0 20\"/></svg>"
    + FACE_SVG +
    "<svg class=\"tface-schal\" viewBox=\"0 0 1600 170\" preserveAspectRatio=\"xMidYMax slice\" aria-hidden=\"true\">"
    "<path class=\"band\" d=\"M-20 92Q800 50 1620 92V190H-20Z\"/>"
    "<path class=\"rippe\" d=\"M-20 110Q800 68 1620 110\"/>"
    "<path class=\"streifen\" d=\"M-20 136Q800 94 1620 136\"/>"
    "<g class=\"ende\" transform=\"rotate(-12 1250 80)\"><path class=\"zipfel\" d=\"M1205 70h90l6 86h-102Z\"/><path class=\"zstreifen\" d=\"M1203 104h94M1202 128h97\"/><path class=\"franse\" d=\"M1212 156v14M1228 156v16M1244 156v14M1260 156v16M1276 156v14M1292 156v16\"/><path class=\"falte\" d=\"M1205 70q45 12 90 0\"/></g></svg>"
    "<div class=\"tface-info\"><div class=\"tface-clock\">${clock}</div><div class=\"tface-date\">${date}</div>"
    "<div class=\"tface-weather\">${weather}</div></div>"
    "<div class=\"tface-problem\" ?hidden=${!problem}>⚠ ${problem}</div>"
    "<div class=\"tface-care\" ?hidden=${!care || busy}>${care}</div>"
    "<div class=\"tface-jubel\">${jubel ? jubel + ': Druck fertig 🎉' : ''}</div></div>`;"
    "const cold = Number.isFinite(t) && t < 3;"
    "const sunny = w?.state === 'sunny' && Number.isFinite(t) && t > 20;"
    "const wrap = ['tface-wrap', homiHut, dozing && homiT2 && sinceWake >= 6 && sinceWake < 16 * 3600 ? 'sterndach' : '', waking ? 'aufwachen' : '', justAwake ? 'wach' : '', night ? 'nacht' : '', moodNow, cold ? 'schal' : '', sunny && !night ? 'sonnenbrille' : '', playing ? 'musik' : '', cleaning ? 'saugt' : '', tzeit ? 'timer' : ''].join(' ');"
    "return render(moodNow, wrap, busy, clock, date, weather, problem, care, jubel, tzeit, tstyle); ]]]"
)


def einkauf_view(assistent):
    """Einkaufsliste als eigene Seite (2026-12-09, B)."""
    heading = detail_head("Einkaufsliste", "Per Sprache: „Setz Milch auf die Einkaufsliste“, „Was steht drauf?“, „Hak Milch ab“.",
                          '<ha-icon icon="mdi:cart-outline" aria-hidden="true"></ha-icon>')
    liste = {"type": "todo-list", "entity": EINKAUF, "hide_create": False,
             "card_mod": {"style": """
:host { display: block; height: 100%; }
ha-card {
  display: flex;
  flex-direction: column;
  text-align: start;
  background: transparent;
  box-shadow: none;
  border: 0;
  --primary-text-color: var(--o-text);
  --secondary-text-color: var(--o-muted);
  --divider-color: var(--o-line);
  --ha-checkbox-border-color: var(--o-accent);
  --ha-checkbox-background-color: transparent;
  --ha-checkbox-background-color-hover: var(--o-soft);
  --ha-checkbox-checked-background-color: var(--o-accent);
  --ha-checkbox-checked-background-color-hover: var(--o-accent);
  --ha-checkbox-checked-icon-color: var(--o-badge);
}
ha-card .addRow { padding: 0 0 8px; flex: none; }
ha-sortable { display: block; flex: 1; min-height: 0; overflow-y: auto; overscroll-behavior-y: contain; }
ha-input, ha-list-item-option { --primary-color: var(--o-accent); }
ha-list-item-option { --disabled-text-color: var(--o-muted); }
.editRow {
  --ha-row-item-min-height: 52px;
  --ha-row-item-gap: 8px;
  --ha-row-item-padding-inline: 8px;
  font-size: 18px;
}
.completed .summary { color: var(--o-muted); text-decoration: line-through; }
.header ha-icon-button[slot="trigger"] { color: var(--o-text); }
.handle { color: var(--o-muted); }
.addRow .addButton {
  --ha-icon-button-size: 48px;
  color: var(--o-accent);
  --ha-color-on-disabled-quiet: var(--o-muted);
}
""" + ORBIT_INPUT_STYLE + """
.addRow ha-input { min-width: 0; --ha-color-form-background: var(--o-soft); }
.addRow ha-input::part(wa-base) { min-height: 52px; border-radius: 16px; }
"""}}
    sheet = detail_sheet([heading, liste])
    sheet["styles"]["card"] += [{"height": "100%"}, {"box-sizing": "border-box"}]
    sheet["styles"]["grid"] += [{"grid-template-rows": "auto minmax(0, 1fr)"}, {"height": "100%"}]
    sheet["styles"]["custom_fields"]["c1"] = FULL_WIDTH_FIELD + NATIVE_CARD_STYLES
    screen_card = detail_screen(assistent, "Übersicht", "homi", sheet)
    screen_card["styles"]["custom_fields"]["sheet"].append({"height": "70dvh"})
    return {"title": "Einkaufsliste", "path": "einkauf", "type": "panel", "subview": True,
            "back_path": "%s/homi" % BASE, "cards": [screen_card]}


def face_view(assistent, devices, ruhemodus):
    """Vollbild-Homi für das Tablet: Bildschirmschoner und Sprachbegleitung, Tippen führt zurück."""
    daten = face_daten(devices)
    bedingung = f"states['{ruhemodus}']?.state !== 'on' && " if ruhemodus else ""
    gesicht = FACE_JS.replace("__RUHEMODUS_BEDINGUNG__", bedingung)
    card = {
        "type": "custom:button-card", "template": "orbit_layout", "entity": VOICE_SENSOR,
        "variables": daten,
        "name": "Zum Dashboard", "tooltip": "Zum Dashboard", "disable_kbd": False,
        "tap_action": navigate("homi"),
        "triggers_update": VOICE_WATCH + ["sun.sun", "input_select.homi_modus", AUFGEWACHT, WEATHER_ENTITY, TABLET_TIMER]
                           + [eid for gruppe in daten.values() for eid in gruppe],
        "update_timer": "1s",
        "styles": {
            "card": [{"background": "#0b7f8a"}, {"cursor": "pointer"},
                     {"height": "calc(100dvh - var(--safe-area-inset-top, 0px) - var(--safe-area-inset-bottom, 0px))"}],
            "grid": [{"grid-template-areas": "'face'"}, {"place-items": "center"}],
            "custom_fields": {"face": [{"width": "100%"}, {"height": "100%"}, {"overflow": "visible"}]},
        },
        "custom_fields": {"face": mit_name(gesicht, assistent)},
        "extra_styles": LAYOUT_STYLES + FACE_CSS,
    }
    return {"title": f"{assistent} Gesicht", "path": "gesicht", "type": "panel", "subview": True,
            "back_path": "%s/homi" % BASE, "cards": [card]}


def erzeuge(bestand, beschreibung=None, *, oeffentlich=False):
    assistent = beschreibung.persoenlichkeit.name if beschreibung else STANDARD_NAME
    regeln = beschreibung.regeln if beschreibung else None
    rooms, favoriten = dashboard_daten(bestand, beschreibung.raeume if beschreibung else (), regeln)
    ruhemodus = "input_boolean.homi_ruhemodus"
    if regeln and not regeln.bisheriges_format:
        ruhemodus = regeln.nacht.entitaet if regeln.nacht else None
        if oeffentlich and ruhemodus:
            ruhemodus = "input_boolean.homi_ruhemodus"
    if oeffentlich:
        platzhalter(rooms, favoriten)
    devices = [d for r in rooms for d in r["devices"]]
    pfade = set()
    for dev in devices:
        if has_detail(dev):
            dev["path"] = eindeutig(geraetepfad(dev), pfade)

    # Gemeinsame Variablen der Button-Card-Vorlagen. Die HA-Geräte-ID
    # hat nur beim Zusammenführen der Entitäten eine Rolle gespielt.
    drucker = [d["e"] for d in devices if d["kind"] == "printer"]
    variablen = {
        "printers": {d["e"]: d["parts"] for d in devices + favoriten if d["kind"] == "printer"},
        "humidifiers": {d["e"]: d["parts"]["befeuchten"] for d in devices + favoriten if "befeuchten" in d["parts"]},
    }
    vorlagen = templates.copy()
    vorlagen["orbit_voice"] = {**templates["orbit_voice"], "name": f"{anzeigetext(assistent)}, hör zu"}
    for key, feld in (("orbit_bubble", "m"), ("orbit_active", "l")):
        felder = templates[key]["custom_fields"].copy()
        felder[feld] = mit_name(felder[feld], assistent)
        vorlagen[key] = {**templates[key], "custom_fields": felder}
    for key in ("orbit_layout", "orbit_node_base", "orbit_fav"):
        vorlagen[key] = {**templates[key], "variables": {**templates[key].get("variables", {}), **variablen}}

    views = [overview_view(assistent, rooms, favoriten, drucker, regeln)]
    views.extend(room_view(assistent, r) for r in rooms)
    views.extend(device_view(assistent, r, d) for r in rooms for d in r["devices"] if has_detail(d))
    views.extend([
        weather_view(assistent), face_view(assistent, devices, ruhemodus), einkauf_view(assistent),
        time_view(assistent, "Wecker", "wecker", "mdi:alarm",
                  time_controls(ALARM_CONTROLS_JS, [WECKZEIT, WECKER_AKTIV, WECKER_WIEDERHOLEN], extra_styles=ALARM_WHEEL_CSS)),
        time_view(assistent, "Timer", "timer", "mdi:timer-outline", time_controls(TIMER_CONTROLS_JS, [TABLET_TIMER], countdown=True)),
    ])
    return {"title": assistent, "button_card_templates": vorlagen,
            "kiosk_mode": {"hide_header": True, "hide_sidebar": True}, "views": views}


def dashboard_schreiben(pfad, inhalt):
    datei = NamedTemporaryFile(mode="w", encoding="utf-8", dir=pfad.parent, delete=False)
    temporaer = Path(datei.name)
    try:
        with datei:
            datei.write(inhalt)
        temporaer.replace(pfad)
    finally:
        temporaer.unlink(missing_ok=True)


def main():
    ordner = Path(__file__).resolve().parent
    oeffentlich = Path(sys.argv[1]) if len(sys.argv) > 1 else ordner / "dashboard-homi-orbit.json"
    lokal = ordner / "lokal" / oeffentlich.name
    if oeffentlich.resolve() == lokal.resolve():
        raise SystemExit("Öffentliche und lokale Dashboard-Ausgabe brauchen unterschiedliche Pfade.")

    bestand = lade_bestand()
    beschreibung = lade_beschreibung()
    config = erzeuge(bestand, beschreibung)
    lokaler_inhalt = json.dumps(config, ensure_ascii=False, indent=1)
    oeffentlicher_inhalt = json.dumps(erzeuge(bestand, beschreibung, oeffentlich=True), ensure_ascii=False, indent=1)
    befund = next(finde_befunde(oeffentlicher_inhalt), None)
    if befund:
        raise SystemExit(f"Öffentliche Dashboard-Ausgabe enthält einen vertraulichen Wert ({befund[0]}).")
    lokal.parent.mkdir(exist_ok=True)
    dashboard_schreiben(lokal, lokaler_inhalt)
    dashboard_schreiben(oeffentlich, oeffentlicher_inhalt)
    write_weather_scene_preview(ordner / "proben" / "wetter-szenen.html", config["title"])
    print("geschrieben:", oeffentlich, "und", lokal, "Ansichten:", len(config["views"]))


if __name__ == "__main__":
    main()
