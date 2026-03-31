$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir

python -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
