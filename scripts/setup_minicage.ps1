$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$ThirdPartyDir = Join-Path $RepoRoot "third_party"
$TargetDir = Join-Path $ThirdPartyDir "CybORG_plus_plus"

if (Test-Path $TargetDir) {
    Write-Host "CybORG_plus_plus already exists at $TargetDir"
} else {
    New-Item -ItemType Directory -Force -Path $ThirdPartyDir | Out-Null
    git clone --depth 1 https://github.com/alan-turing-institute/CybORG_plus_plus.git $TargetDir
}

Write-Host "MiniCAGE source available at: $(Join-Path $TargetDir 'mini_CAGE')"
