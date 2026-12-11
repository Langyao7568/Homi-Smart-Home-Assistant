#!/usr/bin/env bash
# Nachtraining v2 auf PC 1 (Hauptrechner): nur noch das Training, Merkmale kommen fertig von PC 2. Fortsetzbar.
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
export ARBEIT="${ARBEIT:-/root/hey_homi}"
export SCHRITTE="${SCHRITTE:-40000}"
ZIEL="${ZIEL:-/mnt/f/EZ Tech & Solutions/homi/aktivierungswort/export_v2}"
cd "$ARBEIT"
exec >> "$ARBEIT/lauf_pc1.log" 2>&1
schritt() { echo "=== $(date '+%F %T') $1 ===" | tee -a "$ARBEIT/status.txt"; }
if [ ! -f .v2_pc1_neu ]; then   # angefangenen Lauf von PC 2 (2000 Schritte) beiseitelegen
  [ -d trained_models/hey_homi ] && mv trained_models/hey_homi trained_models/hey_homi_pc2_abbruch
  touch .v2_pc1_neu
fi
schritt "v2 Training auf PC 1 ($SCHRITTE Schritte)"
nice -n 10 bash "$HIER/trainieren.sh"
mkdir -p "$ZIEL"
cp "$ARBEIT"/export/* "$ZIEL"/
schritt "v2 FERTIG"
