[CmdletBinding()]
param(
    [string]$Root = 'C:\Homi\waechter'
)
$ErrorActionPreference = 'Stop'

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Bitte als Administrator ausführen.'
}
. (Join-Path $PSScriptRoot '..\werkzeuge\lokal.ps1')
$haHost = ([uri](Get-HomiLokal 'HA_URL')).DnsSafeHost
$pc1Host = Get-HomiLokal 'PC1_HOST'
$pc2Host = Get-HomiLokal 'PC2_HOST'

$Root = (Resolve-Path -LiteralPath $Root).ProviderPath
$startScript = Join-Path $Root 'start.ps1'
foreach ($file in @($startScript, (Join-Path $Root 'waechter.py'))) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Benötigte Datei fehlt: $file" }
}

$name = 'Homi Waechter'
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$action = New-ScheduledTaskAction -Execute $powershell -WorkingDirectory $Root `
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
    LocalPort     = '11434'
    RemoteAddress = @($haHost, $pc1Host)
}
if (Get-NetFirewallRule -Name $name -PolicyStore $firewall.PolicyStore -ErrorAction SilentlyContinue) {
    Set-NetFirewallRule @firewall -NewDisplayName $name | Out-Null
} else {
    New-NetFirewallRule @firewall -DisplayName $name | Out-Null
}
Start-ScheduledTask -TaskName $name
Write-Host "Homi Waechter eingerichtet und gestartet (${pc2Host}:11434)."
