"""Entfernt typische KI-Merkmale aus den Orbit-Entwürfen (Mono-Labels, Großbuchstaben, Neon-Glow, Fast-Schwarz)."""
import re
from pathlib import Path

SRC = Path(__file__).with_name("project")

def satz(s: str) -> str:
    t = s.lower()
    t = t[:1].upper() + t[1:]
    return t.replace("homi", "Homi").replace("wlan", "WLAN")

for name in ["Orbit", "OrbitRaeume", "OrbitRaum"]:
    p = SRC / f"{name}.dc.html"
    t = p.read_text(encoding="utf-8")
    t = t.replace("&family=JetBrains+Mono:wght@400;500", "")
    t = t.replace("font-family: 'JetBrains Mono', monospace; ", "")
    t = t.replace(" 'JetBrains Mono', monospace", " 'Space Grotesk', sans-serif")
    t = re.sub(r" letter-spacing: [12]px;", "", t)
    t = re.sub(r";? ?box-shadow: 0 0 \d+px \{\{glow\}\}(, inset 0 0 \d+px \{\{glow\}\})?", "", t)
    t = re.sub(r'<div style="position: absolute;[^"]*radial-gradient[^"]*"></div>\n?', "", t)
    t = t.replace("● HOMI ONLINE · 6 RÄUME", "Homi passt auf 6 Räume auf")
    t = t.replace("◷ ", "um ")
    t = t.replace(" · ", ", ")
    # Großbuchstaben-Labels in Satzschreibung
    t = re.sub(r">([A-ZÄÖÜ][A-ZÄÖÜß ,]+)<", lambda m: ">" + satz(m.group(1)) + "<", t)
    # Homi behält seine Originalfarben
    t = re.sub(r'(<path d="M14 44 L48 16 L82 44[^"]*" fill=")\{\{roof\}\}', r"\g<1>#0b6f78", t)
    t = t.replace('<rect x="18" y="42" width="60" height="48" rx="16" fill="{{accent}}">', '<rect x="18" y="42" width="60" height="48" rx="16" fill="#0e9aa7">')
    t = t.replace('<path d="M48 6v10" stroke="{{accent}}"', '<path d="M48 6v10" stroke="#0e9aa7"')
    t = t.replace('<circle cx="48" cy="6" r="4" fill="{{accent}}">', '<circle cx="48" cy="6" r="4" fill="#0e9aa7">')
    t = t.replace('<path d="M60 4q6 4 0 10M66 0q10 7 0 18" stroke="{{accent}}"', '<path d="M60 4q6 4 0 10M66 0q10 7 0 18" stroke="#0e9aa7"')
    # Nacht: tiefes Meeresblau statt Fast-Schwarz, Akzent ohne Neon
    t = t.replace("bg: '#03070c'", "bg: '#0f2a33'").replace("badgeText: '#03070c'", "badgeText: '#0f2a33'")
    t = t.replace("'#3fe0e8'", "'#5cc6cd'").replace("rgba(63,224,232,", "rgba(92,198,205,")
    t = t.replace("ok: '#5ef0a8'", "ok: '#7fd3a4'")
    p.write_text(t, encoding="utf-8")
    left = re.findall(r">([A-ZÄÖÜ]{2,}[^<]*)<", t)
    print(name, "Rest-Großschrift:", left, "Mono:", t.count("JetBrains"), "Glow:", t.count("{{glow}}"))
