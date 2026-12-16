[CmdletBinding()]
param([switch]$InstallTools)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$Report = Join-Path $Repo 'build\security'
New-Item -ItemType Directory -Force -Path $Report | Out-Null
$AuditPython = Join-Path $Repo '.venv-audit\Scripts\python.exe'
$GoAudit = Join-Path $Report 'bin\govulncheck.exe'
function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe failed (exit $LASTEXITCODE)" }
}
Push-Location $Repo
try {
    if ($InstallTools) {
        if (-not (Test-Path $AuditPython)) {
            Invoke-Checked py @('-3.12','-m','venv','.venv-audit')
        }
        Invoke-Checked $AuditPython @('-m','pip','install','pip-audit==2.9.0')
        $OldGoBin = $env:GOBIN
        try {
            $env:GOBIN = Join-Path $Report 'bin'
            Invoke-Checked go @('install','golang.org/x/vuln/cmd/govulncheck@v1.1.4')
        } finally { $env:GOBIN = $OldGoBin }
    }
    if (-not (Test-Path $AuditPython) -or -not (Test-Path $GoAudit)) {
        throw 'Audit tools missing. Run this script with -InstallTools first.'
    }
    Invoke-Checked $AuditPython @('-m','pip_audit','--version')
    Invoke-Checked $GoAudit @('-version')
    $Requirements = Join-Path $Repo 'requirements.txt'
    $Pins = @(Get-Content $Requirements | Where-Object { $_.Trim() -and -not $_.Trim().StartsWith('#') })
    foreach ($Pin in $Pins) {
        if ($Pin -notmatch '^[A-Za-z0-9_.-]+==[A-Za-z0-9_.!+-]+$') {
            throw "Dependency not pinned exactly: $Pin"
        }
    }
    $PythonReport = Join-Path $Report 'python-audit.json'
    Remove-Item $PythonReport,(Join-Path $Report 'go-audit.txt') -Force -ErrorAction SilentlyContinue
    Write-Host 'Auditing pinned Python dependencies...' -ForegroundColor Cyan
    # --no-deps audits exactly the complete pinned requirements list.
    & $AuditPython -m pip_audit --strict --no-deps --disable-pip --requirement $Requirements --format json --output $PythonReport
    $PythonExit = $LASTEXITCODE
    Write-Host 'Auditing Go source and reachable vulnerable functions...' -ForegroundColor Cyan
    Push-Location (Join-Path $Repo 'tools\portable-server')
    try {
        # Text mode retains govulncheck's vulnerability exit status.
        & $GoAudit ./... | Tee-Object -FilePath (Join-Path $Report 'go-audit.txt') | Out-Host
        $GoExit = $LASTEXITCODE
    } finally { Pop-Location }
    $PythonClean = $false
    if ($PythonExit -eq 0 -and (Test-Path $PythonReport)) {
        $Parsed = Get-Content $PythonReport -Raw | ConvertFrom-Json
        $PythonClean = @($Parsed.dependencies).Count -eq $Pins.Count
        foreach ($Dependency in $Parsed.dependencies) {
            if ($Dependency.PSObject.Properties['skip_reason'] -or -not $Dependency.PSObject.Properties['vulns'] -or @($Dependency.vulns).Count -gt 0) {
                $PythonClean = $false
            }
        }
    }
    Write-Host "Python exit: $PythonExit; complete clean report: $PythonClean; Go exit: $GoExit"
    if (-not $PythonClean -or $GoExit -ne 0) {
        throw "Security audit failed or found vulnerabilities. Reports: $Report"
    }
    Write-Host "Security audit passed. Reports: $Report" -ForegroundColor Green
} finally { Pop-Location }
