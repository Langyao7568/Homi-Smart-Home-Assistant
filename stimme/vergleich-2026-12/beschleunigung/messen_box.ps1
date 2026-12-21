# Box-Reihe (8-Kern-Mini-PC) nur nach Freigabe. Vorhandene Reihen bleiben erhalten.
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    . ([scriptblock]::Create((Get-Content -LiteralPath ../runde3/lokal.ps1 -Raw -Encoding UTF8)))
    $env:PYTHONUTF8 = '1'
    $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = '1'
    # messen.py ruft ruhe.warten vor jeder noch fehlenden Reihe auf.
    & $py -B -u messen.py --box
    if ($LASTEXITCODE -ne 0) { throw "Messung abgebrochen ($LASTEXITCODE)" }
    & $py -B -u auswerten.py --wav --box
    if ($LASTEXITCODE -ne 0) { throw "Auswertung abgebrochen ($LASTEXITCODE)" }
    # Whisper findet sein Modell nur im echten Benutzerprofil (lokal.ps1 lenkt es um).
    $env:USERPROFILE = [Environment]::GetFolderPath('UserProfile')
    & $py -B -u qualitaet.py --box --python $whisper
    if ($LASTEXITCODE -ne 0) { throw "Klangpruefung abgebrochen ($LASTEXITCODE)" }
    Import-Csv -LiteralPath ergebnisse-box.tsv -Delimiter "`t" |
        Where-Object { $_.gruppe -eq 'gesamt' } |
        Format-Table engine, threads, modus, ton_p90_ms, bis_1s_lueckenlos, rtf, unterlaeufe, ws_max_mib
    Import-Csv -LiteralPath klang-box.tsv -Delimiter "`t" | Format-Table
}
finally {
    Pop-Location
}
