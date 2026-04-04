$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir

if (Get-Command python -ErrorAction SilentlyContinue) {
    $PythonBin = "python"
} elseif (Get-Command python3 -ErrorAction SilentlyContinue) {
    $PythonBin = "python3"
} else {
    Write-Error "Python 3 is required before bootstrap. Install Python and pip first, then rerun scripts/install.ps1."
}

& $PythonBin -m tool prereq-check --path . --project-mode
& $PythonBin -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
