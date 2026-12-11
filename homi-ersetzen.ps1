param([switch]$Ausfuehren)
# Ersetzt das Dashboard 'dashboard-homi' durch den Raum-Orbit (ha-config\dashboard-homi-neu.json).
# Sichert vorher die alte Konfiguration, legt den Helfer input_select.homi_modus an und entfernt das Test-Dashboard.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'werkzeuge\lokal.ps1')
$root = $PSScriptRoot
$neu = Read-HomiVorlagenJson (Join-Path $root 'ha-config\dashboard-homi-neu.json') -Aufloesen
$token = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User')
$ws = New-Object System.Net.WebSockets.ClientWebSocket
$ct = [Threading.CancellationToken]::None
$ws.ConnectAsync((Get-HomiHaWebSocketUrl), $ct).Wait()
$script:id = 0
function Get-WsMsg { $b = New-Object byte[] 8388608; $sb = New-Object Text.StringBuilder; do { $r = $ws.ReceiveAsync([ArraySegment[byte]]$b, $ct).Result; [void]$sb.Append([Text.Encoding]::UTF8.GetString($b, 0, $r.Count)) } while (-not $r.EndOfMessage); $sb.ToString() | ConvertFrom-Json }
function Send-WsMsg($o) { $x = [Text.Encoding]::UTF8.GetBytes(($o | ConvertTo-Json -Depth 80 -Compress)); $ws.SendAsync([ArraySegment[byte]]$x, 'Text', $true, $ct).Wait() }
function Invoke-Ha($o) { $script:id++; $o['id'] = $script:id; Send-WsMsg $o; do { $m = Get-WsMsg } while ($m.id -ne $script:id); if (-not $m.success) { throw "Fehler bei $($o.type): $($m.error.message)" }; $m.result }
[void](Get-WsMsg); Send-WsMsg @{ type = 'auth'; access_token = $token }; if ((Get-WsMsg).type -ne 'auth_ok') { throw 'Anmeldung fehlgeschlagen' }

$selects = Invoke-Ha @{ type = 'input_select/list' }
$helfer = $selects | Where-Object { $_.id -eq 'homi_modus' -or $_.name -eq 'Homi Modus' }
$dashs = Invoke-Ha @{ type = 'lovelace/dashboards/list' }
$test = $dashs | Where-Object { $_.url_path -eq 'dashboard-homi-orbit' }
$alt = Invoke-Ha @{ type = 'lovelace/config'; url_path = 'dashboard-homi' }
"Helfer 'Homi Modus' vorhanden: $([bool]$helfer) | Test-Dashboard vorhanden: $([bool]$test)"
"Altes Homi: $(@($alt.views).Count) Ansicht(en) -> Neu: $(@($neu.views).Count) Ansichten"

if ($Ausfuehren) {
  $backup = Join-Path $root ('ha-config\backup-dashboard-homi-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.json')
  [IO.File]::WriteAllText($backup, ($alt | ConvertTo-Json -Depth 80 -Compress), (New-Object Text.UTF8Encoding $false))
  "Sicherung: $backup"
  if (-not $helfer) { [void](Invoke-Ha @{ type = 'input_select/create'; name = 'Homi Modus'; options = @('Auto', 'Tag', 'Nacht'); initial = 'Auto'; icon = 'mdi:theme-light-dark' }); 'Helfer angelegt.' }
  [void](Invoke-Ha @{ type = 'lovelace/config/save'; url_path = 'dashboard-homi'; config = $neu }); 'Homi ersetzt.'
  if ($test) { [void](Invoke-Ha @{ type = 'lovelace/dashboards/delete'; dashboard_id = $test.id }); 'Test-Dashboard entfernt.' }
  'FERTIG'
}
$ws.Dispose()
