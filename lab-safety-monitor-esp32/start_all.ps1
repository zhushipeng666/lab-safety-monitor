$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendLog = Join-Path $ProjectRoot "backend\server.log"
$BackendErr = Join-Path $ProjectRoot "backend\server.err.log"
$FrontendLog = Join-Path $ProjectRoot "frontend-vue\vite.log"
$FrontendErr = Join-Path $ProjectRoot "frontend-vue\vite.err.log"

function Get-PrimaryIPv4 {
  $configs = Get-NetIPConfiguration |
    Where-Object { $_.IPv4Address -and $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq "Up" }

  $preferred = $configs |
    Where-Object { $_.InterfaceAlias -match "WLAN|Wi-Fi|Ethernet" } |
    Select-Object -First 1

  if (-not $preferred) {
    $preferred = $configs | Select-Object -First 1
  }

  if ($preferred) {
    return $preferred.IPv4Address.IPAddress
  }

  return "127.0.0.1"
}

function Test-PortListening($Port) {
  return [bool](Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
}

if (-not (Test-Path (Join-Path $ProjectRoot ".venv\Scripts\python.exe"))) {
  Write-Host "Backend virtual environment not found. Running setup_backend.ps1..."
  & (Join-Path $ProjectRoot "setup_backend.ps1")
}

if (-not (Test-PortListening 5000)) {
  Start-Process -FilePath "powershell" `
    -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $ProjectRoot "run_backend.ps1")) `
    -WorkingDirectory $ProjectRoot `
    -WindowStyle Hidden `
    -RedirectStandardOutput $BackendLog `
    -RedirectStandardError $BackendErr
  Write-Host "Backend starting on port 5000..."
} else {
  Write-Host "Backend already listening on port 5000."
}

Start-Sleep -Seconds 2

if (-not (Test-PortListening 5175)) {
  Start-Process -FilePath "powershell" `
    -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $ProjectRoot "run_frontend_vue.ps1")) `
    -WorkingDirectory $ProjectRoot `
    -WindowStyle Hidden `
    -RedirectStandardOutput $FrontendLog `
    -RedirectStandardError $FrontendErr
  Write-Host "Frontend starting on port 5175..."
} else {
  Write-Host "Frontend already listening on port 5175."
}

Start-Sleep -Seconds 3

$ip = Get-PrimaryIPv4
Write-Host ""
Write-Host "Local dashboard:  http://127.0.0.1:5175/"
Write-Host "LAN dashboard:    http://$ip`:5175/"
Write-Host "Backend health:   http://$ip`:5000/api/health"
Write-Host "ESP32 backend:    http://$ip`:5000"
