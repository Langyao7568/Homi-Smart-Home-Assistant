# Schickt Saetze als Text durch die Assist-Pipeline "Homi" (wie nach der Spracherkennung) und vergleicht den HA-Zustand davor/danach.
param([string[]]$Saetze, [string]$Aus = '', [switch]$Gespraech, [string]$Pipeline = '01m969v8ccaxx312wer8k4h08j')
[Console]::OutputEncoding = [Text.Encoding]::UTF8
. 'F:\EZ Tech & Solutions\homi\ha-tools.ps1'
. "$PSScriptRoot\ha.ps1"
$pipeline = $Pipeline
$conv = $null
$rows = @()
foreach ($s in $Saetze) {
    $vor = HaSnap
    $script:id++; $myid = $script:id
    $msg = @{ id = $myid; type = 'assist_pipeline/run'; start_stage = 'intent'; end_stage = 'intent'; input = @{ text = $s }; pipeline = $pipeline }
    if ($Gespraech -and $conv) { $msg.conversation_id = $conv }
    $sw = [Diagnostics.Stopwatch]::StartNew()
    Send-WsMsg $msg
    $antwort = ''; $typ = ''; $lokal = ''; $tools = @(); $fehler = ''; $ziele = ''
    while ($true) {
        $m = Get-WsMsg
        if ($m.id -ne $myid) { continue }
        if ($m.type -eq 'result') { if (-not $m.success) { $fehler = $m.error.message; break }; continue }
        $e = $m.event
        if ($e.type -eq 'intent-progress' -and $e.data.chat_log_delta.tool_calls) { foreach ($tc in $e.data.chat_log_delta.tool_calls) { $tools += "$($tc.tool_name)($(($tc.tool_args | ConvertTo-Json -Compress -Depth 6)))" } }
        if ($e.type -eq 'intent-end') {
            $o = $e.data.intent_output; $conv = $o.conversation_id
            $antwort = $o.response.speech.plain.speech; $typ = $o.response.response_type
            $lokal = $e.data.processed_locally
            $ziele = (($o.response.data.success | ForEach-Object { $_.id }) -join ',')
            if ($o.response.data.code) { $typ += "/$($o.response.data.code)" }
        }
        if ($e.type -eq 'error') { $fehler = "$($e.data.code): $($e.data.message)" }
        if ($e.type -eq 'run-end') { break }
    }
    $sw.Stop()
    Start-Sleep -Milliseconds 1500
    $nach = HaSnap
    $diff = HaDiff $vor $nach
    $row = [ordered]@{ satz = $s; antwort = $antwort; typ = $typ; lokal = $lokal; tools = ($tools -join ' ; '); ziele = $ziele; fehler = $fehler; sek = [math]::Round($sw.Elapsed.TotalSeconds, 1); geaendert = ($diff -join ' ; ') }
    $rows += [pscustomobject]$row
    "> $s"
    "  Antwort: $antwort"
    "  typ=$typ lokal=$lokal sek=$($row.sek) tools=$($row.tools) ziele=$ziele fehler=$fehler"
    "  geaendert: $(if ($diff) { $diff -join ' ; ' } else { '-' })"
}
if ($Aus) { $rows | ConvertTo-Json -Depth 5 | Out-File -Encoding utf8 $Aus }

