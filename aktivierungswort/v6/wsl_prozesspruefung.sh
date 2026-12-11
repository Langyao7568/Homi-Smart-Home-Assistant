#!/usr/bin/env bash
set -euo pipefail

HIER="$(cd "$(dirname "$0")" && pwd)"
# Die Schreibweise im Muster verhindert Treffer in anderen Prozessprüfungen.
muster=$(<"$HIER/wsl_prozessmuster.txt")
eigener_pid=$BASHPID
ps -ww -eo pid=,ppid=,args= | awk -v selbst="$eigener_pid" -v muster="$muster" '
    {
        eltern[$1] = $2
        if (tolower($0) ~ muster) treffer[$1] = 1
    }
    END {
        for (pid = selbst; pid > 0 && pid in eltern; pid = eltern[pid]) delete treffer[pid]
        for (pid in treffer) {
            for (p = pid; p > 0 && p in eltern && p != selbst; p = eltern[p]) {}
            if (p != selbst) exit 3
        }
    }
'
