# Gemeinsame Hilfen für HA-WebSocket-Aufrufe (Token nur aus User-Env HA_TOKEN, wird nie ausgegeben)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'werkzeuge\lokal.ps1')
$script:token = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User')
$script:ws = New-Object System.Net.WebSockets.ClientWebSocket
$script:ct = [Threading.CancellationToken]::None
$script:ws.ConnectAsync((Get-HomiHaWebSocketUrl), $script:ct).Wait()
$script:id = 0
function Get-WsMsg { $b = New-Object byte[] 33554432; $sb = New-Object Text.StringBuilder; do { $r = $script:ws.ReceiveAsync([ArraySegment[byte]]$b, $script:ct).Result; [void]$sb.Append([Text.Encoding]::UTF8.GetString($b, 0, $r.Count)) } while (-not $r.EndOfMessage); $sb.ToString() | ConvertFrom-Json }
function Send-WsMsg($o) { $x = [Text.Encoding]::UTF8.GetBytes(($o | ConvertTo-Json -Depth 40 -Compress)); $script:ws.SendAsync([ArraySegment[byte]]$x, 'Text', $true, $script:ct).Wait() }
function Invoke-Ha($o, [switch]$Soft) { $script:id++; $o['id'] = $script:id; Send-WsMsg $o; do { $m = Get-WsMsg } while ($m.id -ne $script:id); if (-not $m.success -and -not $Soft) { throw "Fehler bei $($o.type) $($o.endpoint): $($m.error.message)" }; if ($Soft) { return $m }; $m.result }
function Invoke-Sup($endpoint, $method = 'get', $data = $null, $timeout = 600) { $o = @{ type = 'supervisor/api'; endpoint = $endpoint; method = $method; timeout = $timeout }; if ($data) { $o.data = $data }; Invoke-Ha $o }
[void](Get-WsMsg); Send-WsMsg @{ type = 'auth'; access_token = $script:token }; if ((Get-WsMsg).type -ne 'auth_ok') { throw 'Anmeldung fehlgeschlagen' }
