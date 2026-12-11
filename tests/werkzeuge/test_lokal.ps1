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
    throw 'Erwarteter Einstellungsfehler fehlt.'
}

$ordner = Join-Path ([IO.Path]::GetTempPath()) ('homi-lokal-test-' + [guid]::NewGuid())
$werkzeuge = Join-Path $ordner 'werkzeuge'
$helper = Join-Path $werkzeuge 'lokal.ps1'
$datei = Join-Path $ordner 'homi.lokal.json'
$altHaUrl = $env:HA_URL
$altPc2 = $env:HOMI_PC2_HOST
try {
    New-Item -Path $werkzeuge -ItemType Directory -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot '..\..\werkzeuge\lokal.ps1') -Destination $helper
    . $helper

    $env:HA_URL = $null
    Assert-Fehler { Get-HomiLokal 'HA_URL' } 'HA_URL.*homi\.lokal\.beispiel\.json'
    $env:HA_URL = 'https://ha.example/'
    Assert-Gleich (Get-HomiHaWebSocketUrl).AbsoluteUri 'wss://ha.example/api/websocket'

    [IO.File]::WriteAllText($datei, '{"PC2_HOST":"datei.example"}')
    $env:HOMI_PC2_HOST = 'umgebung.example'
    Assert-Gleich (Get-HomiLokal 'PC2_HOST') 'umgebung.example'
    $env:HOMI_PC2_HOST = ' '
    Assert-Gleich (Get-HomiLokal 'PC2_HOST') 'datei.example'

    [IO.File]::WriteAllText($datei, '{}')
    Assert-Fehler { Get-HomiLokal 'PC2_HOST' } 'HOMI_PC2_HOST.*homi\.lokal\.beispiel\.json'

    [IO.File]::WriteAllText($datei, '[]')
    Assert-Fehler { Get-HomiLokal 'PC2_HOST' } 'JSON-Objekt.*homi\.lokal\.beispiel\.json'
    '5 Testfaelle bestanden (PowerShell)'
} finally {
    $env:HA_URL = $altHaUrl
    $env:HOMI_PC2_HOST = $altPc2
    [IO.File]::Delete($datei)
    [IO.File]::Delete($helper)
    if ([IO.Directory]::Exists($werkzeuge)) { [IO.Directory]::Delete($werkzeuge) }
    if ([IO.Directory]::Exists($ordner)) { [IO.Directory]::Delete($ordner) }
}
