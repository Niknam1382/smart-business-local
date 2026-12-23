<#
.SYNOPSIS
  Stop the bot process that scripts/run_local.ps1 started.

.DESCRIPTION
  Stops only the process recorded in .local-data\run.pid, and only if its command
  line is run.py from this project. Deletes no data: settings, databases, models,
  receipts and backups stay in the data folder.
#>
[CmdletBinding()]
param([string]$DataDir = "")

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $here
if (-not $DataDir) { $DataDir = Join-Path $root ".local-data" }
$DataDir = [System.IO.Path]::GetFullPath($DataDir)
$pidFile = Join-Path $DataDir "run.pid"

if (-not (Test-Path $pidFile)) {
  Write-Host "No local run is recorded ($pidFile not found). Nothing to stop." -ForegroundColor Yellow
  exit 0
}

$botPid = (Get-Content $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
if (-not $botPid) {
  Write-Host "The PID file is empty. Removing it." -ForegroundColor Yellow
  Remove-Item $pidFile -Force
  exit 0
}

$proc = Get-CimInstance Win32_Process -Filter "ProcessId = $botPid" -ErrorAction SilentlyContinue
if (-not $proc) {
  Write-Host "Process $botPid is not running. Removing the stale PID file." -ForegroundColor Yellow
  Remove-Item $pidFile -Force
  exit 0
}

$commandLine = [string]$proc.CommandLine
if ($commandLine -notmatch "run\.py") {
  Write-Host "PID $botPid is not this bot (command line does not contain run.py). Nothing stopped." -ForegroundColor Yellow
  exit 1
}

Write-Host "Stopping local bot (PID $botPid)..." -ForegroundColor Cyan
Stop-Process -Id $botPid -Force
Start-Sleep -Seconds 2
if (Get-Process -Id $botPid -ErrorAction SilentlyContinue) {
  Write-Host "The process did not stop. Close it from Task Manager." -ForegroundColor Red
  exit 1
}
Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
Write-Host "Stopped. Data in $DataDir is untouched." -ForegroundColor Green
