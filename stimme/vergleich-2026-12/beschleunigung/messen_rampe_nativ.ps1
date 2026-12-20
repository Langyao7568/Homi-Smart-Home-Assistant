# Nur fuer den freigegebenen Zeitlauf. Vorhandene Reihen bleiben erhalten.
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    . ([scriptblock]::Create((Get-Content -LiteralPath ../runde3/lokal.ps1 -Raw -Encoding UTF8)))
    $env:PYTHONUTF8 = '1'
    $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = '1'
    # messen.py ruft ruhe.warten vor jeder noch fehlenden Reihe auf.
    & $py -B -u messen.py --rampe-nativ
    if ($LASTEXITCODE -ne 0) { throw "Messung abgebrochen ($LASTEXITCODE)" }
    & $py -B -u auswerten.py --wav --rampe-nativ
    if ($LASTEXITCODE -ne 0) { throw "Auswertung abgebrochen ($LASTEXITCODE)" }
    Import-Csv -LiteralPath ergebnisse-rampe-nativ.tsv -Delimiter "`t" |
        Where-Object { $_.gruppe -eq 'gesamt' } |
        Format-Table engine, threads, modus, ton_p90_ms, rtf, unterlaeufe, ton_und_puffer_ok
}
finally {
    Pop-Location
}
