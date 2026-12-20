#!/usr/bin/env bash
# Git Bash auf dem Entwicklungsrechner: Training, Abnahme und Export in Ubuntu-homi.
set -euo pipefail

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    VERSION=v6
    BEZEICHNUNG='v6-Training (Issue 64)'
fi
HIER="$(cd "$(dirname "$0")" && pwd)"
HELFER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SPERRE=/f/whisper-mess/OLLAMA_BELEGT.txt
LOG="$HIER/training_$VERSION.log"
# Skriptpfade und Argumente direkt übergeben, auch bei Leerzeichen und & im Pfad.
WSL=(wsl.exe -d Ubuntu-homi -u root --shell-type none --)
export MSYS2_ARG_CONV_EXCL='*'

abbruch() {
    printf 'Abbruch: %s\n' "$1" >&2
    exit 1
}

if [[ ( "$VERSION" == v8 || ${TROCKEN:-0} != 1 ) && ( -e "$SPERRE" || -L "$SPERRE" ) ]]; then
    abbruch "Sperrdatei vorhanden: $SPERRE"
fi

windows_hier=$(cygpath -aw "$HIER")
wsl_hier=$("${WSL[@]}" wslpath -au "$windows_hier")
wsl_skript="$wsl_hier/${VERSION}_training.sh"
if [[ ${TROCKEN:-0} == 1 ]]; then
    exec "${WSL[@]}" env TROCKEN=1 bash "$wsl_skript"
fi

pruefe_last() {
    local system=$1 code
    shift
    if "$@"; then
        return
    else
        code=$?
    fi
    if [[ $code == 3 ]]; then
        abbruch "Auf $system läuft bereits ein Training, eine Messung oder eine Datenerzeugung."
    fi
    abbruch "Prozessprüfung auf $system fehlgeschlagen (Exitcode $code)."
}

wsl_helfer="$wsl_hier"
if [[ "$VERSION" != v6 ]]; then wsl_helfer="$wsl_hier/../v6"; fi
MUSTER=$(<"$HELFER/wsl_prozessmuster.txt")
HOMI_V6_PROZESSMUSTER="$MUSTER" pruefe_last Windows powershell.exe -NoProfile -NonInteractive -Command '
    $ErrorActionPreference = "Stop"
    $prozesse = @(Get-CimInstance Win32_Process)
    $eltern = @{}
    foreach ($prozess in $prozesse) {
        $eltern[[int]$prozess.ProcessId] = [int]$prozess.ParentProcessId
    }
    $vorfahren = @{}
    for ($nummer = $PID; $nummer -gt 0 -and -not $vorfahren.ContainsKey($nummer); $nummer = $eltern[$nummer]) {
        $vorfahren[$nummer] = $true
    }
    foreach ($prozess in $prozesse) {
        if (-not $vorfahren.ContainsKey([int]$prozess.ProcessId) -and
            $prozess.CommandLine -match $env:HOMI_V6_PROZESSMUSTER) { exit 3 }
    }
'

pruefe_last Ubuntu-homi "${WSL[@]}" bash "$wsl_helfer/wsl_prozesspruefung.sh"

sperre_angelegt=0
lokal_angelegt=0
wsl_pid=
wsl_lauf=
aufraeumen() {
    trap '' INT TERM
    if [[ -n "$wsl_lauf" ]]; then
        if ! timeout 10 "${WSL[@]}" bash "$wsl_helfer/wsl_aufraeumen.sh" "$wsl_lauf"; then
            printf 'Der WSL-Lauf konnte nicht vollständig aufgeräumt werden.\n' >&2
        fi
    fi
    if [[ -n "$wsl_pid" ]]; then
        kill -TERM "$wsl_pid" 2>/dev/null || true
    fi
    if (( lokal_angelegt )); then
        rm -f -- "$HIER/training.lock" || printf 'Lokale Sperre konnte nicht entfernt werden.\n' >&2
    fi
    if (( sperre_angelegt )); then
        rm -f -- "$SPERRE"
    fi
}
trap aufraeumen EXIT

# Beim Anlegen den Signalcode merken, bis feststeht, wem die Sperrdatei gehört.
abbruchcode=0
trap 'abbruchcode=130' INT
trap 'abbruchcode=143' TERM
set -o noclobber
if [[ "$VERSION" == v7 || "$VERSION" == v8 ]]; then
    if printf '%s\n' "$$" > "$HIER/training.lock"; then
        lokal_angelegt=1
    else
        abbruch "Lokale Sperre konnte nicht angelegt werden: $HIER/training.lock"
    fi
fi
if exec {sperr_fd}> "$SPERRE"; then
    sperre_angelegt=1
else
    abbruch "Sperrdatei konnte nicht exklusiv angelegt werden: $SPERRE"
fi
set +o noclobber
trap 'exit 130' INT
trap 'exit 143' TERM
if (( abbruchcode )); then
    exit "$abbruchcode"
fi
printf '%s, Start %s\n' "$BEZEICHNUNG" "$(date '+%F %T %z')" >&"$sperr_fd"
exec {sperr_fd}>&-

wsl_lauf=$("${WSL[@]}" bash "$wsl_helfer/wsl_laufordner.sh")

laufe() {
    local code=0
    # Eine eigene Linux-Prozessgruppe, damit beim Abbruch nur dieser Lauf endet.
    "${WSL[@]}" setsid --wait bash "$wsl_helfer/wsl_phase.sh" \
        "$wsl_lauf" "$wsl_skript" "$1" >> "$LOG" 2>&1 &
    wsl_pid=$!
    wait "$wsl_pid" || code=$?
    wsl_pid=
    if [[ "$VERSION" == v8 && "$code" != 0 ]]; then
        # Trennprüfung: Fehlermeldung und bis zu zehn betroffene Clips.
        tail -n 11 -- "$LOG" >&2
    fi
    return "$code"
}

printf 'Trainings- und Abnahmelog: %s\n' "$LOG"
laufe --nur-training
laufe --abnahme
