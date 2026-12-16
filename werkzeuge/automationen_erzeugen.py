"""Erzeugt die privaten HA-Automationen offline aus Beschreibung und HA-Abbild."""

import json
import os
import re
from pathlib import Path

if __package__:
    from . import automationen_geraete as geraete, automationen_tablets as tablet
    from .automationen_bausteine import (Handys, aktion, ansage, automation, liste, tagsueber,
                                         vorlage, wechsel, zitat, zuordnung, zustand)
    from .ha_bestand import BESTAND, Fehler, json_schreiben
    from .zuhause import Zuhause, lade_zuhause
else:
    import automationen_geraete as geraete
    import automationen_tablets as tablet
    from automationen_bausteine import (Handys, aktion, ansage, automation, liste, tagsueber,
                                        vorlage, wechsel, zitat, zuordnung, zustand)
    from ha_bestand import BESTAND, Fehler, json_schreiben
    from zuhause import Zuhause, lade_zuhause


ZIEL = BESTAND.with_name("automationen.json")


def einkauf(name, handys):
    if not handys.empfaenger:
        return
    # Gemeinsamer Listentext und Sperrfrist aus #68.
    ziel = "todo.einkaufsliste"
    lesen = dict(aktion("todo.get_items", ziel, status="needs_action"), response_variable="listenstand")
    text = {"variables": {
        "anzahl": "{{ listenstand['todo.einkaufsliste']['items'] | count }}",
        "titel": "Einkaufsliste ({{ anzahl }})",
        "nachricht": r"""{%- set eintraege = listenstand['todo.einkaufsliste']['items'] -%}
{%- for eintrag in eintraege[:30] -%}
  • {{ eintrag.summary.splitlines() | join(' ') }}
  {{- '\n' if not loop.last or anzahl > 30 else '' -}}
{%- endfor -%}
{%- if anzahl > 30 -%}
  … und {{ anzahl - 30 }} weitere
{%- endif -%}""",
    }}
    nachricht = {"title": "{{ titel }}", "message": "{{ nachricht }}"}
    senden = [aktion(m.notify_dienst, optional=True, **nachricht) for m in handys.empfaenger]
    antwort = ("Ich habe die Einkaufsliste mit {{ 'einem Eintrag' if anzahl == 1 else anzahl ~ ' Einträgen' }}"
               " aufs Handy geschickt.")
    befehle = ["[bitte] (schick|schicke|sende) [mir|uns] [bitte] [die|meine|unsere] einkaufsliste "
               "[aufs|auf das|auf mein|ans] [handy|telefon|iphone]",
               "einkaufsliste aufs handy", "einkaufsliste (schicken|senden)"]
    yield automation("satz_einkaufsliste_handy", name + " Satz: Einkaufsliste aufs Handy",
                     [{"trigger": "conversation", "command": befehle}], [
        lesen, text, {"if": [vorlage("anzahl == 0")],
                      "then": [{"set_conversation_response": "Die Einkaufsliste ist leer."}],
                      "else": [*senden, {"set_conversation_response": antwort}]},
    ], mode="queued")
    sperre = ("{% set zuletzt = this.attributes.last_triggered %}\n"
              "{{ zuletzt is none or now().timestamp() - zuletzt.timestamp() >= 3 * 60 * 60 }}")
    for m in handys.empfaenger:
        k = m.kurzname.lower()
        yield automation("einkaufsliste_beim_gehen_" + k, f"{name}: Einkaufsliste beim Verlassen (Person {k.upper()})",
                         [wechsel(m.person_entitaet, f"person_{k}_gegangen", "not_home", vorher="home", minuten=2)],
                         [lesen, text, vorlage("anzahl > 0"), aktion(m.notify_dienst, **nachricht)], [
            {"condition": "numeric_state", "entity_id": ziel, "above": 0},
            {"condition": "template", "value_template": sperre},
        ])


def erinnerungen(name, nacht, haupt, handys):
    ziel = "todo.homi_erinnerungen"
    offen = ("{% set ns = namespace(l=[]) %}{% for i in r[" + zitat(ziel) + "]['items'] if i.due is defined %}"
             "{% set d = as_datetime(i.due) %}{% set d = d if d.tzinfo else as_local(d) %}"
             "{% if d <= now() + timedelta(seconds=20) %}"
             "{% set ns.l = ns.l + [dict(i, spaet=((now() - d).total_seconds() > 300))] %}"
             "{% endif %}{% endfor %}{{ ns.l }}")
    timer = "repeat.item.summary|lower is match('timer')"
    text = ("{{ ('Dein Timer ist abgelaufen.' if repeat.item.summary|lower == 'timer' else "
            "'Der Timer ' ~ repeat.item.summary ~ ' ist abgelaufen.') if " + timer
            + " else 'Erinnerung: ' ~ repeat.item.summary ~ '.' }}")
    beschreibung = "repeat.item.description|default('')"
    sat = ("{% set s = (" + beschreibung + ").split('|')[0] %}"
           "{{ s if s.startswith('assist_satellite.') and states(s) not in ['unavailable','unknown'] else "
           + zitat(haupt.assist) + " }}")
    sprechen = ansage("{{ sat }}", "{{ ansage }}{{ ' Etwas verspätet.' if repeat.item.spaet else '' }}")
    schritte = [
        {"variables": {"timer": "{{ " + timer + " }}", "ansage": text, "sat": sat,
                       "probe": "{{ '|test' in " + beschreibung + " }}"}},
        {"if": tagsueber(nacht), "then": [sprechen]} if nacht else sprechen,
        *handys.meldung("{{ 'Timer' if timer else 'Erinnerung' }}", "{{ ansage }}", test="{{ probe }}", optional=True),
        aktion("todo.remove_item", ziel, item="{{ repeat.item.uid }}"),
    ]
    return automation("erinnerungen_faellig", name + ": Erinnerungen und Timer ansagen", [
        {"trigger": "time_pattern", "seconds": "0"}, {"trigger": "homeassistant", "event": "start"},
    ], [
        dict(aktion("todo.get_items", ziel, status="needs_action"), response_variable="r"),
        {"variables": {"faellig": offen}}, {"repeat": {"for_each": "{{ faellig }}", "sequence": schritte}},
    ], [vorlage("states(" + zitat(ziel) + ")|int(0) > 0")], max_exceeded="silent")


def wetterbericht(wetter):
    wetterarten = {
        "sunny": "sonnig", "clear-night": "klar", "partlycloudy": "teils bewölkt", "cloudy": "bewölkt",
        "rainy": "Regen", "pouring": "starker Regen", "snowy": "Schnee", "snowy-rainy": "Schneeregen",
        "fog": "Nebel", "hail": "Hagel", "lightning": "Gewitter", "lightning-rainy": "Gewitter mit Regen",
        "windy": "windig", "windy-variant": "windig und bewölkt", "exceptional": "ungewöhnliches Wetter",
    }
    eintrag = "wetter[" + zitat(wetter) + "]"
    return ("{% set f = " + eintrag + ".forecast[0] if wetter is defined and " + eintrag
            + " is defined and " + eintrag + ".forecast else none %}{% set n = now() %}"
            "Es ist {{ n.hour }} Uhr{{ (' ' ~ n.minute) if n.minute else '' }}."
            "{% if f %} Das Wetter heute: {{ " + zuordnung(wetterarten) + ".get(f.condition, f.condition) }}, "
            "{% if f.templow is defined and (f.templow|round(0)) != (f.temperature|round(0)) %}"
            "{{ f.templow|round(0)|int }} bis {{ f.temperature|round(0)|int }} Grad"
            "{% else %}{{ 'um' if f.templow is defined else 'bis' }} {{ f.temperature|round(0)|int }} Grad{% endif %}."
            "{% if (f.precipitation_probability|default(0)|int(0)) >= 30 %} Regenwahrscheinlichkeit "
            "{{ f.precipitation_probability|int }} Prozent.{% endif %}{% endif %}")


def wecker(a, name, nacht, t):
    aktiv = "input_boolean.homi_wecker_aktiv"
    modus = "input_select.homi_modus"
    pegel = t.eid("number.assistant_volume")
    letzter = "input_text.homi_wecksatz_letzter"
    schritte = [
        aktion("input_boolean.turn_off", aktiv),
        {"if": [zustand(modus, "Nacht")],
         "then": [aktion("input_select.select_option", modus, option="Auto", optional=True)]},
        aktion("light.turn_on", t.eid("light.screen"), optional=True),
        aktion("select.select_option", t.seite, option=tablet.GESICHT, optional=True),
    ]
    if nacht:
        schritte.append({"if": [zustand(nacht.entitaet, "on")],
                         "then": [aktion("input_boolean.turn_off", nacht.entitaet)]})
    if a.wecklicht:
        schritte.append({"if": [zustand(a.wecklicht, "off")],
                         "then": [aktion("light.turn_on", a.wecklicht, brightness_pct=1, optional=True)]})
    schritte.extend([
        {"delay": {"seconds": 2}},
        aktion("input_datetime.set_datetime", "input_datetime.homi_aufgewacht", timestamp="{{ now().timestamp() }}"),
        {"delay": {"seconds": 6}},
        {"variables": {
            "saetze": list(a.wecksaetze),
            "nr": "{{ range(saetze|count)|reject('eq', states(" + zitat(letzter) + ")|int(-1))|list|random }}",
            "lautstaerke_tag": "{{ states(" + zitat(pegel) + ")|float(80) }}",
        }},
        aktion("input_text.set_value", letzter, value="{{ nr }}"),
        aktion("number.set_value", pegel, value=50, optional=True), {"delay": {"seconds": 1}},
        ansage(t.assist, "{{ saetze[nr|int] }}", False),
        aktion("number.set_value", pegel, value="{{ lautstaerke_tag }}", optional=True),
        dict(aktion("weather.get_forecasts", a.wetter, type="daily", optional=True), response_variable="wetter"),
        {"delay": {"seconds": 1}}, ansage(t.assist, wetterbericht(a.wetter), False),
    ])
    return automation("wecker", name + ": Wecker", [{"trigger": "time", "at": "input_datetime.homi_weckzeit"}],
                      schritte, [zustand(aktiv, "on")])


def begruessung(name, nacht, haupt, sauger):
    teile = ["{% set ns = namespace(t=[]) %}"]
    meldungen = []
    for k, automation_id, satz in [
        ("fertig", "homi_druck_fertig", "Ein Druck ist fertig geworden."),
        ("problem", "homi_drucker_wachter", "Ein Drucker hatte ein Problem, die Meldung steht auf dem Handy."),
    ]:
        teile.append("{% set " + k + " = state_attr('automation." + automation_id + "','last_triggered') %}")
        meldungen.append("{% if " + k + " and " + k + " > weg_seit %}"
                         "{% set ns.t = ns.t + [" + zitat(satz) + "] %}{% endif %}")
    teile.extend(meldungen)
    if sauger:
        a, b = [v.split(".")[1] for v in sauger]
        ende = [f"event.{a}_{suffix}" for suffix in
                ("clean_completed_e_8_6", "seg_clean_completed_e_8_18", "zone_clean_completed_e_8_15")]
        teile.extend([
            "{% set saros = as_datetime(states('sensor." + b + "_letztes_reinigungsende'), none) %}",
            "{% set saugi = " + liste(ende) + " | map('states') | map('as_datetime', none) | reject('none')"
            " | select('gt', weg_seit) | list %}",
            "{% set gesaugt = (['Saugi'] if saugi else []) + (['Saros'] if saros and saros > weg_seit else []) %}",
            "{% if gesaugt %}{% set ns.t = ns.t + [gesaugt | join(' und ') ~ "
            "(' hat' if gesaugt|count == 1 else ' haben') ~ ' gesaugt.'] %}{% endif %}",
        ])
        for v, sensor, ok, bezeichnung in [
            (sauger[0], a + "_fault_p_2_2", "0", "Saugi"),
            (sauger[1], b + "_staubsauger_fehler", "none", "Saros"),
        ]:
            teile.append("{% if is_state(" + zitat(v) + ",'error') or states('sensor." + sensor + "') not in ["
                         + zitat(ok) + ",'unknown','unavailable'] %}{% set ns.t = ns.t + ['"
                         + bezeichnung + " meldet einen Fehler.'] %}{% endif %}")
    teile.append("{{ ns.t | join(' ') }}")
    bereit = "text|trim != ''" + (" and is_state(" + zitat(nacht.entitaet) + ",'off')" if nacht else "")
    return automation("begruessung", name + ": Begrüßung beim Heimkommen",
                      [{"trigger": "numeric_state", "entity_id": "zone.home", "above": 0}], [
        {"variables": {"weg_seit": "{{ trigger.from_state.last_changed }}"}}, {"delay": {"seconds": 45}},
        {"variables": {"text": "".join(teile)}}, vorlage(bereit), ansage(haupt.assist, "Willkommen zurück. {{ text }}"),
    ], [
        vorlage("trigger.from_state is not none and trigger.from_state.state == '0' and "
                "(now() - trigger.from_state.last_changed).total_seconds() > 600"),
        *tagsueber(nacht), zustand(geraete.GAESTE, "off"),
    ], max_exceeded="silent")


def regeln(zuhause, bestand):
    a = zuhause.automationen
    name = zuhause.persoenlichkeit.name
    nacht = zuhause.regeln.nacht
    personen = [m.person_entitaet for m in zuhause.menschen if m.rolle != "gast"]
    handys = Handys.aus(zuhause)
    yield from einkauf(name, handys)
    if personen:
        yield from geraete.licht(a, name, nacht, personen)
    sauger = []
    if a.zweiter_sauger:
        erster = zuhause.anschluss.sauger_entitaet
        if not erster or not re.fullmatch(r"vacuum\.[a-z0-9_]+", erster) or erster == a.zweiter_sauger:
            raise ValueError("Für das Saugerpaar zwei verschiedene Sauger angeben.")
        sauger = [erster, a.zweiter_sauger]
        if a.saugfragen and handys.empfaenger:
            yield geraete.saugen(a, name, personen, handys, sauger)

    entitaeten = {e["entity_id"]: e for e in bestand.get("entities", [])}
    bereiche = {b["area_id"]: b["name"] for b in bestand.get("areas", [])}
    tablets = tablet.zuordnen(zuhause, entitaeten, bereiche)
    if not tablets:
        return
    haupt = tablets[0]
    for t in tablets:
        yield from tablet.einzelregeln(t, name, a.seiten_basis, nacht)
        if t.wecker:
            yield wecker(a, name, nacht, t)
    if nacht:
        yield tablet.ruhemodus(tablets, name, nacht)
    if handys.empfaenger:
        yield tablet.pflege(tablets, name, handys)
        yield tablet.ausfaelle(tablets, zuhause.persoenlichkeit, handys)
    kiosk = [t for t in tablets if not t.satellit.app]
    if kiosk:
        yield tablet.mitschrift(kiosk, name)
    yield erinnerungen(name, nacht, haupt, handys)
    yield begruessung(name, nacht, haupt, sauger)
    if sauger:
        yield geraete.sauger_meldungen(sauger, name, nacht, handys, haupt)
    yield from geraete.druck_fertig(entitaeten, name, haupt.satellit.notify_dienst)
    yield from geraete.dyson(entitaeten, bereiche, name, haupt.satellit.notify_dienst)


def erzeuge(zuhause: Zuhause, bestand: dict | None = None) -> list[dict]:
    configs = list(regeln(zuhause, bestand or {}))
    ids = set()
    for config in configs:
        k = config["id"]
        if not re.fullmatch("[a-z0-9_]+", k) or k in ids:
            raise ValueError("Ungültige oder doppelte Automations-ID.")
        ids.add(k)
        config["description"] = zuhause.automationen.beschreibungen.get(k, config["alias"])
    return configs


def lokal_erzeugen():
    pfad = Path(os.environ.get("HOMI_HA_BESTAND") or BESTAND)
    bestand = json.loads(pfad.read_text(encoding="utf-8-sig")) if pfad.exists() else None
    return erzeuge(lade_zuhause(), bestand)


def main():
    try:
        configs = lokal_erzeugen()
        json_schreiben(ZIEL, configs)
    except Fehler as fehler:
        raise SystemExit(str(fehler)) from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit("Automationen konnten nicht erzeugt werden. Beschreibung und HA-Abbild prüfen.") from None
    print(f"{len(configs)} Automationen in zuhause/automationen.json geschrieben.")


if __name__ == "__main__":
    main()
