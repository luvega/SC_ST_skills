param([string]$CodexDirectory = $env:CODEX_HOME)
$ErrorActionPreference = 'Stop'
$scstRepoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$scstTarget = (Resolve-Path -LiteralPath (Join-Path $scstRepoRoot 'scst')).Path
if ([string]::IsNullOrWhiteSpace($CodexDirectory)) {
    $CodexDirectory = Join-Path ([Environment]::GetFolderPath('UserProfile')) '.codex'
}
$scstSkillsDirectory = Join-Path $CodexDirectory 'skills'
if (-not (Test-Path -LiteralPath $scstSkillsDirectory)) {
    New-Item -ItemType Directory -Path $scstSkillsDirectory | Out-Null
}
$scstEntry = Join-Path $scstSkillsDirectory 'scst'
if (Test-Path -LiteralPath $scstEntry) {
    $scstExisting = Get-Item -LiteralPath $scstEntry
    $scstExistingTarget = [string]@($scstExisting.Target)[0]
    if ($scstExisting.LinkType -ne 'Junction' -or $scstExistingTarget -ne $scstTarget) {
        throw "Existing scst entry is not this repository junction; preserved without changes: $scstEntry"
    }
} else {
    New-Item -ItemType Junction -Path $scstEntry -Target $scstTarget | Out-Null
}
Write-Output "SCST skill entry: $scstEntry -> $scstTarget"
