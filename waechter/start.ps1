[CmdletBinding()]
param(
    [string]$Root = 'C:\Homi\waechter',
    [string]$ListenHost,
    [int]$Port = 11434,
    [string]$Ollama = 'http://localhost:11434'
)
if (-not $PSBoundParameters.ContainsKey('ListenHost')) {
    . (Join-Path $PSScriptRoot '..\werkzeuge\lokal.ps1')
    $ListenHost = Get-HomiLokal 'PC2_HOST'
}
$ErrorActionPreference = 'Continue'
$python = (Get-Command 'python' -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
if (-not $python) { $python = (Get-Command 'py' -CommandType Application).Source; $pyArgs = @('-3.12') } else { $pyArgs = @() }
$Root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Root)
$skript = Join-Path $Root 'waechter.py'
$logs = Join-Path $Root 'logs'
New-Item -Path $logs -ItemType Directory -Force | Out-Null
$startLog = Join-Path $logs 'waechter-start.log'

# Nur das direkt ausgeführte Skript zählt, kein Argument eines anderen Skripts oder von -c/-m.
$argument = '(?:"[^"]+"|[^"\s]+)'
$option = '-(?:[bBdEiIOPqRsSuvx]+|3\.12|[WX]\s*' + $argument + ')'
$pythonAufruf = '^\s*' + $argument + '\s+(?:' + $option + '\s+)*(?:--\s+)?'
$skriptArgument = '(?:"(?<pfad>[^"]+)"|(?<pfad>[^"\s]+))(?=\s|$)'
$filter = "Name = 'python.exe' OR Name = 'pythonw.exe'"
try {
    $kandidaten = Get-CimInstance Win32_Process -Filter $filter -ErrorAction Stop
} catch {
    Add-Content -LiteralPath $startLog -Encoding UTF8 -Value "$(Get-Date -Format s) Prozessabfrage fehlgeschlagen: $_"
    $kandidaten = @()
}
foreach ($kandidat in $kandidaten) {
    if ($kandidat.CommandLine -cnotmatch ($pythonAufruf + $skriptArgument)) { continue }
    if ($Matches.pfad.Replace('/', '\') -ine $skript) { continue }

    try {
        # Keine inzwischen neu vergebene PID beenden. CIM rundet die Startzeit.
        $prozess = Get-Process -Id $kandidat.ProcessId -ErrorAction Stop
        if ([Math]::Abs(($prozess.StartTime - $kandidat.CreationDate).TotalMilliseconds) -ge 1) { continue }
        Stop-Process -InputObject $prozess -Force -ErrorAction Stop
        $meldung = "Wächter PID $($kandidat.ProcessId) beendet"
    } catch {
        $meldung = "Wächter PID $($kandidat.ProcessId) konnte nicht beendet werden: $_"
    }
    Add-Content -LiteralPath $startLog -Encoding UTF8 -Value "$(Get-Date -Format s) $meldung"
}

# Dieselbe Bindung wie Python prüfen. Ollama auf localhost darf denselben Port nutzen.
try {
    $adresse = [Net.Dns]::GetHostAddresses($ListenHost) |
        Where-Object { $_.AddressFamily -eq 'InterNetwork' } | Select-Object -First 1
} catch [Net.Sockets.SocketException] {
    $adresse = $null  # Die Fehlermeldung übernimmt Python.
}
if ($adresse) {
    $ziel = [Net.IPEndPoint]::new($adresse, $Port)
    $wartezeit = [Diagnostics.Stopwatch]::StartNew()
    while ($wartezeit.Elapsed.TotalSeconds -lt 10) {
        $probe = [Net.Sockets.Socket]::new($adresse.AddressFamily, 'Stream', 'Tcp')
        try {
            $probe.ExclusiveAddressUse = $true
            $probe.Bind($ziel)
            break
        } catch [Net.Sockets.SocketException] {
            if ($_.Exception.ErrorCode -notin 10013, 10048) { break }
        } finally {
            $probe.Dispose()
        }
        Start-Sleep -Milliseconds 200
    }
}

# Keine PowerShell-Umleitung: PS 5.1 macht aus Python-stderr Fehler und beendet sonst die Aufgabe.
$logDatei = Join-Path $logs 'waechter.log'
$argumente = @($pyArgs) + @('-B', "`"$skript`"", '--listen-host', $ListenHost, '--listen-port', $Port,
                            '--ollama', $Ollama, '--log-file', "`"$logDatei`"")
$p = Start-Process -FilePath $python -ArgumentList $argumente -NoNewWindow -Wait -PassThru `
    -RedirectStandardOutput (Join-Path $logs 'waechter-konsole.log') -RedirectStandardError (Join-Path $logs 'waechter-fehler.log')
exit $p.ExitCode
