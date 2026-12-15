"""Prüft, ändert oder stellt die Anweisung des Ollama-Gesprächsagenten wieder her.

Die Vorschau gibt aktuelle Zeichen, neue Zeichen und Gleichheit als 1 oder 0 aus.
Rückgabecode 2 steht für Zugang oder Aufrufparameter, 1 für sonstige Fehler.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from time import monotonic, sleep
from typing import Any

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from bestand import (
    FORMULAR_VERSION,
    LESEFEHLER,
    LOKAL,
    REDAKTIONSWERTE,
    ZEITSTEMPEL_FORMAT,
    HomeAssistant,
    JsonObjekt,
    Lesefehler,
    OllamaEintragNichtGeladen,
    Zugangsfehler,
    atomar_schreiben,
    diagnose_subentry_daten,
    formular_vorgaben,
    ha_verbindung,
    ollama_diagnose_abrufen,
    ollama_formular,
    ollama_subentry_lesen,
    pipelinenamen,
    zielpipelines_auswaehlen,
)


def datei_lesen(pfad: Path) -> str:
    prompt = pfad.read_bytes().decode("utf-8")
    if prompt.endswith("\r\n"):
        return prompt[:-2]
    return prompt.removesuffix("\n").removesuffix("\r")


def ziel_agent(ha: HomeAssistant) -> tuple[str, JsonObjekt, list[JsonObjekt]]:
    zielnamen = pipelinenamen()
    pipelines = zielpipelines_auswaehlen(ha.lesen("assist_pipeline/pipeline/list"), zielnamen)
    namen = {pipeline["name"] for pipeline in pipelines}
    if len(pipelines) != len(zielnamen) or namen != set(zielnamen):
        raise Lesefehler("Die beiden Zielpipelines sind nicht eindeutig vorhanden.")
    agent, zweiter_agent = (pipeline.get("conversation_engine") for pipeline in pipelines)
    if not isinstance(agent, str) or not agent or zweiter_agent != agent:
        raise Lesefehler("Die Zielpipelines verwenden keinen gemeinsamen Gesprächsagenten.")
    treffer = [entitaet for entitaet in ha.lesen("config/entity_registry/list") if entitaet["entity_id"] == agent]
    if len(treffer) != 1:
        raise Lesefehler("Der Gesprächsagent ist im Entitätsregister nicht eindeutig zugeordnet.")
    return ollama_subentry_lesen(ha, treffer[0])


def prompt_aus_werte(werte: JsonObjekt) -> str:
    prompt = werte.get("prompt")
    if not isinstance(prompt, str) or prompt in REDAKTIONSWERTE:
        raise Lesefehler("Die Anweisung konnte nicht eindeutig gelesen werden.")
    return prompt


def formularwerte(formular: JsonObjekt) -> JsonObjekt:
    schema = formular.get("data_schema")
    if not isinstance(schema, list) or any(
        not isinstance(feld, dict) or not isinstance(feld.get("name"), str) or not feld["name"]
        for feld in schema
    ):
        raise Lesefehler("Das Ollama-Formularschema hat ein unerwartetes Format.")
    namen = {feld["name"] for feld in schema}
    if len(namen) != len(schema):
        raise Lesefehler("Ein Formularfeld ist mehrfach vorhanden.")
    werte = formular_vorgaben(formular, mit_default=True)
    if namen != werte.keys() or any(
        feld.get("secret") or werte[feld["name"]] in REDAKTIONSWERTE for feld in schema
    ):
        raise Lesefehler("Mindestens ein Formularfeld hat keinen sicher bestimmbaren aktuellen Wert.")
    prompt_aus_werte(werte)
    return werte


def gleiche_werte(links: Any, rechts: Any) -> bool:
    # Home Assistant liefert NumberSelector-Werte nach dem Absenden als Float.
    if isinstance(links, bool) != isinstance(rechts, bool):
        return False
    if isinstance(links, dict) and isinstance(rechts, dict):
        return links.keys() == rechts.keys() and all(gleiche_werte(wert, rechts[key]) for key, wert in links.items())
    if isinstance(links, list) and isinstance(rechts, list):
        return len(links) == len(rechts) and all(gleiche_werte(a, b) for a, b in zip(links, rechts))
    return links == rechts


def diagnose_werte(
    ha: HomeAssistant, eintrag_id: str, subentry: JsonObjekt, subentries: list[JsonObjekt]
) -> JsonObjekt:
    diagnose = ollama_diagnose_abrufen(ha, eintrag_id)
    daten = diagnose_subentry_daten(diagnose, subentry, subentries)
    if not isinstance(daten, dict):
        raise Lesefehler("Die Diagnose enthält keine eindeutigen Optionen für den Gesprächsagenten.")
    return {feld: wert for feld, wert in daten.items() if feld != "prompt"}


def formular_nach_speichern(ha: HomeAssistant, eintrag_id: str, subentry_id: str) -> JsonObjekt:
    frist = monotonic() + 10
    while True:
        try:
            with ollama_formular(ha, eintrag_id, subentry_id) as flow:
                return formularwerte(flow.daten)
        except OllamaEintragNichtGeladen:
            if monotonic() >= frist:
                raise
            sleep(0.5)


def anweisung_setzen(
    ha: HomeAssistant, eintrag_id: str, subentry: JsonObjekt, subentries: list[JsonObjekt], prompt: str
) -> None:
    subentry_id = subentry["subentry_id"]
    with ollama_formular(ha, eintrag_id, subentry_id) as flow:
        vorher = formularwerte(flow.daten)
        # Der Template-Selektor von Home Assistant entfernt Rand-Leerraum.
        if prompt != prompt.strip() or vorher["prompt"] != vorher["prompt"].strip():
            raise Lesefehler(
                "Home Assistant kann die neue oder bisherige Anweisung mit Rand-Leerraum nicht exakt speichern."
            )

        optionen = {feld: wert for feld, wert in vorher.items() if feld != "prompt"}
        diagnose_vorher = diagnose_werte(ha, eintrag_id, subentry, subentries)
        # In der Diagnose können wirksame Vorgaben aus dem Formular fehlen.
        bekannte_optionen = {feld: wert for feld, wert in optionen.items() if feld in diagnose_vorher}
        if not gleiche_werte(diagnose_vorher, bekannte_optionen):
            raise Lesefehler("Die Diagnose enthält vorher Optionen, die das Formular nicht unverändert übernehmen kann.")

        zeitstempel = datetime.now(timezone.utc).strftime(ZEITSTEMPEL_FORMAT)
        sicherung = LOKAL / f"anweisung-vorher-{zeitstempel}.json"
        daten = {"config_entry_id": eintrag_id, "subentry_id": subentry_id, "formular": vorher}
        LOKAL.mkdir(exist_ok=True)
        atomar_schreiben(sicherung, json.dumps(daten, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(f"Sicherung in lokal/{sicherung.name} gespeichert.", flush=True)

        soll = {**vorher, "prompt": prompt}
        antwort = flow.absenden(soll)
        if not isinstance(antwort, dict) or (antwort.get("type"), antwort.get("reason")) != (
            "abort", "reconfigure_successful"
        ):
            raise Lesefehler("Home Assistant hat das Speichern des Formulars nicht bestätigt.")

    nachher = formular_nach_speichern(ha, eintrag_id, subentry_id)
    diagnose_nachher = diagnose_werte(ha, eintrag_id, subentry, subentries)
    if nachher["prompt"] != prompt:
        raise Lesefehler("Die Anweisung weicht nach dem Speichern vom Solltext ab.")
    if not gleiche_werte(nachher, soll):
        raise Lesefehler("Andere Formularwerte weichen nach dem Speichern vom vorherigen Stand ab.")
    if not gleiche_werte(diagnose_nachher, optionen):
        raise Lesefehler("Die Diagnoseoptionen weichen nach dem Speichern vom vorherigen Stand ab.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modus = parser.add_mutually_exclusive_group(required=True)
    modus.add_argument("--dry-run", action="store_true", help="Zeichenzahlen vergleichen")
    modus.add_argument("--ausfuehren", action="store_true", help="Anweisung sichern und setzen")
    modus.add_argument("--zurueck", type=Path, metavar="SICHERUNG", help="Anweisung aus der Sicherung wiederherstellen")
    parser.add_argument("--datei", type=Path, metavar="TXT", help="Datei mit der gewünschten Anweisung")
    args = parser.parse_args(argv)
    if args.zurueck is not None and args.datei is not None:
        parser.error("--datei gilt für --dry-run und --ausfuehren.")
    if args.zurueck is None and args.datei is None:
        parser.error("--dry-run und --ausfuehren benötigen --datei.")

    try:
        sicherung = None
        if args.zurueck is not None:
            sicherung = json.loads(args.zurueck.read_text(encoding="utf-8"))
            if not isinstance(sicherung, dict) or not isinstance(sicherung.get("formular"), dict):
                raise Lesefehler("Die Sicherung hat ein unerwartetes Format.")
            prompt = prompt_aus_werte(sicherung["formular"])
        else:
            prompt = datei_lesen(args.datei)

        with ha_verbindung() as (ha, version):
            if version != FORMULAR_VERSION:
                raise Lesefehler("Für diese Home-Assistant-Version ist der Formularweg ungeprüft.")
            eintrag_id, subentry, subentries = ziel_agent(ha)
            subentry_id = subentry["subentry_id"]
            if sicherung is not None and (sicherung.get("config_entry_id"), sicherung.get("subentry_id")) != (
                eintrag_id, subentry_id
            ):
                raise Lesefehler("Die Sicherung gehört zu einem anderen Gesprächsagenten.")

            if args.dry_run:
                with ollama_formular(ha, eintrag_id, subentry_id) as flow:
                    aktuell = prompt_aus_werte(formular_vorgaben(flow.daten, mit_default=True))
                status = f"{len(aktuell)} {len(prompt)} {int(aktuell == prompt)}"
            else:
                anweisung_setzen(ha, eintrag_id, subentry, subentries, prompt)
                status = "Anweisung gespeichert und geprüft."
    except Zugangsfehler as fehler:
        print(fehler, file=sys.stderr)
        return 2
    except Lesefehler as fehler:
        print(fehler, file=sys.stderr)
        return 1
    except LESEFEHLER:
        print("Datei- oder Verbindungsfehler.", file=sys.stderr)
        return 1

    print(status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
