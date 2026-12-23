<#
.SYNOPSIS
  Run Smart Business Local on this Windows laptop, from source, with its own data folder.

.DESCRIPTION
  One virtual environment (.venv) and one data folder (.local-data) inside the project.
  The installed app and %APPDATA%\SmartBusinessLocal are not used or changed.

  -Setup   install/update dependencies and open the desktop window so you can enter the
           bot token on the "Bots" page. Close the window when the token is saved.
  default  start the bot without a window (headless), write a log file and show it.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\run_local.ps1 -Setup
  powershell -ExecutionPolicy Bypass -File scripts\run_local.ps1
#>
[CmdletBinding()]
param(
  [switch]$Setup,
  [string]$DataDir = "",
  [int]$StatusInterval = 60
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $here
Set-Location $root

if (-not $DataDir) { $DataDir = Join-Path $root ".local-data" }
$DataDir = [System.IO.Path]::GetFullPath($DataDir)
$env:SMART_BUSINESS_DATA_DIR = $DataDir
$logDir = Join-Path $DataDir "logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Fail([string]$message) {
  Write-Host "ERROR: $message" -ForegroundColor Red
  exit 1
}

# ---- 1. Python -----------------------------------------------------------------
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
  $cmd = Get-Command python -ErrorAction SilentlyContinue
  if (-not $cmd) { Fail "Python was not found. Install Python 3.11 or newer from https://www.python.org/downloads/ and tick 'Add python.exe to PATH'." }
  $version = & python -c "import sys;print('%d.%d' % sys.version_info[:2])"
  if ([version]::new($version.Split('.')[0]) -lt 3 -or
      ([version]::new($version.Split('.')[0]) -eq 3 -and [version]::new($version.Split('.')[1]) -lt 11)) {
    Fail "Python $version is too old. Install Python 3.11 or newer."
  }
  Write-Host "Creating virtual environment .venv (first run only)..." -ForegroundColor Cyan
  & python -m venv .venv
  if ($LASTEXITCODE -ne 0) { Fail "Could not create .venv." }
}

# ---- 2. Dependencies -----------------------------------------------------------
# -Setup needs flet for the desktop window; the bot alone needs only requirements-headless.txt.
$reqFile = if ($Setup) { "requirements.txt" } else { "requirements-headless.txt" }
$stamp = Join-Path $root (".venv\.installed-" + $reqFile.Replace("/", "-").Replace(".txt", ""))
if (-not (Test-Path $stamp) -or (Get-Item (Join-Path $root $reqFile)).LastWriteTime -gt (Get-Item $stamp).LastWriteTime) {
  Write-Host "Installing dependencies from $reqFile (this can take a few minutes)..." -ForegroundColor Cyan
  & $py -m pip install --upgrade pip --quiet
  & $py -m pip install -r $reqFile
  if ($LASTEXITCODE -ne 0) { Fail "Dependency install failed. Read the pip output above." }
  New-Item -ItemType File -Force -Path $stamp | Out-Null
}

# ---- 3. Setup mode: desktop window to enter the token --------------------------
if ($Setup) {
  Write-Host ""
  Write-Host "Opening the desktop window with data folder:" -ForegroundColor Cyan
  Write-Host "  $DataDir"
  Write-Host "Go to 'Bots', enter the Telegram bot token, turn the bot on, then close the window." -ForegroundColor Yellow
  & $py run.py
  Write-Host "Desktop window closed. Now start the bot with: powershell -ExecutionPolicy Bypass -File scripts\run_local.ps1"
  exit 0
}

# ---- 4. Preflight --------------------------------------------------------------
Write-Host "Checking configuration in $DataDir ..." -ForegroundColor Cyan
& $py (Join-Path $here "local_preflight.py") --data-dir $DataDir
$preflight = $LASTEXITCODE
if ($preflight -ne 0) {
  if ($preflight -eq 2) { Fail "The data folder cannot be read (see the message above)." }
  Fail "The bot is not configured yet. Run:  powershell -ExecutionPolicy Bypass -File scripts\run_local.ps1 -Setup"
}

# ---- 5. Start the bot without a window ----------------------------------------
$pidFile = Join-Path $DataDir "run.pid"
if (Test-Path $pidFile) {
  $old = Get-Content $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($old -and (Get-Process -Id $old -ErrorAction SilentlyContinue)) {
    Fail "A local bot process is already running (PID $old). Stop it first: powershell -ExecutionPolicy Bypass -File scripts\stop_local.ps1"
  }
  Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
}

$stampText = Get-Date -Format "yyyyMMdd-HHmmss"
$logFile = Join-Path $logDir "local-run-$stampText.log"
Write-Host "Starting the bot. Log: $logFile" -ForegroundColor Cyan
$env:PYTHONUNBUFFERED = "1"
$proc = Start-Process -FilePath $py `
  -ArgumentList @("run.py", "--headless", "--data-dir", "`"$DataDir`"", "--status-interval", "$StatusInterval") `
  -WorkingDirectory $root -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput $logFile -RedirectStandardError (Join-Path $logDir "local-run-$stampText.err.log")
$proc.Id | Set-Content -Path $pidFile -Encoding ascii

Start-Sleep -Seconds 8

if (-not (Get-Process -Id $proc.Id -ErrorAction SilentlyContinue)) {
  Write-Host "The bot process stopped. Last log lines:" -ForegroundColor Red
  Get-Content $logFile -Tail 40 -ErrorAction SilentlyContinue
  Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
  exit 1
}

Write-Host "Process is running (PID $($proc.Id))." -ForegroundColor Green
Write-Host ""
Write-Host "Health check (heartbeat.json):" -ForegroundColor Cyan
& $py run.py --healthcheck --data-dir $DataDir
Write-Host ""
Write-Host "Log so far:" -ForegroundColor Cyan
Get-Content $logFile -Tail 30 -ErrorAction SilentlyContinue
Write-Host ""
Write-Host "Follow the log with Ctrl+C (the bot keeps running). Stop it with:" -ForegroundColor Yellow
Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\stop_local.ps1"
Get-Content $logFile -Wait
