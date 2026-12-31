# Start the model server in this terminal. Stop it with Ctrl+C. Downloads nothing.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$config = @{}
foreach ($line in Get-Content "$PSScriptRoot\server.config") {
    if ($line -match '^([A-Z0-9_]+)=(.+)$') { $config[$Matches[1]] = $Matches[2].Trim() }
}

function Get-FullPath($path) {
    if ([IO.Path]::IsPathRooted($path)) { $path } else { Join-Path $PSScriptRoot $path }
}

$runtime = Join-Path (Get-FullPath $config.RUNTIME_DIR) "$($config.LLAMA_VERSION)-$($config.LLAMA_WINDOWS_BUILD)"
$modelDir = Join-Path (Get-FullPath $config.MODELS_DIR) "$($config.MODEL_REPO)/$($config.MODEL_REVISION)"
$server = Join-Path $runtime 'llama-server.exe'
$model = Join-Path $modelDir $config.MODEL_FILE
$mmproj = Join-Path $modelDir $config.MMPROJ_FILE

foreach ($file in $server, $model, $mmproj) {
    if (-not (Test-Path $file)) { throw "$file not found. Run setup.ps1 first." }
}

if (Get-NetTCPConnection -State Listen -LocalPort $config.PORT -ErrorAction SilentlyContinue) {
    throw "Port $($config.PORT) is already in use. Is the server already running?"
}

& $server `
    --model $model `
    --mmproj $mmproj `
    --host $config.HOST `
    --port $config.PORT `
    --n-gpu-layers $config.GPU_LAYERS `
    --parallel $config.PARALLEL `
    --ctx-size $config.CONTEXT_SIZE `
    --reasoning $config.REASONING
exit $LASTEXITCODE
