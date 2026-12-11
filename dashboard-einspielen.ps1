param([switch]$Ausfuehren)
# Spielt ha-config\dashboard-homi.yaml in das HA-Dashboard 'dashboard-homi' ein.
# Ohne -Ausfuehren nur Vorschau. Vor dem Speichern wird die aktuelle Konfiguration gesichert.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'werkzeuge\lokal.ps1')
$root = $PSScriptRoot
$yaml = Join-Path $root 'ha-config\dashboard-homi.yaml'
$json = [IO.Path]::GetTempFileName()
try {
  uv run --quiet --with pyyaml python -c "import sys,json,yaml; json.dump(yaml.safe_load(open(sys.argv[1],encoding='utf-8')), open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False)" $yaml $json
  if ($LASTEXITCODE -ne 0) { throw 'YAML konnte nicht gelesen werden' }
  $neu = Read-HomiVorlagenJson $json -Aufloesen
} finally {
  [IO.File]::Delete($json)
}

$token = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User')
$ws = New-Object System.Net.WebSockets.ClientWebSocket
$ct = [Threading.CancellationToken]::None
$ws.ConnectAsync((Get-HomiHaWebSocketUrl), $ct).Wait()
function Get-WsMsg { $b = New-Object byte[] 4194304; $sb = New-Object Text.StringBuilder; do { $r = $ws.ReceiveAsync([ArraySegment[byte]]$b, $ct).Result; [void]$sb.Append([Text.Encoding]::UTF8.GetString($b, 0, $r.Count)) } while (-not $r.EndOfMessage); $sb.ToString() | ConvertFrom-Json }
function Send-WsMsg($o) { $x = [Text.Encoding]::UTF8.GetBytes(($o | ConvertTo-Json -Depth 60 -Compress)); $ws.SendAsync([ArraySegment[byte]]$x, 'Text', $true, $ct).Wait() }
[void](Get-WsMsg); Send-WsMsg @{ type = 'auth'; access_token = $token }; if ((Get-WsMsg).type -ne 'auth_ok') { throw 'Anmeldung fehlgeschlagen' }

Send-WsMsg @{ id = 1; type = 'lovelace/config'; url_path = 'dashboard-homi' }; $alt = Get-WsMsg
if (-not $alt.success) { throw "Aktuelle Konfiguration nicht lesbar: $($alt.error.message)" }
$altJson = $alt.result | ConvertTo-Json -Depth 60 -Compress
$neuJson = $neu | ConvertTo-Json -Depth 60 -Compress
"Aktuell: $($altJson.Length) Zeichen | Neu: $($neuJson.Length) Zeichen | Templates: $(@($neu.button_card_templates.PSObject.Properties).Count) | Views: $(@($neu.views).Count)"

if ($Ausfuehren) {
  $backup = Join-Path $root ("ha-config\backup-dashboard-homi-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.json')
  [IO.File]::WriteAllText($backup, $altJson, (New-Object Text.UTF8Encoding $false))
  "Sicherung: $backup"
  Send-WsMsg @{ id = 2; type = 'lovelace/config/save'; url_path = 'dashboard-homi'; config = $neu }; $m = Get-WsMsg
  if (-not $m.success) { throw "Speichern fehlgeschlagen: $($m.error.message)" }
  'GESPEICHERT'
}
$ws.Dispose()
