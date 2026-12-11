# Stimmproben aus de_DE-mls-medium (viele Sprecher) für Homi; ergänzt design\preview\stimmen2.html
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'werkzeuge\lokal.ps1')
$haUrl = (Get-HomiLokal 'HA_URL').TrimEnd('/')
$t = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User'); $h = @{ Authorization = "Bearer $t" }
$satz = 'Hallo, ich bin Homi! Im Wohnzimmer ist das Licht an, und Saugi schläft in seiner Station. Soll ich gute Nacht sagen?'
$rows = @(); $log = @()
foreach ($sp in 0..15) {
  $body = @{ engine_id = 'tts.piper'; message = $satz; language = 'de_DE'; options = @{ voice = 'de_DE-mls-medium'; speaker = $sp } } | ConvertTo-Json -Compress
  try {
    $r = Invoke-RestMethod -Method Post "$haUrl/api/tts_get_url" -Headers $h -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 240
    $file = "$PSScriptRoot\design\preview\mls-$sp.mp3"
    Invoke-WebRequest $r.url -OutFile $file -TimeoutSec 240
    $rows += "<div class='v'><b>Stimme $($sp + 1)</b><audio controls preload='none' src='mls-$sp.mp3'></audio></div>"; $log += "Sprecher $sp ok"
  } catch { $log += "Sprecher $sp FEHLER: $($_.Exception.Message)" }
}
$html = "<!doctype html><html lang='de'><meta charset='utf-8'><title>Homis Stimme 2</title><style>body{font-family:system-ui,sans-serif;background:#eaf1f4;color:#0d2430;padding:32px 44px}h1{margin:0 0 6px}p{color:#5a7380;margin:0 0 24px}.g{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;max-width:1100px}.v{background:#fff;border:1px solid rgba(14,154,167,.25);border-radius:18px;padding:12px 14px;display:flex;flex-direction:column;gap:6px}audio{width:100%}</style><h1>Weitere Stimmen für Homi</h1><p>16 Sprecher aus einem deutschen Stimmenpaket, alle sagen denselben Satz.</p><div class='g'>" + ($rows -join '') + "</div></html>"
[IO.File]::WriteAllText("$PSScriptRoot\design\preview\stimmen2.html", $html, (New-Object Text.UTF8Encoding($false)))
$log
