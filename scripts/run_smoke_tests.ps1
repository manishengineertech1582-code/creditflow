param(
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

Push-Location $repoRoot
try {
    Write-Host "Running backend smoke tests..."
    python -m pytest tests\smoke -q

    Write-Host "Running local smoke evaluation..."
    python -m evals.runners.smoke_eval_runner

    Write-Host "Smoke flow includes pilot readiness checks."

    if (-not $SkipFrontend -and (Test-Path "ui\package.json")) {
        Push-Location "ui"
        try {
            Write-Host "Running frontend tests..."
            npm run test
            Write-Host "Building frontend..."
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
