param(
    [Parameter(Mandatory)][ValidateSet('Buero', 'Schlafzimmer')][string]$Tablet,
    [switch]$Ausfuehren
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'werkzeuge\lokal.ps1')
$haConfig = Join-Path $PSScriptRoot 'ha-config'
$vorlage = @{
    Buero = 'homi_tablet_waechter.json'
    Schlafzimmer = 'tablet2_entwurf\homi_tablet2_waechter.json'
}
$automation = Read-HomiVorlagenJson (Join-Path $haConfig $vorlage[$Tablet]) -Aufloesen
if ($automation.id -cnotmatch '^[a-z0-9_]+\z') { throw 'Die Automations-ID fehlt oder ist ungueltig.' }
"Tablet-Waechter $Tablet geprueft ($($automation.id))."
if (-not $Ausfuehren) { return }

$token = $env:HA_TOKEN
if ([string]::IsNullOrWhiteSpace($token)) { $token = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User') }
if ([string]::IsNullOrWhiteSpace($token)) { throw 'HA_TOKEN fehlt in der Umgebung.' }
$url = (Get-HomiLokal 'HA_URL').TrimEnd('/')
if ($url -notmatch '^https?://') { throw 'HA_URL muss mit http:// oder https:// beginnen.' }
$anfrage = @{
    Uri = "$url/api/config/automation/config/$($automation.id)"
    Headers = @{ Authorization = "Bearer $token" }
    UseBasicParsing = $true
}

$alt = $null
try {
    $alt = (Invoke-WebRequest @anfrage -Method Get).Content
    if ([string]::IsNullOrWhiteSpace($alt)) { throw 'Die Sicherung waere leer.' }
} catch {
    $antwort = $_.Exception.PSObject.Properties['Response']
    if ($null -eq $antwort -or $null -eq $antwort.Value -or [int]$antwort.Value.StatusCode -ne 404) {
        throw 'Die bisherige Automation konnte nicht gelesen werden.'
    }
}
if ($null -ne $alt) {
    # Rueckweg: Sicherung im Automationseditor wiederherstellen.
    # Wurde die Automation neu angelegt, kann sie dort geloescht werden.
    $sicherungen = Join-Path $haConfig 'lokal'
    New-Item -ItemType Directory -Path $sicherungen -Force | Out-Null
    $sicherung = Join-Path $sicherungen ("backup-$($automation.id)-" + [guid]::NewGuid() + '.json')
    [IO.File]::WriteAllText($sicherung, $alt, [Text.UTF8Encoding]::new($false))
    "Sicherung geschrieben: $(Split-Path -Leaf $sicherung)"
}

$inhalt = ConvertTo-Json -InputObject $automation -Depth 100 -Compress
try {
    $utf8 = [Text.Encoding]::UTF8.GetBytes($inhalt)
    Invoke-WebRequest @anfrage -Method Post -ContentType 'application/json; charset=utf-8' -Body $utf8 | Out-Null
} catch {
    throw 'Die Automation konnte in Home Assistant nicht gespeichert werden.'
}
'GESPEICHERT'
