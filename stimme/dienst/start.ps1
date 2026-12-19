[CmdletBinding()]
param(
    [string]$Root,
    # g3 = Qwen3-TTS-Klon auf der GPU (Standard), piper = leichte Stimme nur auf der CPU.
    [ValidateSet('g3', 'piper', 'qwen06')]
    [string]$Engine = 'g3',
    # Piper-Modell; leer = <Root>\piper\de_DE-homi-medium.onnx (die .onnx.json liegt daneben).
    [string]$PiperModell,
    # Home Assistant: Mund-Animation startet mit dem ersten Ton. Leer = kein Webhook.
    [string]$HaWebhook,
    # Home Assistant: Synthese beginnt (Ton kommt erst noch). Leer = kein Webhook.
    [string]$HaSyntheseWebhook,
    # Langen ersten Satz am ersten Komma teilen: erster Ton 1-2 s früher. $false = aus.
    [bool]$ErstenSatzTeilen = $true,
    [int]$QwenThreads = 8,
    [ValidateSet('adaptiv', 'fest')]
    [string]$QwenStart,
    [ValidateRange(0, 2147483647)]
    [int]$QwenStartMaxMs,
    [int]$QwenPufferMs,
    # Optional. Ohne Parameter liest der Dienst HOMI_HA_STIMMWECHSEL_WEBHOOK.
    [string]$HaStimmwechselWebhook,
    [string]$StimmkennungDatei
)

$ErrorActionPreference = 'Stop'

if (-not $PSBoundParameters.ContainsKey('HaWebhook') -or -not $PSBoundParameters.ContainsKey('HaSyntheseWebhook')) {
    . (Join-Path $PSScriptRoot '..\..\werkzeuge\lokal.ps1')
    $haUrl = (Get-HomiLokal 'HA_URL').TrimEnd('/')
    if (-not $PSBoundParameters.ContainsKey('HaWebhook')) { $HaWebhook = "$haUrl/api/webhook/homi-ton-e3d69d48e737a399" }
    if (-not $PSBoundParameters.ContainsKey('HaSyntheseWebhook')) { $HaSyntheseWebhook = "$haUrl/api/webhook/homi-synthese-7c41f2a9e05b" }
}

if (-not $Root) {
    $Root = Split-Path -Parent $PSScriptRoot
}
$Root = (Resolve-Path -LiteralPath $Root).ProviderPath
$python = Join-Path $Root '.venv\Scripts\python.exe'
$server = Join-Path $Root 'dienst\server.py'
$logs = Join-Path $Root 'logs'

if ($Engine -eq 'qwen06') {
    # Bibliothek, GGUFs und ggf. Referenz über HOMI_QWEN_* wie in server.py.
    $requiredFiles = @($python, $server)
    $serverArguments = @(
        '--engine', 'qwen06'
        '--qwen-threads', $QwenThreads
    )
    if ($PSBoundParameters.ContainsKey('QwenStart')) {
        $serverArguments += @('--qwen-start', $QwenStart.ToLowerInvariant())
    }
    if ($PSBoundParameters.ContainsKey('QwenStartMaxMs')) {
        $serverArguments += @('--qwen-start-max-ms', $QwenStartMaxMs)
    }
    if ($PSBoundParameters.ContainsKey('QwenPufferMs')) {
        $serverArguments += @('--qwen-puffer-ms', $QwenPufferMs)
    }
    if (-not $PSBoundParameters.ContainsKey('ErstenSatzTeilen')) {
        $ErstenSatzTeilen = $false
    }
} elseif ($Engine -eq 'piper') {
    if (-not $PiperModell) {
        $PiperModell = Join-Path $Root 'piper\de_DE-homi-medium.onnx'
    }
    $requiredFiles = @($python, $server, $PiperModell, "$PiperModell.json")
    $serverArguments = @(
        '--engine', 'piper'
        '--piper-modell', $PiperModell
    )
} else {
    $model = Join-Path $Root 'model'
    $nestedModel = Join-Path $model 'Qwen3-TTS-12Hz-1.7B-Base'
    if (Test-Path -LiteralPath $nestedModel -PathType Container) {
        $model = $nestedModel
    }
    $refAudio = Join-Path $Root 'ref\de-1.wav'
    $refText = 'Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. Soll ich gute Nacht sagen?'
    $requiredFiles = @($python, $server, (Join-Path $model 'config.json'), $refAudio)
    $serverArguments = @(
        '--model', $model
        '--ref-audio', $refAudio
        '--ref-text', $refText
    )
}

foreach ($file in $requiredFiles) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Benötigte Datei fehlt: $file"
    }
}

New-Item -Path $logs -ItemType Directory -Force | Out-Null
$serverArguments += @('--log-file', (Join-Path $logs 'homi-stimme.log'))
if ($HaWebhook) {
    $serverArguments += @('--ha-webhook', $HaWebhook)
}
if ($HaSyntheseWebhook) {
    $serverArguments += @('--ha-synthese-webhook', $HaSyntheseWebhook)
}
if ($PSBoundParameters.ContainsKey('HaStimmwechselWebhook')) {
    $serverArguments += "--ha-stimmwechsel-webhook=$HaStimmwechselWebhook"
}
if ($StimmkennungDatei) {
    $serverArguments += @('--stimmkennung-datei', $StimmkennungDatei)
}
if ($ErstenSatzTeilen) {
    $serverArguments += '--ersten-satz-teilen'
}
& $python -B $server @serverArguments
exit $LASTEXITCODE
