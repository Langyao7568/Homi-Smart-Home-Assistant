[CmdletBinding()]
param(
    # Adresse von Home Assistant, z. B. http://homeassistant.local:8123
    [Parameter(Mandatory)][string]$HaUrl,
    # Wurzel mit .venv und dienst (wie bei start.ps1).
    [string]$Root = 'C:\Homi\zuhoeren',
    # Fehlhörungen, die in HA als Alias stehen und nie in den Hinweis dürfen (Komma-Liste).
    [string]$Ohne = '',
    [int]$Minuten = 60
)
# Legt die Aufgabe "Homi Zuhoeren Hinweis" an: holt stündlich die Namen aus HA und schreibt
# $Root\hinweis.txt, falls sich etwas geändert hat. Der Dienst liest die Datei bei der nächsten Anfrage.
# Voraussetzung: Benutzer-Umgebungsvariable HOMI_HA_TOKEN (langlebiges Token aus dem HA-Profil).
# Rückweg: Unregister-ScheduledTask 'Homi Zuhoeren Hinweis' -Confirm:$false; Remove-Item $Root\hinweis.txt
$ErrorActionPreference = 'Stop'
if (-not [Environment]::GetEnvironmentVariable('HOMI_HA_TOKEN', 'User')) {
    throw 'Benutzer-Umgebungsvariable HOMI_HA_TOKEN fehlt.'
}
$python = Join-Path $Root '.venv\Scripts\python.exe'
$skript = Join-Path $Root 'dienst\hinweis.py'
$datei = Join-Path $Root 'hinweis.txt'
$log = Join-Path $Root 'logs\hinweis.log'
foreach ($f in @($python, $skript)) {
    if (-not (Test-Path -LiteralPath $f)) { throw "Fehlt: $f" }
}
$befehl = "& '$python' -B '$skript' --ha-url '$HaUrl' --datei '$datei' --ohne '$Ohne' *>> '$log'"
$aktion = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"$befehl`""
$ausloeser = @(
    (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME),
    (New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes $Minuten))
)
$einst = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 5) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Homi Zuhoeren Hinweis' -Action $aktion -Trigger $ausloeser -Settings $einst `
    -Description 'Vokabel-Hinweis fuer Homi Zuhoeren aus den Namen in Home Assistant (#82)' -Force | Out-Null
Start-ScheduledTask 'Homi Zuhoeren Hinweis'
"Aufgabe 'Homi Zuhoeren Hinweis' angelegt (alle $Minuten min). Log: $log"
