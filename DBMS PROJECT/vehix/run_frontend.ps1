# Launch the VEHIX frontend development server on port 5173
$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\frontend"
$nodeExe = "C:\Users\hp\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
$env:PATH = "C:\Users\hp\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin;" + $env:PATH
Write-Host "Starting VEHIX Frontend on http://localhost:5173" -ForegroundColor Cyan
& $nodeExe .\node_modules\vite\bin\vite.js --host 0.0.0.0 --port 5173
