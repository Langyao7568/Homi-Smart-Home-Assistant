$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Assert-Gleich($Ist, $Soll) {
    if ($Ist -cne $Soll) { throw "Erwartet '$Soll', erhalten '$Ist'." }
}

function Assert-Fehler([scriptblock]$Aufruf, [string]$Muster) {
    try {
        & $Aufruf
    } catch {
        if ($_.Exception.Message -match $Muster) { return }
        throw
    }
    throw "Erwarteter Abbruch fehlt ($Muster)."
}

function New-Object { throw 'Einspielskript hat die WebSocket-Verbindung erreicht.' }

function uv {
    # Nur die YAML-Konvertierung ersetzen. Die anschliessende Pruefung laeuft im Einspielskript.
    [IO.File]::WriteAllText($args[-1], '{"views":[{"entity":"vacuum.SAUGER"}]}')
    $global:LASTEXITCODE = 0
}

function Invoke-WebRequest {
    param($Uri, $Headers, [switch]$UseBasicParsing, $Method, $ContentType, $Body)
    if ($Uri -notlike 'https://ha.example/api/config/automation/config/*') {
        throw 'Unerwarteter Endpunkt in der Testanfrage.'
    }
    if ($Headers.Authorization -cne 'Bearer test-token') {
        throw 'Testanfrage verwendet einen unerwarteten Token.'
    }
    $netz.Anfragen.Add($Method)
    if ($Method -eq 'Get') { return [pscustomobject]@{ Content = '{"alias":"Bisheriger Stand"}' } }
    Assert-Gleich $ContentType 'application/json; charset=utf-8'
    $netz.Gesendet = [Text.Encoding]::UTF8.GetString($Body)
}

$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).ProviderPath
$temp = (Resolve-Path -LiteralPath ([IO.Path]::GetTempPath())).ProviderPath.TrimEnd('\')
$ordner = Join-Path $temp ('homi-einspielen-test-' + [guid]::NewGuid())
$ha = Join-Path $ordner 'ha-config'
$jsonLokal = Join-Path $ha 'lokal\dashboard-homi-orbit.json'
$datei = Join-Path $ordner 'homi.lokal.json'
$einstellungen = @{
    HA_URL = 'https://ha.example'
    SAUGER_ENTITAET = 'vacuum.test_sauger'
    TABLET_BUERO_DIENST = 'notify.test_buero'
    TABLET_SCHLAFZIMMER_DIENST = 'notify.test_schlafzimmer'
    HANDY_A_DIENST = 'notify.test_handy_a'
    HANDY_B_DIENST = 'notify.test_handy_b'
}
$alt = @{}
try {
    foreach ($name in @('HA_URL', 'HA_TOKEN') + @($einstellungen.Keys | Where-Object { $_ -ne 'HA_URL' } | ForEach-Object { "HOMI_$_" })) {
        $alt[$name] = [Environment]::GetEnvironmentVariable($name)
        [Environment]::SetEnvironmentVariable($name, $null)
    }
    $env:HA_TOKEN = 'test-token'
    foreach ($teilordner in 'werkzeuge', 'ha-config\tablet2_entwurf', 'ha-config\lokal') {
        New-Item -Path (Join-Path $ordner $teilordner) -ItemType Directory -Force | Out-Null
    }
    foreach ($pfad in 'werkzeuge\lokal.ps1', 'orbit-einspielen.ps1', 'homi-ersetzen.ps1',
        'dashboard-einspielen.ps1', 'tablet-waechter-einspielen.ps1', 'ha-config\homi_tablet_waechter.json',
        'ha-config\tablet2_entwurf\homi_tablet2_waechter.json') {
        Copy-Item -LiteralPath (Join-Path $repo $pfad) -Destination (Join-Path $ordner $pfad)
    }
    . (Join-Path $ordner 'werkzeuge\lokal.ps1')
    $orbit = Join-Path $ordner 'orbit-einspielen.ps1'
    $tabletScript = Join-Path $ordner 'tablet-waechter-einspielen.ps1'
    $platzhalterJson = '{"views":[{"entity":"vacuum.SAUGER"}]}'
    [IO.File]::WriteAllText((Join-Path $ha 'dashboard-homi-orbit.json'), $platzhalterJson)
    [IO.File]::WriteAllText((Join-Path $ha 'dashboard-homi-neu.json'), $platzhalterJson)
    [IO.File]::WriteAllText($datei, (ConvertTo-Json -InputObject $einstellungen))

    $marken = 'vacuum.SAUGER notify.TABLET_BUERO notify.TABLET_SCHLAFZIMMER notify.HANDY_A notify.HANDY_B'
    Assert-Gleich (Expand-HomiVorlage $marken) 'vacuum.test_sauger notify.test_buero notify.test_schlafzimmer notify.test_handy_a notify.test_handy_b'
    Assert-Fehler { & $orbit -Ausfuehren } 'erst Generator laufen lassen'
    [IO.File]::WriteAllText($jsonLokal, '{"views":[{"entity":"vacuum.\u0053AUGER"}]}')
    Assert-Fehler { & $orbit -Ausfuehren } 'Platzhalter vacuum\.SAUGER'

    $ungueltig = $einstellungen.Clone()
    $ungueltig.SAUGER_ENTITAET = 'vacuum.SAUGER'
    $ungueltig.TABLET_BUERO_DIENST = 'notify.TABLET_SCHLAFZIMMER'
    $ungueltig.TABLET_SCHLAFZIMMER_DIENST = 'notify.TABLET_SCHLAFZIMMER'
    [IO.File]::WriteAllText($datei, (ConvertTo-Json -InputObject $ungueltig))
    Assert-Fehler { & (Join-Path $ordner 'homi-ersetzen.ps1') -Ausfuehren } 'Platzhalter vacuum\.SAUGER'
    Assert-Fehler { & (Join-Path $ordner 'dashboard-einspielen.ps1') -Ausfuehren } 'Platzhalter vacuum\.SAUGER'
    Assert-Fehler { & $tabletScript -Tablet Buero -Ausfuehren } 'Platzhalter notify\.TABLET_SCHLAFZIMMER'
    Assert-Fehler { & $tabletScript -Tablet Schlafzimmer -Ausfuehren } 'Platzhalter notify\.TABLET_SCHLAFZIMMER'

    [IO.File]::WriteAllText($datei, (ConvertTo-Json -InputObject $einstellungen))
    foreach ($tablet in 'Buero', 'Schlafzimmer') {
        $netz = @{ Anfragen = [Collections.Generic.List[string]]::new(); Gesendet = '' }
        & $tabletScript -Tablet $tablet | Out-Null
        Assert-Gleich $netz.Anfragen.Count 0
        & $tabletScript -Tablet $tablet -Ausfuehren | Out-Null
        Assert-Gleich ($netz.Anfragen -join ',') 'Get,Post'
        Assert-HomiVorlageAufgeloest $netz.Gesendet
        $dienst = $einstellungen[("TABLET_{0}_DIENST" -f $tablet.ToUpperInvariant())]
        Assert-Gleich ($netz.Gesendet.Contains($dienst)) $true
    }
    $sicherungen = @(Get-ChildItem -LiteralPath (Join-Path $ha 'lokal') -Filter 'backup-*.json')
    Assert-Gleich $sicherungen.Count 2
    foreach ($sicherung in $sicherungen) {
        Assert-Gleich ([IO.File]::ReadAllText($sicherung.FullName)) '{"alias":"Bisheriger Stand"}'
    }
    '9 Testfaelle bestanden (Einspielskripte, ohne Netzwerk)'
} finally {
    foreach ($name in $alt.Keys) { [Environment]::SetEnvironmentVariable($name, $alt[$name]) }
    if (Test-Path -LiteralPath $ordner) {
        $ziel = (Resolve-Path -LiteralPath $ordner).ProviderPath
        if ((Split-Path -Parent $ziel) -ne $temp) { throw 'Testordner liegt ausserhalb des Temp-Ordners.' }
        Remove-Item -LiteralPath $ziel -Recurse -Force
    }
}
