"""Trainiert den Lauf-2-Klassifikator nach dem openWakeWord-Rezept v0.6.0."""

import argparse
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch
from torch import nn

if __package__:
    from . import trainieren_oww as lauf1
else:
    import trainieren_oww as lauf1

# https://github.com/dscripka/openWakeWord/tree/c8ef6912c5feccf1037b852d9bc6c7ed644135ba
BREITE = 32
PHASEN = (50000, 5000, 5000)
BATCH = (1024, 50, 50)  # ACAV100M, deutsche Negative, positive Rufe
KURZ_PHASEN = (24, 5, 5)
KURZ_BATCH = (128, 16, 16)
KURZ_VALIDIERUNGSRAHMEN = 4096
VALIDIERUNGSBATCH = 4096
ACAV_FENSTER = 5_625_000
VALIDIERUNGSRAHMEN = 481_345
MAX_NEGATIVE_WEIGHT = 1500
TARGET_FALSE_POSITIVES_PER_HOUR = 0.2
SCHWELLE = 0.50


def dnn():
    # Eingangsschicht und ein weiterer FCN-Block, jeweils mit LayerNorm und ReLU.
    return nn.Sequential(
        nn.Flatten(), nn.Linear(lauf1.MERKMALE, BREITE), nn.LayerNorm(BREITE), nn.ReLU(),
        nn.Linear(BREITE, BREITE), nn.LayerNorm(BREITE), nn.ReLU(),
        nn.Linear(BREITE, 1), nn.Sigmoid(),
    )


class Merkmalsstrom:
    """Liest ACAV sequenziell aus dem mmap und kann deutsche Merkmale mischen."""

    def __init__(self, daten, reihenfolge=None):
        self.daten = daten
        self.reihenfolge = reihenfolge
        self.gelesen = 0

    def batch(self, anzahl):
        start = self.gelesen % len(self.daten)
        self.gelesen += anzahl
        if self.reihenfolge is None and start + anzahl <= len(self.daten):
            return self.daten[start:start + anzahl]
        indices = np.arange(start, start + anzahl) % len(self.daten)
        if self.reihenfolge is not None:
            indices = self.reihenfolge[indices]
        return self.daten[indices]


def lernrate(schritt, schritte, spitze):
    warmup = schritte // 5
    hold = schritte // 3
    if schritt < warmup:
        return spitze * schritt / warmup
    if schritt < warmup + hold:
        return spitze
    fortschritt = (schritt - warmup - hold) / (schritte - warmup - hold)
    return spitze * (1 + np.cos(np.pi * fortschritt)) / 2


def bewerten(modell, fenster):
    anzahl = 0
    with torch.inference_mode():
        for start in range(0, len(fenster), VALIDIERUNGSBATCH):
            batch = np.array(fenster[start:start + VALIDIERUNGSBATCH], dtype=np.float32, order="C")
            scores = modell(torch.from_numpy(batch))
            if not torch.isfinite(scores).all():
                raise ValueError("Der Checkpoint liefert in der Validierung ungültige Wahrscheinlichkeiten.")
            anzahl += (scores >= SCHWELLE).sum().item()
    return anzahl


def checkpoint_rang(checkpoint):
    rate = checkpoint["fehlstarts_pro_stunde"]
    recall = checkpoint["recall"]
    if rate <= TARGET_FALSE_POSITIVES_PER_HOUR:
        return (0, -recall, rate)
    return (1, rate, -recall)


def anpassen(positiv, hart, acav, rahmen, kurz):
    rng = np.random.default_rng(lauf1.SEED)
    torch.manual_seed(lauf1.SEED)
    modell = dnn()
    optimizer = torch.optim.Adam(modell.parameters(), lr=1e-4)
    phasen = KURZ_PHASEN if kurz else PHASEN
    batchgroessen = KURZ_BATCH if kurz else BATCH
    if kurz:
        rahmen = rahmen[:KURZ_VALIDIERUNGSRAHMEN]
    fenster = np.lib.stride_tricks.sliding_window_view(rahmen, lauf1.EINGABEFORM[0], axis=0).swapaxes(1, 2)
    stunden = len(rahmen) * lauf1.BLOCK / lauf1.RATE / 3600
    print(f"Validierung: {len(fenster)} Fenster über {stunden:.3f} h", flush=True)

    acav_strom = Merkmalsstrom(acav)
    stroeme = (acav_strom, Merkmalsstrom(hart, rng.permutation(len(hart))),
               Merkmalsstrom(positiv, rng.permutation(len(positiv))))
    labels = torch.zeros((sum(batchgroessen), 1))
    labels[-batchgroessen[-1]:] = 1
    positivmaske = labels == 1
    negativmaske = ~positivmaske
    max_gewicht = MAX_NEGATIVE_WEIGHT
    bester = None
    beste_gewichte = None
    gesamt = updates = 0
    ablauf = []

    for phase, schritte in enumerate(phasen, 1):
        spitze = 10.0 ** (-3 - phase)
        start = schritte - schritte // 4 if phase == 1 else 1
        pruefschritte = set(np.linspace(start, schritte, min(20, schritte - start + 1), dtype=int))
        gewichte = np.linspace(1, max_gewicht, schritte, dtype=np.float32)
        akkumuliert = 0
        beste_rate = float("inf")
        print(f"Phase {phase}: {schritte} Schritte, Negativgewicht 1–{max_gewicht}", flush=True)
        optimizer.zero_grad()
        for schritt, gewicht in enumerate(gewichte, 1):
            x = np.concatenate([strom.batch(n) for strom, n in zip(stroeme, batchgroessen)], dtype=np.float32)
            scores = modell(torch.from_numpy(x))
            schwierig = (negativmaske & (scores >= 0.001)) | (positivmaske & (scores < 0.999))
            anzahl = schwierig.sum().item()
            if anzahl:
                ziele = labels[schwierig]
                w = torch.where(ziele == 1, 1.0, float(gewicht))
                nn.functional.binary_cross_entropy(scores[schwierig], ziele, weight=w, reduction="sum").backward()
                akkumuliert += anzahl
            if akkumuliert and (akkumuliert >= 128 or schritt == schritte):
                optimizer.param_groups[0]["lr"] = lernrate(schritt - 1, schritte, spitze)
                for parameter in modell.parameters():
                    parameter.grad.div_(akkumuliert)
                optimizer.step()
                optimizer.zero_grad()
                akkumuliert = 0
                updates += 1

            gesamt += 1
            if schritt in pruefschritte:
                modell.eval()
                fehlfenster = bewerten(modell, fenster)
                recall = bewerten(modell, positiv) / len(positiv)
                modell.train()
                rate = fehlfenster / stunden
                beste_rate = min(beste_rate, rate)
                kandidat = {"schritt": gesamt, "fehlfenster": fehlfenster, "fehlstarts_pro_stunde": rate,
                            "recall": recall}
                if bester is None or checkpoint_rang(kandidat) < checkpoint_rang(bester):
                    bester = kandidat
                    beste_gewichte = deepcopy(modell.state_dict())
                print(f"Schritt {gesamt}: {rate:.3f} Fehlfenster/h, Recall auf Trainingsrufen {recall:.3f}", flush=True)
            elif schritt == 1 or schritt % 250 == 0:
                print(f"Phase {phase}: Schritt {schritt}/{schritte}", flush=True)

        ablauf.append({"schritte": schritte, "max_negative_weight": max_gewicht,
                       "beste_fehlstarts_pro_stunde": beste_rate})
        if beste_rate > TARGET_FALSE_POSITIVES_PER_HOUR:
            max_gewicht *= 2

    modell.load_state_dict(beste_gewichte)
    return modell.eval(), {
        "schritte": gesamt,
        "optimizer_updates": updates,
        "phasen": ablauf,
        "batchgroessen": list(batchgroessen),
        "acav_verfuegbare_fenster": len(acav),
        "acav_genutzte_fenster": min(len(acav), acav_strom.gelesen),
        "acav_gelesene_fenster": acav_strom.gelesen,
        "validierung": {
            "stunden": stunden,
            "merkmalsrahmen": len(rahmen),
            "bewertete_fenster": len(fenster),
            "ziel_fehlstarts_pro_stunde": TARGET_FALSE_POSITIVES_PER_HOUR,
            "ziel_erreicht": bester["fehlstarts_pro_stunde"] <= TARGET_FALSE_POSITIVES_PER_HOUR,
            "checkpoint_schwelle": SCHWELLE,
            "ausgewaehlter_checkpoint": bester,
        },
    }


def exportiere_onnx(modell, pfad):
    import onnx
    import onnxruntime as ort

    probe = np.random.default_rng(lauf1.SEED).normal(size=(1, *lauf1.EINGABEFORM)).astype(np.float32)
    tensor = torch.from_numpy(probe)
    with torch.inference_mode():
        erwartet = modell(tensor).numpy()
    puffer = BytesIO()
    torch.onnx.export(modell, tensor, puffer, opset_version=13, dynamo=False,
                      input_names=["embedding"], output_names=["score"])
    daten = puffer.getvalue()
    onnx.checker.check_model(daten)
    optionen = ort.SessionOptions()
    optionen.intra_op_num_threads = optionen.inter_op_num_threads = 1
    sitzung = ort.InferenceSession(daten, sess_options=optionen, providers=["CPUExecutionProvider"])
    np.testing.assert_allclose(sitzung.run(None, {"embedding": probe})[0], erwartet, atol=2e-5)
    pfad.write_bytes(daten)


def trainieren(args):
    from scipy.io import wavfile

    positiv = lauf1.merkmale(args.features / "positiv.npy", lauf1.EINGABEFORM)
    hart = lauf1.merkmale(args.features / "negativ.npy", lauf1.EINGABEFORM)
    acav = lauf1.merkmale(args.acav, lauf1.EINGABEFORM)
    rahmen = lauf1.merkmale(args.validation, (lauf1.EINGABEFORM[1],))
    if len(rahmen) < lauf1.EINGABEFORM[0]:
        raise ValueError("Das Validierungsset ist kürzer als ein Merkmalsfenster.")
    if not args.kurz:
        if (len(acav), len(rahmen)) != (ACAV_FENSTER, VALIDIERUNGSRAHMEN):
            raise ValueError("Der Hauptlauf benötigt die vollständigen offiziellen ACAV- und Validierungsmerkmale.")
        if len(acav) > sum(PHASEN) * BATCH[0]:
            raise ValueError("Die geplanten Schritte decken nicht die gesamte ACAV-Datei ab.")
    rate, pcm = wavfile.read(args.probe)
    if rate != lauf1.RATE or pcm.ndim != 1 or pcm.dtype != np.int16 or not len(pcm):
        raise ValueError("Für die WAV-Prüfung wird eine Mono-WAV mit 16 kHz und 16 Bit benötigt.")
    rand = lauf1.RATE // 2
    rest = (-(len(pcm) + 2 * rand)) % lauf1.BLOCK
    pcm = np.pad(pcm, (rand, rand + rest))

    modell, info = anpassen(positiv, hart, acav, rahmen, args.kurz)
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output) as temp:
        pfad = Path(temp) / "hey_homi.onnx"
        exportiere_onnx(modell, pfad)
        pruefung = lauf1.wav_pruefen(pfad, pcm, "onnx")
        pfad.replace(args.output / pfad.name)
    print(pruefung["hinweis"], flush=True)
    lauf1.json_schreiben(args.output / "pruefung.json", {"onnx": pruefung})
    lauf1.json_schreiben(args.output / "train.json", {
        "modus": "Kurzlauf" if args.kurz else "Hauptlauf", "seed": lauf1.SEED,
        "upstream": "openWakeWord v0.6.0 (c8ef6912c5feccf1037b852d9bc6c7ed644135ba)",
        "positive_merkmalsfenster": len(positiv), "harte_negative_merkmalsfenster": len(hart),
        "export": {"onnx": {"ok": True, "hinweis": "Klassifikator-Ausgabe mit ONNX Runtime geprüft"}},
        **info,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("features", "acav", "validation", "output", "probe"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--kurz", action="store_true")
    trainieren(parser.parse_args())


if __name__ == "__main__":
    main()
