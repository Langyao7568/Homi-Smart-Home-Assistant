<#
.SYNOPSIS
    Homi Heilung: prüft die Homi-Dienste und startet einen ausgefallenen Dienst über seine geplante Aufgabe neu.

.DESCRIPTION
    Prüft alle IntervallSek Sekunden Ollama (intern), den Wächter, den Zuhör-Dienst und den Stimmdienst.
    Antwortet ein Dienst nicht, wird nach BestaetigungSek erneut geprüft. Fällt auch die zweite Prüfung aus,
    wird nur die zum Dienst gehörende Aufgabe neu gestartet.

    - Kein Neustart, solange eine Sperrdatei (OLLAMA_BELEGT.txt, PAUSE.txt) anliegt.
    - Höchstens MaxNeustarts Neustarts je Dienst in FensterMin Minuten (Zustand überlebt einen Neustart der Heilung).
    - Schonfrist: Eine Aufgabe, die vor weniger als AnlaufSek gestartet wurde, wird nicht angefasst.
    - Prüfungen lösen keine Gespräche aus: Wyoming "describe" und HTTP GET /api/version.

    Die Heilung läuft als Schleife. Die geplante Aufgabe hat zusätzlich einen Minutentrigger mit
    "IgnoreNew": Wird die Schleife beendet (z. B. 0xC000013A), startet sie spätestens nach einer Minute neu.
#>
[CmdletBinding()]
param(
    [string]$Root = 'C:\Homi\heilung',
    # Adresse, auf der der Wächter lauscht. Leer = IPv4 der Schnittstelle mit der Standardroute.
    [string]$WaechterHost = '',
    [int]$IntervallSek = 20,
    [int]$BestaetigungSek = 5,
    [int]$ZeitlimitSek = 6,
    [int]$AnlaufSek = 90,
    [int]$MaxNeustarts = 3,
    [int]$FensterMin = 15,
    [string[]]$Sperrdateien = @('C:\Homi\OLLAMA_BELEGT.txt', 'C:\Chatbot-Projekt\OLLAMA_BELEGT.txt'),
    # JSON-Datei mit eigener Dienstliste (für Tests). Leer = eingebaute Liste.
    [string]$DiensteDatei = '',
    # Nur prüfen und protokollieren, keine Aufgabe anfassen, keinen Prozess beenden.
    [switch]$Probelauf,
    # Anzahl Durchläufe (0 = endlos).
    [int]$Durchlaeufe = 0
)

$ErrorActionPreference = 'Continue'
$Root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Root)
$logOrdner = Join-Path $Root 'logs'
New-Item -Path $logOrdner -ItemType Directory -Force | Out-Null
$logDatei = Join-Path $logOrdner 'heilung.log'
$zustandDatei = Join-Path $Root 'zustand.json'
$Sperrdateien = @($Sperrdateien) + (Join-Path $Root 'PAUSE.txt')

function Write-HeilLog([string]$Text) {
    try {
        if ((Test-Path -LiteralPath $logDatei) -and (Get-Item -LiteralPath $logDatei).Length -gt 5MB) {
            Move-Item -LiteralPath $logDatei -Destination "$logDatei.1" -Force
        }
        Add-Content -LiteralPath $logDatei -Encoding UTF8 -Value ("{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Text)
    } catch { }
}

# --- Nur eine Heilung zur Zeit ---------------------------------------------------------------
$mutex = New-Object System.Threading.Mutex($false, 'Local\HomiHeilung')
try {
    if (-not $mutex.WaitOne(0)) { exit 0 }
} catch [System.Threading.AbandonedMutexException] { }

# --- Dienste ------------------------------------------------------------------------------
function Get-StandardHost {
    try {
        $route = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction Stop |
            Sort-Object { $_.RouteMetric + $_.InterfaceMetric } | Select-Object -First 1
        $ip = Get-NetIPAddress -InterfaceIndex $route.InterfaceIndex -AddressFamily IPv4 -ErrorAction Stop |
            Select-Object -First 1
        return $ip.IPAddress
    } catch { return $null }
}

if ($DiensteDatei) {
    # PS 5.1 gibt ein JSON-Array als ein Objekt aus: über die Klammer aufzählen.
    $dienste = @((Get-Content -LiteralPath $DiensteDatei -Raw -Encoding UTF8 | ConvertFrom-Json) | ForEach-Object { $_ })
} else {
    if (-not $WaechterHost) { $WaechterHost = Get-StandardHost }
    $dienste = @(
        [pscustomobject]@{ Name = 'Ollama';   Aufgabe = 'Ollama Start';  Art = 'http';    Host = '127.0.0.1';   Port = 11434; Prozess = 'ollama*' }
        [pscustomobject]@{ Name = 'Waechter'; Aufgabe = 'Homi Waechter'; Art = 'http';    Host = $WaechterHost; Port = 11434; Prozess = 'python*'; HaengtAn = 'Ollama' }
        [pscustomobject]@{ Name = 'Zuhoeren'; Aufgabe = 'Homi Zuhoeren'; Art = 'wyoming'; Host = '127.0.0.1';   Port = 10300; Prozess = 'python*' }
        [pscustomobject]@{ Name = 'Stimme';   Aufgabe = 'Homi Stimme';   Art = 'wyoming'; Host = '127.0.0.1';   Port = 10210; Prozess = 'python*' }
    )
    if (-not $WaechterHost) {
        Write-HeilLog 'WARNUNG Wächter-Adresse nicht ermittelt, Wächter wird nicht geprüft'
        $dienste = @($dienste | Where-Object Name -ne 'Waechter')
    }
}

# --- Prüfungen ----------------------------------------------------------------------------
function Test-Wyoming($d) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $verbindung = $client.BeginConnect($d.Host, [int]$d.Port, $null, $null)
        if (-not $verbindung.AsyncWaitHandle.WaitOne($ZeitlimitSek * 1000)) { return 'keine Verbindung (Zeitlimit)' }
        $client.EndConnect($verbindung)
        $strom = $client.GetStream()
        $strom.ReadTimeout = $ZeitlimitSek * 1000
        $frage = [Text.Encoding]::UTF8.GetBytes("{`"type`": `"describe`"}`n")
        $strom.Write($frage, 0, $frage.Length)
        $puffer = New-Object byte[] 4096
        $text = ''
        $uhr = [Diagnostics.Stopwatch]::StartNew()
        while ($text -notmatch "`n" -and $uhr.Elapsed.TotalSeconds -lt $ZeitlimitSek) {
            $n = $strom.Read($puffer, 0, $puffer.Length)
            if ($n -le 0) { break }
            $text += [Text.Encoding]::UTF8.GetString($puffer, 0, $n)
        }
        if ($text -match '"type"\s*:\s*"info"') { return $null }
        return 'keine info-Antwort auf describe'
    } catch {
        return ($_.Exception.InnerException, $_.Exception | Where-Object { $_ } | Select-Object -First 1).Message
    } finally {
        $client.Close()
    }
}

function Test-Http($d) {
    # Jede HTTP-Antwort zählt: Der Wächter antwortet auch dann, wenn Ollama dahinter fehlt.
    try {
        $anfrage = [Net.HttpWebRequest]::Create(('http://{0}:{1}/api/version' -f $d.Host, $d.Port))
        $anfrage.Timeout = $ZeitlimitSek * 1000
        $anfrage.ReadWriteTimeout = $ZeitlimitSek * 1000
        $anfrage.Proxy = $null
        $antwort = $anfrage.GetResponse()
        $antwort.Close()
        return $null
    } catch [Net.WebException] {
        if ($_.Exception.Response) {
            $code = [int]$_.Exception.Response.StatusCode
            $_.Exception.Response.Close()
            if ($d.Name -eq 'Ollama') { return "HTTP $code" }
            return $null
        }
        return $_.Exception.Status.ToString()
    } catch {
        return $_.Exception.Message
    }
}

function Test-Dienst($d) {
    if ($d.Art -eq 'wyoming') { return Test-Wyoming $d }
    return Test-Http $d
}

# --- Zustand (Neustart-Zeiten) ------------------------------------------------------------
function Read-Zustand {
    $z = @{}
    if (Test-Path -LiteralPath $zustandDatei) {
        try {
            $roh = Get-Content -LiteralPath $zustandDatei -Raw -Encoding UTF8 | ConvertFrom-Json
            foreach ($p in $roh.PSObject.Properties) { $z[$p.Name] = @($p.Value | ForEach-Object { [datetime]$_ }) }
        } catch { Write-HeilLog "WARNUNG zustand.json unlesbar, beginne neu: $($_.Exception.Message)" }
    }
    $z
}

function Save-Zustand($z) {
    $aus = @{}
    foreach ($k in $z.Keys) { $aus[$k] = @($z[$k] | ForEach-Object { $_.ToString('o') }) }
    try { ConvertTo-Json -InputObject $aus -Depth 3 | Set-Content -LiteralPath $zustandDatei -Encoding UTF8 } catch { }
}

# --- Neustart -----------------------------------------------------------------------------
function Get-AufgabenInfo([string]$Name) {
    try {
        $aufgabe = Get-ScheduledTask -TaskName $Name -ErrorAction Stop
        $info = $aufgabe | Get-ScheduledTaskInfo -ErrorAction Stop
        return [pscustomobject]@{ Status = [string]$aufgabe.State; Start = $info.LastRunTime }
    } catch { return $null }
}

function Stop-Lauscher($d) {
    # Ein hängender Prozess hält den Port: nur den Lauscher genau dieses Dienstes beenden.
    $adressen = if ($d.Host -eq '127.0.0.1') { @('127.0.0.1', '0.0.0.0') } else { @($d.Host, '0.0.0.0') }
    $lauscher = Get-NetTCPConnection -State Listen -LocalPort ([int]$d.Port) -ErrorAction SilentlyContinue |
        Where-Object { $_.LocalAddress -in $adressen }
    foreach ($l in $lauscher) {
        $p = Get-Process -Id $l.OwningProcess -ErrorAction SilentlyContinue
        if ($p -and $p.ProcessName -like $d.Prozess) {
            Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
            Write-HeilLog ("  hängenden Prozess beendet: {0} PID {1} ({2}:{3})" -f $p.ProcessName, $p.Id, $l.LocalAddress, $d.Port)
        }
    }
}

function Restart-Aufgabe($d, $info) {
    if ($Probelauf) {
        Write-HeilLog "NEUSTART $($d.Name): Probelauf, Aufgabe '$($d.Aufgabe)' nicht angefasst"
        return
    }
    if ($info -and $info.Status -eq 'Running') {
        Stop-ScheduledTask -TaskName $d.Aufgabe -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
    }
    Stop-Lauscher $d
    try {
        Start-ScheduledTask -TaskName $d.Aufgabe -ErrorAction Stop
        Write-HeilLog "NEUSTART $($d.Name): Aufgabe '$($d.Aufgabe)' gestartet (vorher: $(if ($info) { $info.Status } else { 'unbekannt' }))"
    } catch {
        Write-HeilLog "FEHLER $($d.Name): Aufgabe '$($d.Aufgabe)' ließ sich nicht starten: $($_.Exception.Message)"
    }
}

# --- Hauptschleife ------------------------------------------------------------------------
$zustand = Read-Zustand
$lage = @{}
foreach ($d in $dienste) {
    $lage[$d.Name] = [pscustomobject]@{ Ok = $true; LetztesOk = $null; AusfallSeit = $null; Neustart = $null; GrenzeGemeldet = $false }
}
$sperreGemeldet = $null
$letzterStatus = Get-Date
Write-HeilLog ("START Heilung PID {0}: {1}{2}" -f $PID, (($dienste | ForEach-Object { "$($_.Name)=$($_.Host):$($_.Port)" }) -join ', '),
    $(if ($Probelauf) { ' (Probelauf)' } else { '' }))

$durchlauf = 0
while ($true) {
    $durchlauf++
    $jetzt = Get-Date
    $sperre = $Sperrdateien | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if ($sperre -ne $sperreGemeldet) {
        if ($sperre) { Write-HeilLog "PAUSE Sperrdatei $sperre liegt an: keine Neustarts" }
        else { Write-HeilLog 'PAUSE beendet: Neustarts wieder erlaubt' }
        $sperreGemeldet = $sperre
    }

    foreach ($d in $dienste) {
        $l = $lage[$d.Name]
        $fehler = Test-Dienst $d
        if ($fehler) {
            Start-Sleep -Seconds $BestaetigungSek
            $fehler2 = Test-Dienst $d
            if (-not $fehler2) { $fehler = $null } else { $fehler = $fehler2 }
        }
        $jetzt = Get-Date

        if (-not $fehler) {
            if (-not $l.Ok) {
                $dauer = ($jetzt - $l.AusfallSeit).TotalSeconds
                $text = "WIEDER DA $($d.Name) nach {0:N1} s ab Erkennung" -f $dauer
                if ($l.LetztesOk) { $text += ", höchstens {0:N1} s ab letzter guter Prüfung" -f ($jetzt - $l.LetztesOk).TotalSeconds }
                if ($l.Neustart) { $text += ", {0:N1} s nach Neustart" -f ($jetzt - $l.Neustart).TotalSeconds }
                Write-HeilLog $text
            }
            $l.Ok = $true; $l.LetztesOk = $jetzt; $l.AusfallSeit = $null; $l.Neustart = $null; $l.GrenzeGemeldet = $false
            continue
        }

        if ($l.Ok) {
            $l.Ok = $false
            $l.AusfallSeit = $jetzt
            $letztes = if ($l.LetztesOk) { $l.LetztesOk.ToString('HH:mm:ss') } else { 'keine' }
            Write-HeilLog "AUSFALL $($d.Name) ($($d.Host):$($d.Port)): $fehler (letzte gute Prüfung: $letztes)"
        }

        if ($sperre) { continue }
        # Der Wächter reicht an Ollama durch: Hängt Ollama, zuerst nur Ollama neu starten.
        if ($d.HaengtAn -and $lage.ContainsKey($d.HaengtAn) -and -not $lage[$d.HaengtAn].Ok) { continue }

        $info = Get-AufgabenInfo $d.Aufgabe
        if (-not $info -and -not $Probelauf) {
            if (-not $l.GrenzeGemeldet) { Write-HeilLog "FEHLER $($d.Name): Aufgabe '$($d.Aufgabe)' nicht gefunden"; $l.GrenzeGemeldet = $true }
            continue
        }
        # Schonfrist nach einem Start (eigener Neustart oder Anmeldung).
        $seit = $null
        if ($l.Neustart) { $seit = $l.Neustart }
        if ($info -and $info.Status -eq 'Running' -and $info.Start -and ($null -eq $seit -or $info.Start -gt $seit)) { $seit = $info.Start }
        if ($seit -and ($jetzt - $seit).TotalSeconds -lt $AnlaufSek) { continue }

        $fenster = $jetzt.AddMinutes(-$FensterMin)
        $liste = @($zustand[$d.Name] | Where-Object { $_ -and $_ -gt $fenster })
        if ($liste.Count -ge $MaxNeustarts) {
            if (-not $l.GrenzeGemeldet) {
                Write-HeilLog "GRENZE $($d.Name): $MaxNeustarts Neustarts in $FensterMin min erreicht, kein weiterer Neustart bis $($liste[0].AddMinutes($FensterMin).ToString('HH:mm:ss'))"
                $l.GrenzeGemeldet = $true
            }
            continue
        }
        Restart-Aufgabe $d $info
        $l.Neustart = Get-Date
        $zustand[$d.Name] = @($liste) + $l.Neustart
        Save-Zustand $zustand
    }

    if (((Get-Date) - $letzterStatus).TotalHours -ge 1) {
        $ok = @($dienste | Where-Object { $lage[$_.Name].Ok }).Count
        Write-HeilLog "STATUS $ok von $($dienste.Count) Diensten erreichbar"
        $letzterStatus = Get-Date
    }
    if ($Durchlaeufe -gt 0 -and $durchlauf -ge $Durchlaeufe) { break }
    Start-Sleep -Seconds $IntervallSek
}
$mutex.ReleaseMutex()
