"""Rendert .dc.html-Entwuerfe lokal zu statischen HTML-Seiten (je Modus), damit man sie im Browser pruefen kann."""
import re
from pathlib import Path

SRC = Path(__file__).with_name("project")
OUT = Path(__file__).with_name("preview")
OUT.mkdir(exist_ok=True)
FILES = ["E2-Meer", "E2-Fjord", "E2-Moos", "E2-Pflaume", "E2-Bernstein", "Orbit", "OrbitRaeume", "OrbitRaum", "Grundriss", "Schaltwand", "HomisWelt", "Holo"]

links = []
for name in FILES:
    p = SRC / f"{name}.dc.html"
    if not p.exists():
        continue
    t = p.read_text(encoding="utf-8")
    body = re.search(r"<x-dc>(.*)</x-dc>", t, re.S).group(1)
    helmet = re.search(r"<helmet>(.*?)</helmet>", body, re.S)
    head = helmet.group(1) if helmet else ""
    body = body.replace(helmet.group(0), "") if helmet else body
    modes_src = re.search(r"const MODES = \{(.*?)\n\};", t, re.S).group(1)
    for mode, block in re.findall(r"(\w+):\s*\{([^}]*)\}", modes_src):
        vals = dict(re.findall(r"(\w+):\s*'([^']*)'", block))
        html = re.sub(r"\{\{(\w+)\}\}", lambda m: vals.get(m.group(1), m.group(0)), body)
        out = OUT / f"{name}-{mode}.html"
        out.write_text(f"<!doctype html><html lang='de'><head><meta charset='utf-8'>{head}</head><body style='margin:0'>{html}</body></html>", encoding="utf-8")
        links.append(f"<li><a href='{out.name}'>{out.name}</a></li>")
(OUT / "index.html").write_text("<!doctype html><meta charset='utf-8'><ul>" + "".join(links) + "</ul>", encoding="utf-8")
print(len(links), "Seiten")

