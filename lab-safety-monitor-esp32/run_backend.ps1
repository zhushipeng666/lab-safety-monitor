$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Backend = Join-Path $ProjectRoot "backend"

if (-not (Test-Path $Python)) {
  throw "Virtual environment not found: $Python"
}

Set-Location $Backend
& $Python "app.py"

