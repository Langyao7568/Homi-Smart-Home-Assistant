#!/usr/bin/env bash
# Bereitet "Hey Homi" v6 vor, trainiert und exportiert das abgenommene Modell.
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
TRAIN="$HIER/../training"
MODUS="${1:-}"
if [[ $# -gt 1 || ( -n "$MODUS" && "$MODUS" != --nur-training && "$MODUS" != --abnahme ) ]]; then
  echo "Aufruf: $0 [--nur-training|--abnahme]" >&2
  exit 2
fi

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then VERSION=v6; fi
export ARBEIT=/root/hey_homi VERSION SCHRITTE=40000 NEG_GEWICHT=6.0 SPEECH_GEWICHT=10.0
W="$ARBEIT/${VERSION}s"
PY="$ARBEIT/.venv/bin/python"
MODELL="$ARBEIT/export_$VERSION"
ZIEL="$HIER/../export_$VERSION"

if [[ "${TROCKEN:-0}" == 1 ]]; then
  exec "$PY" "$HIER/daten_training_$VERSION.py" --trocken
fi

schritt() { echo "=== $(date '+%F %T') $VERSION $* ===" | tee -a "$HIER/STATUS.txt"; }

training() {
  local daten=("$HIER/daten_training_$VERSION.py" --arbeit "$ARBEIT" --ziel "$W/daten")
  schritt "Datentrennung und Zusammenstellung"
  if [[ -f "$W/.merkmale_fertig" ]]; then
    "$PY" "${daten[@]}" --vorhanden
  else
    "$PY" "${daten[@]}"
    ln -sfnT "$ARBEIT/audioset_16k" "$W/audioset_16k"
    schritt "Merkmale"
    nice -n 10 "$PY" "$TRAIN/merkmale.py" --daten "$W/daten" --arbeit "$W"
    touch "$W/.merkmale_fertig"
  fi

  if [[ -s "$MODELL/hey_homi.tflite" && -s "$MODELL/hey_homi.json" ]]; then
    schritt "WSL-Export bereits vorhanden"
    return
  fi
  if [[ -e "$MODELL" ]]; then
    local sicherung
    sicherung="$(mktemp -d "$ARBEIT/.export_${VERSION}_unvollstaendig.XXXXXX")"
    mv -- "$MODELL" "$sicherung/"
    schritt "Unvollständigen WSL-Export gesichert"
  fi

  schritt "Training ($SCHRITTE Schritte)"
  export ZUSATZ_FEATURES="$W/features/positive=3.0=true;$W/features/negative=6.0=false"
  FORTSETZEN=1 STUFE2_SCHRITTE=0 nice -n 10 bash "$TRAIN/trainieren_v.sh"
}

abnahme() (
  if [[ ! -s "$MODELL/hey_homi.tflite" || ! -s "$MODELL/hey_homi.json" ]]; then
    echo "WSL-Export $VERSION fehlt oder ist unvollständig." >&2
    exit 1
  fi
  local cutoff zwischen=""
  cutoff="$(mktemp "$ARBEIT/.$VERSION-cutoff.XXXXXX")"
  trap 'rm -f -- "$cutoff"; if [[ -n "$zwischen" ]]; then rm -f -- "$zwischen/hey_homi.tflite" "$zwischen/hey_homi.json"; rmdir -- "$zwischen"; fi' EXIT
  schritt "Abnahme"
  "$PY" "$HIER/abnahme_$VERSION.py" --cutoff-aus "$cutoff"

  schritt "Export"
  mkdir -p -- "$ZIEL"
  zwischen="$(mktemp -d "$ZIEL/.export.XXXXXX")"
  cp -- "$MODELL/hey_homi.tflite" "$zwischen/"
  "$PY" - "$MODELL/hey_homi.json" "$cutoff" "$zwischen/hey_homi.json" <<'PY'
import json
import os
import sys
from pathlib import Path

manifest, cutoff_datei, ziel = map(Path, sys.argv[1:])
cutoff = float(cutoff_datei.read_text(encoding="utf-8").strip())
if not 0.80 <= cutoff <= 0.99:
    raise SystemExit(f"Ungültiger {os.environ['VERSION']}-Cutoff: {cutoff}")
modell = json.loads(manifest.read_text(encoding="utf-8"))
modell["micro"]["probability_cutoff"] = cutoff
ziel.write_text(json.dumps(modell, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PY
  mv -fT -- "$zwischen/hey_homi.tflite" "$ZIEL/hey_homi.tflite"
  mv -fT -- "$zwischen/hey_homi.json" "$ZIEL/hey_homi.json"
  schritt "FERTIG -> export_$VERSION, ABNAHME_$VERSION.md"
)

cd "$ARBEIT"
if [[ "$MODUS" != --abnahme ]]; then
  if [[ "$VERSION" == v8 ]]; then
    training_v8
  else
    training
  fi
fi
if [[ "$MODUS" != --nur-training ]]; then
  abnahme
fi
