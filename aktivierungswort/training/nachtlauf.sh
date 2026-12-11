#!/usr/bin/env bash
# Nachtraining v2: zusaetzliche Piper-Stimmen, neue Merkmale, laengeres Training. Fortsetzbar.
# Das erste Modell bleibt erhalten (features_v1, trained_models/hey_homi_v1, export_v1).
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
export ARBEIT="${ARBEIT:-$HOME/hey_homi}"
ALT="${ALT:-/mnt/c/Homi/aktivierungswort/daten}"
NEU="$ARBEIT/daten2"
FAKTOR="${FAKTOR:-1.0}"
export SCHRITTE="${SCHRITTE:-40000}"
cd "$ARBEIT"
schritt() { echo "=== $(date '+%F %T') $1 ===" | tee -a "$ARBEIT/status.txt"; }

schritt "v2 Piper-Proben"
[ -d .venv_piper ] || python3 -m venv .venv_piper
.venv_piper/bin/pip install -q --upgrade pip
.venv_piper/bin/pip install -q "piper-tts>=1.3" numpy scipy
.venv_piper/bin/python "$HIER/piper_proben.py" --alt "$ALT" --neu "$NEU" --faktor "$FAKTOR"

schritt "v2 Merkmale"
if [ ! -f .v2_merkmale_neu ]; then
  [ -d features ] && mv features features_v1
  rm -rf clips
  touch .v2_merkmale_neu
fi
(source .venv/bin/activate && python "$HIER/merkmale.py" --daten "$NEU" --arbeit "$ARBEIT")

schritt "v2 Training ($SCHRITTE Schritte)"
if [ ! -f .v2_training_neu ]; then
  [ -d trained_models/hey_homi ] && mv trained_models/hey_homi trained_models/hey_homi_v1
  [ -d export ] && mv export export_v1
  touch .v2_training_neu
fi
bash "$HIER/trainieren.sh"
mkdir -p /mnt/c/Homi/aktivierungswort/export_v2
cp "$ARBEIT"/export/* /mnt/c/Homi/aktivierungswort/export_v2/
schritt "v2 FERTIG"
