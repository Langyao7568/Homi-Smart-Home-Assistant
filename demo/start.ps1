[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet("homi","praxis")][string]$Modus,
    [string]$Modell = "gemma4:12b-it-qat",
    [string]$Stimme,
    [string]$Root = "F:\whisper-mess\zuhoeren-root",
    [string]$SttHost = "127.0.0.1",
    [int]$SttPort = 10399,
    [string]$FasterWhisper,
    [int]$WebPort = 8765,
    [switch]$OhneBrowser,
    [switch]$Pruefen
)
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$pakete = Join-Path $PSScriptRoot 'requirements.txt'
if (-not (Test-Path -LiteralPath $python)) {
    $basis = Join-Path $Root '.venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $basis) {
        & $basis -m venv (Join-Path $PSScriptRoot '.venv')
    } else {
        py -3.12 -m venv (Join-Path $PSScriptRoot '.venv')
    }
    if ($LASTEXITCODE) { throw 'Python 3.12 wird fuer die Demo benoetigt.' }
}
$marke = Join-Path $PSScriptRoot '.venv\pakete.txt'
$hash = (Get-FileHash -LiteralPath $pakete).Hash
if (!(Test-Path -LiteralPath $marke) -or (Get-Content -LiteralPath $marke) -ne $hash) {
    & $python -m pip install --disable-pip-version-check -r $pakete
    if ($LASTEXITCODE) { throw 'Installation fehlgeschlagen.' }
    Set-Content -LiteralPath $marke -Value $hash
}
$optionen = @('--modus', $Modus.ToLowerInvariant(), '--modell', $Modell,
    '--root', $Root, '--host', $SttHost, '--port', $SttPort)
if ($Stimme) { $optionen += @('--stimme', $Stimme) }
if ($FasterWhisper) {
    & $python -c "import importlib.util,sys; sys.exit(importlib.util.find_spec('faster_whisper') is None)"
    if ($LASTEXITCODE) {
        & $python -m pip install --disable-pip-version-check faster-whisper
        if ($LASTEXITCODE) { throw 'faster-whisper fehlt.' }
    }
    $optionen += @('--faster-whisper', $FasterWhisper)
}
if ($Pruefen) {
    & $python (Join-Path $PSScriptRoot 'pruefe_demo.py') @optionen
} else {
    $optionen += @('--web-port', $WebPort)
    if ($OhneBrowser) { $optionen += '--ohne-browser' }
    & $python (Join-Path $PSScriptRoot 'server.py') @optionen
}
exit $LASTEXITCODE
