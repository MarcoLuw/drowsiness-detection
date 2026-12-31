# Download llama.cpp and the model. Safe to run again: finished parts are skipped.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$config = @{}
foreach ($line in Get-Content "$PSScriptRoot\server.config") {
    if ($line -match '^([A-Z0-9_]+)=(.+)$') { $config[$Matches[1]] = $Matches[2].Trim() }
}

function Get-FullPath($path) {
    if ([IO.Path]::IsPathRooted($path)) { $path } else { Join-Path $PSScriptRoot $path }
}

$downloads = Get-FullPath $config.DOWNLOAD_DIR
$runtime = Join-Path (Get-FullPath $config.RUNTIME_DIR) "$($config.LLAMA_VERSION)-$($config.LLAMA_WINDOWS_BUILD)"
$modelDir = Join-Path (Get-FullPath $config.MODELS_DIR) "$($config.MODEL_REPO)/$($config.MODEL_REVISION)"

function Save-Url($url, $file, $options = @()) {
    & curl.exe --fail --location --retry $config.DOWNLOAD_RETRIES --output $file @options $url
    if ($LASTEXITCODE -ne 0) { throw "Download failed: $url" }
}

function Install-Runtime {
    if (Test-Path $runtime) { Write-Host 'llama.cpp: already there'; return }

    # Unpack to a temporary folder, so that $runtime only exists when complete
    $unpacked = "$runtime.tmp"
    if (Test-Path $unpacked) { Remove-Item -Recurse -Force $unpacked }
    New-Item -ItemType Directory -Force $downloads, $unpacked | Out-Null

    $name = "llama-$($config.LLAMA_VERSION)-bin-$($config.LLAMA_WINDOWS_BUILD).zip"
    $archive = Join-Path $downloads $name
    Write-Host "llama.cpp: downloading $name"
    Save-Url "$($config.LLAMA_RELEASE_URL)/$($config.LLAMA_VERSION)/$name" $archive
    Expand-Archive $archive $unpacked
    Remove-Item $archive

    # Start it once, to find a missing file or system library now and not in run.ps1
    & "$unpacked\llama-server.exe" --version
    if ($LASTEXITCODE -ne 0) { throw 'llama-server.exe does not start on this computer' }

    Move-Item $unpacked $runtime
    Write-Host 'llama.cpp: ready'
}

function Test-Sha256($file, $sha256) {
    (Test-Path $file) -and ((Get-FileHash $file -Algorithm SHA256).Hash -eq $sha256)
}

function Install-ModelFile($name, $sha256) {
    $target = Join-Path $modelDir $name
    if (Test-Path $target) { Write-Host "${name}: already there"; return }

    # Download to a .part file, so that $target only exists when checked
    $part = "$target.part"
    New-Item -ItemType Directory -Force $modelDir | Out-Null
    if (-not (Test-Sha256 $part $sha256)) {
        Write-Host "${name}: downloading"
        $url = "$($config.MODEL_HUB_URL)/$($config.MODEL_REPO)/resolve/$($config.MODEL_REVISION)/$name"
        Save-Url $url $part @('--continue-at', '-')
        if (-not (Test-Sha256 $part $sha256)) {
            Remove-Item $part
            throw "$name does not match its SHA256 in server.config, deleted. Run setup again."
        }
    }
    Move-Item $part $target
    Write-Host "${name}: ready"
}

Install-Runtime
Install-ModelFile $config.MODEL_FILE $config.MODEL_SHA256
Install-ModelFile $config.MMPROJ_FILE $config.MMPROJ_SHA256
Write-Host 'Setup done. Start the server with run.ps1'
