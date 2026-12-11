# Schalttests ausserhalb des Bueros. Bricht ab, sobald jemand zu Hause ist, und stellt den Ausgangszustand her.
param([string[]]$Saetze, [switch]$NurWiederherstellen, [string]$Pipeline = "01m969v8ccaxx312wer8k4h08j")
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$w = $PSScriptRoot
. "$w\ha.ps1"
$tok = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User')
$merk = "$w\raeume_ausgang.json"
$lampen = 'light.badezimmer', 'light.waschraum', 'light.wohnzimmer_wohnzimmer_1', 'light.wohnzimmer_wohnzimmer_2',
          'light.schlafzimmer_hue_white_lamp_1', 'light.schlafzimmer_hue_white_lamp_2', 'light.schlafzimmer_hue_white_candle_1', 'light.schlafzimmer_hue_white_candle_2',
          'light.buro_buro_mitte', 'light.buro_hue_color_lamp_1', 'light.buro_hue_color_lamp_2'
function Dienst($d, $body) { $j = [Text.Encoding]::UTF8.GetBytes(($body | ConvertTo-Json -Compress)); Invoke-RestMethod -Uri "$script:HaUrl/api/services/$d" -Method Post -Headers @{Authorization = "Bearer $tok" } -ContentType 'application/json' -Body $j | Out-Null }
$ausgang = @{}
if (Test-Path $merk) { (Get-Content $merk -Raw -Encoding UTF8 | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $ausgang[$_.Name] = $_.Value } }
function Zeig {
    $o = foreach ($e in $lampen) {
        $s = HaGet "/api/states/$e"
        if ($s.state -eq 'on') {
            if (-not $ausgang.ContainsKey($e)) {
                # erste Sichtung im eingeschalteten Zustand = Ausgangseinstellung der Lampe
                $ausgang[$e] = [pscustomobject]@{ b = $s.attributes.brightness; mode = $s.attributes.color_mode; ct = $s.attributes.color_temp_kelvin; xy = $s.attributes.xy_color }
                ($ausgang | ConvertTo-Json -Depth 5) | Set-Content $merk -Encoding UTF8
            }
            "$($e -replace 'light\.','') b=$($s.attributes.brightness) $($s.attributes.color_mode) ct=$($s.attributes.color_temp_kelvin)"
        } elseif ($s.state -ne 'off') { "$($e -replace 'light\.','') $($s.state)" }
    }
    "   AN: " + ($(if ($o) { $o -join ' | ' } else { '(keine Lampe)' }))
    "   screen=$((HaGet '/api/states/light.hey_homi_screen').state) ruhe=$((HaGet '/api/states/input_boolean.homi_ruhemodus').state) tv=$((HaGet '/api/states/media_player.wohnzimmer_fernsi_ue65ru7379uxzg').state) zuhause=$((HaGet '/api/states/zone.home').state)"
}
function Wiederherstellen {
    "=== Wiederherstellen"
    foreach ($e in $ausgang.Keys) {
        $a = $ausgang[$e]; $b = @{ entity_id = $e }
        if ($a.b) { $b.brightness = [int]$a.b }
        if ($a.mode -eq 'color_temp' -and $a.ct) { $b.color_temp_kelvin = [int]$a.ct } elseif ($a.mode -eq 'xy' -and $a.xy) { $b.xy_color = @([double]$a.xy[0], [double]$a.xy[1]) }
        Dienst 'light/turn_on' $b
    }
    Start-Sleep 3
    Dienst 'light/turn_off' @{ entity_id = $lampen }
    if ((HaGet '/api/states/input_boolean.homi_ruhemodus').state -eq 'on') { Dienst 'input_boolean/turn_off' @{ entity_id = 'input_boolean.homi_ruhemodus' } }
    Start-Sleep 4; Zeig
}
"Zeit: $(Get-Date -Format 'HH:mm:ss')"; Zeig
if (-not $NurWiederherstellen) {
    foreach ($s in $Saetze) {
        if ((HaGet '/api/states/zone.home').state -ne '0') { "ABBRUCH: jemand ist zu Hause"; break }
        if ($s -like '#*') {
            # Zeilen mit # sind direkte Dienstaufrufe: "#domain/dienst entity1,entity2"
            $t = $s.Substring(1).Split(' '); Dienst $t[0] @{ entity_id = $t[1].Split(',') }; "# $s"; Start-Sleep 4; Zeig; continue
        }
        $r = & "$w\frage.ps1" -Saetze @($s) -Pipeline $Pipeline
        $r | Where-Object { $_ -match '^>|Antwort|typ=|geaendert' } | ForEach-Object { if ($_.Length -gt 900) { $_.Substring(0, 900) + ' …' } else { $_ } }
        Start-Sleep 3; Zeig
    }
}
Wiederherstellen
"Zeit: $(Get-Date -Format 'HH:mm:ss')"
