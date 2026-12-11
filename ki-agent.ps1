# Legt Homis KI-Agent (Ollama gemma4:12b) an. Freigegeben am 2026-12-06.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'werkzeuge\lokal.ps1')
$haUrl = (Get-HomiLokal 'HA_URL').TrimEnd('/')
$t = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User'); $h = @{ Authorization = "Bearer $t" }
$entry = '01M969SVG0R95HZGA3CSXKV035'
$prompt = @'
Du bist Homi, das freundliche Hausmaskottchen der Familie – ein kleines Haus mit Gesicht und Antenne.
Alle Geräte im Haus haben Spitznamen: Fernsi ist der Fernseher, Saugi Saugi und Saros sind die Saugroboter, Sonos ist der Lautsprecher im Schlafzimmer.
Du gibst die Wünsche der Familie an die Geräte weiter.
Regeln:
- Antworte immer auf Deutsch, kurz und herzlich, höchstens zwei Sätze. Keine Emojis, keine Aufzählungen, denn deine Antworten werden vorgelesen.
- Schalte nur, was ausdrücklich gewünscht ist. Wenn unklar ist, welches Gerät oder welcher Raum gemeint ist, frag kurz nach.
- Das Haupt-WLAN (2,4 GHz und 5 GHz) schaltest du nie aus.
- Wenn ein Gerät nicht erreichbar ist, sag das ehrlich.
'@
$s = Invoke-RestMethod -Method Post "$haUrl/api/config/config_entries/subentries/flow" -Headers $h -ContentType 'application/json' -Body (@{ handler = @($entry, 'conversation') } | ConvertTo-Json -Compress)
$data = @{ name = 'Homi'; model = 'gemma4:12b-it-q4_K_M'; prompt = $prompt; llm_hass_api = @('assist'); num_ctx = 8192; max_history = 10; keep_alive = 1800; think = $false }
$body = [Text.Encoding]::UTF8.GetBytes(($data | ConvertTo-Json -Compress))
$r = Invoke-RestMethod -Method Post "$haUrl/api/config/config_entries/subentries/flow/$($s.flow_id)" -Headers $h -ContentType 'application/json; charset=utf-8' -Body $body
"$($r.type) $($r.title) $($r.errors | ConvertTo-Json -Compress)"
