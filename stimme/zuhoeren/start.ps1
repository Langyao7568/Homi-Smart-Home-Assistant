[CmdletBinding()]
param(
    # Wurzel mit .venv, dienst, modelle, logs; leer = Ordner über diesem Skript.
    [string]$Root,
    [int]$Port = 10300,
    # Sekunden je Anfrage auf der GPU, danach CPU-Rückfall und GPU-Neustart (normal 0,2-0,7 s).
    [double]$Zeitlimit = 5,
    # $false = ohne CPU-Rückfall (bei GPU-Ausfall bekommt HA einen Fehler).
    [bool]$CpuRueckfall = $true,
    # CPU-Rückfall schon beim Start laden: +1,8 GB RAM, dafür kein Nachladen (ca. 3 s) beim Ausfall.
    [switch]$CpuVorladen,
    [int]$CpuThreads = 8,
    # Minuten zwischen Selbstprüfungen der GPU (0 = aus).
    [double]$SelbstpruefungMin = 10,
    # Nur CPU (z. B. zum Vergleich oder wenn ROCm fehlt).
    [switch]$NurCpu,
    # Nur für lokale Testsätze. Ohne Ordner werden keine Anfragen gespeichert.
    [string]$AufnahmenOrdner = '',
    [int]$AufnahmenMax = 2000,
    [int]$AufnahmenTage = 14,
    # Vokabel-Hinweis mit Namen aus HA (#82). Fehlt die Datei, gilt der feste Hinweis; Datei löschen = Rückweg.
    [string]$HinweisDatei = ''
)

$ErrorActionPreference = 'Stop'

if (-not $Root) {
    $Root = Split-Path -Parent $PSScriptRoot
}
$Root = (Resolve-Path -LiteralPath $Root).ProviderPath
$python = Join-Path $Root '.venv\Scripts\python.exe'
$server = Join-Path $Root 'dienst\server.py'
$gpuModell = Join-Path $Root 'modelle\whisper-large-v3-turbo'
$cpuModell = Join-Path $Root 'modelle\faster-whisper-large-v3-turbo'
$logs = Join-Path $Root 'logs'

$requiredFiles = @($python, $server, (Join-Path $Root 'dienst\aufwaermen.wav'))
if (-not $NurCpu) {
    $requiredFiles += @((Join-Path $gpuModell 'config.json'), (Join-Path $gpuModell 'model.safetensors'))
}
if ($CpuRueckfall -or $NurCpu) {
    $requiredFiles += (Join-Path $cpuModell 'model.bin')
}
foreach ($file in $requiredFiles) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Benötigte Datei fehlt: $file"
    }
}

# Nur lokale Modelle, kein Netz beim Start.
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'

New-Item -Path $logs -ItemType Directory -Force | Out-Null
$serverArguments = @(
    '--uri', "tcp://0.0.0.0:$Port"
    '--modell', $gpuModell
    '--cpu-modell', $cpuModell
    '--cpu-threads', $CpuThreads
    '--zeitlimit', $Zeitlimit
    '--selbstpruefung-min', $SelbstpruefungMin
    '--log-file', (Join-Path $logs 'homi-zuhoeren.log')
)
if ($NurCpu) {
    $serverArguments += '--no-gpu'
}
if (-not $CpuRueckfall -and -not $NurCpu) {
    $serverArguments += '--no-cpu-rueckfall'
}
if ($CpuVorladen) {
    $serverArguments += '--cpu-vorladen'
}
if (-not [string]::IsNullOrWhiteSpace($HinweisDatei)) {
    $serverArguments += @('--hinweis-datei', $HinweisDatei)
}
if (-not [string]::IsNullOrWhiteSpace($AufnahmenOrdner)) {
    $serverArguments += @(
        '--aufnahmen-ordner', $AufnahmenOrdner
        '--aufnahmen-max', $AufnahmenMax
        '--aufnahmen-tage', $AufnahmenTage
    )
}
& $python -B $server @serverArguments
exit $LASTEXITCODE
