# Launch the VEHIX backend API server on port 5000
$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\backend"
Write-Host "Starting VEHIX Backend API Server on http://localhost:5000" -ForegroundColor Cyan
python run.py
