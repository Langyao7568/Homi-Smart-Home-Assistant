"""Sichert den Sprachbestand von Home Assistant unter lokal/.

Die Konsolenzahlen stehen für Entitäten, Domänen, Pipelines, Agenten,
gelesene Prompts und fehlende Agentenfelder. Rückgabecodes bei Fehlern:
2 für Zugangsdaten, Adresse oder Abhängigkeit, 1 für Abruf oder Dateiausgabe.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from html import escape
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from itertools import count
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from typing import TYPE_CHECKING, Any
from urllib.parse import SplitResult, quote, urlsplit, urlunsplit

if TYPE_CHECKING:
    from websockets.sync.client import ClientConnection

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "werkzeuge"))
from lokal import lokaler_wert
from zuhause import lade_zuhause


JsonObjekt = dict[str, Any]
LOKAL = Path(__file__).resolve().parent / "lokal"
ZEITSTEMPEL_FORMAT = "%Y%m%dT%H%M%S-%fZ"
OLLAMA_FELDER = ("prompt", "llm_hass_api", "max_history", "num_ctx", "think", "model")
REDAKTIONSWERTE = ("**REDACTED**", "[REDACTED]")
FORMULAR_PFAD = "/api/config/config_entries/subentries/flow"
# Der Ollama-Reconfigure-Handler 2026.12.1 zeigt bei der Initialisierung nur
# ein Formular. Erst eine Übermittlung von Feldwerten kann Änderungen speichern.
# https://github.com/home-assistant/core/blob/2026.12.1/homeassistant/components/ollama/config_flow.py
FORMULAR_VERSION = "2026.12.1"


class Lesefehler(Exception):
    """Fehler mit einer Meldung ohne Inhalte aus der API-Antwort."""


class Zugangsfehler(Exception):
    """Der WebSocket-Zugang konnte nicht eingerichtet werden."""


class OllamaEintragNichtGeladen(Lesefehler):
    """Der Ollama-Config-Entry ist gerade nicht geladen."""


LESEFEHLER = (Lesefehler, HTTPException, OSError, ValueError, KeyError, TypeError, AttributeError)


class HomeAssistant:
    def __init__(self, websocket: ClientConnection, adresse: SplitResult, token: str):
        self.websocket = websocket
        self.adresse = adresse
        self.token = token
        self.nummern = count(1)

    def empfangen(self) -> JsonObjekt:
        antwort = json.loads(self.websocket.recv(timeout=15))
        if not isinstance(antwort, dict):
            raise Lesefehler("Unerwartetes WebSocket-Format.")
        return antwort

    def anmelden(self) -> str:
        if self.empfangen().get("type") != "auth_required":
            raise Lesefehler("Authentifizierung wurde nicht angefordert.")
        self.websocket.send(json.dumps({"type": "auth", "access_token": self.token}))
        antwort = self.empfangen()
        if antwort.get("type") != "auth_ok":
            raise Lesefehler("Authentifizierung wurde abgelehnt.")
        return antwort.get("ha_version", "")

    def lesen(self, befehl: str, **felder: Any) -> Any:
        return self.aufrufen(befehl, **felder)

    def aufrufen(self, befehl: str, **felder: Any) -> Any:
        nummer = next(self.nummern)
        self.websocket.send(json.dumps({"id": nummer, "type": befehl, **felder}))
        antwort = self.empfangen()
        if (antwort.get("id") != nummer or antwort.get("type") != "result"
                or antwort.get("success") is not True):
            raise Lesefehler(f"WebSocket-Befehl {befehl} fehlgeschlagen.")
        return antwort["result"]

    def http_json(self, pfad: str, *, methode: str = "GET", daten: JsonObjekt | None = None) -> Any:
        verbindungstyp = HTTPSConnection if self.adresse.scheme == "https" else HTTPConnection
        verbindung = verbindungstyp(self.adresse.hostname, self.adresse.port, timeout=20)
        headers = {"Authorization": f"Bearer {self.token}"}
        inhalt = None
        if daten is not None:
            headers["Content-Type"] = "application/json"
            inhalt = json.dumps(daten).encode("utf-8")
        try:
            verbindung.request(methode, pfad, body=inhalt, headers=headers)
            antwort = verbindung.getresponse()
            if not 200 <= antwort.status < 300:
                raise Lesefehler(f"HTTP {antwort.status}")
            inhalt = antwort.read()
            return json.loads(inhalt) if inhalt else None
        finally:
            verbindung.close()


def freigaben_lesen(ha: HomeAssistant) -> JsonObjekt:
    return ha.lesen("homeassistant/expose_entity/list")["exposed_entities"]


def conversation_ids(freigaben: JsonObjekt) -> list[str]:
    return sorted(
        entitaet_id for entitaet_id, assistenten in freigaben.items()
        if assistenten.get("conversation") is True
    )


def bereichs_id(entitaet: JsonObjekt, geraete: dict[str, JsonObjekt]) -> str | None:
    return entitaet.get("area_id") or geraete.get(entitaet.get("device_id"), {}).get("area_id")


def zaehle_domaenen(entitaeten: list[JsonObjekt]) -> dict[str, int]:
    return dict(sorted(Counter(entitaet["domain"] for entitaet in entitaeten).items()))


def entitaeten_aufbereiten(
    freigaben: JsonObjekt,
    register: dict[str, JsonObjekt],
    geraete: dict[str, JsonObjekt],
    bereiche: dict[str, JsonObjekt],
    zustaende: dict[str, JsonObjekt],
) -> list[JsonObjekt]:
    ergebnis = []
    for entitaet_id in conversation_ids(freigaben):
        entitaet = register.get(entitaet_id, {})
        zustand = zustaende.get(entitaet_id, {})
        attribute = zustand.get("attributes", {})
        bereich = bereichs_id(entitaet, geraete)
        ergebnis.append({
            "entity_id": entitaet_id,
            "name": (attribute.get("friendly_name") or entitaet.get("name")
                     or entitaet.get("original_name") or entitaet_id),
            "domain": entitaet_id.split(".", 1)[0],
            "device_class": (attribute.get("device_class") or entitaet.get("device_class")
                             or entitaet.get("original_device_class")),
            "entity_category": entitaet.get("entity_category"),
            "area_id": bereich,
            "area": bereiche.get(bereich, {}).get("name"),
            "state": zustand.get("state"),
            "aliases": entitaet.get("aliases"),
            "disabled": entitaet["disabled_by"] is not None if "disabled_by" in entitaet else None,
            "disabled_by": entitaet.get("disabled_by"),
            "hidden": entitaet["hidden_by"] is not None if "hidden_by" in entitaet else None,
            "hidden_by": entitaet.get("hidden_by"),
        })
    return ergebnis


def ollama_felder(daten: JsonObjekt) -> JsonObjekt:
    """Übernimmt nur die angeforderten, tatsächlich lesbaren Optionen."""
    return {
        feld: daten[feld] for feld in OLLAMA_FELDER
        if feld in daten and daten[feld] not in REDAKTIONSWERTE
        and (feld != "prompt" or isinstance(daten[feld], str))
    }


def diagnose_subentry_daten(
    diagnose: JsonObjekt, subentry: JsonObjekt, subentries: list[JsonObjekt]
) -> JsonObjekt | None:
    zeilen = diagnose["data"]["subentries"]
    treffer = [zeile for zeile in zeilen if zeile.get("subentry_id") == subentry["subentry_id"]]
    if not treffer and isinstance(subentry.get("title"), str):
        # Die Diagnose kann die Subentry-ID auslassen. Dann muss das Paar
        # aus Typ und Titel auch im Subentry-Register eindeutig sein.
        def passt(zeile: JsonObjekt) -> bool:
            return (zeile.get("subentry_type"), zeile.get("title")) == (
                subentry["subentry_type"], subentry["title"]
            )

        if sum(passt(zeile) for zeile in subentries) == 1:
            treffer = [zeile for zeile in zeilen if not zeile.get("subentry_id") and passt(zeile)]
    return treffer[0]["data"] if len(treffer) == 1 else None


def diagnose_optionen(
    diagnose: JsonObjekt, subentry: JsonObjekt, subentries: list[JsonObjekt]
) -> JsonObjekt:
    return ollama_felder(diagnose_subentry_daten(diagnose, subentry, subentries) or {})


def ollama_diagnose_abrufen(ha: HomeAssistant, eintrag_id: str) -> JsonObjekt:
    return ha.http_json(f"/api/diagnostics/config_entry/{quote(eintrag_id, safe='')}")


def formular_vorgaben(formular: JsonObjekt, *, mit_default: bool = False) -> JsonObjekt:
    werte = {}
    for feld in formular["data_schema"]:
        beschreibung = feld.get("description") or {}
        if isinstance(beschreibung, dict) and "suggested_value" in beschreibung:
            werte[feld["name"]] = beschreibung["suggested_value"]
        elif "suggested_value" in feld:
            werte[feld["name"]] = feld["suggested_value"]
        elif mit_default and "default" in feld:
            werte[feld["name"]] = feld["default"]
    return werte


def formular_optionen(formular: JsonObjekt) -> JsonObjekt:
    return ollama_felder(formular_vorgaben(formular))


@dataclass(repr=False)
class OllamaFormular:
    ha: HomeAssistant
    pfad: str
    daten: JsonObjekt
    beendet: bool = False

    def absenden(self, werte: JsonObjekt) -> Any:
        antwort = self.ha.http_json(self.pfad, methode="POST", daten=werte)
        self.beendet = isinstance(antwort, dict) and antwort.get("type") in ("abort", "create_entry")
        return antwort


@contextmanager
def ollama_formular(ha: HomeAssistant, eintrag_id: str, subentry_id: str) -> Iterator[OllamaFormular]:
    """Öffnet den Reconfigure-Flow und verwirft ihn, falls er noch offen ist."""
    formular = ha.http_json(
        FORMULAR_PFAD, methode="POST",
        daten={"handler": [eintrag_id, "conversation"], "subentry_id": subentry_id},
    )
    if not isinstance(formular, dict):
        raise Lesefehler("Unerwartetes Antwortformat beim Öffnen des Ollama-Formulars.")
    if formular.get("type") == "abort":
        if formular.get("reason") == "entry_not_loaded":
            raise OllamaEintragNichtGeladen("Der Ollama-Config-Entry ist nicht geladen.")
        raise Lesefehler("Ollama hat das Formular beim Öffnen abgebrochen.")
    flow_id = formular.get("flow_id", "")
    if not isinstance(flow_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", flow_id):
        raise Lesefehler("Die Formular-ID fehlt oder hat ein unerwartetes Format.")
    flow = OllamaFormular(ha, f"{FORMULAR_PFAD}/{flow_id}", formular)
    try:
        if formular.get("type") != "form" or formular.get("step_id") != "set_options":
            raise Lesefehler("Unerwarteter Schritt im Ollama-Formular.")
        yield flow
    finally:
        if not flow.beendet:
            try:
                ha.http_json(flow.pfad, methode="DELETE")
            except LESEFEHLER:
                raise Lesefehler("Der Abbruch des temporären Formulars blieb unbestätigt.") from None


def ollama_formular_lesen(ha: HomeAssistant, eintrag_id: str, subentry_id: str) -> JsonObjekt:
    with ollama_formular(ha, eintrag_id, subentry_id) as flow:
        return formular_optionen(flow.daten)


def ollama_subentry_lesen(
    ha: HomeAssistant, entitaet: JsonObjekt
) -> tuple[str, JsonObjekt, list[JsonObjekt]]:
    eintrag_id = entitaet.get("config_entry_id")
    subentry_id = entitaet.get("config_subentry_id")
    if (entitaet.get("platform") != "ollama" or not isinstance(eintrag_id, str) or not eintrag_id
            or not isinstance(subentry_id, str) or not subentry_id):
        raise Lesefehler("Kein Ollama-Gesprächsagent im Entitätsregister zugeordnet.")

    eintraege = ha.lesen("config_entries/get", domain="ollama")
    if not any(eintrag["entry_id"] == eintrag_id for eintrag in eintraege):
        raise Lesefehler("Der Ollama-Config-Entry fehlt.")
    subentries = ha.lesen("config_entries/subentries/list", entry_id=eintrag_id)
    subentry = next((zeile for zeile in subentries if zeile["subentry_id"] == subentry_id), {})
    if subentry.get("subentry_type") != "conversation":
        raise Lesefehler("Der Ollama-Subentry für den Gesprächsagenten fehlt.")
    return eintrag_id, subentry, subentries


def ollama_optionen_lesen(
    ha: HomeAssistant, version: str, entitaet: JsonObjekt
) -> tuple[JsonObjekt, dict[str, str], list[str]]:
    optionen: JsonObjekt = {}
    quellen: dict[str, str] = {}
    hinweise: list[str] = []
    try:
        eintrag_id, subentry, subentries = ollama_subentry_lesen(ha, entitaet)
    except LESEFEHLER as fehler:
        hinweise.append(str(fehler) if isinstance(fehler, Lesefehler) else "Config-Entry-Abruf fehlgeschlagen.")
        return optionen, quellen, hinweise

    try:
        diagnose = ollama_diagnose_abrufen(ha, eintrag_id)
        optionen = diagnose_optionen(diagnose, subentry, subentries)
        quellen = dict.fromkeys(optionen, "diagnose")
    except LESEFEHLER as fehler:
        status = f" ({fehler})" if isinstance(fehler, Lesefehler) else ""
        hinweise.append(f"Ollama-Diagnose konnte nicht ausgewertet werden{status}.")

    if len(optionen) == len(OLLAMA_FELDER):
        return optionen, quellen, hinweise
    if version != FORMULAR_VERSION:
        hinweise.append("Für diese Home-Assistant-Version ist der Formular-Leseweg ungeprüft.")
        return optionen, quellen, hinweise

    try:
        vorschau = ollama_formular_lesen(ha, eintrag_id, subentry["subentry_id"])
        for feld, wert in vorschau.items():
            if feld not in optionen:
                optionen[feld] = wert
                quellen[feld] = "reconfigure_formular"
    except LESEFEHLER as fehler:
        status = f" ({fehler})" if isinstance(fehler, Lesefehler) else ""
        hinweise.append(f"Ollama-Formular konnte nicht gelesen und verworfen werden{status}.")
    return optionen, quellen, hinweise


def pipelinenamen() -> tuple[str, str]:
    name = lade_zuhause().persoenlichkeit.name
    return name, f"{name} Nacht"


def zielpipelines_auswaehlen(pipeline_liste: JsonObjekt, namen: tuple[str, str]) -> list[JsonObjekt]:
    return [pipeline for pipeline in pipeline_liste["pipelines"] if pipeline["name"] in namen]


def bestand_lesen(ha: HomeAssistant, version: str) -> JsonObjekt:
    freigaben = freigaben_lesen(ha)
    register = {zeile["entity_id"]: zeile for zeile in ha.lesen("config/entity_registry/list")}
    geraete = {zeile["id"]: zeile for zeile in ha.lesen("config/device_registry/list")}
    bereiche = {zeile["area_id"]: zeile for zeile in ha.lesen("config/area_registry/list")}
    zustaende = {zeile["entity_id"]: zeile for zeile in ha.http_json("/api/states")}
    pipeline_liste = ha.lesen("assist_pipeline/pipeline/list")

    # Die Listenansicht enthält u. a. keine Aliasse oder Registry-Geräteklasse.
    registrierte_ids = [entitaet_id for entitaet_id in conversation_ids(freigaben) if entitaet_id in register]
    if registrierte_ids:
        details = ha.lesen("config/entity_registry/get_entries", entity_ids=registrierte_ids)
        for entitaet_id, detail in details.items():
            if detail is not None:
                register[entitaet_id].update(detail)
    entitaeten = entitaeten_aufbereiten(freigaben, register, geraete, bereiche, zustaende)

    namen = pipelinenamen()
    zielpipelines = zielpipelines_auswaehlen(pipeline_liste, namen)
    nach_agent = {}
    for pipeline in zielpipelines:
        nach_agent.setdefault(pipeline["conversation_engine"], []).append(pipeline)

    agenten = []
    for engine, pipelines in nach_agent.items():
        optionen, quellen, hinweise = ollama_optionen_lesen(ha, version, register.get(engine, {}))
        prompt = optionen.get("prompt")
        agenten.append({
            "conversation_engine": engine,
            "pipelines": [{"id": pipeline["id"], "name": pipeline["name"]} for pipeline in pipelines],
            "optionen": optionen,
            "quellen": quellen,
            "fehlende_felder": [feld for feld in OLLAMA_FELDER if feld not in optionen],
            "prompt_zeichen": len(prompt) if prompt is not None else None,
            "hinweise": hinweise,
        })

    vorhandene_namen = {pipeline["name"] for pipeline in zielpipelines}
    return {
        "ha_version": version,
        "assistent": "conversation",
        "entitaeten_gesamt": len(entitaeten),
        "nach_domaene": zaehle_domaenen(entitaeten),
        "entitaeten": entitaeten,
        "pipeline_liste": pipeline_liste,
        "ollama_agenten": agenten,
        "fehlende_zielpipelines": [name for name in namen if name not in vorhandene_namen],
    }


def markdown_zelle(wert: Any) -> str:
    if wert is None:
        return "—"
    text = wert if isinstance(wert, str) else json.dumps(wert, ensure_ascii=False)
    text = escape(text, quote=False)
    text = re.sub(r"([\\|*_`\[\]~])", r"\\\1", text)
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def markdown_zeile(*werte: Any) -> str:
    return "| " + " | ".join(map(markdown_zelle, werte)) + " |"


def uebersicht(bestand: JsonObjekt, dateiname: str) -> str:
    zeilen = [
        "# Bestand der Sprachsteuerung", "",
        f"Erfasst am {bestand['erfasst_am']}. [{dateiname}]({dateiname})", "",
        f"**{bestand['entitaeten_gesamt']}** für `conversation` freigegebene Entitäten", "",
        "| Domäne | Anzahl |", "| --- | ---: |",
    ]
    zeilen.extend(markdown_zeile(*eintrag) for eintrag in bestand["nach_domaene"].items())
    zeilen.extend([
        "", "## Freigegebene Entitäten", "",
        "| entity_id | Name | Bereich | Domäne | device_class | entity_category | Zustand |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ])
    for entitaet in bestand["entitaeten"]:
        zeilen.append(markdown_zeile(
            entitaet["entity_id"], entitaet["name"], entitaet["area"] or entitaet["area_id"],
            entitaet["domain"], entitaet["device_class"], entitaet["entity_category"], entitaet["state"],
        ))

    zeilen.extend([
        "", "## Pipelines", "",
        "| Name | conversation_engine | conversation_language | prefer_local_intents | stt_engine | tts_engine |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for pipeline in bestand["pipeline_liste"]["pipelines"]:
        zeilen.append(markdown_zeile(*(pipeline.get(feld) for feld in (
            "name", "conversation_engine", "conversation_language", "prefer_local_intents", "stt_engine", "tts_engine",
        ))))
    zeilen.extend(["", "— kennzeichnet fehlende Angaben.", "", "## Ollama-Gesprächsagenten"])

    for name in bestand["fehlende_zielpipelines"]:
        zeilen.extend(["", f"Pipeline {markdown_zelle(name)} fehlt."])
    for agent in bestand["ollama_agenten"]:
        namen = ", ".join(markdown_zelle(pipeline["name"]) for pipeline in agent["pipelines"])
        zeilen.extend(["", f"### {namen}", "", "| Option | Wert | Quelle |", "| --- | --- | --- |"])
        for feld in OLLAMA_FELDER:
            if feld != "prompt":
                zeilen.append(markdown_zeile(feld, agent["optionen"].get(feld), agent["quellen"].get(feld)))
        prompt = agent["optionen"].get("prompt")
        if prompt is not None:
            laengste_folge = max((len(treffer) for treffer in re.findall(r"`+", prompt)), default=0)
            zaun = "`" * max(3, laengste_folge + 1)
            zeilen.extend(["", f"Anweisungstext ({agent['prompt_zeichen']} Zeichen, {agent['quellen']['prompt']})",
                           "", f"{zaun}\n{prompt}\n{zaun}"])
        if agent["fehlende_felder"]:
            felder = ", ".join(f"`{feld}`" for feld in agent["fehlende_felder"])
            zeilen.extend(["", f"Nicht lesbar waren {felder}."])
        for hinweis in agent["hinweise"]:
            zeilen.extend(["", hinweis])
    return "\n".join(zeilen) + "\n"


def atomar_schreiben(pfad: Path, inhalt: str) -> None:
    datei = NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=pfad.parent, delete=False)
    temporaer = Path(datei.name)
    try:
        with datei:
            datei.write(inhalt)
        temporaer.replace(pfad)
    finally:
        temporaer.unlink(missing_ok=True)


@contextmanager
def ha_verbindung() -> Iterator[tuple[HomeAssistant, str]]:
    token = os.environ.get("HA_TOKEN", "").strip()
    if not token:
        raise Zugangsfehler("HA_TOKEN fehlt.")
    try:
        from websockets.exceptions import WebSocketException
        from websockets.sync.client import connect

        adresse = urlsplit(lokaler_wert("HA_URL").strip())
        if adresse.scheme not in {"http", "https"} or not adresse.hostname or adresse.username is not None:
            raise Zugangsfehler("HA_URL ist ungültig.")
        websocket_url = urlunsplit(("wss" if adresse.scheme == "https" else "ws", adresse.netloc,
                                   "/api/websocket", "", ""))
    except (ImportError, SystemExit, ValueError):
        raise Zugangsfehler("Der WebSocket-Zugang konnte nicht eingerichtet werden.") from None

    try:
        with connect(websocket_url, open_timeout=10, max_size=16 * 1024 * 1024) as websocket:
            ha = HomeAssistant(websocket, adresse, token)
            yield ha, ha.anmelden()
    except WebSocketException:
        raise Lesefehler("WebSocket-Verbindung fehlgeschlagen.") from None


def main() -> int:
    try:
        with ha_verbindung() as (ha, version):
            bestand = bestand_lesen(ha, version)

        zeit = datetime.now(timezone.utc)
        bestand["erfasst_am"] = zeit.isoformat()
        dateiname = f"bestand-{zeit.strftime(ZEITSTEMPEL_FORMAT)}.json"
        LOKAL.mkdir(exist_ok=True)
        atomar_schreiben(LOKAL / dateiname, json.dumps(bestand, ensure_ascii=False, indent=2) + "\n")
        atomar_schreiben(LOKAL / "bestand-uebersicht.md", uebersicht(bestand, dateiname))
    except Zugangsfehler:
        return 2
    except LESEFEHLER:
        return 1

    agenten = bestand["ollama_agenten"]
    print(bestand["entitaeten_gesamt"], len(bestand["nach_domaene"]), len(bestand["pipeline_liste"]["pipelines"]),
          len(agenten), sum(agent["prompt_zeichen"] is not None for agent in agenten),
          sum(len(agent["fehlende_felder"]) for agent in agenten))
    return 0


if __name__ == "__main__":
    sys.exit(main())
