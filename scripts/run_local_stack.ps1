param(
    [switch]$StartBackend,
    [switch]$NoReload
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$backendCommand = if ($NoReload) {
    "python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"
} else {
    "python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"
}

Write-Host "CreditFlow local stack runbook"
Write-Host "Repository root: $repoRoot"
Write-Host ""
Write-Host "Backend command:"
Write-Host "  $backendCommand"
Write-Host ""
Write-Host "Frontend commands:"
Write-Host "  cd ui"
Write-Host "  npm install"
Write-Host "  npm run dev"
Write-Host ""
Write-Host "Pilot auth header for protected upload and analyst routes:"
Write-Host "  Authorization: Bearer pilot-analyst-token"
Write-Host ""
Write-Host "Smoke validation command:"
Write-Host "  .\scripts\run_smoke_tests.ps1"
Write-Host "Pilot preflight command:"
Write-Host "  .\scripts\run_pilot_preflight.ps1"

if ($StartBackend) {
    Push-Location $repoRoot
    try {
        if ($NoReload) {
            python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
        } else {
            python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
        }
    }
    finally {
        Pop-Location
    }
}
