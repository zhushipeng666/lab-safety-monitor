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
  "frontend\index.html",
  "hardware\wiring.md",
  "hardware\arduino_uno_rev3_schematic.pdf",
  "firmware\arduino_uno\lab_node_uno\lab_node_uno.ino",
  "firmware\esp8266\wifi_uploader_esp8266\wifi_uploader_esp8266.ino"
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

$EspSketch = Get-Content (Join-Path $ProjectRoot "firmware\esp8266\wifi_uploader_esp8266\wifi_uploader_esp8266.ino") -Raw
if ($EspSketch -match "YOUR_WIFI_SSID|YOUR_WIFI_PASSWORD|192\.168\.1\.100") {
  Write-Host "WARN: ESP8266 WiFi/server placeholders still need to be replaced before hardware upload."
}

Write-Host "verification finished"
