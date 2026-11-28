$ErrorActionPreference = 'Stop'

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$FrontendSource = Join-Path $ProjectRoot 'frontend\workswarm-v0.2.7'
$FrontendDist = Join-Path $FrontendSource 'dist'
$InstalledDist = Join-Path $ProjectRoot '.venv\Lib\site-packages\jiuwenswarm\channels\web\frontend\dist'

if (-not (Test-Path (Join-Path $FrontendSource 'package-lock.json'))) {
    throw "Pinned WorkSwarm frontend source is missing: $FrontendSource"
}
if (-not (Test-Path $InstalledDist)) {
    throw "WorkSwarm v0.2.7 installed frontend was not found: $InstalledDist"
}

Push-Location $FrontendSource
try {
    npm ci --ignore-scripts --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw "npm ci failed with exit code $LASTEXITCODE" }
    & (Join-Path $ProjectRoot '.venv\Scripts\python.exe') (Join-Path $ProjectRoot 'scripts\brand_workswarm.py') $FrontendSource
    if ($LASTEXITCODE -ne 0) { throw "Frontend branding failed with exit code $LASTEXITCODE" }
    npm run build --ignore-scripts
    if ($LASTEXITCODE -ne 0) { throw "Frontend build failed with exit code $LASTEXITCODE" }

    $ResolvedDist = (Resolve-Path $FrontendDist).Path
    $ResolvedInstall = (Resolve-Path $InstalledDist).Path
    if (-not $ResolvedDist.StartsWith($ProjectRoot, [System.StringComparison]::OrdinalIgnoreCase) -or
        -not $ResolvedInstall.StartsWith($ProjectRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw 'Frontend build or install path escaped the project root'
    }
    Copy-Item -Path (Join-Path $ResolvedDist '*') -Destination $ResolvedInstall -Recurse -Force
    Remove-Item -LiteralPath $ResolvedDist -Recurse -Force
}
finally {
    Pop-Location
    $NodeModules = Join-Path $FrontendSource 'node_modules'
    if (Test-Path $NodeModules) {
        $ResolvedModules = (Resolve-Path $NodeModules).Path
        $ExpectedModules = (Join-Path $FrontendSource 'node_modules').TrimEnd('\')
        if (-not $ResolvedModules.Equals($ExpectedModules, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw 'Refusing to remove a node_modules path outside the pinned frontend source'
        }
        Remove-Item -LiteralPath $ResolvedModules -Recurse -Force
    }
}
