New-Item -ItemType Directory -Force C:\Homi\wsl-export | Out-Null
wsl --export Ubuntu-24.04 C:\Homi\wsl-export\ubuntu-homi.tar
"export exit $LASTEXITCODE"
"Groesse GB: {0:N1}" -f ((Get-Item C:\Homi\wsl-export\ubuntu-homi.tar).Length/1GB)
wsl --shutdown
Start-Sleep 10
$os = Get-CimInstance Win32_OperatingSystem
"RAM frei: {0:N1} von {1:N1} GB" -f ($os.FreePhysicalMemory/1MB), ($os.TotalVisibleMemorySize/1MB)
