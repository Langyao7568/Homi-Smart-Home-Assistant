"""Bringt gen_homi_orbit.py auf die überarbeitete Meer-Fassung (E2-Meer) und ergänzt die Karte „Gerade an“."""
import re
from pathlib import Path

p = Path(__file__).with_name("gen_homi_orbit.py")
t = p.read_text(encoding="utf-8")

def rep(old, new, count=1):
    global t
    assert t.count(old) >= 1, "nicht gefunden: " + old[:70]
    t = t.replace(old, new) if count == 0 else t.replace(old, new, count)

# Statuswörter in Satzschreibung
rep("""return 'OFFLINE';const v""", """return 'Offline';const v""")
rep("""if(v!=='on')return 'AUS';""", """if(v!=='on')return 'Aus';""")
rep("""+' %':'AN';}""", """+' %':'An';}""")
rep("""return v==='on'?'AN':'AUS';""", """return v==='on'?'An':'Aus';""")
rep("""return 'SZENE';""", """return 'Szene';""")
rep("""({docked:'STATION',cleaning:'SAUGT',returning:'ZURÜCK',paused:'PAUSE',idle:'BEREIT',error:'FEHLER'})[v]||v.toUpperCase();""",
    """({docked:'Station',cleaning:'Saugt',returning:'Fährt zurück',paused:'Pause',idle:'Bereit',error:'Fehler'})[v]||v;""")
rep("""({on:'AN',playing:'SPIELT',paused:'PAUSE',idle:'BEREIT',off:'AUS',standby:'STANDBY',buffering:'LÄDT'})[v]||v.toUpperCase();""",
    """({on:'An',playing:'Spielt',paused:'Pause',idle:'Bereit',off:'Aus',standby:'Standby',buffering:'Lädt'})[v]||v;""")
rep("""return v.toUpperCase();};""", """return v;};""")
rep("""'>OFFLINE</span>`""", """'>Offline</span>`""")
rep("""${n ? n + ' AKTIV' : 'RUHIG'}""", """${n ? n + ' an' : 'Ruhig'}""")
rep("""return n ? `● ${n} AKTIV` : '○ RUHIG';""", """return n ? `${n} Geräte an` : 'Alles aus';""")
rep('"name": "HOMI, HÖR ZU"', '"name": "Homi, hör zu"')
rep('label_card("FAVORITEN")', 'label_card("Favoriten")')

# Nacht: tiefes Meeresblau statt Fast-Schwarz, Akzent ohne Neon
rep("{bg:'#03070c',glass:'rgba(255,255,255,0.05)',line:'rgba(120,200,210,0.22)',text:'#e8f6f8',muted:'#7f98a3',accent:'#3fe0e8',soft:'rgba(63,224,232,0.10)',roof:'#2aa9b0',core:'rgba(63,224,232,0.06)',glow:'rgba(63,224,232,0.18)',ok:'#5ef0a8',badge:'#03070c'}",
    "{bg:'#0f2a33',glass:'rgba(255,255,255,0.05)',line:'rgba(120,200,210,0.22)',text:'#e8f6f8',muted:'#7f98a3',accent:'#5cc6cd',soft:'rgba(92,198,205,0.10)',roof:'#2aa9b0',core:'rgba(92,198,205,0.07)',glow:'rgba(92,198,205,0.18)',ok:'#7fd3a4',badge:'#0f2a33'}")
# Kein Glühen, keine Mono-Schrift, keine Sperrung
rep('"radial-gradient(circle at 50% 50%, var(--o-glow) 0%, transparent 45%), var(--o-bg)"', '"var(--o-bg)"')
rep("--o-mono: 'JetBrains Mono', ui-monospace, monospace;", "--o-mono: 'Space Grotesk', system-ui, sans-serif;")
rep(" box-shadow: 0 0 24px var(--o-glow);", "")
rep(" box-shadow: 0 0 40px var(--o-glow), inset 0 0 30px var(--o-glow);", "")
t = re.sub(r', \{"letter-spacing": "[12]px"\}', "", t)
rep(" letter-spacing: 2px; margin-bottom: 8px;", " margin-bottom: 8px;")

# Uhr: Statuszeile weg, kein Mittelpunkt
rep('"● HOMI ONLINE\\n\\n"\n', "")
rep('"p:first-child { color: var(--o-accent); font: 500 calc(12px * var(--o-s, 1))/1 var(--o-mono); margin-bottom: 8px; }\\n"\n', "")
rep("°C · {{ wetter", "°C, {{ wetter")

# Karte „Gerade an“: alle aktiven Geräte aller Räume
rep('''    "orbit_roomoff": {''', '''    "orbit_active": {
        "triggers_update": "all",
        "template": "orbit_layout",
        "variables": {"items": []},
        "custom_fields": {
            "h": "Gerade an",
            "l": "[[[ " + ACTIVE_JS + "const on = variables.items.filter((x) => act(x.e)); if (!on.length) return `<div class='row'><span>Alles aus</span><span class='r'>Homi ruht</span></div>`; const rows = on.slice(0, 5).map((x) => `<div class='row'><span>${x.n}</span><span class='r'>${x.r}</span></div>`).join(''); return rows + (on.length > 5 ? `<div class='row more'>und ${on.length - 5} weitere</div>` : ''); ]]]",
        },
        "styles": {
            "card": [{"height": "auto"}, {"padding": "%s %s" % (s(12), s(14))}, {"border-radius": s(20)}, {"background": "var(--o-glass)"},
                     {"border": "1px solid var(--o-line)"}],
            "grid": [{"grid-template-areas": "'h' 'l'"}, {"grid-template-columns": "minmax(0, 1fr)"}, {"row-gap": s(6)}, {"height": "auto"}],
            "custom_fields": {"h": [{"justify-self": "start"}, {"font": "600 %s/1.2 var(--o-font)" % s(17)}, {"color": "var(--o-text)"}],
                              "l": [{"justify-self": "stretch"}, {"text-align": "left"}]},
        },
        "extra_styles": (".row { display: flex; justify-content: space-between; gap: 8px; padding: %s 0; border-top: 1px solid var(--o-line);"
                         " font: 500 %s/1.2 var(--o-font); color: var(--o-text); }\\n"
                         ".row .r { color: var(--o-muted); white-space: nowrap; }\\n.row.more { color: var(--o-muted); }") % (s(7), s(15)),
    },
    "orbit_roomoff": {''')
rep('''    right = column(stack([label_card("Favoriten")] + [fav_card(f) for f in FAVORITES]), None, VOICE)''',
    '''    items = [{"e": d["e"], "n": d["name"] if d["kind"] != "light" else "Licht " + d["name"], "r": r["name"]}
             for r in ROOMS for d in r["devices"] if d["kind"] != "scene" and not d.get("safe")]
    active = {"type": "custom:button-card", "template": "orbit_active", "variables": {"items": items}}
    right = column(stack([label_card("Favoriten")] + [fav_card(f) for f in FAVORITES] + [active]), None, VOICE)''')

p.write_text(t, encoding="utf-8")
left = re.findall(r"'[A-ZÄÖÜ]{3,}[^']*'", t)
print("ok; verbleibende Großschrift-Strings:", [x for x in left if x not in ("'WLAN'",)][:10])
