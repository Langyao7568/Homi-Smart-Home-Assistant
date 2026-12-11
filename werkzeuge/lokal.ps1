# Gemeinsame Einstellungen ohne Zugangsdaten.
$script:HomiLokalDatei = Join-Path (Split-Path -Parent $PSScriptRoot) 'homi.lokal.json'

function Get-HomiLokal([string]$Name) {
    $umgebung = if ($Name -ceq 'HA_URL') { $Name } else { "HOMI_$Name" }
    $wert = [Environment]::GetEnvironmentVariable($umgebung)
    if (-not [string]::IsNullOrWhiteSpace($wert)) { return $wert }

    if (Test-Path -LiteralPath $script:HomiLokalDatei -PathType Leaf) {
        try {
            $inhalt = Get-Content -LiteralPath $script:HomiLokalDatei -Raw -Encoding UTF8 -ErrorAction Stop
            $einstellungen = ConvertFrom-Json -InputObject $inhalt -ErrorAction Stop
        } catch {
            throw 'homi.lokal.json konnte nicht gelesen werden. Siehe homi.lokal.beispiel.json.'
        }
        if ($inhalt -notmatch '^\s*{' -or $einstellungen -isnot [pscustomobject]) {
            throw 'homi.lokal.json muss ein JSON-Objekt sein. Siehe homi.lokal.beispiel.json.'
        }
        $eintrag = $einstellungen.PSObject.Properties[$Name]
        if ($null -ne $eintrag -and $eintrag.Name -ceq $Name) {
            $wert = $eintrag.Value
            if ($wert -is [string] -and -not [string]::IsNullOrWhiteSpace($wert)) { return $wert }
        }
    }

    throw "Einstellung $Name fehlt. Setze $umgebung oder trage den Wert laut homi.lokal.beispiel.json in homi.lokal.json ein."
}

function Get-HomiHaWebSocketUrl {
    $url = (Get-HomiLokal 'HA_URL').TrimEnd('/')
    if ($url -notmatch '^https?://') {
        throw 'HA_URL muss mit http:// oder https:// beginnen. Siehe homi.lokal.beispiel.json.'
    }
    [Uri](($url -replace '^http', 'ws') + '/api/websocket')
}

$script:HomiPlatzhalter = @{
    'vacuum.SAUGER'              = 'SAUGER_ENTITAET'
    'notify.TABLET_BUERO'        = 'TABLET_BUERO_DIENST'
    'notify.TABLET_SCHLAFZIMMER' = 'TABLET_SCHLAFZIMMER_DIENST'
    'notify.HANDY_A'             = 'HANDY_A_DIENST'
    'notify.HANDY_B'             = 'HANDY_B_DIENST'
}

function Assert-HomiVorlageAufgeloest([string]$Inhalt) {
    foreach ($marke in $script:HomiPlatzhalter.Keys) {
        if ($Inhalt.Contains($marke)) {
            throw "Platzhalter $marke ist noch vorhanden. Pruefe homi.lokal.json."
        }
    }
}

function Expand-HomiVorlage([string]$Inhalt) {
    foreach ($marke in $script:HomiPlatzhalter.Keys) {
        if ($Inhalt.Contains($marke)) {
            $name = $script:HomiPlatzhalter[$marke]
            $wert = Get-HomiLokal $name
            Assert-HomiVorlageAufgeloest $wert
            $domaene = [regex]::Escape($marke.Split('.')[0])
            if ($wert -cnotmatch "^$domaene\.[a-z0-9_]+\z") {
                throw "Einstellung $name ist ungueltig. Pruefe homi.lokal.json."
            }
            $Inhalt = $Inhalt.Replace($marke, $wert)
        }
    }
    Assert-HomiVorlageAufgeloest $Inhalt
    $Inhalt
}

function Read-HomiVorlagenJson([string]$Pfad, [switch]$Aufloesen) {
    $inhalt = Get-Content -LiteralPath $Pfad -Raw -Encoding UTF8 -ErrorAction Stop
    if ($Aufloesen) { $inhalt = Expand-HomiVorlage $inhalt }
    $vorlage = ConvertFrom-Json -InputObject $inhalt -ErrorAction Stop
    Assert-HomiVorlageAufgeloest (ConvertTo-Json -InputObject $vorlage -Depth 100 -Compress)
    $vorlage
}
