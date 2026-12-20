"""Rechenbeispiele aus cpu-allein. Keine neuen Systemzeitmessungen."""
import json
import math
from statistics import mean

from auswerten import kennzahlen, pruefe_antwort
from messen import ANTWORTEN, server
from profil import ALT, tabelle
from prototyp import FEST


def p90(x):
    return sorted(x)[math.ceil(.9*len(x))-1]


def grenze(row):
    # Selbst mit perfekter Vorhersage muss am Anfang jedes Paket rechtzeitig eintreffen.
    times = row["zeiten_s"]
    pos = 0
    start = 0
    for i, (t, n) in enumerate(zip(times, row["samples"], strict=True)):
        if not i:
            t -= server.start_delay(n, None)
        start = max(start, t-pos/row["rate"])
        pos += n
    return start+row["stille_ms"]/1000


def rechnung():
    result, cache = [], []
    frei = {i for i,t in enumerate(ANTWORTEN) if t in FEST}
    assert frei == {0,1,5,6,10,14}
    for t, m in ((4,"last"),(4,"frei"),(4,"4k"),(4,"2k-smt"),(8,"frei")):
        runs = [json.loads((ALT/f"messdaten/qwen06-{t}-{m}-{i}.json").read_bytes()) for i in (1,2,3)]
        alle = [x for r in runs for x in r["messungen"]]
        for x in alle:
            pruefe_antwort(x)
        alt = kennzahlen(runs, "gesamt")
        ohne = [x["ton_s"]-server.start_delay(x["samples"][0], None) for x in alle]
        ideal = [grenze(x) for x in alle]
        misses = [x for x in alle if x["satz"] not in frei]
        # Cache idealisiert: kein TCP-Overhead, PCM einschließlich des Originalvorlaufs.
        cache_ton = [x["stille_ms"] if x["satz"] in frei else 1000*x["ton_s"] for x in alle]
        result.append(dict(threads=t, modus=m, n=len(alle), p90_ms=round(alt["ton_p90_ms"],2),
                           rtf=round(alt["rtf"],4), unterlaeufe=alt["unterlaeufe"],
                           p90_ohne_wartezeit_ms=round(1000*p90(ohne),2),
                           p90_lueckenlos_ms=round(1000*p90(ideal),2),
                           innerhalb_s=sum(v<=1 for v in ideal),
                           p90_cache_ms=round(p90(cache_ton),2),
                           ton_cache_ms=round(mean(cache_ton),2),
                           rtf_cache=round(sum(x["gesamt_s"] for x in misses)/alt["audio_s"],4),
                           unterlaeufe_cache=sum(x["luecken"] for x in misses),
                           prozent_zeit_sparen=round(100*(1-.8/alt["rtf"]),2)))
        if t==4 and m=="last":
            for i, text in enumerate(ANTWORTEN):
                x = [r for r in alle if r["satz"]==i]
                cache.append(dict(satz=i, fest=int(text in FEST), bytes=sum(x[0]["samples"])*2,
                                  ton_ms=round(1000*mean(v["ton_s"] for v in x),2),
                                  ideal_ms=round(1000*mean(map(grenze, x)),2),
                                  unterlaeufe=sum(v["luecken"] for v in x)))
    tabelle("spielraum",result)
    tabelle("satzcache",cache)


if __name__=="__main__":
    rechnung()
