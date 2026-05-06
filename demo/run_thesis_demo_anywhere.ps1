param(
    [string]$ThesisCheckpoint = "",
    [int]$Port = 8000,
    [switch]$ForceInstall,
    [switch]$ForceDownloadFallback,
    [switch]$SetupOnly,
    [switch]$SkipBrowser
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param(
        [string]$Message
    )

    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Test-CommandExit {
    param(
        [int]$ExitCode,
        [string]$FailureMessage
    )

    if ($ExitCode -ne 0) {
        throw $FailureMessage
    }
}

function Wait-ForSite {
    param(
        [string]$Url,
        [int]$TimeoutSeconds = 30
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -eq 200) {
                return $true
            }
        } catch {
            Start-Sleep -Seconds 2
        }
    } while ((Get-Date) -lt $deadline)

    return $false
}

function Stop-ExistingDemoServer {
    $existing = Get-CimInstance Win32_Process | Where-Object {
        $_.CommandLine -and $_.CommandLine -like "*thesis_demo_server.py*"
    }

    foreach ($process in $existing) {
        try {
            Stop-Process -Id $process.ProcessId -Force -ErrorAction Stop
        } catch {
        }
    }
}

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$runtimePython = "C:\Users\saros\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$venvDir = Join-Path $scriptRoot ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
$tmpDir = Join-Path $scriptRoot ".tmp"
$requirementsPath = Join-Path $scriptRoot "demo_requirements.txt"
$extractMetricsScript = Join-Path $scriptRoot "extract_notebook_metrics.py"
$downloadFallbackScript = Join-Path $scriptRoot "download_public_fallback_model.py"
$siteLauncher = Join-Path $scriptRoot "start_demo_site.ps1"
$defaultCheckpoint = Join-Path $scriptRoot "checkpoints\roberta_best"
$fallbackCheckpoint = Join-Path $scriptRoot "checkpoints\public_demo_fallback"
$statusUrl = "http://127.0.0.1:$Port/api/status"
$siteUrl = "http://127.0.0.1:$Port"

if (-not (Test-Path $runtimePython)) {
    throw "Bundled Python runtime not found at $runtimePython"
}

Write-Step "Preparing writable temp directory"
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
$env:TEMP = $tmpDir
$env:TMP = $tmpDir
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"

Write-Step "Ensuring demo virtual environment"
if ($ForceInstall -and (Test-Path $venvDir)) {
    Remove-Item -LiteralPath $venvDir -Recurse -Force
}

if (-not (Test-Path $venvPython)) {
    & $runtimePython -m venv $venvDir
    Test-CommandExit -ExitCode $LASTEXITCODE -FailureMessage "Virtual environment creation failed."
}

Write-Step "Checking core Python dependencies"
& $venvPython -c "import torch, transformers"
$depsReady = $LASTEXITCODE -eq 0
if ($ForceInstall -or -not $depsReady) {
    & $venvPython -m pip install -r $requirementsPath
    Test-CommandExit -ExitCode $LASTEXITCODE -FailureMessage "Dependency installation failed."
}

Write-Step "Refreshing notebook metrics summary"
& $venvPython $extractMetricsScript
Test-CommandExit -ExitCode $LASTEXITCODE -FailureMessage "Metrics extraction failed."

Write-Step "Resolving model source"
Remove-Item Env:\BIOMED_NER_CHECKPOINT -ErrorAction SilentlyContinue
Remove-Item Env:\BIOMED_NER_FALLBACK_CHECKPOINT -ErrorAction SilentlyContinue

if ($ThesisCheckpoint) {
    if (-not (Test-Path $ThesisCheckpoint)) {
        throw "Thesis checkpoint path does not exist: $ThesisCheckpoint"
    }

    $resolvedCheckpoint = (Resolve-Path $ThesisCheckpoint).Path
    $env:BIOMED_NER_CHECKPOINT = $resolvedCheckpoint
    Write-Host "Using thesis checkpoint: $resolvedCheckpoint" -ForegroundColor Green
} elseif (Test-Path $defaultCheckpoint) {
    $resolvedCheckpoint = (Resolve-Path $defaultCheckpoint).Path
    $env:BIOMED_NER_CHECKPOINT = $resolvedCheckpoint
    Write-Host "Using default thesis checkpoint: $resolvedCheckpoint" -ForegroundColor Green
} else {
    if ($ForceDownloadFallback -and (Test-Path $fallbackCheckpoint)) {
        Remove-Item -LiteralPath $fallbackCheckpoint -Recurse -Force
    }

    if (-not (Test-Path $fallbackCheckpoint)) {
        Write-Step "Downloading public fallback biomedical NER model"
        & $venvPython $downloadFallbackScript
        Test-CommandExit -ExitCode $LASTEXITCODE -FailureMessage "Fallback model download failed."
    }

    $resolvedFallback = (Resolve-Path $fallbackCheckpoint).Path
    $env:BIOMED_NER_FALLBACK_CHECKPOINT = $resolvedFallback
    Write-Host "Using public fallback model: $resolvedFallback" -ForegroundColor Yellow
}

if ($SetupOnly) {
    Write-Host ""
    Write-Host "Setup complete. No server was started because -SetupOnly was used." -ForegroundColor Green
    return
}

Write-Step "Stopping any existing thesis demo server"
Stop-ExistingDemoServer
Start-Sleep -Seconds 2

Write-Step "Starting thesis demo site on port $Port"
$launcherArgs = "-NoExit -ExecutionPolicy Bypass -File `"$siteLauncher`" -Port $Port"
Start-Process -FilePath "powershell.exe" -ArgumentList $launcherArgs -WindowStyle Normal | Out-Null

Write-Step "Waiting for the site to respond"
if (-not (Wait-ForSite -Url $statusUrl -TimeoutSeconds 40)) {
    throw "The thesis demo site did not become reachable at $statusUrl"
}

$status = (Invoke-WebRequest -Uri $statusUrl -UseBasicParsing).Content
Write-Host "Site status: $status" -ForegroundColor Green

if (-not $SkipBrowser) {
    Write-Step "Opening browser"
    Start-Process $siteUrl | Out-Null
}

Write-Host ""
Write-Host "Thesis demo site is ready: $siteUrl" -ForegroundColor Green
Write-Host "To stop it later, run:" -ForegroundColor Cyan
Write-Host 'Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*thesis_demo_server.py*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }'
