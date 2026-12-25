[CmdletBinding()]
param([switch] $SkipInstall)

$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $project
$originalDb = $env:SEHATSAATHI_DB
try {
    $python = Join-Path $project '.venv\Scripts\python.exe'
    if (-not $SkipInstall) {
        if (-not (Test-Path -LiteralPath $python)) {
            python -m venv .venv
            if ($LASTEXITCODE) { throw 'Could not set up Python 3.12.' }
        }
        & $python -m pip install -r requirements.txt
        if ($LASTEXITCODE) { throw 'Python dependency installation failed.' }
        npm.cmd ci --prefix web --ignore-scripts
        if ($LASTEXITCODE) { throw 'Web dependency installation failed.' }
    }
    npm.cmd run build --prefix web
    if ($LASTEXITCODE) { throw 'Web build failed.' }
    if (-not $env:SEHATSAATHI_DB) { $env:SEHATSAATHI_DB = 'data/site.sqlite3' }
    & $python -m app.serve
    if ($LASTEXITCODE) { throw "SehatSathi exited with code $LASTEXITCODE." }
}
finally {
    $env:SEHATSAATHI_DB = $originalDb
    Pop-Location
}
