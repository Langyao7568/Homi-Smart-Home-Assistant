#!/usr/bin/env bash
set -euo pipefail

ordner=$(mktemp -d /tmp/homi-v6.XXXXXXXX)
touch -- "$ordner/start"
printf '%s\n' "$ordner"
