"""Lädt die offiziellen openWakeWord-Modelle und Negativmerkmale."""

import argparse
import hashlib
import re
import subprocess
from io import BytesIO
from pathlib import Path

import numpy as np
import requests


MODELL_URL = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1"
FEATURE_URL = (
    "https://huggingface.co/datasets/davidscripka/openwakeword_features"
    "/resolve/985bf1b47e7f19c07741af82bfe32d5a9dc56096"
)
FEATURES = {
    "openwakeword_features_ACAV100M_2000_hrs_16bit.npy": (
        "721a66d0682c65a1b5c1da0aa109409cede1d20e28b15235c344b000cbb7654f",
        17_280_000_128,
        4 * 1024**2,
    ),
    "validation_set_features.npy": (
        "a56a8a0f8e0efb91900acc6de4c0cdf4c564842e8475a7d49b36c039e17a690f",
        184_836_608,
        2 * 1024**2,
    ),
}


def sha256(pfad):
    digest = hashlib.sha256()
    with pfad.open("rb") as datei:
        for stueck in iter(lambda: datei.read(8 * 1024**2), b""):
            digest.update(stueck)
    return digest.hexdigest()


def laden(url, ziel, *, fortsetzen=False):
    teil = ziel.with_suffix(ziel.suffix + ".teil")
    befehl = ["curl", "-fL", "--connect-timeout", "20", "--retry", "4", "-o", str(teil)]
    if fortsetzen:
        befehl += ["-C", "-"]
    subprocess.run([*befehl, url], check=True)
    return teil


def standard():
    import openwakeword

    ziel = Path(openwakeword.__file__).parent / "resources/models"
    ziel.mkdir(parents=True, exist_ok=True)
    formate = ["onnx"]
    try:
        from tflite_runtime import interpreter  # noqa: F401
    except ImportError:
        pass
    else:
        formate.append("tflite")
    for formatname in formate:
        for modell in ("melspectrogram", "embedding_model"):
            pfad = ziel / f"{modell}.{formatname}"
            if not pfad.is_file() or pfad.stat().st_size == 0:
                try:
                    teil = laden(f"{MODELL_URL}/{pfad.name}", pfad)
                    teil.replace(pfad)
                except subprocess.CalledProcessError:
                    if formatname == "onnx":
                        raise
                    print(f"TFLite-Standardmodell konnte nicht geladen werden: {pfad.name}", flush=True)


def header(datei):
    version = np.lib.format.read_magic(datei)
    if version == (1, 0):
        return np.lib.format.read_array_header_1_0(datei)
    if version == (2, 0):
        return np.lib.format.read_array_header_2_0(datei)
    raise ValueError(f"Unbekannte NPY-Version: {version}")


def prefix(daten, ziel):
    datei = BytesIO(daten)
    form, fortran, dtype = header(datei)
    if fortran or dtype.kind != "f" or form[1:] not in ((96,), (16, 96)):
        raise ValueError("Unerwartetes NPY-Layout der offiziellen Features")
    zeile = int(np.prod(form[1:]))
    rest = datei.getbuffer()[datei.tell():]
    anzahl = min(len(rest) // (zeile * dtype.itemsize), form[0])
    if anzahl < 64:
        raise ValueError("Der geladene Ausschnitt enthält weniger als 64 vollständige Zeilen")
    merkmale = np.frombuffer(rest, dtype=dtype, count=anzahl * zeile).reshape((anzahl, *form[1:]))
    teil = ziel.with_suffix(".teil")
    with teil.open("wb") as aus:
        np.save(aus, merkmale, allow_pickle=False)
    teil.replace(ziel)


def kurz_laden(url, limit):
    zusatz = {"Range": f"bytes=0-{limit - 1}", "Accept-Encoding": "identity"}
    with requests.get(url, headers=zusatz, stream=True, timeout=(20, 60)) as antwort:
        antwort.raise_for_status()
        if antwort.status_code == 206:
            bereich = antwort.headers.get("Content-Range", "")
            if not re.fullmatch(r"bytes 0-\d+/\d+", bereich):
                raise ValueError("Der Server lieferte einen unerwarteten Bytebereich")
        elif antwort.status_code != 200:
            raise ValueError(f"Download antwortete mit HTTP {antwort.status_code}")
        return antwort.raw.read(limit)


def features(ziel, kurz):
    ziel.mkdir(parents=True, exist_ok=True)
    for name, (digest, groesse, limit) in FEATURES.items():
        voll = ziel / name
        attest = voll.with_suffix(".sha256")
        voll_geprueft = (
            voll.is_file() and voll.stat().st_size == groesse
            and attest.is_file() and attest.read_text().strip() == digest
        )
        if kurz:
            ausschnitt = voll.with_suffix(".kurz.npy")
            if not ausschnitt.is_file():
                if voll_geprueft:
                    with voll.open("rb") as datei:
                        daten = datei.read(limit)
                else:
                    daten = kurz_laden(f"{FEATURE_URL}/{name}", limit)
                prefix(daten, ausschnitt)
            print(f"{ausschnitt.name}: {np.load(ausschnitt, mmap_mode='r').shape}", flush=True)
            continue
        if not voll_geprueft:
            if not (voll.is_file() and voll.stat().st_size == groesse and sha256(voll) == digest):
                teil = voll.with_suffix(".npy.teil")
                if not teil.is_file() or teil.stat().st_size < groesse:
                    teil = laden(f"{FEATURE_URL}/{name}", voll, fortsetzen=True)
                if teil.stat().st_size != groesse or sha256(teil) != digest:
                    if teil.stat().st_size >= groesse:
                        teil.unlink()
                    raise ValueError(f"Größe oder SHA256 stimmt nicht: {name}")
                teil.replace(voll)
            attest.write_text(digest + "\n")
        print(f"{voll.name}: {np.load(voll, mmap_mode='r').shape}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    aktionen = parser.add_subparsers(dest="aktion", required=True)
    aktionen.add_parser("standard")
    feature_parser = aktionen.add_parser("features")
    feature_parser.add_argument("--ziel", required=True, type=Path)
    feature_parser.add_argument("--kurz", action="store_true")
    args = parser.parse_args()
    if args.aktion == "standard":
        standard()
    else:
        features(args.ziel, args.kurz)


if __name__ == "__main__":
    main()
