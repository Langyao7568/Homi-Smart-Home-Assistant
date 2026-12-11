# Startet Codex interaktiv fuer Phase 2c. Schreibschutz ist nur waehrend dieses Laufs aus.
$cfg = Join-Path $env:USERPROFILE '.codex\config.toml'
$utf8 = New-Object Text.UTF8Encoding $false
function Set-ReadOnly([string]$value) {
  $c = [IO.File]::ReadAllText($cfg)
  [IO.File]::WriteAllText($cfg, ($c -replace 'READ_ONLY_MODE = "(true|false)"', "READ_ONLY_MODE = `"$value`""), $utf8)
}
$env:HA_TOKEN = [Environment]::GetEnvironmentVariable('HA_TOKEN', 'User')
Set-Location 'F:\EZ Tech & Solutions\homi'
Set-ReadOnly 'false'
try {
  codex (Get-Content -Raw -Encoding utf8 '.\auftrag-phase2c.md')
} finally {
  Set-ReadOnly 'true'
  Write-Host 'Schreibschutz ist wieder an.'
}
