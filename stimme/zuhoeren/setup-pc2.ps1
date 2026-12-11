[CmdletBinding()]
param(
    # Zielordner auf PC 2. Erwartet: dienst\ (dieser Ordner) und modelle\ (beide Modelle) schon kopiert.
    [string]$Root = 'C:\Homi\zuhoeren',
    [int]$Port = 10300,
    # Wer den Dienst erreichen darf: HA-VM und PC 1 (Messung).
    [string[]]$Erlaubt,
    # Aufgabe/Firewall nicht anlegen (nur venv + Selbsttest).
    [switch]$NurVenv
)

$ErrorActionPreference = 'Stop'
if (-not $NurVenv -and -not $PSBoundParameters.ContainsKey('Erlaubt')) {
    . (Join-Path $PSScriptRoot '..\..\werkzeuge\lokal.ps1')
    $haHost = ([uri](Get-HomiLokal 'HA_URL')).DnsSafeHost
    $pc1Host = Get-HomiLokal 'PC1_HOST'
    $Erlaubt = @($haHost, $pc1Host)
}

$dienst = Join-Path $Root 'dienst'
$venv = Join-Path $Root '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
$startScript = Join-Path $dienst 'start.ps1'

foreach ($f in @($startScript, (Join-Path $dienst 'server.py'), (Join-Path $dienst 'requirements-zuhoeren.txt'),
                 (Join-Path $Root 'modelle\whisper-large-v3-turbo\model.safetensors'),
                 (Join-Path $Root 'modelle\faster-whisper-large-v3-turbo\model.bin'))) {
    if (-not (Test-Path -LiteralPath $f -PathType Leaf)) { throw "Fehlt: $f" }
}

$uv = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $uv) { throw 'uv nicht gefunden (winget install astral-sh.uv)' }
if (-not (Test-Path -LiteralPath $python)) {
    & $uv venv --python 3.12 $venv
    if ($LASTEXITCODE -ne 0) { throw 'venv konnte nicht angelegt werden' }
}
& $uv pip install --no-deps --python $python -r (Join-Path $dienst 'requirements-zuhoeren.txt')
if ($LASTEXITCODE -ne 0) { throw 'Installation fehlgeschlagen' }

# Selbsttest in zwei Prozessen (torch und CTranslate2 dürfen nicht in denselben Prozess).
@'
import torch
print('torch', torch.__version__, 'cuda', torch.cuda.is_available())
if not torch.cuda.is_available():
    raise SystemExit('ROCm-GPU nicht verfuegbar.')
print('Geraet:', torch.cuda.get_device_name(0))
import transformers; print('transformers', transformers.__version__)
'@ | & $python -B -
if ($LASTEXITCODE -ne 0) { throw "GPU-Selbsttest fehlgeschlagen ($LASTEXITCODE)" }
@'
import faster_whisper, wyoming
from faster_whisper.vad import get_speech_timestamps
print('faster-whisper', faster_whisper.__version__, 'ok')
'@ | & $python -B -
if ($LASTEXITCODE -ne 0) { throw "CPU-Selbsttest fehlgeschlagen ($LASTEXITCODE)" }

if ($NurVenv) { Write-Host 'venv fertig (ohne Aufgabe/Firewall).'; return }

$name = 'Homi Zuhoeren'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$action = New-ScheduledTaskAction -Execute $powershell -WorkingDirectory $dienst `
    -Argument ('-NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}" -Root "{1}" -Port {2}' -f $startScript, $Root, $Port)
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $identity.Name
$taskPrincipal = New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -Hidden -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger `
    -Principal $taskPrincipal -Settings $settings -Force | Out-Null

$firewall = @{
    Name          = $name
    PolicyStore   = 'PersistentStore'
    Direction     = 'Inbound'
    Action        = 'Allow'
    Enabled       = 'True'
    Profile       = 'Any'
    Protocol      = 'TCP'
    LocalPort     = "$Port"
    RemoteAddress = $Erlaubt
}
if (Get-NetFirewallRule -Name $name -PolicyStore $firewall.PolicyStore -ErrorAction SilentlyContinue) {
    Set-NetFirewallRule @firewall -NewDisplayName $name | Out-Null
} else {
    New-NetFirewallRule @firewall -DisplayName $name | Out-Null
}
Write-Host "Aufgabe '$name' und Firewall-Regel (TCP $Port) angelegt. Start: Start-ScheduledTask '$name'"
