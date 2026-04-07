param(
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"

Write-Host "[CreditFlow] Running Phase 8 production-readiness validation..."

python -m pytest -q
python -m pytest tests/integration -q
python -m pytest tests/smoke -q
python -m compileall backend agents tests evals
python -m evals.runners.smoke_eval_runner

if (-not $SkipFrontend) {
    Push-Location ui
    try {
        npm run test
        npm run build
    }
    finally {
        Pop-Location
    }
}

Write-Host "[CreditFlow] Phase 8 production-readiness validation completed."
