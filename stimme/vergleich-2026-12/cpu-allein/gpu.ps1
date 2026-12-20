# Nur lokale Leistungsdaten, ohne Prozess- oder Gerätekennungen speichern.
$ErrorActionPreference = 'Stop'
$start = Get-Date
$proben = @()
$ende = Join-Path $env:MESS_ORDNER 'stop'
do {
    $satz = Get-Counter '\GPU Engine(*)\Utilization Percentage' -MaxSamples 2 -ErrorAction SilentlyContinue
    $werte = @($satz[-1].CounterSamples | Where-Object { $_.Status -in 0,1 })
    if ($werte.Count -eq 0) { throw 'Keine gueltigen GPU-Zaehler' }
    $dienst = @($werte | Where-Object { $_.InstanceName -like "pid_$($env:MESS_PID)_*" })
    $proben += [ordered]@{
        sekunden = ($satz[-1].Timestamp - $start).TotalSeconds
        zaehler = $werte.Count
        system_max_prozent = ($werte | Measure-Object CookedValue -Maximum).Maximum
        dienst_zaehler = $dienst.Count
        dienst_max_prozent = ($dienst | Measure-Object CookedValue -Maximum).Maximum
    }
} until ((Test-Path -LiteralPath $ende) -or ((Get-Date) - $start).TotalSeconds -gt 180)
ConvertTo-Json -InputObject $proben | Set-Content -LiteralPath (Join-Path $env:MESS_ORDNER 'gpu.json') -Encoding UTF8
