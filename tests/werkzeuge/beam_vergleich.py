# -*- coding: utf-8 -*-
"""Vergleich Whisper-Erkennung (beam_size 1) gegen Lauf 1 (beam_size 5): gleiche Texte, Stimme -> Whisper.
Zusaetzlich typische Befehle. Token aus HA_TOKEN, wird nie ausgegeben. Spielt nichts ab."""
import json, os, re, sys, time
sys.argv = sys.argv[:1]
import importlib.util
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("tt", os.path.join(here, "tts_test.py"))
src = open(os.path.join(here, "tts_test.py"), encoding="utf-8").read().split("\ndef run(")[0]
ns = {"__file__": os.path.join(here, "tts_test.py")}
exec(compile(src, "tts_test_kopf", "exec"), ns)
tts, stt = ns["tts"], ns["stt"]


def norm(s):
    return re.sub(r"[^a-zäöüß0-9 ]", "", (s or "").lower()).split()


def gleich(a, b):
    return norm(a) == norm(b)


alt = {r["text"]: r for r in json.load(open(os.path.join(here, "tts_result1.json"), encoding="utf-8"))}
befehle = ["Schalte das Licht im Büro an.", "Schalte das Licht im Wohnzimmer aus.", "Mach das Licht im Bad blau.",
           "Dimme das Licht im Wohnzimmer auf vierzig Prozent.", "Wie wird das Wetter morgen?", "Wo ist Saugi gerade?",
           "Ist Person B zu Hause?", "Stell das Bürolicht auf warmweiß.", "Schalte das Nachtlicht an.", "Gute Nacht.",
           "Alles aus.", "Was druckt der X1C gerade?", "Setz Milch auf die Einkaufsliste.", "Wie spät ist es?",
           "Schalte das Licht im Waschraum an.", "Mach das Licht im Schlafzimmer aus."]
out = []
for text in list(alt) + befehle:
    try:
        data, _, _, t_tts = tts(text, False)
        hoert, _, t_stt = stt(data)
    except Exception as e:  # noqa
        print("FEHLER %r: %s" % (text, e), flush=True)
        continue
    a = alt.get(text)
    row = {"text": text, "neu": hoert, "neu_ok": gleich(text, hoert), "t_stt": round(t_stt, 2)}
    if a:
        row.update(alt=a.get("stt"), alt_ok=gleich(text, a.get("stt")), t_stt_alt=a.get("t_stt"))
    out.append(row)
    print("%s %s | %s -> %r%s" % ("ok  " if row["neu_ok"] else "ABW ", ("(alt ok)  " if row.get("alt_ok") else "(alt ABW) ") if a else "(Befehl)  ",
                                   text, hoert, "" if not a or row.get("alt_ok") else "  [alt: %r]" % a.get("stt")), flush=True)
json.dump(out, open(os.path.join(here, "beam_vergleich.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
v = [r for r in out if "alt_ok" in r]
b = [r for r in out if "alt_ok" not in r]
print("Vergleichssaetze: neu %d/%d woertlich, alt %d/%d | Befehle neu %d/%d | STT-Zeit neu %.2f s, alt %.2f s" % (
    sum(r["neu_ok"] for r in v), len(v), sum(r["alt_ok"] for r in v), len(v), sum(r["neu_ok"] for r in b), len(b),
    sum(r["t_stt"] for r in v) / max(1, len(v)), sum(r["t_stt_alt"] or 0 for r in v) / max(1, len(v))))
