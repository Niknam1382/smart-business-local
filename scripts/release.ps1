<#
.SYNOPSIS
  One command to publish a release: checks, tag, wait for the build, verify, sign.

.DESCRIPTION
  1) the working folder is clean and pushed,   2) CI is green for this commit,
  3) the tag vX.Y.Z (from app/version.py) is created or moved and pushed,
  4) waits for the Release files to appear,   5) runs scripts/check_release.py,
  6) prints (or, with -Sign, performs) the signing step.

  Plain git is enough. If the GitHub CLI ("gh") is installed, CI status and the .sig upload are automatic.
  The file is ASCII on purpose: Windows PowerShell 5.1 garbles non-ASCII text in files without a BOM.

  -DryRun prints every step it would do (including steps 4 to 6) and changes nothing. A problem that would stop a
  real run is reported as "a real run would stop here" and the dry run goes on, so you see all problems at once.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\release.ps1
  powershell -ExecutionPolicy Bypass -File scripts\release.ps1 -Sign -KeyPath D:\keys\update_signing_key.pem
  powershell -ExecutionPolicy Bypass -File scripts\release.ps1 -DryRun
#>
param(
    [switch]$Force,        # move the tag if it already exists (a re-release of the same version)
    [switch]$Sign,         # sign SHA256SUMS.txt at the end with your private key
    [string]$KeyPath = "", # path of the private key (default: ~\SmartBusinessLocal-signing\update_signing_key.pem)
    [switch]$Passphrase,   # the key has a passphrase (it will be asked for)
    [switch]$NoWait,       # do not wait for the build; stop after the tag is pushed
    [switch]$DryRun        # print what would happen, change nothing
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

function Say($text)  { Write-Host "[release] $text" }
function Ok($text)   { Write-Host "[ ok ] $text" -ForegroundColor Green }
function Warn($text) { Write-Host "[warn] $text" -ForegroundColor Yellow }
function Fail($text) { Write-Host "[FAIL] $text" -ForegroundColor Red; exit 1 }
function Block($text) {
    # A real run stops here. A dry run only reports it and goes on.
    if ($DryRun) { Warn "DRY RUN, a real run would stop here: $text"; return }
    Fail $text
}
function Ask($question) {
    if ($DryRun) { Say "DRY RUN, would ask: $question (assuming yes)"; return $true }
    $answer = Read-Host "$question (y/n)"
    return [regex]::IsMatch($answer, '^(y|yes)$', [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
}
function Run($label, [scriptblock]$block) {
    if ($DryRun) { Say "DRY RUN, would run: $label"; return }
    & $block
}

# Every git and gh call goes through these helpers, so a failed call is never ignored.
function GitOut {
    # Runs git and returns its output as one trimmed string. Stops the script if git fails.
    $out = & git @args
    if ($LASTEXITCODE -ne 0) { Fail ("git " + ($args -join " ") + " failed (exit code $LASTEXITCODE).") }
    return (($out | Out-String).Trim())
}
function GitDo {
    # Same, for commands whose output is not needed (fetch, tag, push).
    & git @args
    if ($LASTEXITCODE -ne 0) { Fail ("git " + ($args -join " ") + " failed (exit code $LASTEXITCODE).") }
}
function GhOut {
    # The GitHub CLI may print warnings on stderr. They must not stop the script, the exit code decides.
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { $out = & gh @args 2>$null; $code = $LASTEXITCODE } finally { $ErrorActionPreference = $previous }
    if ($code -ne 0) { Fail ("gh " + ($args -join " ") + " failed (exit code $code). If you never logged in, run: gh auth login") }
    return (($out | Out-String).Trim())
}

if ($DryRun) { Warn "DRY RUN: nothing will be changed. Questions are answered with yes." }

# ---- tools ---------------------------------------------------------------------------------------------------
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Fail "git is not installed. Install Git for Windows first." }
$python = $null
foreach ($candidate in @("python", "py")) {
    if (-not (Get-Command $candidate -ErrorAction SilentlyContinue)) { continue }
    try { & $candidate --version *> $null } catch { continue }   # the Microsoft Store stub fails here
    if ($LASTEXITCODE -eq 0) { $python = $candidate; break }
}
if (-not $python) { Fail "Python is not installed (needed for check_release.py and sign_release.py)." }
$hasGh = [bool](Get-Command gh -ErrorAction SilentlyContinue)

# ---- version and repository ------------------------------------------------------------------------------------
$versionText = Get-Content "app\version.py" -Raw
$versionMatch = [regex]::Match($versionText, '__version__\s*=\s*"([0-9]+\.[0-9]+\.[0-9]+[^"]*)"')
if (-not $versionMatch.Success) { Fail "Could not read __version__ from app\version.py." }
$version = $versionMatch.Groups[1].Value
$tag = "v$version"
$brandText = Get-Content "app\branding.py" -Raw
$repoMatch = [regex]::Match($brandText, 'GITHUB_REPO\s*=\s*"([^"]+)"')
if (-not $repoMatch.Success) { Fail "Could not read GITHUB_REPO from app\branding.py." }
$repo = $repoMatch.Groups[1].Value
Say "Version $version, tag $tag, repository $repo"

# ---- checks that need no change (a missing key must be found BEFORE anything is tagged) -------------------------------
if (-not $KeyPath) { $KeyPath = Join-Path $HOME "SmartBusinessLocal-signing\update_signing_key.pem" }
if ($Sign -and -not (Test-Path $KeyPath)) { Block "Private key not found: $KeyPath" }
$need = @("SmartBusinessLocal-$version-windows-setup.exe", "SmartBusinessLocal-$version-windows.exe", "SmartBusinessLocal-$version-linux.tar.gz", "SHA256SUMS.txt")

# ---- 1. clean and pushed -------------------------------------------------------------------------------------------
$dirty = GitOut status --porcelain
if ($dirty) {
    Write-Host $dirty
    Block "There are uncommitted changes. Commit them in GitHub Desktop first, then run this again."
} else {
    Ok "Working folder is clean."
}
$branch = GitOut rev-parse --abbrev-ref HEAD
if ($branch -ne "main") {
    Warn "You are on branch '$branch', not 'main'."
    if (-not (Ask "Continue anyway?")) { Fail "Stopped." }
}
Run "git fetch origin" { GitDo fetch origin --quiet }
$counts = @((GitOut rev-list --left-right --count "origin/$branch...HEAD") -split '\s+')
if ($counts.Count -ne 2) { Fail "Could not compare your branch with origin/$branch. Is the branch on GitHub yet?" }
$behind = [int]$counts[0]
$ahead = [int]$counts[1]
if ($behind -gt 0) { Block "Your copy is $behind commit(s) behind GitHub. Pull in GitHub Desktop, then run this again." }
if ($ahead -gt 0) {
    Warn "You have $ahead commit(s) that are not on GitHub yet."
    if (Ask "Push them now?") { Run "git push origin $branch" { GitDo push origin $branch } } else { Block "Push first, CI must run on this commit." }
}
$head = GitOut rev-parse HEAD
Ok "Everything is pushed (commit $($head.Substring(0, 7)))."

# ---- 2. CI is green ----------------------------------------------------------------------------------------------------
$ciUrl = "https://github.com/$repo/actions"
if ($hasGh) {
    $json = GhOut run list --repo $repo --workflow ci.yml --branch $branch --limit 5 --json "conclusion,status,headSha"
    $runs = @()
    if ($json) { $runs = @($json | ConvertFrom-Json) }
    $mine = $runs | Where-Object { $_.headSha -eq $head } | Select-Object -First 1
    if (-not $mine) { Block "No CI run found for this commit yet. Wait a minute and try again, or look at $ciUrl" }
    elseif ($mine.status -ne "completed") { Block "CI is still running for this commit. Wait until it finishes: $ciUrl" }
    elseif ($mine.conclusion -ne "success") { Block "CI is not green (result: $($mine.conclusion)). Fix it first: $ciUrl" }
    else { Ok "CI is green for this commit." }
} else {
    Say "The GitHub CLI is not installed, so please check CI yourself: $ciUrl"
    if (-not (Ask "Is the newest run for this commit green?")) { Block "Wait for green CI, then run this again." }
}

# ---- 3. tag --------------------------------------------------------------------------------------------------------------
$remoteTag = GitOut ls-remote --tags origin "refs/tags/$tag"
$localTag = GitOut tag --list $tag
if ($remoteTag -and -not $Force) {
    Block "Tag $tag already exists on GitHub. If you really want to publish this version again, run with -Force."
} elseif ($remoteTag -and $Force) {
    Warn "Moving the existing tag $tag to this commit."
    Run "git tag -f $tag" { GitDo tag -f $tag }
    Run "git push origin $tag --force" { GitDo push origin $tag --force }
} else {
    if ($localTag) { Warn "Tag $tag exists only on this computer. It will be moved to this commit." }
    Run "git tag -f $tag" { GitDo tag -f $tag }
    Run "git push origin $tag" { GitDo push origin $tag }
}
if ($DryRun) { Say "DRY RUN, step 3 finished. Nothing was tagged or pushed." } else { Ok "Tag $tag is on GitHub. The build starts now: https://github.com/$repo/actions" }
if ($NoWait) { Say "Stopping here (-NoWait)."; exit 0 }

# ---- dry run: show steps 4 to 6 and stop -----------------------------------------------------------------------------
if ($DryRun) {
    Say ("DRY RUN, step 4 would wait up to 50 minutes for these Release files: " + ($need -join ", "))
    Say "DRY RUN, step 5 would run: $python scripts\check_release.py $tag"
    if ($Sign) {
        Say "DRY RUN, step 6 would sign SHA256SUMS.txt with the key $KeyPath and upload the .sig file."
    } else {
        Say "DRY RUN, step 6 would only print the signing command (run again with -Sign to do it)."
    }
    Ok "Dry run finished. Nothing was changed."; exit 0
}

# ---- 4. wait for the Release files -----------------------------------------------------------------------------------
$deadline = (Get-Date).AddMinutes(50)
Say "Waiting for the build (usually 10 to 20 minutes). Checking every minute..."
$ready = $false
while ((Get-Date) -lt $deadline) {
    try {
        $release = Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/releases/tags/$tag" -Headers @{ "User-Agent" = "smart-business-release-script" }
        $names = @($release.assets | ForEach-Object { $_.name })
        $missing = @($need | Where-Object { $names -notcontains $_ })
        if ($missing.Count -eq 0) { $ready = $true; break }
        Say ("Still missing: " + ($missing -join ", "))
    } catch {
        Say "Release page is not there yet."
    }
    Start-Sleep -Seconds 60
}
if (-not $ready) { Fail "The Release did not get all files within 50 minutes. Open $ciUrl and read the red step." }
Ok "All build files are on the Release."

# ---- 5. check ------------------------------------------------------------------------------------------------------------
& $python scripts\check_release.py $tag
$checkExit = $LASTEXITCODE
if ($checkExit -eq 2) { Fail "Could not reach GitHub to check the Release." }
if ($checkExit -eq 1) { Say "check_release.py reports something missing. Only the signature is expected before signing." }

# ---- 6. sign -------------------------------------------------------------------------------------------------------------
if ($Sign) {
    $signArgs = @("scripts\sign_release.py", $tag, "--key", $KeyPath)
    if ($Passphrase) { $signArgs += "--passphrase" }
    & $python @signArgs
    if ($LASTEXITCODE -ne 0) { Fail "Signing failed. Read the message above." }
    if ($hasGh) {
        $null = GhOut release upload $tag SHA256SUMS.txt.sig --repo $repo --clobber
        Ok "Signature uploaded."
        & $python scripts\check_release.py $tag
    } else {
        Say "Now open https://github.com/$repo/releases/tag/$tag , press Edit, attach SHA256SUMS.txt.sig, press Update release."
    }
} else {
    Say "Last step, signing (about 30 seconds):"
    Say "  $python scripts\sign_release.py $tag"
    Say "Then attach the file SHA256SUMS.txt.sig on the Release page (Edit, drag the file, Update release)."
    Say "Or run this script again with -Sign. Without the signature the release works, but one-click update is off for it."
}
Ok "Done."
