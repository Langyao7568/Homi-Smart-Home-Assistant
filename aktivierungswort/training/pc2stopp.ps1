schtasks /End /TN "Homi Weckwort Nachtraining" 2>&1 | Out-String
schtasks /Change /TN "Homi Weckwort Nachtraining" /DISABLE 2>&1 | Out-String
foreach ($n in 'Homi Weckwort Nachtraining','Homi Weckwort Training') { schtasks /Query /TN $n /FO LIST 2>&1 | Select-String 'Status|Aufgabenname|TaskName' | Out-String }
$os = Get-CimInstance Win32_OperatingSystem
"RAM frei: {0:N1} von {1:N1} GB" -f ($os.FreePhysicalMemory/1MB), ($os.TotalVisibleMemorySize/1MB)
Get-Process vmmem* -ErrorAction SilentlyContinue | ForEach-Object { "{0}: {1:N1} GB" -f $_.Name, ($_.WS/1GB) }
