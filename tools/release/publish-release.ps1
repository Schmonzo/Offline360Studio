[CmdletBinding(SupportsShouldProcess=$true, ConfirmImpact='High')]
param()
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$RemoteRepo = 'Schmonzo/Offline360Studio'
function Invoke-Checked {
    param([string]$Exe,[string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe failed (exit $LASTEXITCODE)" }
}
Push-Location $Repo
try {
    if (@(Invoke-Checked git @('status','--porcelain')).Count -ne 0) { throw 'Working tree must be clean.' }
    $Version = Invoke-Checked python @('-c','from core.version import __version__; print(__version__)')
    if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid release version.' }
    $Tag = "v$Version"
    $Branch = Invoke-Checked git @('branch','--show-current')
    $Commit = Invoke-Checked git @('rev-parse','HEAD')
    $Origin = Invoke-Checked git @('remote','get-url','origin')
    if ($Origin -notin @("https://github.com/$RemoteRepo.git","https://github.com/$RemoteRepo","git@github.com:$RemoteRepo.git","ssh://git@github.com/$RemoteRepo.git")) { throw "Unexpected origin: $Origin" }
    $Changelog = Get-Content CHANGELOG.md -Raw
    $Escaped = [regex]::Escape($Version)
    $Section = [regex]::Match($Changelog,"(?ms)^## $Escaped \((?<date>\d{4}-\d{2}-\d{2})\)\r?$\n(?<notes>.*?)(?=^## |\z)")
    if (-not $Section.Success -or -not $Section.Groups['notes'].Value.Trim()) {
        if ($WhatIfPreference) { Write-Warning 'Release blocked: changelog must have a dated, nonempty release section.' }
        else { throw 'Finalize the dated changelog section before publishing.' }
    } else {
        $null = [datetime]::ParseExact($Section.Groups['date'].Value,'yyyy-MM-dd',[Globalization.CultureInfo]::InvariantCulture)
    }
    if ($Branch -ne 'main') {
        if ($WhatIfPreference) { Write-Warning 'Release blocked: merge and synchronize main before publishing.' }
        else { throw 'Publish only from main after merging the reviewed release branch.' }
    }
    Invoke-Checked gh @('auth','status','--hostname','github.com')
    $RemoteHead = @(Invoke-Checked git @('ls-remote','origin','refs/heads/main'))
    if ($RemoteHead.Count -ne 1 -or ($RemoteHead[0] -split '\s+')[0] -ne $Commit) {
        if ($WhatIfPreference) { Write-Warning 'Release blocked: HEAD must equal origin/main.' }
        else { throw 'HEAD must equal origin/main.' }
    }
    $LocalTags = @(Invoke-Checked git @('tag','--list',$Tag))
    $RemoteTags = @(Invoke-Checked git @('ls-remote','origin',"refs/tags/$Tag"))
    $Releases = Invoke-Checked gh @('api','--paginate','--slurp',"repos/$RemoteRepo/releases?per_page=100")
    $Pages = ($Releases -join "\n") | ConvertFrom-Json
    $Existing = @($Pages | ForEach-Object { $_ } | Where-Object { $_.tag_name -eq $Tag })
    if ($LocalTags.Count -or $RemoteTags.Count -or $Existing.Count) { throw "Tag or release already exists: $Tag. No overwrite or automatic cleanup." }
    $Zip = Join-Path $Repo "build\release\Offline360Studio-$Version-win64-standalone.zip"
    $HashFile = "$Zip.sha256"
    Write-Host "Release: $Tag; commit: $Commit; repository: $RemoteRepo"
    Write-Host "Assets: $Zip and $HashFile"
    if (-not $PSCmdlet.ShouldProcess("$RemoteRepo/$Tag",'Build, verify and publish public release')) { return }
    # Rebuild rather than trusting an old local package.
    & "$PSScriptRoot\build-release.ps1" -Mode standalone
    if ((Invoke-Checked git @('rev-parse','HEAD')) -ne $Commit -or @(Invoke-Checked git @('status','--porcelain')).Count) { throw 'Repository changed during build.' }
    $RemoteHead = @(Invoke-Checked git @('ls-remote','origin','refs/heads/main'))
    if ($RemoteHead.Count -ne 1 -or ($RemoteHead[0] -split '\s+')[0] -ne $Commit) { throw 'Remote main changed during build.' }
    $Expected = (Get-Content $HashFile -Raw).Trim()
    $Actual = (Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($Expected -cne "$Actual  $([IO.Path]::GetFileName($Zip))") { throw 'Release SHA-256 verification failed.' }
    $Notes = [IO.Path]::GetTempFileName()
    try {
        [IO.File]::WriteAllText($Notes,$Section.Groups['notes'].Value.Trim(),[Text.UTF8Encoding]::new($false))
        Invoke-Checked git @('tag','-a',$Tag,$Commit,'-m',"Offline360 Studio $Tag")
        Invoke-Checked git @('push','origin',"refs/tags/$Tag")
        # Upload as draft first. A failed upload must not expose a partial public release.
        Invoke-Checked gh @('release','create',$Tag,$Zip,$HashFile,'--repo',$RemoteRepo,'--title',"Offline360 Studio $Tag",'--notes-file',$Notes,'--verify-tag','--draft')
        $ReleaseJson = Invoke-Checked gh @('release','view',$Tag,'--repo',$RemoteRepo,'--json','assets,isDraft')
        $Release = ($ReleaseJson -join "\n") | ConvertFrom-Json
        if (-not $Release.isDraft -or @($Release.assets).Count -ne 2) { throw 'Unexpected draft release state.' }
        foreach ($Path in @($Zip,$HashFile)) {
            $Name = [IO.Path]::GetFileName($Path)
            $Asset = @($Release.assets | Where-Object { $_.name -eq $Name })
            if ($Asset.Count -ne 1 -or $Asset[0].size -ne (Get-Item -LiteralPath $Path).Length) { throw "Asset verification failed: $Name" }
        }
        Invoke-Checked gh @('release','edit',$Tag,'--repo',$RemoteRepo,'--draft=false','--latest')
        Write-Host "Published $Tag successfully." -ForegroundColor Green
    } finally { Remove-Item -LiteralPath $Notes -Force }
} finally { Pop-Location }
