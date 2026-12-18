$ErrorActionPreference='Stop'
$py='F:\Wuxia\neues-spiel-konzepte\audio\stimmen-lokal\.venv\Scripts\python.exe'
$mos='..\runde2\.venv-m\Scripts\python.exe'
$whisper='F:\EZ Tech & Solutions\virtueller-prototyp\voice\.venv\Scripts\python.exe'
foreach ($key in ('TMP TEMP HOME USERPROFILE APPDATA LOCALAPPDATA XDG_CACHE_HOME HF_HOME UV_CACHE_DIR HF_HUB_CACHE HUGGINGFACE_HUB_CACHE TRANSFORMERS_CACHE MODELSCOPE_CACHE NUMBA_CACHE_DIR TORCH_HOME MPLCONFIGDIR MIOPEN_USER_DB_PATH MIOPEN_CUSTOM_CACHE_DIR TORCHINDUCTOR_CACHE_DIR TRITON_CACHE_DIR HIP_CACHE_DIR PIP_CACHE_DIR PYTHONPYCACHEPREFIX UTMOSV2_CHACHE UTMOSV2_CACHE CUDA_CACHE_PATH DOTNET_CLI_HOME' -split ' ')) {
    [Environment]::SetEnvironmentVariable($key,(New-Item -ItemType Directory -Force ".laufzeit\$key").FullName,'Process')
}
foreach ($key in 'HF_TOKEN','HF_TOKEN_PATH','HUGGING_FACE_HUB_TOKEN','onnx_path') {
    [Environment]::SetEnvironmentVariable($key,$null,'Process')
}
$env:HF_HUB_OFFLINE=$env:TRANSFORMERS_OFFLINE=$env:HF_HUB_DISABLE_TELEMETRY=$env:HF_HUB_DISABLE_IMPLICIT_TOKEN='1'
$env:VSCMD_SKIP_SENDTELEMETRY=$env:DOTNET_CLI_TELEMETRY_OPTOUT=$env:DO_NOT_TRACK=$env:PYTHONDONTWRITEBYTECODE='1'
$env:TOKENIZERS_PARALLELISM='false'
$env:MIOPEN_FIND_MODE='FAST'
$env:GIT_CEILING_DIRECTORIES=$PWD.Path
