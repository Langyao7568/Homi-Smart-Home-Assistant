"""Erzeugt Farbvarianten des Entwurfs E2 (Raum-Orbit) je Palette in Tag und Nacht und trägt sie ins Canvas ein."""
import json
import re
from pathlib import Path

SRC = Path(__file__).with_name("project")
BASIS = (SRC / "OrbitRaeume.dc.html").read_text(encoding="utf-8")

def modus(bg, glass, line, text, muted, accent, rgb, ok, badge, uhr):
    return (f"{{ bg: '{bg}', glass: '{glass}', line: '{line}', text: '{text}', muted: '{muted}', accent: '{accent}', "
            f"accentSoft: 'rgba({rgb},0.10)', roof: '{accent}', core: 'rgba({rgb},0.07)', glow: 'rgba({rgb},0.18)', "
            f"ok: '{ok}', badgeText: '{badge}', uhr: '{uhr}' }}")

PALETTEN = {
    "Meer": ("Meer (Türkis)",
        modus("#eaf1f4", "rgba(255,255,255,0.8)", "rgba(14,154,167,0.25)", "#0d2430", "#5a7380", "#0aa3ae", "10,163,174", "#13a865", "#ffffff", "14:30"),
        modus("#0f2a33", "rgba(255,255,255,0.05)", "rgba(120,200,210,0.22)", "#e8f6f8", "#7f98a3", "#5cc6cd", "92,198,205", "#7fd3a4", "#0f2a33", "22:45")),
    "Fjord": ("Fjord (Schieferblau)",
        modus("#e3e9f1", "rgba(255,255,255,0.82)", "rgba(61,111,182,0.25)", "#16233a", "#5b6b85", "#3d6fb6", "61,111,182", "#2f9a6a", "#ffffff", "14:30"),
        modus("#141d2e", "rgba(255,255,255,0.05)", "rgba(140,170,220,0.22)", "#e9eef8", "#8592ab", "#7fa6e2", "127,166,226", "#7fcfa2", "#141d2e", "22:45")),
    "Moos": ("Moos (Waldgrün)",
        modus("#e7ece1", "rgba(255,255,255,0.8)", "rgba(80,125,55,0.25)", "#1e2a1b", "#5f6d58", "#4f8233", "79,130,51", "#2f8f6a", "#ffffff", "14:30"),
        modus("#162016", "rgba(255,255,255,0.05)", "rgba(160,200,130,0.2)", "#ebf2e6", "#8b9a84", "#9cc47a", "156,196,122", "#9fd9b0", "#162016", "22:45")),
    "Pflaume": ("Pflaume (Beere)",
        modus("#eee6ee", "rgba(255,255,255,0.8)", "rgba(132,74,128,0.25)", "#2a1a2a", "#6e5a6d", "#844a80", "132,74,128", "#2f9a6a", "#ffffff", "14:30"),
        modus("#221624", "rgba(255,255,255,0.05)", "rgba(210,160,205,0.2)", "#f4eaf3", "#a08ea0", "#d197cb", "209,151,203", "#8fd3a8", "#221624", "22:45")),
    "Bernstein": ("Bernstein (Honig)",
        modus("#ebe4d6", "rgba(255,255,255,0.75)", "rgba(176,112,20,0.28)", "#2b2112", "#6f6250", "#a8650c", "168,101,12", "#3b8f5c", "#ffffff", "14:30"),
        modus("#1e1912", "rgba(255,255,255,0.05)", "rgba(230,170,80,0.22)", "#f6efe2", "#a39784", "#e3a440", "227,164,64", "#9fd3a2", "#1e1912", "22:45")),
}

canvas_p = SRC / "canvas.json"
canvas = json.loads(canvas_p.read_text(encoding="utf-8"))
y0 = 8000
for i, (key, (titel, tag, nacht)) in enumerate(PALETTEN.items()):
    block = f"const MODES = {{\n  Tag:   {tag},\n  Nacht: {nacht}\n}};"
    t = re.sub(r"const MODES = \{.*?\n\};", lambda m: block, BASIS, flags=re.S)
    t = re.sub(r"<title>.*?</title>", f"<title>Entwurf E2 Farbe {key}</title>", t)
    for m in ("Tag", "Nacht"):
        name = f"E2-{key}{'' if m == 'Tag' else '-Nacht'}.dc.html"
        out = re.sub(r'"default":"(Tag|Nacht)"', f'"default":"{m}"', t)
        (SRC / name).write_text(out, encoding="utf-8")
        canvas["boards"][name] = {"x": 0 if m == "Tag" else 1360, "y": y0 + i * 900, "w": 1280, "h": 800,
                                  "title": f"E2 Farbe {titel} – {m}"}
        if name not in canvas["order"]:
            canvas["order"].append(name)
canvas["notes"]["farben"] = {"x": 0, "y": y0 - 200, "text": "E2 in Farben: links Tag, rechts Nacht – Homi behält seine Farben", "kind": "title2", "maxW": 2640}
canvas_p.write_text(json.dumps(canvas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("Varianten:", len(PALETTEN) * 2)
