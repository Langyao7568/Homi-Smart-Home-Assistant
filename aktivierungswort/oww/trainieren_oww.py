"""Trainiert und exportiert den binären Klassifikator für openWakeWord-Embeddings."""

import argparse
import json
from pathlib import Path

import numpy as np


EINGABEFORM = (16, 96)
MERKMALE = int(np.prod(EINGABEFORM))
RATE = 16000
BLOCK = 1280
COOLDOWN = 25  # 2 Sekunden bei 80 ms pro Block
SEED = 6503
VALIDIERUNGSSCHWELLEN = (0.10, 0.30, 0.50, 0.70, 0.90, 0.95)


def merkmale(pfad, form):
    daten = np.load(pfad, mmap_mode="r", allow_pickle=False)
    if daten.shape[1:] != form or not len(daten) or daten.dtype.kind != "f":
        raise ValueError(f"{pfad.name}: erwartet nichtleere Fließkomma-Merkmale (*, {form}), "
                         f"erhalten {daten.shape} ({daten.dtype})")
    return daten


def flach(daten):
    return np.asarray(daten, dtype=np.float32).reshape(len(daten), MERKMALE)


def anpassen(positiv, hart, acav, kurz):
    from sklearn.neural_network import MLPClassifier

    rng = np.random.default_rng(SEED)
    schritte, pro_gruppe = (12, 8) if kurz else (6000, 64)
    acav_anzahl = min(len(acav), schritte * pro_gruppe * 2)
    # Ohne Wiederholung aus der gesamten ACAV-Datei ziehen. In Dateireihenfolge
    # lesen, damit über den Lauf hinweg keine zufälligen Plattenzugriffe nötig sind.
    acav_zeilen = np.sort(rng.choice(len(acav), size=acav_anzahl, replace=False))
    acav_gruppen = np.array_split(acav_zeilen, schritte)
    modell = MLPClassifier(hidden_layer_sizes=(64,), activation="relu", solver="adam",
                           learning_rate_init=0.001, alpha=0.0001,
                           random_state=SEED, max_iter=schritte + 1)
    for schritt, acav_gruppe in enumerate(acav_gruppen, 1):
        rufe = positiv[rng.integers(len(positiv), size=pro_gruppe)]
        woerter = hart[rng.integers(len(hart), size=pro_gruppe)]
        x = np.concatenate((flach(rufe), flach(woerter), flach(acav[acav_gruppe])))
        y = np.zeros(len(x), dtype=np.int32)
        y[:pro_gruppe] = 1
        modell.batch_size = len(x)
        modell.partial_fit(x, y, classes=np.array([0, 1]))
        if schritt == 1 or schritt == schritte or schritt % 250 == 0:
            print(f"Training {schritt}/{schritte}, Batch-Loss {modell.loss_:.4f}", flush=True)
    return modell, schritte, acav_anzahl


def validieren(modell, rahmen):
    # Das offizielle Set enthält DiPCo. Es dient ausschließlich der Diagnose
    # nach abgeschlossenem Training, unabhängig von Modell- und Schwellwertwahl.
    fenster = np.lib.stride_tricks.sliding_window_view(rahmen, EINGABEFORM[0], axis=0)
    fenster = fenster.swapaxes(1, 2)
    scores = np.concatenate([
        modell.predict_proba(flach(fenster[i:i + 1024]))[:, 1]
        for i in range(0, len(fenster), 1024)
    ])
    stunden = len(rahmen) * BLOCK / RATE / 3600
    schwellen = {}
    for grenze in VALIDIERUNGSSCHWELLEN:
        ereignisse, naechster = 0, 0
        for i in np.flatnonzero(scores > grenze):
            if i >= naechster:
                ereignisse += 1
                naechster = i + COOLDOWN
        schwellen[f"{grenze:.2f}"] = {
            "ereignisse": ereignisse,
            "fehlstarts_pro_stunde": ereignisse / stunden,
        }
    return {"stunden": stunden, "merkmalsrahmen": len(rahmen),
            "bewertete_fenster": len(fenster), "schwellen": schwellen}


def export_onnx(modell, pfad, probe, erwartet):
    import onnx
    import onnxruntime as ort
    from onnx import TensorProto, helper, numpy_helper

    gewichte = [numpy_helper.from_array(w, name) for w, name in zip(
        (*modell.coefs_, *modell.intercepts_), ("gewicht1", "gewicht2", "bias1", "bias2"))]
    graph = helper.make_graph([
        helper.make_node("Flatten", ["embedding"], ["vektor"], axis=1),
        helper.make_node("Gemm", ["vektor", "gewicht1", "bias1"], ["aktivierung1"]),
        helper.make_node("Relu", ["aktivierung1"], ["verdeckt"]),
        helper.make_node("Gemm", ["verdeckt", "gewicht2", "bias2"], ["logit"]),
        helper.make_node("Sigmoid", ["logit"], ["score"]),
    ], "hey_homi",
        [helper.make_tensor_value_info("embedding", TensorProto.FLOAT, [1, *EINGABEFORM])],
        [helper.make_tensor_value_info("score", TensorProto.FLOAT, [1, 1])], gewichte)
    paket = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)], ir_version=8)
    onnx.checker.check_model(paket)
    daten = paket.SerializeToString()
    sitzungsoptionen = ort.SessionOptions()
    sitzungsoptionen.intra_op_num_threads = 1
    sitzungsoptionen.inter_op_num_threads = 1
    sitzung = ort.InferenceSession(daten, sess_options=sitzungsoptionen,
                                   providers=["CPUExecutionProvider"])
    np.testing.assert_allclose(sitzung.run(None, {"embedding": probe})[0], erwartet, atol=2e-5)
    atomar_schreiben(pfad, daten)


def export_tflite(modell, pfad, probe, erwartet):
    import flatbuffers
    import tflite as schema
    from tflite_runtime.interpreter import Interpreter

    # Ein FullyConnected-Operator mit KeepNumDims=False übernimmt das Flatten.
    # Die Gewichte stehen im Lite-Format in der Reihenfolge [Ausgang, Eingang].
    builder = flatbuffers.Builder(0)

    def vektor(elemente):
        builder.StartVector(4, len(elemente), 4)
        for element in reversed(elemente):
            builder.PrependUOffsetTRelative(element)
        return builder.EndVector()

    puffer = []
    for array in (None, modell.coefs_[0].T, modell.intercepts_[0],
                  modell.coefs_[1].T, modell.intercepts_[1]):
        daten = (builder.CreateByteVector(np.asarray(array, dtype="<f4").tobytes())
                 if array is not None else None)
        schema.BufferStart(builder)
        if daten is not None:
            schema.BufferAddData(builder, daten)
        puffer.append(schema.BufferEnd(builder))
    puffer_vektor = vektor(puffer)

    tensors = []
    verborgen = modell.coefs_[0].shape[1]
    for name, form, puffer_index in (
        ("embedding", (1, *EINGABEFORM), 0), ("gewicht1", (verborgen, MERKMALE), 1),
        ("bias1", (verborgen,), 2), ("verdeckt", (1, verborgen), 0),
        ("gewicht2", (1, verborgen), 3), ("bias2", (1,), 4),
        ("logit", (1, 1), 0), ("score", (1, 1), 0),
    ):
        name_offset = builder.CreateString(name)
        form_offset = builder.CreateNumpyVector(np.asarray(form, dtype="<i4"))
        schema.TensorStart(builder)
        schema.TensorAddName(builder, name_offset)
        schema.TensorAddShape(builder, form_offset)
        schema.TensorAddType(builder, schema.TensorType.FLOAT32)
        schema.TensorAddBuffer(builder, puffer_index)
        tensors.append(schema.TensorEnd(builder))
    tensor_vektor = vektor(tensors)

    codes = []
    for code in (schema.BuiltinOperator.FULLY_CONNECTED, schema.BuiltinOperator.LOGISTIC):
        schema.OperatorCodeStart(builder)
        schema.OperatorCodeAddVersion(builder, 1)
        schema.OperatorCodeAddBuiltinCode(builder, code)
        schema.OperatorCodeAddDeprecatedBuiltinCode(builder, code)
        codes.append(schema.OperatorCodeEnd(builder))
    code_vektor = vektor(codes)

    operatoren = []
    for code_idx, inputs, output, aktivierung in (
        (0, (0, 1, 2), 3, schema.ActivationFunctionType.RELU),
        (0, (3, 4, 5), 6, schema.ActivationFunctionType.NONE),
        (1, (6,), 7, None),
    ):
        eingabe = builder.CreateNumpyVector(np.asarray(inputs, dtype="<i4"))
        ausgabe = builder.CreateNumpyVector(np.asarray([output], dtype="<i4"))
        optionen = None
        if aktivierung is not None:
            schema.FullyConnectedOptionsStart(builder)
            schema.FullyConnectedOptionsAddFusedActivationFunction(builder, aktivierung)
            optionen = schema.FullyConnectedOptionsEnd(builder)
        schema.OperatorStart(builder)
        schema.OperatorAddOpcodeIndex(builder, code_idx)
        schema.OperatorAddInputs(builder, eingabe)
        schema.OperatorAddOutputs(builder, ausgabe)
        if optionen is not None:
            schema.OperatorAddBuiltinOptionsType(builder, schema.BuiltinOptions.FullyConnectedOptions)
            schema.OperatorAddBuiltinOptions(builder, optionen)
        operatoren.append(schema.OperatorEnd(builder))
    operatorkette = vektor(operatoren)

    eingabe = builder.CreateNumpyVector(np.asarray([0], dtype="<i4"))
    ausgabe = builder.CreateNumpyVector(np.asarray([7], dtype="<i4"))
    schema.SubGraphStart(builder)
    schema.SubGraphAddTensors(builder, tensor_vektor)
    schema.SubGraphAddInputs(builder, eingabe)
    schema.SubGraphAddOutputs(builder, ausgabe)
    schema.SubGraphAddOperators(builder, operatorkette)
    subgraph_vektor = vektor([schema.SubGraphEnd(builder)])
    schema.ModelStart(builder)
    schema.ModelAddVersion(builder, 3)
    schema.ModelAddOperatorCodes(builder, code_vektor)
    schema.ModelAddSubgraphs(builder, subgraph_vektor)
    schema.ModelAddBuffers(builder, puffer_vektor)
    builder.Finish(schema.ModelEnd(builder), file_identifier=b"TFL3")
    daten = bytes(builder.Output())

    interpreter = Interpreter(model_content=daten, num_threads=1)
    interpreter.allocate_tensors()
    interpreter.set_tensor(interpreter.get_input_details()[0]["index"], probe)
    interpreter.invoke()
    score = interpreter.get_tensor(interpreter.get_output_details()[0]["index"])
    np.testing.assert_allclose(score, erwartet, atol=2e-5)
    atomar_schreiben(pfad, daten)


def atomar_schreiben(pfad, daten):
    temp = pfad.with_name(pfad.name + ".part")
    temp.write_bytes(daten)
    temp.replace(pfad)


def json_schreiben(pfad, daten):
    atomar_schreiben(pfad, (json.dumps(daten, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def trainieren(args):
    positiv = merkmale(args.features / "positiv.npy", EINGABEFORM)
    hart = merkmale(args.features / "negativ.npy", EINGABEFORM)
    acav = merkmale(args.official_train, EINGABEFORM)
    rahmen = merkmale(args.official_validation, (EINGABEFORM[1],))
    if len(rahmen) < EINGABEFORM[0]:
        raise ValueError("Das Validierungsset ist kürzer als ein Merkmalsfenster.")
    modell, schritte, acav_anzahl = anpassen(positiv, hart, acav, args.short)
    diagnose = validieren(modell, rahmen)
    args.output.mkdir(parents=True, exist_ok=True)
    probe = np.random.default_rng(SEED).normal(size=(1, *EINGABEFORM)).astype(np.float32)
    erwartet = modell.predict_proba(flach(probe))[:, 1:]
    export_onnx(modell, args.output / "hey_homi.onnx", probe, erwartet)
    tflite_pfad = args.output / "hey_homi.tflite"
    tflite_pfad.unlink(missing_ok=True)
    try:
        export_tflite(modell, tflite_pfad, probe, erwartet)
        tflite = {"ok": True, "hinweis": "Klassifikator-Ausgabe mit TFLite Runtime geprüft"}
    except Exception as fehler:
        tflite = {"ok": False, "hinweis": f"{type(fehler).__name__}: {fehler}"}
        print(f"TFLite-Export fehlgeschlagen: {tflite['hinweis']}", flush=True)
    json_schreiben(args.output / "train.json", {
        "modus": "Kurzlauf" if args.short else "Hauptlauf", "seed": SEED, "schritte": schritte,
        "positive_merkmalsfenster": len(positiv), "harte_negative_merkmalsfenster": len(hart),
        "acav_verfuegbare_fenster": len(acav), "acav_genutzte_fenster": acav_anzahl,
        "export": {"onnx": {"ok": True, "hinweis": "Klassifikator-Ausgabe mit ONNX Runtime geprüft"},
                   "tflite": tflite},
        "validierung": diagnose,
    })


def wav_pruefen(pfad, pcm, backend):
    from openwakeword import Model

    if backend == "tflite":
        from tflite_runtime.interpreter import Interpreter

    name = pfad.stem
    modell = Model(wakeword_models=[str(pfad)], inference_framework=backend)
    if backend == "tflite" and not isinstance(modell.models[name], Interpreter):
        raise RuntimeError("openWakeWord hat keinen TFLite-Interpreter für das Modell verwendet.")
    scores = [float(modell.predict(block)[name]) for block in pcm.reshape(-1, BLOCK)]
    if not np.all(np.isfinite(scores)) or min(scores) < 0 or max(scores) > 1:
        raise ValueError("openWakeWord lieferte ungültige Wahrscheinlichkeiten.")
    return {"ok": True, "hinweis": "WAV mit openwakeword.Model gestreamt",
            "bloecke": len(scores), "max_score": max(scores)}


def pruefen(args):
    from scipy.io import wavfile

    rate, pcm = wavfile.read(args.wav)
    if rate != RATE or pcm.ndim != 1 or pcm.dtype != np.int16 or not len(pcm):
        raise ValueError("Für die WAV-Prüfung wird eine Mono-WAV mit 16 kHz und 16 Bit benötigt.")
    rand = RATE // 2
    rest = (-(len(pcm) + 2 * rand)) % BLOCK
    pcm = np.pad(pcm, (rand, rand + rest))
    ergebnis = {"onnx": wav_pruefen(args.models / "hey_homi.onnx", pcm, "onnx")}
    tflite_pfad = args.models / "hey_homi.tflite"
    if tflite_pfad.is_file():
        try:
            ergebnis["tflite"] = wav_pruefen(tflite_pfad, pcm, "tflite")
        except Exception as fehler:
            ergebnis["tflite"] = {"ok": False, "hinweis": f"{type(fehler).__name__}: {fehler}"}
    else:
        ergebnis["tflite"] = {"ok": False, "hinweis": "Kein TFLite-Export vorhanden"}
    for formatname, details in ergebnis.items():
        print(f"{formatname}: {details['hinweis']}", flush=True)
    json_schreiben(args.models / "pruefung.json", ergebnis)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="befehl", required=True)
    training = sub.add_parser("train")
    training.add_argument("--features", type=Path, required=True)
    training.add_argument("--official-train", type=Path, required=True)
    training.add_argument("--official-validation", type=Path, required=True)
    training.add_argument("--output", type=Path, required=True)
    training.add_argument("--short", action="store_true")
    training.set_defaults(ausfuehren=trainieren)
    pruefung = sub.add_parser("pruefen")
    pruefung.add_argument("--models", type=Path, required=True)
    pruefung.add_argument("--wav", type=Path, required=True)
    pruefung.set_defaults(ausfuehren=pruefen)
    args = parser.parse_args()
    args.ausfuehren(args)


if __name__ == "__main__":
    main()
