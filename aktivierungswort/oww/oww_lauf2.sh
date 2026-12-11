#!/usr/bin/env bash
set -Eeuo pipefail

skript="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)/oww_lauf2.sh"
if [[ "${1:-}" != --intern ]]; then
    exec nice -n 10 bash "$skript" --intern "$@"
fi
shift

if (( $# > 1 )); then
    printf 'Genau einen Modus angeben.\n' >&2
    exit 2
fi
case "${1:-}" in
    --help|-h)
        printf 'Aufruf: bash oww/oww_lauf2.sh [--kurz|--hauptlauf]\n'
        exit 0
        ;;
    --kurz) modus=lauf2_kurz; kurz=(--kurz); kurz_features=(--short) ;;
    --hauptlauf|'') modus=lauf2; kurz=(); kurz_features=() ;;
    *) printf 'Unbekannter Modus: %s\n' "$1" >&2; exit 2 ;;
esac

oww="$(dirname -- "$skript")"
repo="$(dirname -- "$oww")"
arbeit="${ARBEIT:-/root/hey_homi}"
daten="${V5_DATEN:-$repo/v5/daten_v5/daten}"
arbeitsordner="$arbeit/oww"
quellen="$arbeitsordner/quellen"
dinner="${DINNER_PARTY:-$quellen/dipco/Dipco/audio}"
mww_v2="${MWW_V2:-$arbeit/export_v2/hey_homi.tflite}"
mww_v5="${MWW_V5:-$arbeit/export_v5/hey_homi.tflite}"
modell_lauf1="${OWW_LAUF1_MODELL:-$repo/export_oww/hey_homi.onnx}"
basispython="${OWW_PYTHON:-python3}"
mww_python="$arbeit/.venv/bin/python"
venv="$arbeitsordner/.venv_lauf2"
python="$venv/bin/python"
acav="$quellen/openwakeword_features_ACAV100M_2000_hrs_16bit.npy"
validierung="$quellen/validation_set_features.npy"

ausgabe="$oww/$modus"
if [[ "$modus" == lauf2 ]]; then
    exportordner="$repo/export_oww/lauf2"
    bericht="$oww/ABNAHME_oww_lauf2.md"
else
    exportordner="$ausgabe"
    bericht="$ausgabe/ABNAHME_oww_lauf2.md"
fi

mkdir -p -- "$arbeitsordner"
exec 9>>"$arbeitsordner/lauf.lock"
if ! flock -n 9; then
    printf 'In diesem Arbeitsordner läuft bereits ein openWakeWord-Lauf.\n' >&2
    exit 1
fi
mkdir -p -- "$ausgabe"
exec > >(tee -a "$ausgabe/oww_lauf.log") 2>&1
STATUS="$ausgabe/STATUS.txt"
status() {
    printf '%s  %s\n' "$(date -Is)" "$*" | tee -a "$STATUS"
}
aktuell="Vorprüfung"
trap 'fehler=$?; status "FEHLER in $aktuell (Exit $fehler)"; exit "$fehler"' ERR
trap 'status "ABBRUCH in $aktuell"; exit 130' INT
trap 'status "ABBRUCH in $aktuell"; exit 143' TERM
status "START $modus"

if [[ ! -x "$mww_python" || ! -d "$daten" || ! -s "$mww_v2" || ! -s "$mww_v5" ]]; then
    printf 'Die bestehende microWakeWord-venv, die v5-WAVs und beide TFLite-Modelle müssen lokal vorliegen.\n' >&2
    false
fi
if [[ ! -s "$acav" || ! -s "$validierung" ]]; then
    printf 'Die vollständigen offiziellen ACAV100M- und Validierungsmerkmale aus Lauf 1 fehlen unter %s.\n' "$quellen" >&2
    false
fi
if [[ "$modus" == lauf2 && ! -s "$modell_lauf1" ]]; then
    printf 'Das geprüfte Lauf-1-ONNX für die Vergleichsmessung fehlt unter %s.\n' "$modell_lauf1" >&2
    false
fi
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
export OMP_NUM_THREADS="${OWW_THREADS:-2}" OPENBLAS_NUM_THREADS="${OWW_THREADS:-2}"
export MKL_NUM_THREADS="${OWW_THREADS:-2}" TF_NUM_INTRAOP_THREADS="${OWW_THREADS:-2}"
export TF_NUM_INTEROP_THREADS=1
"$mww_python" "$oww/abnahme_oww.py" dinner --dinner "$dinner" "${kurz[@]}"

lauf1_vollstaendig() {
    local basis="$1"
    [[ -s "$basis/ABNAHME_oww.md" && -f "$basis/features.fertig" && -f "$basis/messdaten.fertig" &&
        -s "$basis/features/positiv.npy" && -s "$basis/features/negativ.npy" &&
        -s "$basis/features/probe.wav" && -s "$basis/features/daten.json" &&
        -s "$basis/messdaten/manifest.json" ]] || return 1
    cmp -s -- "$basis/modelle/hey_homi.onnx" "$modell_lauf1" || return 1
    "$mww_python" - "$basis/messdaten" <<'PY'
import json
import sys
from pathlib import Path

cache = Path(sys.argv[1])
try:
    manifest = json.loads((cache / "manifest.json").read_bytes())
    vollstaendig = (
        manifest["schema"] == 1 and manifest["kurz"] is False
        and manifest["clips"] and manifest["spuren"]
        and all((cache / eintrag["wav"]).is_file() for eintrag in manifest["clips"] + manifest["spuren"])
    )
except (OSError, ValueError, KeyError, TypeError):
    vollstaendig = False
sys.exit(not vollstaendig)
PY
}

lauf1=""
if [[ "$modus" == lauf2 ]]; then
    if [[ -n "${OWW_LAUF1_ZUSTAND:-}" ]]; then
        lauf1="$OWW_LAUF1_ZUSTAND"
        if ! lauf1_vollstaendig "$lauf1"; then
            printf 'OWW_LAUF1_ZUSTAND muss auf einen abgeschlossenen Lauf-1-Hauptlauf zum verwendeten ONNX mit vollständigem WAV-Cache zeigen.\n' >&2
            false
        fi
    elif [[ -z "${V5_DATEN:-}${DINNER_PARTY:-}${OWW_DATENSTAND:-}" ]]; then
        for ordner in "$arbeitsordner"/hauptlauf/*; do
            if lauf1_vollstaendig "$ordner"; then
                if [[ -z "$lauf1" ]]; then
                    lauf1="$ordner"
                elif ! cmp -s -- "$lauf1/messdaten/manifest.json" "$ordner/messdaten/manifest.json"; then
                    printf 'Zum Lauf-1-ONNX gehören unterschiedliche PCM-Caches. Den ursprünglichen Zwischenstand mit OWW_LAUF1_ZUSTAND angeben.\n' >&2
                    false
                fi
            fi
        done
    fi
fi

# Änderungen an Eingabepfaden oder Programmdateien erhalten eigene Zwischenstände.
stand="$(
    {
        printf '%s\n' "$modus" "$arbeit" "$daten" "$dinner" "$basispython" "$OMP_NUM_THREADS" "${OWW_DATENSTAND:-}"
        stat -Lc '%n %s %y' -- "$acav" "$validierung"
        sha256sum -- "$mww_v2" "$mww_v5" "$oww/requirements.txt" \
            "$oww/quellen_oww.py" "$oww/daten_oww.py" "$oww/abnahme_oww.py" \
            "$oww/trainieren_oww.py" "$oww/trainieren_oww_lauf2.py" \
            "$oww/laufbericht_oww.py" "$oww/laufbericht_oww_lauf2.py" "$skript"
        if [[ "$modus" == lauf2 ]]; then
            sha256sum -- "$modell_lauf1"
        fi
        if [[ -n "$lauf1" ]]; then
            sha256sum -- "$lauf1/features/daten.json" "$lauf1/messdaten/manifest.json"
            stat -Lc '%n %s %y' -- "$lauf1/features/positiv.npy" "$lauf1/features/negativ.npy" "$lauf1/features/probe.wav"
        fi
    } | sha256sum | cut -c1-16
)"
zustand="$arbeitsordner/$modus/$stand"
mkdir -p -- "$zustand"
features="$zustand/features"
cache="$zustand/messdaten"
modelle="$zustand/modelle"
bericht_lauf1=()
if [[ -n "$lauf1" ]]; then
    features="$lauf1/features"
    cache="$lauf1/messdaten"
fi

schritt() {
    local name="$1" beschreibung="$2"
    shift 2
    local marker="$zustand/$name.fertig" pfad
    local vollstaendig=1
    while [[ "$1" != -- ]]; do
        pfad="$1"
        [[ -s "$pfad" ]] || vollstaendig=0
        shift
    done
    shift
    if [[ -s "$marker" && "$vollstaendig" == 1 ]]; then
        status "$beschreibung – bereits fertig"
        return
    fi
    aktuell="$beschreibung"
    status "$beschreibung"
    "$@"
    date -Is > "$marker.teil"
    mv -f -- "$marker.teil" "$marker"
}

umgebung() {
    if [[ ! -x "$python" ]]; then
        "$basispython" -m venv "$venv"
    fi
    local pip=("$python" -m pip --isolated install --only-binary=:all:)
    "${pip[@]}" --index-url https://download.pytorch.org/whl/cpu 'torch==2.5.1'
    "${pip[@]}" --index-url https://pypi.org/simple -r "$oww/requirements.txt"
    "${pip[@]}" --index-url https://pypi.org/simple --no-deps openwakeword==0.6.0
    "$python" "$oww/quellen_oww.py" standard
    "$python" -c 'import onnx, openwakeword, torch'
}

kopiere() {
    local quelle="$1" ziel="$2"
    cp -- "$quelle" "$ziel.teil"
    mv -f -- "$ziel.teil" "$ziel"
}

schritt umgebung "Separate openWakeWord-Umgebung mit PyTorch und Standardmodellen" "$python" -- umgebung
if [[ -n "$lauf1" ]]; then
    status "Trainingsmerkmale und PCM-Zwischenstand aus Lauf 1 wiederverwenden"
else
    schritt features "Trainingsdaten prüfen, augmentieren und Merkmale erzeugen" \
        "$features/positiv.npy" "$features/negativ.npy" "$features/probe.wav" "$features/daten.json" -- \
        "$python" "$oww/daten_oww.py" --arbeit "$arbeit" --daten "$daten" --out "$features" \
        --ncpu "$OMP_NUM_THREADS" "${kurz_features[@]}"
fi

schritt training "Klassifikator trainieren, ONNX exportieren und auf einer WAV prüfen" \
    "$modelle/hey_homi.onnx" "$modelle/train.json" "$modelle/pruefung.json" -- \
    "$python" "$oww/trainieren_oww_lauf2.py" --features "$features" --acav "$acav" \
        --validation "$validierung" --output "$modelle" --probe "$features/probe.wav" "${kurz[@]}"
if [[ -z "$lauf1" ]]; then
    schritt messdaten "Gemeinsame PCM-Testdaten vorbereiten" "$cache/manifest.json" -- \
        "$mww_python" "$oww/abnahme_oww.py" vorbereiten --arbeit "$arbeit" --daten "$daten" \
        --cache "$cache" --dinner "$dinner" "${kurz[@]}"
fi
schritt mww "microWakeWord v2 und v5 messen" "$zustand/mww.json" -- \
    "$mww_python" "$oww/abnahme_oww.py" mww --cache "$cache" \
        --v2 "$mww_v2" --v5 "$mww_v5" --aus "$zustand/mww.json"
if [[ "$modus" == lauf2 ]]; then
    schritt oww_lauf1 "openWakeWord Lauf 1 für den Vergleich messen" "$zustand/oww_lauf1.json" -- \
        "$python" "$oww/abnahme_oww.py" oww --cache "$cache" \
        --modell "$modell_lauf1" --aus "$zustand/oww_lauf1.json"
    bericht_lauf1=(--lauf1 "$zustand/oww_lauf1.json")
fi
schritt oww "openWakeWord Lauf 2 im 80-ms-Stream messen" "$zustand/oww.json" -- \
    "$python" "$oww/abnahme_oww.py" oww --cache "$cache" \
        --modell "$modelle/hey_homi.onnx" --aus "$zustand/oww.json"
schritt bericht "Abnahmebericht erstellen" "$zustand/ABNAHME_oww_lauf2.md" -- \
    "$python" "$oww/laufbericht_oww_lauf2.py" --cache "$cache" --mww "$zustand/mww.json" \
        --oww "$zustand/oww.json" --daten "$features/daten.json" --modelle "$modelle" \
        --aus "$zustand/ABNAHME_oww_lauf2.md" "${bericht_lauf1[@]}"

aktuell="Bericht und geprüften ONNX-Export ablegen"
status "$aktuell"
mkdir -p -- "$exportordner"
kopiere "$modelle/hey_homi.onnx" "$exportordner/hey_homi.onnx"
kopiere "$modelle/train.json" "$ausgabe/train.json"
kopiere "$modelle/pruefung.json" "$ausgabe/pruefung.json"
kopiere "$zustand/ABNAHME_oww_lauf2.md" "$bericht"
status FERTIG
