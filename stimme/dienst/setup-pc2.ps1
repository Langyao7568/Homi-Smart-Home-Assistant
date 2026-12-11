[CmdletBinding()]
param(
    [string]$Root = 'C:\Homi\stimme'
)

$ErrorActionPreference = 'Stop'

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Bitte Windows PowerShell als Administrator für denselben Benutzer öffnen, der Homi betreiben soll.'
}

. (Join-Path $PSScriptRoot '..\..\werkzeuge\lokal.ps1')
$haHost = ([uri](Get-HomiLokal 'HA_URL')).DnsSafeHost
$pc1Host = Get-HomiLokal 'PC1_HOST'

$Root = (Resolve-Path -LiteralPath $Root).ProviderPath
$dienst = Join-Path $Root 'dienst'
$requirements = Join-Path $dienst 'requirements-dienst.txt'
$startScript = Join-Path $dienst 'start.ps1'
$model = Join-Path $Root 'model'
$nestedModel = Join-Path $model 'Qwen3-TTS-12Hz-1.7B-Base'
if (Test-Path -LiteralPath $nestedModel -PathType Container) {
    $model = $nestedModel
}

$requiredFiles = @(
    $requirements
    $startScript
    (Join-Path $dienst 'server.py')
    (Join-Path $model 'config.json')
    (Join-Path $Root 'ref\de-1.wav')
)
foreach ($file in $requiredFiles) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Benötigte Datei fehlt: $file"
    }
}

$uv = (Get-Command 'uv' -CommandType Application).Source
$venv = Join-Path $Root '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    & $uv venv --python 3.12 $venv
    if ($LASTEXITCODE -ne 0) {
        throw "uv venv fehlgeschlagen (Exitcode $LASTEXITCODE)."
    }
}

& $python -B -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)"
if ($LASTEXITCODE -ne 0) {
    throw "Die virtuelle Umgebung unter $venv benötigt ein funktionsfähiges Python 3.12."
}

# Die Paketliste enthält alle Laufzeitabhängigkeiten. Gradio gehört zur Qwen-Webdemo.
& $uv pip install --no-deps --python $python --requirements $requirements
if ($LASTEXITCODE -ne 0) {
    throw "Paketinstallation fehlgeschlagen (Exitcode $LASTEXITCODE)."
}

@'
import torch

available = torch.cuda.is_available()
print(f'torch.cuda.is_available() = {available}')
if not available:
    raise SystemExit('ROCm-GPU nicht verfuegbar.')
print(f'Geraet: {torch.cuda.get_device_name(0)}')

from qwen_tts import Qwen3TTSModel
'@ | & $python -B -
if ($LASTEXITCODE -ne 0) {
    throw "Der Selbsttest ist fehlgeschlagen (Exitcode $LASTEXITCODE)."
}

$name = 'Homi Stimme'
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$action = New-ScheduledTaskAction -Execute $powershell -WorkingDirectory $dienst `
    -Argument ('-NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}" -Root "{1}"' -f $startScript, $Root)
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
    LocalPort     = '10210'
    RemoteAddress = @($haHost, $pc1Host)
}
if (Get-NetFirewallRule -Name $name -PolicyStore $firewall.PolicyStore -ErrorAction SilentlyContinue) {
    Set-NetFirewallRule @firewall -NewDisplayName $name | Out-Null
} else {
    New-NetFirewallRule @firewall -DisplayName $name | Out-Null
}

Write-Host 'Homi Stimme startet bei der nächsten Anmeldung.'
