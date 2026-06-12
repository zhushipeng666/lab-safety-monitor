$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
  throw "Virtual environment not found. Run .\setup_backend.ps1 first."
}

$RequiredFiles = @(
  "backend\app.py",
  "backend\schema.sql",
  "backend\requirements.txt",
  "backend\verify_backend.py",
  "frontend-vue\package.json",
  "frontend-vue\src\App.vue",
  "hardware\wiring.md",
  "firmware\esp32_lab_node\esp32_lab_node.ino"
)

foreach ($file in $RequiredFiles) {
  $path = Join-Path $ProjectRoot $file
  if (-not (Test-Path $path)) {
    throw "Missing required file: $file"
  }
}

Set-Location (Join-Path $ProjectRoot "backend")
& $Python -m py_compile "app.py" "verify_backend.py"
& $Python "verify_backend.py"

Set-Location (Join-Path $ProjectRoot "frontend-vue")
npm run build

$Sketch = Get-Content (Join-Path $ProjectRoot "firmware\esp32_lab_node\esp32_lab_node.ino") -Raw
if ($Sketch -match "YOUR_WIFI_SSID|YOUR_WIFI_PASSWORD|YOUR_SERVER_IP") {
  Write-Host "WARN: ESP32 WiFi/server placeholders still need to be replaced before hardware upload."
}

Write-Host "ESP32 project verification finished"
