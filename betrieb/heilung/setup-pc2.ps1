[CmdletBinding()]
param(
    [string]$Root = 'C:\Homi\heilung'
)
# Legt die geplante Aufgabe "Homi Heilung" für den angemeldeten Benutzer an und startet sie.
# Keine Administratorrechte nötig: Die Aufgabe läuft wie die Homi-Dienste als Benutzer (Interactive, Limited).
$ErrorActionPreference = 'Stop'

$Root = (Resolve-Path -LiteralPath $Root).ProviderPath
$skript = Join-Path $Root 'heilung.ps1'
if (-not (Test-Path -LiteralPath $skript -PathType Leaf)) { throw "Benötigte Datei fehlt: $skript" }

$name = 'Homi Heilung'
$benutzer = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$action = New-ScheduledTaskAction -Execute $powershell -WorkingDirectory $Root `
    -Argument ('-NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}" -Root "{1}"' -f $skript, $Root)

# Anmeldetrigger plus Minutentrigger: Läuft die Heilung, verwirft "IgnoreNew" den Minutenstart.
# Wurde sie beendet (z. B. 0xC000013A), startet der Minutentrigger sie spätestens nach 60 s neu.
$anmeldung = New-ScheduledTaskTrigger -AtLogOn -User $benutzer
$minute = New-ScheduledTaskTrigger -Once -At (Get-Date).Date -RepetitionInterval (New-TimeSpan -Minutes 1)
$principal = New-ScheduledTaskPrincipal -UserId $benutzer -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -Hidden -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $name -Action $action -Trigger @($anmeldung, $minute) `
    -Principal $principal -Settings $settings -Force | Out-Null
Start-ScheduledTask -TaskName $name
Write-Host "Homi Heilung eingerichtet und gestartet. Log: $(Join-Path $Root 'logs\heilung.log')"
Write-Host "Rückweg: Unregister-ScheduledTask -TaskName '$name' -Confirm:`$false"
