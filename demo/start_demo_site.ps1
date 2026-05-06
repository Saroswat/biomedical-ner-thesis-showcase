param(
    [int]$Port = 8000
)

$Host.UI.RawUI.WindowTitle = "Thesis Demo Site"
$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$serverScript = Join-Path $scriptRoot "thesis_demo_server.py"
$venvPython = Join-Path $scriptRoot ".venv\Scripts\python.exe"

if (Test-Path $venvPython) {
    $pythonExe = $venvPython
} else {
    $pythonExe = "python"
}

Write-Host ""
Write-Host "Starting thesis demo site..." -ForegroundColor Cyan
Write-Host "URL: http://127.0.0.1:$Port" -ForegroundColor Green
Write-Host "Press Ctrl+C to stop the server." -ForegroundColor Yellow
Write-Host ""

& $pythonExe $serverScript --host 127.0.0.1 --port $Port
