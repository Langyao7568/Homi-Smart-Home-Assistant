#!/usr/bin/env bash
# Richtet die microWakeWord-Trainingsumgebung in WSL (Ubuntu 24.04) ein. Idempotent.
set -euo pipefail
ARBEIT="${ARBEIT:-$HOME/hey_homi}"
mkdir -p "$ARBEIT"
cd "$ARBEIT"

if ! dpkg -s python3-venv unzip wget git ffmpeg >/dev/null 2>&1; then
  sudo apt-get update -q
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -q python3-venv python3-dev build-essential unzip wget git ffmpeg
fi

[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q --upgrade pip wheel

# Offizieller Trainer der Open Home Foundation
[ -d micro-wake-word ] || git clone -q https://github.com/OHF-Voice/micro-wake-word
pip install -q -e ./micro-wake-word
pip install -q tensorboard  # train.py schreibt tf.summary-Werte
pip install -q "datasets<4" soundfile librosa scipy tqdm pyyaml "audio-metadata @ git+https://github.com/whatsnowplaying/audio-metadata@d4ebb238e6a401bb1a5aaaac60c9e2b3cb30929f" || \
  pip install -q "datasets<4" soundfile librosa scipy tqdm pyyaml
python -c "import microwakeword, tensorflow as tf; print('microwakeword ok, TensorFlow', tf.__version__)"
