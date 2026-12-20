#!/usr/bin/env bash
# In Ubuntu-homi über starte_v8.sh aufrufen.
set -euo pipefail
VERSION=v8
export CUDA_VISIBLE_DEVICES=-1 HART_GEWICHT="${HART_GEWICHT:-8.0}"

training_v8() {
  local stand="$ARBEIT/trained_models/hey_homi_v8"
  if [[ -e "$stand" || -L "$stand" || -e "$MODELL" || -L "$MODELL" ]]; then
    if [[ -f "$stand/.training_fertig" && -s "$MODELL/hey_homi.tflite" && -s "$MODELL/hey_homi.json" ]]; then
      schritt "Training v8 vollständig, weiter zur Abnahme"
      return
    fi
    echo "Abbruch: Unvollständiger v8-Lauf. Kein Fortsetzen. $stand und $MODELL prüfen und separat sichern." >&2
    exit 1
  fi

  schritt "Fehlstart-Analyse v7 (nur Bericht)"
  nice -n 10 "$PY" "$HIER/fehlstarts_v7.py"
  schritt "Trennprüfung, Mining und Merkmale hart_v7"
  nice -n 10 "$PY" "$HIER/daten_training_v8.py" --arbeit "$ARBEIT"

  local basis="$ARBEIT/v7s/features"
  export ZUSATZ_FEATURES="$basis/positive=3.0=true;$basis/negative=6.0=false;$W/features/hart_v7=$HART_GEWICHT=false"
  schritt "Training ($SCHRITTE Schritte, hart_v7 Gewicht $HART_GEWICHT)"
  FORTSETZEN=0 STUFE2_SCHRITTE=0 nice -n 10 bash "$TRAIN/trainieren_v.sh"
  touch "$stand/.training_fertig"
}

source "$(dirname "$0")/../v6/v6_training.sh"
