# Test-Hilfen (nur REST, Token wird nie ausgegeben)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\..\werkzeuge\lokal.ps1')
$script:HaUrl = (Get-HomiLokal 'HA_URL').TrimEnd('/')
$script:HaTok = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User')
$script:HaHdr = @{ Authorization = "Bearer $script:HaTok" }
Add-Type -AssemblyName System.Web.Extensions
function HaJson($text) { $j = New-Object System.Web.Script.Serialization.JavaScriptSerializer; $j.MaxJsonLength = 268435456; if ($text.Length -lt 2000000) { $text | ConvertFrom-Json } else { $text | ConvertFrom-Json } }
function HaGet($path) {
    $r = Invoke-WebRequest -UseBasicParsing -Method Get "$script:HaUrl$path" -Headers $script:HaHdr -TimeoutSec 60
    [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray()) | ConvertFrom-Json
}
function HaPost($path, $obj, $timeout = 120) {
    $body = [Text.Encoding]::UTF8.GetBytes(($obj | ConvertTo-Json -Depth 20 -Compress))
    $r = Invoke-WebRequest -UseBasicParsing -Method Post "$script:HaUrl$path" -Headers $script:HaHdr -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec $timeout
    [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray()) | ConvertFrom-Json
}
function HaTemplate($tpl) {
    $body = [Text.Encoding]::UTF8.GetBytes((@{ template = $tpl } | ConvertTo-Json -Compress))
    $r = Invoke-WebRequest -UseBasicParsing -Method Post "$script:HaUrl/api/template" -Headers $script:HaHdr -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 60
    [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
}
# Schnappschuss aller schaltbaren Zustaende (Domain -> entity -> state + wichtige Attribute)
function HaSnap {
    $doms = 'light','switch','fan','media_player','cover','climate','vacuum','humidifier','input_boolean','scene','script','lock','automation','select','number','timer','button'
    $m = @{}
    foreach ($s in (HaGet '/api/states')) {
        $d = $s.entity_id.Split('.')[0]
        if ($doms -contains $d) {
            $a = $s.attributes
            $m[$s.entity_id] = "$($s.state)|b=$($a.brightness)|ct=$($a.color_temp_kelvin)|rgb=$($a.rgb_color -join ',')|vol=$($a.volume_level)|pct=$($a.percentage)|t=$($a.temperature)"
        }
    }
    $m
}
function HaDiff($a, $b) {
    $out = @()
    foreach ($k in ($b.Keys | Sort-Object)) { if ($a[$k] -ne $b[$k]) { $out += "$k : $($a[$k]) -> $($b[$k])" } }
    $out
}
