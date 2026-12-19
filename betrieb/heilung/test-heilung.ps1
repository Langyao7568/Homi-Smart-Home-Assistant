[CmdletBinding()]
param()
# Selbsttest der Heilung auf dem Entwicklungsrechner: falsche Dienste auf freien Ports, nur Probelauf.
# Fasst keine geplante Aufgabe und keinen fremden Prozess an.
$ErrorActionPreference = 'Stop'
$heilung = Join-Path $PSScriptRoot 'heilung.ps1'
$root = Join-Path ([IO.Path]::GetTempPath()) ("heilung-test-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
New-Item -ItemType Directory -Path $root | Out-Null
$fehler = 0
function Assert-Log([string]$Muster, [string]$Was, [int]$Anzahl = -1) {
    $log = Get-Content -LiteralPath (Join-Path $root 'logs\heilung.log') -Encoding UTF8
    $treffer = @($log | Where-Object { $_ -match $Muster }).Count
    $ok = if ($Anzahl -ge 0) { $treffer -eq $Anzahl } else { $treffer -gt 0 }
    if ($ok) { Write-Host "OK    $Was" } else { Write-Host "FEHLT $Was (Muster '$Muster', Treffer $treffer)"; $script:fehler++ }
}

# Falscher Wyoming-Dienst und falscher HTTP-Dienst als Hintergrundjobs.
$stopp = Join-Path $root 'STOPP'
$wyoming = Start-Job -ArgumentList $stopp {
    param($stopp)
    $l = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0); $l.Start()
    Write-Output $l.LocalEndpoint.Port
    while (-not (Test-Path $stopp)) {
        if (-not $l.Pending()) { Start-Sleep -Milliseconds 50; continue }
        $c = $l.AcceptTcpClient(); $s = $c.GetStream(); $b = New-Object byte[] 256; [void]$s.Read($b, 0, 256)
        $a = [Text.Encoding]::UTF8.GetBytes("{`"type`": `"info`", `"data_length`": 0}`n"); $s.Write($a, 0, $a.Length); $c.Close()
    }
}
$http = Start-Job -ArgumentList $stopp {
    param($stopp)
    $l = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0); $l.Start()
    Write-Output $l.LocalEndpoint.Port
    while (-not (Test-Path $stopp)) {
        if (-not $l.Pending()) { Start-Sleep -Milliseconds 50; continue }
        $c = $l.AcceptTcpClient(); $s = $c.GetStream(); $b = New-Object byte[] 1024; [void]$s.Read($b, 0, 1024)
        $a = [Text.Encoding]::ASCII.GetBytes("HTTP/1.1 502 Bad Gateway`r`nContent-Length: 0`r`nConnection: close`r`n`r`n"); $s.Write($a, 0, $a.Length); $c.Close()
    }
}
$frei = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0); $frei.Start(); $totPort = $frei.LocalEndpoint.Port; $frei.Stop()
Start-Sleep -Seconds 2
$wPort = Receive-Job $wyoming | Select-Object -First 1
$hPort = Receive-Job $http | Select-Object -First 1

try {
    $dienste = Join-Path $root 'dienste.json'
    @(
        @{ Name = 'GutWyoming'; Aufgabe = 'Test A'; Art = 'wyoming'; Host = '127.0.0.1'; Port = [int]$wPort; Prozess = 'nichts*' }
        @{ Name = 'Waechter';   Aufgabe = 'Test B'; Art = 'http';    Host = '127.0.0.1'; Port = [int]$hPort; Prozess = 'nichts*' }
        @{ Name = 'Tot';        Aufgabe = 'Test C'; Art = 'wyoming'; Host = '127.0.0.1'; Port = $totPort;   Prozess = 'nichts*' }
    ) | ConvertTo-Json | Set-Content -LiteralPath $dienste -Encoding UTF8
    $gemeinsam = @{ Root = $root; DiensteDatei = $dienste; Probelauf = $true; IntervallSek = 1; BestaetigungSek = 1; ZeitlimitSek = 2; AnlaufSek = 0; Sperrdateien = @() }

    # 1) Fünf Durchläufe: Tot fällt aus, drei Neustarts, dann Grenze. Wächter mit 502 gilt als erreichbar.
    & $heilung @gemeinsam -Durchlaeufe 5
    Assert-Log 'START Heilung' 'Start protokolliert'
    Assert-Log 'AUSFALL Tot ' 'Ausfall des toten Dienstes erkannt' 1
    Assert-Log 'AUSFALL GutWyoming' 'gesunder Wyoming-Dienst nicht als Ausfall' 0
    Assert-Log 'AUSFALL Waechter' 'Wächter mit HTTP 502 gilt als erreichbar' 0
    Assert-Log 'NEUSTART Tot' 'genau drei Neustarts' 3
    Assert-Log 'GRENZE Tot' 'Grenze gemeldet' 1

    # 2) Zustand überlebt einen Neustart der Heilung: kein weiterer Neustart.
    & $heilung @gemeinsam -Durchlaeufe 1
    Assert-Log 'NEUSTART Tot' 'Grenze gilt nach Neustart der Heilung weiter' 3

    # 3) Sperrdatei: Ausfall wird protokolliert, aber kein Neustart.
    Remove-Item -LiteralPath (Join-Path $root 'zustand.json')
    Set-Content -LiteralPath (Join-Path $root 'PAUSE.txt') -Value 'Test'
    & $heilung @gemeinsam -Durchlaeufe 2
    Assert-Log 'PAUSE Sperrdatei' 'Pause durch Sperrdatei gemeldet'
    Assert-Log 'NEUSTART Tot' 'kein Neustart während der Sperre' 3
    Remove-Item -LiteralPath (Join-Path $root 'PAUSE.txt')

    # 4) Wiederanlauf messen: toter Port wird nach 15 s belebt.
    $spaeter = Start-Job -ArgumentList $totPort, $stopp {
        param($p, $stopp) Start-Sleep -Seconds 15
        $l = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $p); $l.Start()
        while (-not (Test-Path $stopp)) {
            if (-not $l.Pending()) { Start-Sleep -Milliseconds 50; continue }
            $c = $l.AcceptTcpClient(); $s = $c.GetStream(); $b = New-Object byte[] 256; [void]$s.Read($b, 0, 256)
            $a = [Text.Encoding]::UTF8.GetBytes("{`"type`": `"info`"}`n"); $s.Write($a, 0, $a.Length); $c.Close()
        }
    }
    & $heilung @gemeinsam -Durchlaeufe 6
    Assert-Log 'WIEDER DA Tot nach' 'Wiederanlauf mit Dauer protokolliert' 1

    # 5) Zweite Instanz beendet sich sofort (Mutex).
    $erste = Start-Job -ArgumentList $heilung, $root, $dienste { param($h, $r, $d) & $h -Root $r -DiensteDatei $d -Probelauf -IntervallSek 1 -Durchlaeufe 6 -Sperrdateien @() }
    Start-Sleep -Seconds 3
    $uhr = [Diagnostics.Stopwatch]::StartNew()
    & $heilung @gemeinsam -Durchlaeufe 3
    if ($uhr.Elapsed.TotalSeconds -lt 2) { Write-Host 'OK    zweite Instanz beendet sich sofort' } else { Write-Host 'FEHLT zweite Instanz lief mit'; $fehler++ }
    Wait-Job $erste -Timeout 30 | Out-Null; Remove-Job $erste -Force
} finally {
    Set-Content -LiteralPath $stopp -Value 'stopp'
    Get-Job | Wait-Job -Timeout 10 | Out-Null
    Get-Job | Remove-Job -Force
    Write-Host "--- Log ($root)"
    Get-Content -LiteralPath (Join-Path $root 'logs\heilung.log') -Encoding UTF8
}
if ($fehler) { Write-Host "$fehler Prüfung(en) fehlgeschlagen"; exit 1 }
Write-Host 'Alle Prüfungen bestanden'
