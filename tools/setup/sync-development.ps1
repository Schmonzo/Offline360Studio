# Synchronize the current tracked branch without overwriting local work.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
function Invoke-Git {
    & git @args
    if ($LASTEXITCODE -ne 0) { throw "Git command failed: $args" }
}
Push-Location $Repo
try {
    $Status = @(Invoke-Git status --porcelain)
    if ($Status.Count -gt 0) { throw 'Working tree is not clean. Review and commit intended changes before synchronizing.' }
    $Branch = Invoke-Git branch --show-current
    if (-not $Branch) { throw 'Detached HEAD. Switch to a development branch first.' }
    $Upstream = Invoke-Git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}'
    if ($Upstream -ne "origin/$Branch") { throw "Unexpected upstream: $Upstream" }
    Invoke-Git fetch origin --tags
    Invoke-Git merge --ff-only $Upstream
    Invoke-Git status --short --branch
    Write-Host 'Synchronization completed. No files committed or pushed.' -ForegroundColor Green
} finally {
    Pop-Location
}
