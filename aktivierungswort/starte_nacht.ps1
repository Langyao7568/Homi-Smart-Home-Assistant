#requires -Version 5.1
[CmdletBinding()]
param(
    [string] $Out = 'C:\Homi\aktivierungswort\daten',
    [string] $Python = 'C:\Homi\stimme\.venv\Scripts\python.exe',
    [int] $AnzahlStimmen,
    [int] $ProStimme,
    [int] $Negative,
    [long] $Seed,
    [switch] $Kurztest,
    [string] $ModelDesign,
    [string] $ModelBase,
    [string] $Ref
)

$generator = Join-Path $PSScriptRoot 'erzeuge_proben.py'
foreach ($benoetigterPfad in @($Python, $generator)) {
    if (-not (Test-Path -LiteralPath $benoetigterPfad -PathType Leaf)) {
        throw "Datei fehlt: $benoetigterPfad"
    }
}
$Python = (Resolve-Path -LiteralPath $Python -ErrorAction Stop).ProviderPath
$ziel = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Out)
[System.IO.Directory]::CreateDirectory($ziel) | Out-Null
$startLog = Join-Path $ziel 'start-nacht.log'

$pythonArgumente = @('-B', '-u', $generator, '--out', $ziel)
$optionen = [ordered]@{
    AnzahlStimmen = '--anzahl-stimmen'
    ProStimme = '--pro-stimme'
    Negative = '--negative'
    Seed = '--seed'
    ModelDesign = '--model-design'
    ModelBase = '--model-base'
    Ref = '--ref'
}
foreach ($option in $optionen.GetEnumerator()) {
    if ($PSBoundParameters.ContainsKey($option.Key)) {
        $pythonArgumente += @($option.Value, [string] $PSBoundParameters[$option.Key])
    }
}
if ($Kurztest) {
    $pythonArgumente += '--kurztest'
}

Write-Host "Konsolenausgabe: $startLog"
Add-Content -LiteralPath $startLog -Encoding UTF8 -Value "[$(Get-Date -Format o)] Starte Probenerzeugung." -ErrorAction Stop

$bisherigeKodierung = [Console]::OutputEncoding
$bisherigePythonKodierung = $env:PYTHONIOENCODING
$bisherigeFehlerbehandlung = $ErrorActionPreference
try {
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    $env:PYTHONIOENCODING = 'utf-8'
    # Windows PowerShell behandelt umgeleitetes natives stderr als Fehlerstrom.
    $ErrorActionPreference = 'Continue'
    & $Python @pythonArgumente 2>&1 | ForEach-Object { [string] $_ } |
        Out-File -LiteralPath $startLog -Encoding UTF8 -Append -ErrorAction Stop
    $exitCode = $LASTEXITCODE
}
finally {
    $ErrorActionPreference = $bisherigeFehlerbehandlung
    $env:PYTHONIOENCODING = $bisherigePythonKodierung
    [Console]::OutputEncoding = $bisherigeKodierung
}
Add-Content -LiteralPath $startLog -Encoding UTF8 -Value "[$(Get-Date -Format o)] Python beendet (Exitcode $exitCode)." -ErrorAction Stop
exit $exitCode
