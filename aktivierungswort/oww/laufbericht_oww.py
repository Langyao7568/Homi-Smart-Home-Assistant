"""Ergänzt den Abnahmebericht um Training und Exportprüfung."""

import argparse
import json
from pathlib import Path


QUELLEN = {
    "v5_positiv": "v5 positiv",
    "v5_positiv_fern": "v5 positiv fern",
    "v5_negativ": "v5 negativ",
    "v5_negativ_homi": "v5 negativ Homi",
    "alt_positiv": "Alte Rufe (train)",
    "alt_negativ": "Alte harte Negative (train)",
}


def lies(pfad):
    return json.loads(pfad.read_text(encoding="utf-8"))


def datenbericht(daten):
    zeilen = [
        "| WAV-Quelle | Vorhanden | Nach Prüfung | Verwendet | Merkmalsfenster |",
        "|---|---:|---:|---:|---:|",
    ]
    for quelle, name in QUELLEN.items():
        counts = " | ".join(str(daten[key][quelle]) for key in
                            ("wav_verfuegbar", "wav_nach_pruefung", "wav_verwendet", "merkmalsfenster"))
        zeilen.append(f"| {name} | {counts} |")
    p = daten["pruefung"]
    a = daten["augmentierung"]
    schnitt = p["augmentierung_dateipfade_schnittmenge"]
    n = p["ausgeschlossen"]
    zeilen.extend([
        "",
        f"Die Prüfung verglich {p['trainingsclips_geprueft']} Trainingskandidaten mit "
        f"{p['test_wavs_geprueft']} Test-WAVs. Nach der Filterung blieben "
        f"{p['dateinamen_schnittmenge']} gemeinsame normalisierte Dateinamen, "
        f"{p['dateipfade_schnittmenge']} gemeinsame Dateipfade und "
        f"{p['gehaltene_stimmen_schnittmenge']} gemeinsame zurückgehaltene Stimmen "
        "aus den Ruf-, Satz- und Qwen-Testdaten.",
        f"Ausgeschlossen wurden {n['name_oder_datei']} Kandidaten mit gleichem Namen oder Pfad, "
        f"{n['gehaltene_stimme']} mit zurückgehaltener Stimme und {n['v5_fern_testmusik']} "
        "voraugmentierte v5-Fernclips mit Musik aus der v5-Testmenge.",
    ])
    if p["piper_homi_stimme_geteilt"]:
        zeilen.append("Die verlangten Trainingsnegative und die Störspur homi_piper verwenden "
                      "dieselbe synthetische Stimme. Die Störspur besteht aus getrennt "
                      "zurückgehaltenen Satzpositionen.")
    zeilen.extend([
        f"Der Trainingspool enthält {a['mit_rirs']} MIT-Impulsantworten, {a['audioset_16k']} "
        f"AudioSet-WAVs und {a['fma_16k']} FMA-WAVs. Gemeinsame Dateien der "
        f"Trainings- und Testpools (MIT, AudioSet, FMA) "
        f"{schnitt['mit_rirs']}/{schnitt['audioset_16k']}/{schnitt['fma_16k']}.",
        "Die Zuordnung der Musik zu den voraugmentierten v5-Fernclips beruht auf dem "
        "Seed, der Dateireihenfolge und den WAV-Längen aus dem v5-Generator. "
        "Sie setzt denselben lokalen Augmentierungsbestand voraus.",
    ])
    return zeilen


def bericht(daten, training, pruefung, tflite):
    zeilen = [
        "## Training",
        "",
        "Ein kleiner Klassifikator lernt auf den 16 × 96 Merkmalen der Standardmodelle "
        "von openWakeWord. So lassen sich die vorhandenen deutschen WAVs wiederverwenden. "
        "Der Export enthält den Klassifikator für die gemeinsame Vorverarbeitung in openWakeWord.",
        "",
        *datenbericht(daten),
        "",
        f"{training['schritte']} Trainingsschritte nutzten "
        f"{training['acav_genutzte_fenster']} von {training['acav_verfuegbare_fenster']} "
        "offiziellen ACAV100M-Merkmalsfenstern.",
        "",
        "### Offizielles openWakeWord-Validierungsset",
        "",
    ]
    v = training["validierung"]
    zeilen.extend([
        f"Nach dem Training wurden {v['stunden']:.3f} h "
        f"({v['bewertete_fenster']} Fenster) ausgewertet. Das offizielle Set enthält DiPCo. "
        "Die Auswertung dient als zusätzliche Diagnose nach dem Training. "
        "Die Schwellwertwahl für die Abnahme verwendet die gemeinsamen WAVs.",
        "",
        "| Schwellwert | Ereignisse | Fehl/h |",
        "|---:|---:|---:|",
    ])
    for schwelle, werte in v["schwellen"].items():
        zeilen.append(f"| {schwelle} | {werte['ereignisse']} | {werte['fehlstarts_pro_stunde']:.2f} |")
    onnx = pruefung["onnx"]
    zeilen.extend([
        "",
        "### Export",
        "",
        f"- ONNX lud mit `openwakeword.Model` und verarbeitete {onnx['bloecke']} WAV-Blöcke "
        f"(höchster Score {onnx['max_score']:.4f}).",
    ])
    if tflite:
        lite = pruefung["tflite"]
        zeilen.append(f"- TFLite lud mit `openwakeword.Model` und verarbeitete {lite['bloecke']} WAV-Blöcke "
                      f"(höchster Score {lite['max_score']:.4f}).")
    else:
        zeilen.append("- Für TFLite fehlt eine erfolgreiche Export- und WAV-Prüfung. Das Log enthält den Befund.")
    return "\n".join(zeilen) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelle", required=True, type=Path)
    parser.add_argument("--daten", type=Path)
    parser.add_argument("--aus", type=Path)
    parser.add_argument("--hat-tflite", action="store_true")
    args = parser.parse_args()
    t = lies(args.modelle / "train.json")
    p = lies(args.modelle / "pruefung.json")
    tflite = t["export"]["tflite"]["ok"] and p["tflite"]["ok"] and (args.modelle / "hey_homi.tflite").is_file()
    if args.hat_tflite:
        print("ja" if tflite else "nein")
    else:
        if args.daten is None or args.aus is None:
            parser.error("--daten und --aus sind für den Bericht erforderlich")
        args.aus.write_text(bericht(lies(args.daten), t, p, tflite), encoding="utf-8")


if __name__ == "__main__":
    main()
