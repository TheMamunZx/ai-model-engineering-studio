<#
.SYNOPSIS
    Global installer for AI Model Engineering Studio master skill.
.DESCRIPTION
    Copies .claude/skills/ai-model-engineering-studio cleanly to
    $HOME\.claude\skills\ai-model-engineering-studio and/or
    $HOME\.agents\skills\ai-model-engineering-studio.
.PARAMETER Target
    Install target: claude, agents, or all (default: all).
#>
[CmdletBinding()]
param(
    [ValidateSet("claude", "agents", "all")]
    [string]$Target = "all"
)

$ErrorActionPreference = "Stop"

$SkillName = "ai-model-engineering-studio"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SrcDir = Join-Path $ScriptDir ".claude\skills\$SkillName"

if (-not (Test-Path $SrcDir -PathType Container)) {
    throw "Source skill directory not found: $SrcDir"
}

function Install-SkillTo {
    param([string]$DestRoot)
    $Dest = Join-Path $DestRoot $SkillName
    if (-not (Test-Path $DestRoot -PathType Container)) {
        New-Item -ItemType Directory -Path $DestRoot -Force | Out-Null
    }
    if (Test-Path $Dest) {
        Remove-Item -Recurse -Force $Dest
    }
    Copy-Item -Recurse -Force -Path $SrcDir -Destination $Dest
    Write-Host "Installed $SkillName -> $Dest"
}

if ($Target -eq "claude" -or $Target -eq "all") {
    Install-SkillTo (Join-Path $HOME ".claude\skills")
}

if ($Target -eq "agents" -or $Target -eq "all") {
    Install-SkillTo (Join-Path $HOME ".agents\skills")
}

Write-Host "Done (Target=$Target)."
