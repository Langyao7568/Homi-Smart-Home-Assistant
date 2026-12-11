#!/usr/bin/env bash
# Kompletter Lauf: Einrichtung, Daten, Merkmale, Training. Jeder Schritt ist fortsetzbar.
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
export ARBEIT="${ARBEIT:-$HOME/hey_homi}"
DATEN="${DATEN:-/mnt/c/Homi/aktivierungswort/daten}"
mkdir -p "$ARBEIT"
schritt() { echo "=== $(date '+%F %T') $1 ===" | tee -a "$ARBEIT/status.txt"; }
schritt "Einrichtung";  bash "$HIER/einrichten.sh"
schritt "Daten holen";  bash "$HIER/daten_holen.sh"
schritt "Merkmale";     (cd "$ARBEIT" && source .venv/bin/activate && python "$HIER/merkmale.py" --daten "$DATEN" --arbeit "$ARBEIT")
schritt "Training";     bash "$HIER/trainieren.sh"
mkdir -p /mnt/c/Homi/aktivierungswort/export
cp "$ARBEIT"/export/* /mnt/c/Homi/aktivierungswort/export/
schritt "FERTIG"
