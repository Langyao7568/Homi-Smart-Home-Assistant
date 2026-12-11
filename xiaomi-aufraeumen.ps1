param([switch]$Ausfuehren)
# Xiaomi aufraeumen: Badezimmer -> Bad zusammenfuehren, Kamera-Technikeintraege ausblenden.
# Ohne -Ausfuehren nur Vorschau (nichts wird geaendert).
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'werkzeuge\lokal.ps1')
$token = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User')
$ws = New-Object System.Net.WebSockets.ClientWebSocket
$ct = [Threading.CancellationToken]::None
$ws.ConnectAsync((Get-HomiHaWebSocketUrl), $ct).Wait()
$script:id = 0
function Receive-Msg {
  $buf = New-Object byte[] 1048576; $sb = New-Object Text.StringBuilder
  do { $r = $ws.ReceiveAsync([ArraySegment[byte]]$buf, $ct).Result; [void]$sb.Append([Text.Encoding]::UTF8.GetString($buf, 0, $r.Count)) } while (-not $r.EndOfMessage)
  $sb.ToString() | ConvertFrom-Json
}
function Send-Raw($obj) { $b = [Text.Encoding]::UTF8.GetBytes(($obj | ConvertTo-Json -Depth 10 -Compress)); $ws.SendAsync([ArraySegment[byte]]$b, 'Text', $true, $ct).Wait() }
function Invoke-Ha($obj) {
  $script:id++; $obj['id'] = $script:id; Send-Raw $obj
  do { $m = Receive-Msg } while ($m.id -ne $script:id)
  if (-not $m.success) { throw "Fehler bei $($obj.type): $($m.error.message)" }
  $m.result
}
[void](Receive-Msg); Send-Raw @{ type = 'auth'; access_token = $token }; $a = Receive-Msg
if ($a.type -ne 'auth_ok') { throw 'Anmeldung fehlgeschlagen' }

$areas = Invoke-Ha @{ type = 'config/area_registry/list' }
$bad = $areas | Where-Object { $_.name -eq 'Bad' }
$badezimmer = $areas | Where-Object { $_.name -eq 'Badezimmer' }
$devices = Invoke-Ha @{ type = 'config/device_registry/list' }
$entities = Invoke-Ha @{ type = 'config/entity_registry/list' }

$moveDevices = @(); if ($badezimmer) { $moveDevices = $devices | Where-Object { $_.area_id -eq $badezimmer.area_id } }
$camPattern = '^[a-z_]+\.(chuangmi|xiaomi)_de_\d+_[0-9a-f]+_'
$keep = '_on_p_2_1$|_motion_detection_p_5_1$'
$hide = $entities | Where-Object { $_.platform -eq 'xiaomi_home' -and $_.entity_id -match $camPattern -and $_.entity_id -notmatch $keep -and -not $_.hidden_by }

"Bereich Bad: $($bad.area_id) | Badezimmer: $($badezimmer.area_id)"
"Geraete von Badezimmer nach Bad: $($moveDevices.Count)"; $moveDevices | ForEach-Object { "  - " + ($(if ($_.name_by_user) { $_.name_by_user } else { $_.name })) }
"Kamera-Eintraege ausblenden: $($hide.Count) (sichtbar bleiben: Kamera an/aus, Bewegungserkennung)"
"Danach Bereich Badezimmer loeschen: $([bool]$badezimmer)"

if ($Ausfuehren) {
  if (-not $bad) { throw 'Bereich Bad fehlt' }
  foreach ($d in $moveDevices) { [void](Invoke-Ha @{ type = 'config/device_registry/update'; device_id = $d.id; area_id = $bad.area_id }) }
  foreach ($e in $hide) { [void](Invoke-Ha @{ type = 'config/entity_registry/update'; entity_id = $e.entity_id; hidden_by = 'user' }) }
  $left = (Invoke-Ha @{ type = 'config/device_registry/list' }) | Where-Object { $_.area_id -eq $badezimmer.area_id }
  $leftEnt = (Invoke-Ha @{ type = 'config/entity_registry/list' }) | Where-Object { $_.area_id -eq $badezimmer.area_id }
  if ($badezimmer -and -not $left -and -not $leftEnt) { [void](Invoke-Ha @{ type = 'config/area_registry/delete'; area_id = $badezimmer.area_id }); 'Bereich Badezimmer geloescht.' }
  elseif ($badezimmer) { 'Bereich Badezimmer NICHT geloescht, es haengen noch Eintraege daran.' }
  'FERTIG'
}
$ws.Dispose()
