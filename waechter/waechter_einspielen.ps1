$ErrorActionPreference = 'Stop'
$w = 'C:\Homi\waechter'
$werkzeuge = Join-Path (Split-Path -Parent $w) 'werkzeuge'
$lokal = Join-Path $werkzeuge 'lokal.ps1'
if (-not (Test-Path -LiteralPath $lokal -PathType Leaf) -or
    -not (Test-Path -LiteralPath (Join-Path $werkzeuge 'lokal.py') -PathType Leaf)) {
    throw 'Die Einstellungshelfer fehlen. Lege werkzeuge neben waechter ab. Siehe homi.lokal.beispiel.json.'
}
. $lokal
$pc2Host = Get-HomiLokal 'PC2_HOST'
[void](Get-HomiLokal 'HA_URL')
$s = 'vor-einschlaf'
if (-not (Test-Path "$w\waechter.$s.py")) { Copy-Item "$w\waechter.py" "$w\waechter.$s.py" }
if (-not (Test-Path "$w\test_waechter.$s.py")) { Copy-Item "$w\test_waechter.py" "$w\test_waechter.$s.py" }
Copy-Item "$HOME\waechter_neu.py" "$w\waechter.py" -Force
Copy-Item "$HOME\test_waechter_neu.py" "$w\test_waechter.py" -Force
Push-Location $w
$py = (Get-Command python -CommandType Application | Select-Object -First 1).Source
$ErrorActionPreference = 'Continue'; $out = & cmd /c "`"$py`" -B -m unittest test_waechter 2>&1" | Out-String; $ErrorActionPreference = 'Stop'
Pop-Location
if ($out -notmatch '(?m)^OK') {
  Copy-Item "$w\waechter.$s.py" "$w\waechter.py" -Force
  Copy-Item "$w\test_waechter.$s.py" "$w\test_waechter.py" -Force
  "TESTS ROT, alter Stand zurueck:"; $out; exit 1
}
($out -split "`n" | Select-String 'Ran |^OK').Line
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'waechter\.py' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force; "gestoppt $($_.ProcessId)" }
Stop-ScheduledTask -TaskName 'Homi Waechter' -ErrorAction SilentlyContinue
Start-Sleep 2
Start-ScheduledTask -TaskName 'Homi Waechter'
Start-Sleep 5
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'waechter\.py' } | ForEach-Object { "laeuft $($_.ProcessId)" }
(Invoke-WebRequest -UseBasicParsing "http://${pc2Host}:11434/api/tags" -TimeoutSec 10).StatusCode

