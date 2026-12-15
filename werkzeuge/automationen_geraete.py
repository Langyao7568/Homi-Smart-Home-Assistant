"""Licht, Drucker und Pflegegeräte mit den Zielen des jeweiligen Zuhauses."""

import json
from pathlib import Path

if __package__:
    from .automationen_bausteine import (aktion, ansage, automation, fall, liste, tagsueber,
                                         vorlage, wechsel, zitat, zuordnung, zustand)
else:
    from automationen_bausteine import (aktion, ansage, automation, fall, liste, tagsueber,
                                        vorlage, wechsel, zitat, zuordnung, zustand)


GAESTE = "input_boolean.homi_gaeste"
URLAUB = "input_boolean.homi_urlaub"


def jemand_da(personen):
    return {"condition": "or", "conditions": [zustand(p, "home") for p in personen]}


def licht(a, name, nacht, personen):
    if a.lichter_aus:
        yield automation("alle_weg", name + ": Alle weg – Lichter aus", [
            {"trigger": "numeric_state", "entity_id": "zone.home", "below": 1, "for": {"minutes": 10}},
        ], [aktion("light.turn_off", list(a.lichter_aus))], [
            vorlage("trigger.from_state is not none and trigger.from_state.state | is_number"),
            zustand(personen, "not_home"), zustand(GAESTE, "off"),
        ])
    if not (a.abendlicht or a.szenenlichter):
        return
    lichter = liste(a.abendlicht)
    einleitung = ""
    if a.szenen:
        werte = ", ".join("(states(" + zitat(e) + ")|as_datetime(none))" for e in a.szenen)
        # Variablenname der alten HA-Vorlage bleibt beim Umstieg erhalten.
        einleitung = ("{% set buero_szene = " + werte + ("," if len(a.szenen) == 1 else "") + " %}"
                      "{% set frisch = buero_szene | reject('none') | select('>', now() - timedelta(hours=6))"
                      " | list | count > 0 %}")
        lichter += " + ([] if frisch else " + liste(a.szenenlichter) + ")"
    ziele = einleitung + "{% set l = " + lichter + " %}{{ l | select('is_state','off') | list }}"
    nachholen = ("is_state('sun.sun','below_horizon') and not state_attr('sun.sun','rising')"
                 " and (state_attr('sun.sun','elevation')|float(-90)) > -9 and "
                 "(this.attributes.last_triggered is none or "
                 "as_local(this.attributes.last_triggered).date() != now().date())")
    yield automation("abendlicht", name + ": Abendlicht", [
        {"trigger": "sun", "event": "sunset", "id": "sunset"},
        wechsel("sun.sun", "nachholen", "below_horizon"),
        {"trigger": "homeassistant", "event": "start", "id": "nachholen"},
    ], [
        {"variables": {"ziele": ziele}}, vorlage("ziele|count > 0"),
        aktion("light.turn_on", "{{ ziele }}", color_temp_kelvin=2700, brightness_pct=60, transition=10),
    ], [
        jemand_da(personen), *tagsueber(nacht),
        vorlage("now().timestamp() - (state_attr('input_datetime.homi_letzte_handschaltung','timestamp') or 0) > 1800"),
        zustand(URLAUB, "off"),
        {"condition": "or", "conditions": [{"condition": "trigger", "id": "sunset"}, vorlage(nachholen)]},
    ])


def druck_fertig(entitaeten, name, ziel):
    drucker = {}
    for eid, e in entitaeten.items():
        if not eid.endswith("_druckstatus") or not e.get("model"):
            continue
        aufgabe = eid.removesuffix("_druckstatus") + "_name_der_aufgabe"
        if aufgabe not in entitaeten:
            continue
        modell = e["model"]
        if modell in drucker:
            raise ValueError("Druckermodell im Abbild nicht eindeutig.")
        drucker[modell] = (eid, aufgabe)
    if not drucker:
        return
    trigger = [wechsel(drucker[m][0], m, "finish") for m in sorted(drucker)]
    aufgabe = ""
    for modell in sorted(drucker, reverse=True):
        wert = "states(" + zitat(drucker[modell][1]) + ")"
        aufgabe = wert + (" if trigger.id == " + zitat(modell) + " else " + aufgabe if aufgabe else "")
    titel = "{{ trigger.id }} ist fertig"
    text = "{{ aufgabe }} ist fertig gedruckt."
    yield automation("druck_fertig", name + ": Druck fertig", trigger, [
        {"variables": {"aufgabe": "{{ " + aufgabe + " }}"}},
        aktion(ziel, title=titel, message=name + " meldet: " + text),
        aktion("persistent_notification.create", title=titel, message=text,
               notification_id="druck_fertig_{{ trigger.id }}"),
    ], [vorlage("trigger.from_state is not none and trigger.from_state.state not in "
                "['unknown','unavailable','offline','finish']")], "queued")


def dyson(entitaeten, bereiche, name, ziel):
    for wasser, eintrag in entitaeten.items():
        if not wasser.endswith("_fehler_wasserstand") or eintrag.get("manufacturer") != "Dyson":
            continue
        prefix = wasser.removesuffix("_fehler_wasserstand")
        wechsel_id = prefix + "_filterwechsel"
        dauer = prefix.replace("binary_sensor.", "sensor.") + "_hepa_filter_lebensdauer"
        if wechsel_id not in entitaeten or dauer not in entitaeten:
            continue
        raum = bereiche.get(eintrag.get("area_id"))
        titel = name + ": Dyson" + (" im " + raum if raum else "")
        text = ("{% set w = is_state(" + zitat(wasser) + ",'on') %}"
                "{% set f = is_state(" + zitat(wechsel_id) + ",'on') %}"
                "{{ 'Der Wassertank vom Dyson ist leer. ' if w else '' }}"
                "{{ 'Der Dyson-Filter ist fast verbraucht (' ~ states(" + zitat(dauer)
                + ") ~ ' %), bitte wechseln.' if f else '' }}")
        offen = {"condition": "or", "conditions": [zustand(wasser, "on"), zustand(wechsel_id, "on")]}
        taeglich = {"condition": "and", "conditions": [{"condition": "trigger", "id": "taeglich"}, offen]}
        yield automation("dyson_pflege", name + ": Dyson braucht Pflege", [
            wechsel(wasser, "wasser", "on", minuten=2), wechsel(wechsel_id, "filter", "on"),
            {"trigger": "time", "at": "10:00:00", "id": "taeglich"},
        ], [{"variables": {"text": text}}, aktion(ziel, title=titel, message="{{ text }}")], [
            {"condition": "or", "conditions": [{"condition": "trigger", "id": ["wasser", "filter"]}, taeglich]},
        ], "queued")


def saugfrage(handys, tasten):
    if handys.skripte:
        return [aktion("script.homi_saugen_frage", ziel="beide")]
    knoepfe = [{"action": k, "title": w} for k, w in tasten.items()]
    return [aktion("input_boolean.turn_on", "input_boolean.homi_saugen_gefragt"),
            *[aktion(m.notify_dienst, message="Heute saugen?", data={"tag": "homi_saugen", "actions": knoepfe},
                     optional=True) for m in handys.empfaenger]]


def saugen(a, name, personen, handys, sauger):
    start, ende = a.saugzeiten
    gefragt, frei, aktiv = ("input_boolean.homi_saugen_" + k for k in ("gefragt", "freigegeben", "laeuft"))
    wahl = "input_select.homi_saugen_wahl"
    erlaubt = [zustand(GAESTE, "off"), zustand(URLAUB, "off")]
    auswahl = {"Saugi": [sauger[0]], "Saros": [sauger[1]], "Beide": sauger}
    tasten = {"SAUGEN_" + k.upper(): k for k in (*auswahl, "Nein")}
    frage = fall("frage", saugfrage(handys, tasten), jemand_da(personen), zustand(gefragt, "off"),
                 zustand(sauger, "docked"), *erlaubt)
    antwort = fall("antwort", [
        {"variables": {"wahl": "{{ " + zuordnung(tasten) + "[trigger.event.data.action] }}"}},
        {"if": [vorlage("wahl == 'Nein'")], "then": [aktion("input_boolean.turn_off", frei)],
         "else": [aktion("input_select.select_option", wahl, option="{{ wahl }}"),
                  aktion("input_boolean.turn_on", frei)]},
        *[aktion(m.notify_dienst, message="clear_notification", data={"tag": "homi_saugen"}, optional=True)
          for m in handys.empfaenger],
        aktion("persistent_notification.create", notification_id="homi_saugen", title="Saugen heute",
               message="{{ 'Heute wird nicht gesaugt.' if wahl == 'Nein' else 'Freigegeben: ' ~ wahl ~ "
                       "', sobald alle 15 Minuten weg sind.' }}"),
    ], vorlage("trigger.event.data.action in " + liste(tasten)))
    geraete = ",".join(zitat(k) + ":" + liste(v) for k, v in auswahl.items())
    namen = "".join(" | map('replace'," + zitat(v[0]) + "," + zitat(k) + ")"
                    for k, v in auswahl.items() if len(v) == 1)
    bereit = "{{ {" + geraete + "}[states(" + zitat(wahl) + ")] | select('is_state','docked') | list }}"
    abwesend = " and ".join("(now() - states." + p + ".last_changed).total_seconds() > 840" for p in personen)
    weg = fall("alle_weg", [
        {"variables": {"sauger": bereit}},
        aktion("input_boolean.turn_off", frei), vorlage("sauger|count > 0"),
        aktion("input_boolean.turn_on", aktiv), aktion("vacuum.start", "{{ sauger }}"),
        {"variables": {"namen": "{{ sauger" + namen + " | join(' und ') }}"}},
        *handys.meldung(name + " saugt", "{{ namen }} {{ 'saugt' if sauger|count == 1 else 'saugen' }} jetzt.",
                        leise=True, optional=True),
    ], zustand(personen, "not_home"), zustand(frei, "on"), {"condition": "time", "after": start, "before": ende},
        *erlaubt, vorlage(abwesend))
    heim = fall("heim", [
        {"variables": {"fahrend": "{{ " + liste(sauger) + " | select('is_state','cleaning') | list }}"}},
        aktion("input_boolean.turn_off", aktiv),
        {"if": [vorlage("fahrend|count > 0")], "then": [aktion("vacuum.return_to_base", "{{ fahrend }}")]},
    ], zustand(aktiv, "on"))
    reset = fall("reset", [aktion("input_boolean.turn_off", [frei, gefragt, aktiv])])
    fragen = [{"trigger": "time", "at": zeit, "id": "frage"} for zeit in a.saugfragen]
    integration = "mobile_app"
    return automation("saugen", name + ": Saugen, wenn alle weg sind", [
        fragen[0], {"trigger": "event", "event_type": integration + "_notification_action",
                    "event_data": {}, "id": "antwort"},
        wechsel(personen, "alle_weg", "not_home", minuten=15),
        {"trigger": "time", "at": start, "id": "alle_weg"}, wechsel(personen, "heim", "home"),
        {"trigger": "time", "at": "00:00:00", "id": "reset"}, *fragen[1:],
    ], [{"choose": [frage, antwort, weg, heim, reset]}], None, "queued")


def sauger_meldungen(sauger, name, nacht, handys, tablet):
    # Die geprüften Fehlerbedingungen und Meldungstexte aus dem Entwurf weiterverwenden.
    pfad = Path(__file__).resolve().parents[1] / "ha-config/automationen_entwurf/saugi-fehlalarm/nachher.json"
    muster = json.loads(pfad.read_text(encoding="utf-8-sig"))
    a, b = [v.split(".")[1] for v in sauger]
    variablen, meldung, _ = muster["actions"]
    test = "trigger.entity_id.split('.', 1)[1].startswith('SAUGER')"
    quelle = ("'roborock' in trigger.entity_id" if "roborock" in a and "roborock" not in b
              else test.replace("'SAUGER'", zitat(a)))
    werte = variablen["variables"]
    werte["text"] = werte["text"].replace(test, quelle)
    fertig = wechsel(sauger, "fertig", "docked", vorher=["cleaning", "returning"], minuten=1)
    return automation("sauger_meldungen", name + ": Sauger-Meldungen", [
        wechsel(sauger, "fehler_status", "error"),
        wechsel(f"sensor.{b}_staubsauger_fehler", "saros_fehler"),
        wechsel(f"sensor.{b}_dock_ladestation_fehler", "saros_station"),
        wechsel(f"binary_sensor.{b}_dock_schmutzwassertank", "saros_schmutz", "on"),
        wechsel(f"binary_sensor.{b}_dock_frischwassertank", "saros_frisch", "on"),
        wechsel(f"sensor.{a}_fault_p_2_2", "saugi_fehler"),
        wechsel(f"event.{a}_error_e_8_1", "saugi_fehler_ev"),
        wechsel(f"event.{a}_bin_full_e_8_7", "saugi_voll"), fertig,
    ], [
        variablen, *handys.meldung(**meldung["data"]),
        {"if": [vorlage("not ist_fertig"), {"condition": "numeric_state", "entity_id": "zone.home", "above": 0},
                *tagsueber(nacht), zustand(GAESTE, "off")], "then": [ansage(tablet.assist, "{{ text }}")]},
    ], muster["conditions"], "queued", max=10)
