"""Automationen der Wand-Tablets und gemeinsame Regeln für die Satelliten."""

from dataclasses import dataclass

if __package__:
    from .automationen_bausteine import (aktion, ansage, automation, fall, tagsueber, vorlage,
                                         wechsel, zitat, zuordnung, zustand)
    from .zuhause import Satellit
else:
    from automationen_bausteine import (aktion, ansage, automation, fall, tagsueber, vorlage,
                                        wechsel, zitat, zuordnung, zustand)
    from zuhause import Satellit


GESICHT = "dashboard-homi/gesicht"
STIMME = "esphome.kiosk_satellite_voice"
NICHT_DA = ["offline", "unavailable", "unknown"]


@dataclass(frozen=True)
class Tablet:
    satellit: Satellit
    geraet: str | None
    raum: str
    wecker: bool

    @property
    def kennung(self):
        nr = self.satellit.nummer
        return "tablet" if nr == 1 else f"tablet{nr}"

    @property
    def zusatz(self):
        return "" if self.satellit.nummer == 1 else " " + self.raum

    def eid(self, feld):
        if self.satellit.app:
            raise ValueError("Keine Präfix-Ableitung für die Homi-App.")
        domaene, suffix = feld.split(".")
        return f"{domaene}.{self.satellit.geraetepraefix}_{suffix}"

    @property
    def assist(self):
        if self.satellit.app:
            return self.satellit.app.assist_satellite
        return self.eid("assist_satellite.assist_satellit")

    @property
    def strom(self):
        if app := self.satellit.app:
            return app.battery, app.charging
        return self.eid("sensor.battery"), self.eid("binary_sensor.charging")

    @property
    def seite(self):
        return self.eid("select.dashboard_view")


def zuordnen(zuhause, entitaeten, bereiche):
    """Die Nummer bestimmt die HA-IDs. App-Geräte löst HA erst beim Ereignis auf."""
    tablets = []
    for s in zuhause.satelliten:
        if s.nummer is None:
            continue
        quelle = s.app.assist_satellite if s.app else f"sensor.{s.geraetepraefix}_voice_satellite"
        sensor = entitaeten.get(quelle, {})
        geraet = sensor.get("device_id")
        raum = bereiche.get(sensor.get("area_id"))
        if s.app:
            raum = raum or s.raum or s.kurzname.capitalize()
            if zuhause.automationen.wecker == s.kurzname:
                raise ValueError("Der Wecker braucht die Lautstärke- und Seitenauswahl von Kiosk Satellite.")
        if (not geraet and not s.app) or not raum or (geraet and any(t.geraet == geraet for t in tablets)):
            raise ValueError("Tablet-Gerät oder Bereich fehlt oder ist nicht eindeutig.")
        tablets.append(Tablet(s, geraet, raum, zuhause.automationen.wecker == s.kurzname))
    if zuhause.automationen.wecker and not any(t.wecker for t in tablets):
        raise ValueError("automationen.wecker verweist auf kein Tablet.")
    return sorted(tablets, key=lambda t: t.satellit.nummer)


def einzelregeln(t, name, basis, nacht):
    titel = name + " Tablet" + t.zusatz + ": "
    # Ohne aktuelle Seite und letzte Berührung würde die App die Bedienung unterbrechen.
    if not t.satellit.app:
        yield from kiosk_seiten(t, titel, basis)
    yield sprechsignal(t, titel)
    yield waechter(t, name)
    if t.satellit.timer_entitaet:
        schritte = []
        if not t.satellit.app:
            schritte.append(aktion("select.select_option", t.seite, option=GESICHT, optional=True))
        schritte.extend(tagsueber(nacht))
        if not t.satellit.app:
            schritte.append({"delay": {"seconds": 5}})
        schritte.append(ansage(t.assist, "Dein Timer ist abgelaufen.", False))
        yield automation(t.kennung + "_timer_ansagen", name + ": Tablet-Timer ansagen" + t.zusatz,
                         [{"trigger": "event", "event_type": "timer.finished",
                           "event_data": {"entity_id": t.satellit.timer_entitaet}}],
                         schritte, max_exceeded="silent")


def kiosk_seiten(t, titel, basis):
    stimme = t.eid("sensor.voice_satellite")
    seite = "states(" + zitat(t.eid("sensor.current_page")) + ")"
    kontakt = "states(" + zitat(t.eid("sensor.last_interaction")) + ")"
    zeigen = aktion("select.select_option", t.seite, option=GESICHT)
    inaktiv = (kontakt + " not in ['unknown','unavailable'] and now() - as_datetime("
               + kontakt + ") > timedelta(minutes=3)")
    frei = "'gesicht' not in " + seite + " and states(" + zitat(stimme) + ") == 'idle'"
    yield automation(t.kennung + "_schoner", titel + "Bildschirmschoner-Gesicht",
                     [{"trigger": "template", "value_template": "{{ " + inaktiv + " }}"}],
                     [zeigen], [vorlage(frei)])

    pfad = seite + (".split(" + zitat(basis) + ")[-1]" if basis else "")
    zurueck = "{{ seite if seite in optionen else 'dashboard-homi/homi' }}"
    bedingung = [vorlage("'gesicht' not in seite")]
    yield automation(t.kennung + "_sprechen", titel + "Gesicht beim Sprechen",
                     [{"trigger": "state", "entity_id": stimme, "to": "listening"}], [
        {"variables": {"optionen": "{{ state_attr(" + zitat(t.seite) + ",'options') }}",
                       "seite": "{{ " + pfad + ".split('?')[0] }}"}},
        {"if": bedingung, "then": [zeigen]},
        {"wait_for_trigger": [{"trigger": "state", "entity_id": stimme,
                              "to": "idle", "for": {"seconds": 6}}],
         "timeout": {"minutes": 3}, "continue_on_timeout": True},
        {"if": bedingung, "then": [aktion("select.select_option", t.seite, option=zurueck)]},
    ], conditions=None, mode="restart")


def sprechsignal(t, titel):
    merker = "input_boolean.homi_spricht"
    if t.zusatz:
        merker += "_" + t.satellit.kurzname
        titel += "Sprechsignal (Mund)"
    else:
        titel += "Sprechsignal"

    if app := t.satellit.app:
        # Fremde Panels vor dem restart ausschließen, auch bei fehlender Registrierung.
        eigen = ("trigger.id != 'ton' or (trigger.event.data.get('device_id') and "
                 "trigger.event.data.device_id == device_id(" + zitat(t.assist) + "))")
        start = ("trigger.id == 'ton' and trigger.event.data.phase == 'started' and "
                 "trigger.event.data.kind in ['response', 'announcement']")
        return automation(t.kennung + "_sprechsignal", titel, [
            {"trigger": "event", "id": "ton", "event_type": "panel_assistant_speaking"},
            wechsel(app.status, "zu", NICHT_DA),
            wechsel(t.assist, "zu", ["idle", "unavailable", "unknown"]),
            wechsel(app.speaking, "zu", vorher="on"),
            {"trigger": "homeassistant", "event": "start", "id": "zu"},
        ], [{"if": [vorlage(start), zustand(app.status, "online")],
             "then": [aktion("input_boolean.turn_on", merker)],
             "else": [aktion("input_boolean.turn_off", merker)]}],
            [vorlage(eigen)], mode="restart", trace={"stored_traces": 40})

    stimme = t.eid("sensor.voice_satellite")
    # Synthese und Ton können beide vor der Automation eingetroffen sein.
    syn = "states('input_text.homi_synthese_zeitstempel')|float(0)"
    ton = "states('input_text.homi_ton_zeitstempel')|float(0)"
    verzug = "states('input_number.homi_mund_verzogerung')|int(700)"
    nachlauf = "states('input_number.homi_mund_nachlauf')|int(0)"
    frisch = "(now().timestamp() - " + syn + ") < 6"
    erkannt = "{{ " + ton + " >= syn }}"
    rest = ("{{ [ ((" + ton + " + (" + verzug + ")/1000 - now().timestamp()) * 1000)|round(0)|int, 0 ]"
            " | max if " + ton + " >= syn else (" + verzug + ") }}")
    warten = [
        {"variables": {"syn": "{{ " + syn + " }}"}},
        {"wait_template": erkannt, "timeout": {"seconds": 8}, "continue_on_timeout": True},
        {"variables": {"ton": "{{ " + ton + " }}", "ton_erkannt": erkannt,
                       "verz": "{{ " + verzug + " }}", "rest_ms": rest}},
        {"delay": {"milliseconds": "{{ rest_ms }}"}},
        {"variables": {"mund_an": "{{ '%.3f' % now().timestamp() }}",
                       "mund_nach_ton_ms": "{{ ((now().timestamp() - ton) * 1000)|round(0)|int "
                                           "if ton_erkannt else -1 }}"}},
    ]
    an = [
        {"wait_template": "{{ " + frisch + " }}", "timeout": {"milliseconds": 150}, "continue_on_timeout": True},
        {"if": [vorlage(frisch)], "then": warten},
        zustand(stimme, "responding"), aktion("input_boolean.turn_on", merker),
    ]
    aus = [
        {"if": [vorlage(nachlauf + " > 0")], "then": [{"delay": {"milliseconds": "{{ " + nachlauf + " }}"}}]},
        aktion("input_boolean.turn_off", merker),
    ]
    spricht = "trigger.id == 'ereignis' and trigger.event.data.event_type in ['speaking', 'announcement']"
    return automation(t.kennung + "_sprechsignal", titel, [
        {"trigger": "event", "id": "ereignis", "event_type": STIMME, "event_data": {"device_id": t.geraet}},
        wechsel(stimme, "ruhe", ["idle", "unavailable", "unknown"]),
    ], [{"choose": [{"conditions": [vorlage(spricht)], "sequence": an}], "default": aus}],
        mode="parallel", max=10, trace={"stored_traces": 40})


def stromdaten(t):
    akku, laden = t.strom
    pruefen = [vorlage("is_number(states(" + zitat(akku) + ")) and states(" + zitat(laden) + ") in ['on','off']")]
    if app := t.satellit.app:
        pruefen.append(zustand(app.status, "online"))
    return pruefen


def waechter(t, name):
    akku, laden = t.strom
    titel = name + (" Tablet" + t.zusatz + ": Akku" if t.zusatz else ": Tablet-Akku")
    warnung = (t.raum if t.zusatz else name) + "-Tablet: Akku niedrig"
    prozent = "Akku {{ states(" + zitat(akku) + ") | int(0) }} %"
    if app := t.satellit.app:
        ausfall = "Das Tablet ist seit 5 Minuten nicht erreichbar. Homi-App oder Stromversorgung prüfen."
        weg_trigger = wechsel(app.status, "weg", NICHT_DA, minuten=5)
        da_trigger = wechsel(app.status, "da", "online")
    else:
        ausfall = ('Der Sprachteil des Tablets ist seit {{ as_timestamp(states["' + t.assist
                   + "\"].last_changed) | timestamp_custom('%H:%M') }} Uhr nicht erreichbar (Akku zuletzt {{ states("
                   + zitat(akku) + ") | int('unbekannt') }} %). Kiosk-App öffnen bzw. Strom prüfen.")
        weg_trigger = wechsel(t.assist, "weg", "unavailable", minuten=5)
        da_trigger = wechsel(t.assist, "da", vorher="unavailable")
    niedrig = "homi_" + t.kennung + "_akku"
    weg = "homi_" + t.kennung + "_weg"
    melden = "persistent_notification.create"
    loeschen = "persistent_notification.dismiss"
    return automation(t.kennung + "_waechter", titel + " und Erreichbarkeit melden", [
        {"trigger": "numeric_state", "entity_id": akku, "below": 30, "for": {"minutes": 2}, "id": "akku"},
        wechsel(laden, "akku", "off", minuten=2), weg_trigger, da_trigger, wechsel(laden, "laedt", "on"),
    ], [{"choose": [
        fall("akku", [
            aktion(melden, notification_id=niedrig, title=warnung,
                   message=prozent + " und das Tablet lädt nicht. Bitte Netzteil/Kabel prüfen, "
                           "sonst fällt " + name + " aus."),
            aktion(t.satellit.notify_dienst, optional=True, title=warnung if t.zusatz else name + ": Akku niedrig",
                   message=prozent + ", lädt nicht. Bitte ans Netzteil."),
        ], *([zustand(app.status, "online")] if app else []),
             {"condition": "numeric_state", "entity_id": akku, "below": 30}, zustand(laden, "off")),
        fall("weg", [aktion(melden, notification_id=weg, title=name + " nicht erreichbar", message=ausfall)]),
        fall("da", [aktion(loeschen, notification_id=weg)]),
        fall("laedt", [aktion(loeschen, notification_id=niedrig)]),
    ]}], mode="queued")


def pflege(tablets, name, handys):
    triggers, faelle, pruefung = [], [], []
    for t in tablets:
        akku, laden = t.strom
        k = t.satellit.pflege_id
        merker = f"input_boolean.homi_tablet{t.satellit.nummer}_akku_gemeldet"
        triggers.extend([
            {"trigger": "numeric_state", "entity_id": akku, "below": 20, "for": {"minutes": 2}, "id": k},
            wechsel(laden, k, "off", minuten=10), wechsel(laden, k + "_laedt", "on", minuten=2),
        ])
        wenig = "states(" + zitat(akku) + ")|float(100) < 20 or "
        getrennt = "is_state(" + zitat(laden) + ",'off')"
        laenger = "(" + getrennt + " and (now() - states." + laden + ".last_changed).total_seconds() > 600)"
        text = (t.raum + "-Tablet: Akku {{ states(" + zitat(akku) + ")|int(0) }} %{{ ', lädt nicht' if "
                + getrennt + " else '' }}. Bitte ans Netzteil, sonst fällt " + name + " dort aus.")
        melden = [aktion("input_boolean.turn_on", merker, optional=True),
                  *handys.meldung(t.raum + "-Tablet braucht Strom", text, optional=True)]
        frei = zustand(merker, "off")
        bereit = stromdaten(t)
        faelle.append(fall(k, melden, *bereit, frei, vorlage(wenig + getrennt)))
        faelle.append(fall(k + "_laedt", [aktion("input_boolean.turn_off", merker, optional=True)],
                           *bereit, zustand(laden, "on")))
        pruefung.append({"if": [*bereit, frei, vorlage(wenig + laenger)], "then": melden,
                         "continue_on_error": True})
    triggers.append({"trigger": "time_pattern", "hours": "/1", "id": "pruefen"})
    faelle.append(fall("pruefen", pruefung))
    return automation("tablet_pflege", name + ": Tablet-Pflege (Akku)", triggers, [{"choose": faelle}], mode="queued")


def einstellungen(t, name, nachts):
    if app := t.satellit.app:
        return [{"if": [zustand(app.status, "online"), zustand(app.bildschirm, "on")],
                 "continue_on_error": True,
                 "then": [aktion("light.turn_on", app.bildschirm, optional=True, brightness=10 if nachts else 225)]}]

    def setzen(dienst, feld, **daten):
        return aktion(dienst, t.eid(feld), optional=True, **daten)

    schritte = [setzen("select.select_option", "select.assistent", option=name + (" Nacht" if nachts else ""))]
    if nachts:
        schritte.append(setzen("select.select_option", "select.aktivierungswort_2", option="no_wake_word"))
    schritte.extend([
        setzen("number.set_value", "number.vs_wake_word_fine_tune", value=-2 if nachts else 0),
        setzen("number.set_value", "number.assistant_volume", value=40 if nachts else (80 if t.wecker else 100)),
    ])
    if t.wecker:
        schritte.append(setzen("switch.turn_off" if nachts else "switch.turn_on", "switch.vs_chimes"))
        schritte.append(setzen("light.turn_off", "light.screen") if nachts else
                         setzen("light.turn_on", "light.screen", brightness=120))
    else:
        bildschirm = t.eid("light.screen")
        schritte.append({"if": [zustand(bildschirm, "on")], "continue_on_error": True,
                         "then": [aktion("light.turn_on", bildschirm, brightness=10 if nachts else 225)]})
    return schritte


def ruhemodus(tablets, name, nacht):
    ziel = nacht.entitaet
    triggers, faelle = [], []
    if nacht.von != nacht.bis:
        for stunde, k, dienst in [(nacht.von, "start", "turn_on"), (nacht.bis, "ende", "turn_off")]:
            triggers.append({"trigger": "time", "at": f"{stunde % 24:02}:00:00", "id": k})
            faelle.append(fall(k, [aktion("input_boolean." + dienst, ziel)]))
    triggers.extend([wechsel(ziel, "an", "on"), wechsel(ziel, "aus", "off")])
    an, aus, wieder_da = [], [], []
    for t in tablets:
        k = t.kennung + "_wieder_da"
        wieder = (wechsel(t.satellit.app.status, k, "online") if t.satellit.app
                  else wechsel(t.assist, k, vorher="unavailable"))
        triggers.append({**wieder, "for": {"seconds": 10}})
        leise = einstellungen(t, name, True)
        normal = einstellungen(t, name, False)
        an.extend(leise)
        aus.extend(normal)
        wieder_da.append(fall(k, [{"if": [zustand(ziel, "on")], "then": leise, "else": normal}]))
    faelle.extend([fall("an", an), fall("aus", aus), *wieder_da])
    return automation("ruhemodus", name + ": Ruhemodus", triggers, [{"choose": faelle}], None, "queued")


def ausfaelle(tablets, persoenlichkeit, handys):
    name = persoenlichkeit.name
    namen = {"conversation.homi": name + "s KI", persoenlichkeit.stimme: name + "s Stimme"}
    namen.update({t.assist: "das " + t.raum + "-Tablet" for t in tablets if not t.satellit.app})
    triggers = [wechsel(list(namen), "weg", "unavailable", minuten=5),
                wechsel(list(namen), "da", vorher="unavailable")]
    for t in tablets:
        if app := t.satellit.app:
            namen[app.status] = "das " + t.raum + "-Tablet"
            triggers.extend([wechsel(app.status, "weg", NICHT_DA, minuten=5),
                             wechsel(app.status, "da", "online", vorher=NICHT_DA)])
    lang = ("trigger.to_state is not none and trigger.from_state is not none and "
            "trigger.to_state.state not in ['unknown'] and "
            "(trigger.to_state.last_changed - trigger.from_state.last_changed).total_seconds() >= 300")
    wer = "{{ name[0]|upper ~ name[1:] }}"
    return automation("ausfall_melden", name + ": Ausfälle melden", triggers, [
        {"variables": {"name": "{{ " + zuordnung(namen) + "[trigger.entity_id] }}"}},
        {"choose": [
            fall("weg", handys.meldung(name + ": Ausfall", wer + " ist seit 5 Minuten nicht erreichbar.")),
            fall("da", handys.meldung(name + ": wieder da", wer + " ist wieder erreichbar."), vorlage(lang)),
        ]},
    ], mode="queued")


def mitschrift(tablets, name):
    namen = zuordnung({t.geraet: t.raum for t in tablets})
    quelle = "trigger.event.data.device_id"
    ziel = "todo.homi_weckwort_mitschrift"
    start = "{{ now().strftime('%Y-%m-%d %H:%M:%S') }} {{ tablet }}: "
    wort = "{{ trigger.event.data.wake_word | default('?') }} (Slot {{ trigger.event.data.slot | default('?') }})"
    return automation("weckwort_mitschrift", name + ": Weckwort-Mitschrift", [
        {"trigger": "event", "event_type": STIMME, "event_data": {"event_type": "started"}},
    ], [
        {"variables": {"tablet": "{{ " + namen + ".get(" + quelle + ", " + quelle + ") }}"}},
        aktion("todo.add_item", ziel, item=start + wort, description="{{ trigger.event.data | tojson }}"),
        dict(aktion("todo.get_items", ziel, status="needs_action"), response_variable="liste"),
        {"variables": {"alle": '{{ liste["' + ziel + '"]' + "['items'] | map(attribute='summary') | sort | list }}"}},
        vorlage("alle | count > 200"),
        aktion("todo.remove_item", ziel, item="{{ alle[:(alle | count) - 200] }}"),
    ], [vorlage("trigger.event.data.reason == 'voice' and " + quelle + " in " + namen)], "queued", max=20)
