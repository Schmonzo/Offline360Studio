[CmdletBinding()]
param([switch]$InstallMissing)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
function Invoke-Checked {
    param([string]$Exe,[string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe failed (exit $LASTEXITCODE)" }
}
function Refresh-Path {
    $env:Path = $env:Path + ';' + [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
}
function Ensure-Tool {
    param([string]$Command,[string]$Package)
    if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) {
        if (-not $InstallMissing) { throw "$Command missing. Run with -InstallMissing." }
        Invoke-Checked winget @('install','--id',$Package,'--exact','--source','winget','--accept-package-agreements','--accept-source-agreements','--disable-interactivity')
        Refresh-Path
        if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) { throw "$Command unavailable. Reopen PowerShell and retry." }
    }
}
function Ensure-Python {
    param([string]$Version)
    & py "-$Version" --version
    if ($LASTEXITCODE -ne 0) {
        if (-not $InstallMissing) { throw "Python $Version missing. Run with -InstallMissing." }
        Invoke-Checked py @('install',$Version)
        Invoke-Checked py @("-$Version",'--version')
    }
}
Push-Location $Repo
try {
    Ensure-Tool git Git.Git
    Ensure-Tool gh GitHub.cli
    Ensure-Tool py Python.PythonInstallManager
    Ensure-Tool node OpenJS.NodeJS.LTS
    Ensure-Tool go GoLang.Go
    Ensure-Python 3.15
    Ensure-Python 3.12
    $PythonVersion = & py -3.15 -c 'import sys; print(".".join(map(str, sys.version_info[:3])))'
    if ($LASTEXITCODE -ne 0 -or [version]$PythonVersion -lt [version]'3.15.3') { throw 'Python 3.15.3 or a later 3.15 patch is required.' }
    $GoVersion = & go version
    if ($LASTEXITCODE -ne 0 -or $GoVersion -notmatch 'go(\d+\.\d+\.\d+) windows/amd64' -or [version]$Matches[1] -lt [version]'1.27.5') {
        throw 'Go 1.27.5 or later for Windows x64 required. Update with winget upgrade --id GoLang.Go --exact.'
    }
    Invoke-Checked git @('--version')
    Invoke-Checked node @('--version')
    Invoke-Checked gh @('--version')
    Write-Host $GoVersion
    & gh auth status --hostname github.com
    if ($LASTEXITCODE -ne 0) { Write-Warning 'GitHub authentication missing. Run gh auth login before pushing.' }
    $Python = Join-Path $Repo '.venv\Scripts\python.exe'
    if (-not (Test-Path $Python)) { Invoke-Checked py @('-3.15','-m','venv','.venv') }
    Invoke-Checked $Python @('-c','import sys,struct; assert sys.version_info[:2] == (3,15) and sys.version_info[:3] >= (3,15,3) and struct.calcsize("P")==8, "Existing .venv must use 64-bit Python 3.15.3+"')
    Invoke-Checked $Python @('tools/security/lock-python-wheels.py')
    Invoke-Checked $Python @('-m','pip','install','--only-binary=:all:','--require-hashes','-r','requirements-win64.lock')
    Invoke-Checked $Python @('-m','pip','check')
    & "$Repo\tools\security\audit-dependencies.ps1" -InstallTools
    Invoke-Checked $Python @('-m','unittest','discover','-s','tests')
    Write-Host 'Development setup passed. Activate with .\.venv\Scripts\Activate.ps1' -ForegroundColor Green
} finally { Pop-Location }
