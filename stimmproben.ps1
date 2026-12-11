# Erzeugt Stimmproben aller deutschen Piper-Stimmen über HA und baut eine Hörseite (design\preview\stimmen.html)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'werkzeuge\lokal.ps1')
$haUrl = (Get-HomiLokal 'HA_URL').TrimEnd('/')
$t = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User'); $h = @{ Authorization = "Bearer $t" }
$satz = 'Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. Soll ich gute Nacht sagen?'
$stimmen = @(
  @('de_DE-thorsten-high', $null, 'Thorsten', 'männlich, klar'),
  @('de_DE-thorsten_emotional-medium', 'amused', 'Thorsten fröhlich', 'männlich, gut gelaunt'),
  @('de_DE-thorsten_emotional-medium', 'surprised', 'Thorsten staunend', 'männlich, neugierig'),
  @('de_DE-kerstin-low', $null, 'Kerstin', 'weiblich, freundlich'),
  @('de_DE-eva_k-x_low', $null, 'Eva', 'weiblich, hell'),
  @('de_DE-ramona-low', $null, 'Ramona', 'weiblich, ruhig'),
  @('de_DE-karlsson-low', $null, 'Karlsson', 'männlich, tief'),
  @('de_DE-pavoque-low', $null, 'Pavoque', 'männlich, sachlich')
)
$rows = foreach ($s in $stimmen) {
  $opt = @{ voice = $s[0] }; if ($s[1]) { $opt.speaker = $s[1] }
  $body = @{ engine_id = 'tts.piper'; message = $satz; language = 'de_DE'; options = $opt } | ConvertTo-Json -Compress
  try {
    $r = Invoke-RestMethod -Method Post "$haUrl/api/tts_get_url" -Headers $h -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 180
    $file = Join-Path "$PSScriptRoot\design\preview" ("stimme-" + ($s[2] -replace '[^A-Za-z]', '') + ".mp3")
    Invoke-WebRequest $r.url -OutFile $file -TimeoutSec 180
    "$($s[2]) ok"
    "<div class='v'><b>$($s[2])</b><span>$($s[3])</span><audio controls preload='none' src='$(Split-Path $file -Leaf)'></audio></div>"
  } catch { "$($s[2]) FEHLER: $($_.Exception.Message)" }
}
$html = "<!doctype html><html lang='de'><meta charset='utf-8'><title>Homis Stimme</title><style>body{font-family:system-ui,sans-serif;background:#eaf1f4;color:#0d2430;padding:32px 44px}h1{margin:0 0 6px}p{color:#5a7380;margin:0 0 24px}.g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;max-width:900px}.v{background:#fff;border:1px solid rgba(14,154,167,.25);border-radius:18px;padding:14px 16px;display:flex;flex-direction:column;gap:6px}.v span{color:#5a7380}audio{width:100%}</style><h1>Welche Stimme passt zu Homi?</h1><p>Alle sagen denselben Satz. Einfach abspielen.</p><div class='g'>" + (($rows | ? { $_ -like '<div*' }) -join '') + "</div></html>"
[IO.File]::WriteAllText("$PSScriptRoot\design\preview\stimmen.html", $html, (New-Object Text.UTF8Encoding($false)))
$rows | ? { $_ -notlike '<div*' }
