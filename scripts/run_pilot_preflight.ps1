param(
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

Push-Location $repoRoot
try {
    Write-Host "Running pilot preflight checks..."
    python -m pytest -q
    python -m pytest tests\integration -q
    python -m pytest tests\smoke -q
    python -m compileall backend agents tests evals
    python -m evals.runners.smoke_eval_runner

    if (-not $SkipFrontend -and (Test-Path "ui\package.json")) {
        Push-Location "ui"
        try {
            npm run test
            npm run build
        }
        finally {
            Pop-Location
        }
    }
}
finally {
    Pop-Location
}
