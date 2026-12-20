# Erst nach dem Training starten. Die Last laeuft ausschliesslich in messen.py.
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    . ([scriptblock]::Create((Get-Content -LiteralPath ../runde3/lokal.ps1 -Raw -Encoding UTF8)))
    $env:PYTHONUTF8 = '1'
    $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = '1'
    # messen.py ruft ruhe.warten vor jedem einzelnen Versuch auf.
    & $py -B -u messen.py --alle
    if ($LASTEXITCODE -ne 0) { throw "Messung abgebrochen ($LASTEXITCODE)" }
    & $py -B -u auswerten.py --wav --alle
    if ($LASTEXITCODE -ne 0) { throw "Auswertung abgebrochen ($LASTEXITCODE)" }
    & $py -B -u qualitaet.py --python $whisper
    if ($LASTEXITCODE -ne 0) { throw "Qualitaetspruefung abgebrochen ($LASTEXITCODE)" }
    Import-Csv -LiteralPath ergebnisse.tsv -Delimiter "`t" |
        Where-Object { $_.gruppe -eq 'gesamt' -and $_.modus -eq 'last' -and
                       $_.threads -eq '4' -and $_.sichtung -eq '0' } |
        Format-Table engine, ton_p90_ms, rtf, unterlaeufe, ton_und_puffer_ok
}
finally {
    Pop-Location
}
