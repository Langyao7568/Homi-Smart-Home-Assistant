#!/usr/bin/env bash
set -euo pipefail

lauf=${1:?Laufordner fehlt}
rm -f -- "$lauf/start"
if [[ -f "$lauf/pid" ]] && read -r pid < "$lauf/pid" && [[ $pid =~ ^[1-9][0-9]*$ ]] && (( pid > 1 )); then
    kill -TERM -- "-$pid" 2>/dev/null || true
    for versuch in {1..20}; do
        kill -0 -- "-$pid" 2>/dev/null || break
        sleep 0.1
    done
    kill -KILL -- "-$pid" 2>/dev/null || true
fi
rm -f -- "$lauf/pid"
rmdir -- "$lauf"
