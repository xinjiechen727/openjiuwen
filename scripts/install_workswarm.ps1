$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$source = if ($env:WORKSWARM_SOURCE_DIR) { (Resolve-Path $env:WORKSWARM_SOURCE_DIR).Path } else { Join-Path $root '.cache\jiuwenswarm-v0.2.7' }
$env:GIT_LFS_SKIP_SMUDGE = '1'
$env:NODE_TLS_REJECT_UNAUTHORIZED = '1'
if (-not $env:WORKSWARM_SOURCE_DIR -and -not (Test-Path (Join-Path $source '.git'))) {
    New-Item -ItemType Directory -Force -Path (Split-Path $source) | Out-Null
    git clone --depth 1 --branch v0.2.7 https://github.com/openJiuwen-ai/jiuwenswarm.git $source
}
$commit = (& git -C $source rev-parse HEAD).Trim()
if ($commit -ne '2aa7fea7e55fbe1edaae0d468ef666b088c76fa9') {
    throw "Unexpected WorkSwarm commit: $commit"
}
$frontend = Join-Path $source 'jiuwenswarm\channels\web\frontend'
& (Join-Path $root '.venv\Scripts\python.exe') (Join-Path $root 'scripts\brand_workswarm.py') $frontend
if ($LASTEXITCODE -ne 0) { throw 'WorkSwarm UI branding patch failed.' }
Push-Location $frontend
try {
    npm ci --strict-ssl=true --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw 'Official frontend npm ci failed.' }
    npm run build
    if ($LASTEXITCODE -ne 0) { throw 'Official frontend build failed.' }
} finally {
    Pop-Location
}
$python = Join-Path $root '.venv\Scripts\python.exe'
& $python -m pip install --force-reinstall --no-deps $source
if ($LASTEXITCODE -ne 0) { throw 'Pinned WorkSwarm installation failed.' }
& $python -m pip show workswarm openjiuwen
