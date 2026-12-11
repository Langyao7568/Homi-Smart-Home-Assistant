[CmdletBinding()]
param(
    [string]$Root = 'C:\Homi\waechter',
    [string]$ListenHost,
    [int]$Port = 11434,
    [string]$Ollama = 'http://127.0.0.1:11434'
)
if (-not $PSBoundParameters.ContainsKey('ListenHost')) {
    . (Join-Path $PSScriptRoot '..\werkzeuge\lokal.ps1')
    $ListenHost = Get-HomiLokal 'PC2_HOST'
}
$ErrorActionPreference = 'Continue'
$python = (Get-Command 'python' -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
if (-not $python) { $python = (Get-Command 'py' -CommandType Application).Source; $pyArgs = @('-3.12') } else { $pyArgs = @() }
$logs = Join-Path $Root 'logs'
New-Item -Path $logs -ItemType Directory -Force | Out-Null
# Keine PowerShell-Umleitung: PS 5.1 macht aus Python-stderr Fehler und beendet sonst die Aufgabe.
$argumente = @($pyArgs) + @('-B', (Join-Path $Root 'waechter.py'), '--listen-host', $ListenHost, '--listen-port', $Port, '--ollama', $Ollama, '--log-file', (Join-Path $logs 'waechter.log'))
$p = Start-Process -FilePath $python -ArgumentList $argumente -NoNewWindow -Wait -PassThru `
    -RedirectStandardOutput (Join-Path $logs 'waechter-konsole.log') -RedirectStandardError (Join-Path $logs 'waechter-fehler.log')
exit $p.ExitCode
