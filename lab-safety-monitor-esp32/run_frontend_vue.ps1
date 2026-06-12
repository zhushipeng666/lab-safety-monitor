$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Frontend = Join-Path $ProjectRoot "frontend-vue"

Set-Location $Frontend
npm run dev -- --port 5175

