param([switch]$Ausfuehren)
# Legt das Test-Dashboard 'dashboard-homi-orbit' an (falls noch nicht da), registriert die Schriften
# und speichert die Konfiguration aus ha-config\lokal\dashboard-homi-orbit.json. Ohne -Ausfuehren nur Vorschau.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'werkzeuge\lokal.ps1')
$root = $PSScriptRoot
$json = Join-Path $root 'ha-config\lokal\dashboard-homi-orbit.json'
if (-not (Test-Path -LiteralPath $json -PathType Leaf)) {
  throw 'Lokale Orbit-Datei fehlt. Bitte erst Generator laufen lassen: python ha-config/gen_homi_orbit.py'
}
$neu = Read-HomiVorlagenJson $json
$font = 'https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap'

$token = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User')
$ws = New-Object System.Net.WebSockets.ClientWebSocket
$ct = [Threading.CancellationToken]::None
$ws.ConnectAsync((Get-HomiHaWebSocketUrl), $ct).Wait()
$script:id = 0
function Get-WsMsg { $b = New-Object byte[] 8388608; $sb = New-Object Text.StringBuilder; do { $r = $ws.ReceiveAsync([ArraySegment[byte]]$b, $ct).Result; [void]$sb.Append([Text.Encoding]::UTF8.GetString($b, 0, $r.Count)) } while (-not $r.EndOfMessage); $sb.ToString() | ConvertFrom-Json }
function Send-WsMsg($o) { $x = [Text.Encoding]::UTF8.GetBytes(($o | ConvertTo-Json -Depth 80 -Compress)); $ws.SendAsync([ArraySegment[byte]]$x, 'Text', $true, $ct).Wait() }
function Invoke-Ha($o) { $script:id++; $o['id'] = $script:id; Send-WsMsg $o; do { $m = Get-WsMsg } while ($m.id -ne $script:id); if (-not $m.success) { throw "Fehler bei $($o.type): $($m.error.message)" }; $m.result }
[void](Get-WsMsg); Send-WsMsg @{ type = 'auth'; access_token = $token }; if ((Get-WsMsg).type -ne 'auth_ok') { throw 'Anmeldung fehlgeschlagen' }

$dash = (Invoke-Ha @{ type = 'lovelace/dashboards/list' }) | Where-Object { $_.url_path -eq 'dashboard-homi-orbit' }
$res = (Invoke-Ha @{ type = 'lovelace/resources' }) | Where-Object { $_.url -eq $font }
"Dashboard 'Homi Orbit' vorhanden: $([bool]$dash) | Schrift-Ressource vorhanden: $([bool]$res)"
"Ansichten: $(@($neu.views).Count) ($((@($neu.views) | ForEach-Object { $_.title }) -join ', '))"
"Bestehendes Dashboard 'Homi' (dashboard-homi) wird NICHT veraendert."

if ($Ausfuehren) {
  if (-not $dash) { [void](Invoke-Ha @{ type = 'lovelace/dashboards/create'; url_path = 'dashboard-homi-orbit'; title = 'Homi Orbit'; icon = 'mdi:orbit'; show_in_sidebar = $true; require_admin = $false; mode = 'storage' }); 'Dashboard angelegt.' }
  if (-not $res) { [void](Invoke-Ha @{ type = 'lovelace/resources/create'; res_type = 'css'; url = $font }); 'Schrift-Ressource angelegt.' }
  [void](Invoke-Ha @{ type = 'lovelace/config/save'; url_path = 'dashboard-homi-orbit'; config = $neu })
  'GESPEICHERT'
}
$ws.Dispose()
