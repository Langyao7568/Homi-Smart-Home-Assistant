#!/usr/bin/env bash
set -euo pipefail

lauf=${1:?Laufordner fehlt}
skript=${2:?Phasenskript fehlt}
modus=${3:?Phasenmodus fehlt}

printf '%s\n' "$BASHPID" > "$lauf/pid"
[[ -f "$lauf/start" ]] || exit 143
code=0
bash "$skript" "$modus" || code=$?
rm -f -- "$lauf/pid"
exit "$code"
