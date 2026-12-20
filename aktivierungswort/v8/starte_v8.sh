#!/usr/bin/env bash
# Git Bash auf dem Entwicklungsrechner.
set -euo pipefail
VERSION=v8
BEZEICHNUNG=v8-Training
export HART_GEWICHT="${HART_GEWICHT:-8.0}"
export HART_NEGATIV_ANTEIL="${HART_NEGATIV_ANTEIL:-0.5}"
export WSLENV="${WSLENV:+$WSLENV:}HART_GEWICHT/u:HART_NEGATIV_ANTEIL/u"
source "$(dirname "$0")/../v6/starte_v6.sh"
