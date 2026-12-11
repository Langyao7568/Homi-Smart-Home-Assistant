#!/usr/bin/env bash
set -Eeuo pipefail

skript="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)/oww_lauf.sh"
if [[ "${1:-}" != --intern ]]; then
    exec nice -n 10 bash "$skript" --intern "$@"
fi
shift

case "${1:-}" in
    --help|-h)
        printf 'Aufruf: bash oww/oww_lauf.sh [--kurz|--hauptlauf]\n'
        exit 0
        ;;
    --kurz) modus=kurzlauf; suffix=.kurz.npy; kurz=(--kurz); short=(--short) ;;
    --hauptlauf|'') modus=hauptlauf; suffix=.npy; kurz=(); short=() ;;
    *) printf 'Unbekannter Modus: %s\n' "$1" >&2; exit 2 ;;
esac
if (( $# > 1 )); then
    printf 'Genau einen Modus angeben.\n' >&2
    exit 2
fi

oww="$(dirname -- "$skript")"
repo="$(dirname -- "$oww")"
arbeit="${ARBEIT:-/root/hey_homi}"
daten="${V5_DATEN:-$repo/v5/daten_v5/daten}"
dinner="${DINNER_PARTY:-$arbeit/negative_datasets}"
mww_v2="${MWW_V2:-$arbeit/export_v2/hey_homi.tflite}"
mww_v5="${MWW_V5:-$arbeit/export_v5/hey_homi.tflite}"
basispython="${OWW_PYTHON:-python3}"
arbeitsordner="$arbeit/oww"
mww_python="$arbeit/.venv/bin/python"
python="$arbeitsordner/.venv/bin/python"
quellen="$arbeitsordner/quellen"

if [[ "$modus" == kurzlauf ]]; then
    ausgabe="$oww/kurzlauf"
    exportordner="$ausgabe"
    bericht="$ausgabe/ABNAHME_oww.md"
else
    ausgabe="$oww"
    exportordner="$repo/export_oww"
    bericht="$oww/ABNAHME_oww.md"
fi

mkdir -p -- "$arbeitsordner" "$ausgabe"
exec 9>"$arbeitsordner/lauf.lock"
if ! flock -n 9; then
    printf 'In diesem Arbeitsordner läuft bereits ein openWakeWord-Lauf.\n' >&2
    exit 1
fi

exec > >(tee -a "$ausgabe/oww_lauf.log") 2>&1
STATUS="$ausgabe/STATUS.txt"
status() {
    printf '%s  %s\n' "$(date -Is)" "$*" | tee -a "$STATUS"
}
aktuell="Vorprüfung"
trap 'fehler=$?; status "FEHLER in $aktuell (Exit $fehler)"; exit "$fehler"' ERR
status "START $modus"

if [[ ! -x "$mww_python" || ! -d "$daten" || ! -s "$mww_v2" || ! -s "$mww_v5" ]]; then
    printf 'Die bestehende microWakeWord-venv, die v5-WAVs und beide TFLite-Modelle müssen lokal vorliegen.\n' >&2
    false
fi
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
export OMP_NUM_THREADS="${OWW_THREADS:-2}" OPENBLAS_NUM_THREADS="${OWW_THREADS:-2}"
export MKL_NUM_THREADS="${OWW_THREADS:-2}" TF_NUM_INTRAOP_THREADS="${OWW_THREADS:-2}"
export TF_NUM_INTEROP_THREADS=1
if [[ "$modus" == hauptlauf ]]; then
    "$mww_python" "$oww/abnahme_oww.py" dinner --dinner "$dinner"
fi

# Ein geänderter Programmstand oder andere Eingabepfade bekommen eigene Zwischenstände.
stand="$(
    {
        printf '%s\n' "$modus" "$arbeit" "$daten" "$dinner" "$mww_v2" "$mww_v5" "$basispython" "${OWW_DATENSTAND:-}"
        sha256sum -- "$mww_v2" "$mww_v5" "$oww/"*.py "$oww/requirements.txt" "$skript"
    } | sha256sum | cut -c1-16
)"
zustand="$arbeitsordner/$modus/$stand"
mkdir -p -- "$zustand"
features="$zustand/features"
modelle="$zustand/modelle"
cache="$zustand/messdaten"
acav="$quellen/openwakeword_features_ACAV100M_2000_hrs_16bit$suffix"
validierung="$quellen/validation_set_features$suffix"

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
    if [[ -f "$marker" && "$vollstaendig" == 1 ]]; then
        status "$beschreibung – bereits fertig"
        return
    fi
    aktuell="$beschreibung"
    status "$beschreibung"
    "$@"
    date -Is > "$marker"
}

umgebung() {
    if [[ ! -x "$python" ]]; then
        "$basispython" -m venv "$arbeitsordner/.venv"
    fi
    local pip=("$python" -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all:)
    "${pip[@]}" -r "$oww/requirements.txt"
    # Der Upstream fordert unter Linux tflite-runtime auch bei ONNX-Inferenz.
    "${pip[@]}" --no-deps openwakeword==0.6.0
    if "$python" -c 'import sys; sys.exit(not ((3, 10) <= sys.version_info[:2] <= (3, 11)))'; then
        if ! "${pip[@]}" 'numpy>=1.26,<2' tflite-runtime==2.14.0 tflite==2.18.0; then
            printf 'Optionale TFLite-Abhängigkeiten konnten nicht installiert werden.\n'
        fi
    fi
    "$python" "$oww/quellen_oww.py" standard
}

kopiere() {
    local quelle="$1" ziel="$2"
    cp -- "$quelle" "$ziel.teil"
    mv -f -- "$ziel.teil" "$ziel"
}

lege_modelle_ab() {
    local tflite
    tflite="$("$python" "$oww/laufbericht_oww.py" --modelle "$modelle" --hat-tflite)"
    mkdir -p -- "$exportordner"
    kopiere "$modelle/hey_homi.onnx" "$exportordner/hey_homi.onnx"
    if [[ "$tflite" == ja ]]; then
        kopiere "$modelle/hey_homi.tflite" "$exportordner/hey_homi.tflite"
    elif [[ -f "$exportordner/hey_homi.tflite" ]]; then
        mv --backup=numbered -- "$exportordner/hey_homi.tflite" "$exportordner/hey_homi.tflite.vor-$stand"
    fi
}

schritt umgebung "Separate openWakeWord-Umgebung und Standardmodelle" "$python" -- umgebung
schritt quellen "Offizielle ACAV100M- und Validierungsmerkmale laden" "$acav" "$validierung" -- \
    "$python" "$oww/quellen_oww.py" features --ziel "$quellen" "${kurz[@]}"
schritt features "Trainingsdaten prüfen, augmentieren und Merkmale erzeugen" \
    "$features/positiv.npy" "$features/negativ.npy" "$features/probe.wav" "$features/daten.json" -- \
    "$python" "$oww/daten_oww.py" --arbeit "$arbeit" --daten "$daten" --out "$features" \
        --ncpu "$OMP_NUM_THREADS" "${short[@]}"
schritt training "Klassifikator trainieren und Modelle exportieren" "$modelle/hey_homi.onnx" "$modelle/train.json" -- \
    "$python" "$oww/trainieren_oww.py" train --features "$features" --official-train "$acav" \
        --official-validation "$validierung" --output "$modelle" "${short[@]}"
schritt pruefung "Exportierte Modelle mit openWakeWord auf einer WAV prüfen" "$modelle/pruefung.json" -- \
    "$python" "$oww/trainieren_oww.py" pruefen --models "$modelle" --wav "$features/probe.wav"
if [[ "$modus" == kurzlauf ]]; then
    aktuell="Geprüfte Kurzlaufmodelle ablegen"
    lege_modelle_ab
    aktuell="DiPCo-Vorprüfung"
    "$mww_python" "$oww/abnahme_oww.py" dinner --dinner "$dinner" --kurz
fi
schritt messdaten "Gemeinsame PCM-Testdaten vorbereiten" "$cache/manifest.json" -- \
    "$mww_python" "$oww/abnahme_oww.py" vorbereiten --arbeit "$arbeit" --daten "$daten" \
        --cache "$cache" --dinner "$dinner" "${kurz[@]}"
schritt mww "microWakeWord v2 und v5 messen" "$zustand/mww.json" -- \
    "$mww_python" "$oww/abnahme_oww.py" mww --cache "$cache" \
        --v2 "$mww_v2" --v5 "$mww_v5" --aus "$zustand/mww.json"
schritt oww "openWakeWord im 80-ms-Stream messen" "$zustand/oww.json" -- \
    "$python" "$oww/abnahme_oww.py" oww --cache "$cache" \
        --modell "$modelle/hey_homi.onnx" --aus "$zustand/oww.json"

aktuell="Bericht und Export ablegen"
status "$aktuell"
"$python" "$oww/laufbericht_oww.py" --daten "$features/daten.json" --modelle "$modelle" --aus "$zustand/training.md"
"$python" "$oww/abnahme_oww.py" bericht --cache "$cache" --mww "$zustand/mww.json" --oww "$zustand/oww.json" \
    --training "$zustand/training.md" --aus "$zustand/ABNAHME_oww.md"
if [[ "$modus" == hauptlauf ]]; then
    lege_modelle_ab
fi
kopiere "$zustand/ABNAHME_oww.md" "$bericht"
status FERTIG
