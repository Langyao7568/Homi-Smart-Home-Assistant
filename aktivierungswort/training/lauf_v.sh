#!/usr/bin/env bash
# Ein weiterer Trainingslauf als eigene Version auf PC 1, danach Vergleich aller Versionen. Ueberschreibt nichts.
# Aufruf: VERSION=v3 NEG_GEWICHT=12 bash lauf_v.sh
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
export ARBEIT=/root/hey_homi SCHRITTE="${SCHRITTE:-40000}"
cd "$ARBEIT"
exec >> "$ARBEIT/lauf_$VERSION.log" 2>&1
echo "=== $(date '+%F %T') $VERSION Training (NEG_GEWICHT=${NEG_GEWICHT:-6.0}, SPEECH_GEWICHT=${SPEECH_GEWICHT:-10.0}, $SCHRITTE Schritte) ===" | tee -a status.txt
nice -n 10 bash "$HIER/trainieren_v.sh"
ZIEL="/mnt/f/EZ Tech & Solutions/homi/aktivierungswort/export_$VERSION"
mkdir -p "$ZIEL" && cp "export_$VERSION"/* "$ZIEL"/
echo "=== $(date '+%F %T') $VERSION FERTIG ===" | tee -a status.txt
source .venv/bin/activate
args=(); for d in export_v*; do args+=("${d#export_}=$d/hey_homi.tflite"); done
python "$HIER/vergleich.py" "${args[@]}" --aus "vergleich_bis_$VERSION.md"
python "$HIER/analyse_neg.py" 0.97 "${args[@]}" > "analyse_neg_bis_$VERSION.txt"
echo "=== $(date '+%F %T') $VERSION Vergleich fertig ===" | tee -a status.txt
