Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Section([string]$Title) {
  Write-Output ""
  Write-Output "=== $Title ==="
}

function Get-RelativeProjectPath([string]$BasePath, [string]$TargetPath) {
  $normalizedBase = [System.IO.Path]::GetFullPath($BasePath)
  $normalizedTarget = [System.IO.Path]::GetFullPath($TargetPath)
  if ($normalizedTarget.StartsWith($normalizedBase, [System.StringComparison]::OrdinalIgnoreCase)) {
    $relative = $normalizedTarget.Substring($normalizedBase.Length).TrimStart('\', '/')
    if ([string]::IsNullOrWhiteSpace($relative)) {
      return "."
    }
    return $relative -replace "\\", "/"
  }
  return "."
}

function Invoke-GitLines([string[]]$Arguments) {
  try {
    $output = & git @Arguments 2>$null
    if ($LASTEXITCODE -ne 0) {
      return @()
    }
    return @($output)
  } catch {
    return @()
  }
}

try {
  $projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
} catch {
  Write-Error "Unable to resolve the script directory."
  exit 1
}

if ([string]::IsNullOrWhiteSpace($projectRoot)) {
  Write-Error "Unable to resolve the project root."
  exit 1
}

$gitRootOutput = @(Invoke-GitLines @("-C", $projectRoot, "rev-parse", "--show-toplevel"))
$gitRoot = if ($gitRootOutput.Count -gt 0) { $gitRootOutput[0].Trim() } else { $projectRoot }
$projectRelativePath =
  if ([string]::Equals($gitRoot, $projectRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    "."
  } else {
    Get-RelativeProjectPath -BasePath $gitRoot -TargetPath $projectRoot
  }

Set-Location $projectRoot

$branchOutput = @(Invoke-GitLines @("-C", $gitRoot, "branch", "--show-current"))
$branch = if ($branchOutput.Count -gt 0) { $branchOutput[0].Trim() } else { "(unknown)" }
$recentCommits = if ($projectRelativePath -eq ".") {
  @(Invoke-GitLines @("-C", $gitRoot, "log", "--oneline", "-5"))
} else {
  @(Invoke-GitLines @("-C", $gitRoot, "log", "--oneline", "-5", "--", $projectRelativePath))
}
$changedFiles = if ($projectRelativePath -eq ".") {
  @(Invoke-GitLines @("-C", $gitRoot, "diff", "--name-only"))
} else {
  @(Invoke-GitLines @("-C", $gitRoot, "diff", "--name-only", "--", $projectRelativePath))
}
$stagedFiles = if ($projectRelativePath -eq ".") {
  @(Invoke-GitLines @("-C", $gitRoot, "diff", "--name-only", "--cached"))
} else {
  @(Invoke-GitLines @("-C", $gitRoot, "diff", "--name-only", "--cached", "--", $projectRelativePath))
}
$statusLines = if ($projectRelativePath -eq ".") {
  @(Invoke-GitLines @("-C", $gitRoot, "status", "--short"))
} else {
  @(Invoke-GitLines @("-C", $gitRoot, "status", "--short", "--", $projectRelativePath))
}
$primerPath = Join-Path $projectRoot "primer.md"
$primerExists = Test-Path $primerPath
$primerTimestamp = if ($primerExists) {
  (Get-Item $primerPath).LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
} else {
  "missing"
}

Write-Output "=== LIVE PROJECT CONTEXT ==="
Write-Output "Timestamp: $(Get-Date -Format o)"
Write-Output "Project Root: $projectRoot"
Write-Output "Git Root: $gitRoot"
Write-Output "Branch: $branch"
Write-Output "Primer: $primerTimestamp"

Write-Section "Latest Commits"
if (@($recentCommits).Count -gt 0) {
  $recentCommits | Write-Output
} else {
  Write-Output "(no commits found)"
}

Write-Section "Changed Files"
if (@($changedFiles).Count -gt 0) {
  $changedFiles | Write-Output
} else {
  Write-Output "(none)"
}

Write-Section "Staged Files"
if (@($stagedFiles).Count -gt 0) {
  $stagedFiles | Write-Output
} else {
  Write-Output "(none)"
}

Write-Section "Worktree Status"
if (@($statusLines).Count -gt 0) {
  $statusLines | Write-Output
} else {
  Write-Output "(clean)"
}

Write-Section "Session Reminder"
Write-Output "1. Read CLAUDE.md"
Write-Output "2. Read primer.md"
Write-Output "3. Paste this output into the opening prompt"
Write-Output "4. Update primer.md again before ending the session"
Write-Output "============================"
