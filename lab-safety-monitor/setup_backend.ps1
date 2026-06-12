$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Requirements = Join-Path $ProjectRoot "backend\requirements.txt"

Set-Location $ProjectRoot

if (-not (Test-Path $Python)) {
  python -m venv ".venv"
}

& $Python -m pip install --upgrade pip
& $Python -m pip install -r $Requirements
& $Python -c "import sys; print(sys.executable)"

