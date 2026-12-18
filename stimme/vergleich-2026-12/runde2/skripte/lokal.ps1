$py='F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv\Scripts\python.exe'
$env:TMP=$env:TEMP=(New-Item -ItemType Directory -Force .laufzeit\tmp).FullName
foreach ($key in 'HF_HOME','UV_CACHE_DIR','PIP_CACHE_DIR','XDG_CACHE_HOME','UV_PYTHON_INSTALL_DIR','UV_TOOL_DIR','TORCH_HOME','NUMBA_CACHE_DIR','PYTHONPYCACHEPREFIX','MPLCONFIGDIR','HF_HUB_CACHE','LOCALAPPDATA','APPDATA','HOME','USERPROFILE') { [Environment]::SetEnvironmentVariable($key,(New-Item -ItemType Directory -Force ".laufzeit\$key").FullName,'Process') }
$env:UV_PYTHON_DOWNLOADS='never'; $env:UV_NO_CONFIG='1'; $env:PYTHONDONTWRITEBYTECODE='1'; $env:HF_HUB_DISABLE_TELEMETRY='1'
$env:VSCMD_SKIP_SENDTELEMETRY='1'
$env:DOTNET_CLI_HOME=$env:TEMP
$env:DOTNET_CLI_TELEMETRY_OPTOUT='1'
$env:UV_NO_PROGRESS='1'
