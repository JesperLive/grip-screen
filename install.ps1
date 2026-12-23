<#
grip-screen installer for Windows. No administrator rights needed.

What it does, in order:
  1. Checks that this is Windows and finds a regular 64-bit Python 3.12 or newer, trying 3.14, 3.13 and
     3.12 first. It skips free-threaded builds, for which mcp's pywin32 has no wheels.
  2. Copies grip_screen_mcp.py into the install folder (default %LOCALAPPDATA%\grip-screen), replacing an
     older copy. It copies grip_screen_allowlist.json only when the folder has none yet or holds one of an
     older format, which it saves as grip_screen_allowlist.v<format>.json, so your own edits survive an
     update; -ResetAllowlist replaces it.
  3. Creates a private Python environment in <install folder>\venv-<version> and installs mcp 1.29.0 into
     it, so nothing else on this PC changes.
  4. Makes the allowlist read-only. grip-screen refuses to act while it is writable.
  5. Checks which World of Warcraft clients the allowlist finds on this PC.
  6. Starts the server once, the way an AI client will, and checks its fourteen tools (verify_install.py).
  7. Prints the values for your AI client's MCP settings and saves them to <install folder>\client-config.json.

It never changes an AI client's own settings.

Usage, from the folder that holds this file:
    powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
Options:
    -InstallDir <path>   install somewhere else
    -Python <path>       the python.exe to build the environment from
    -ResetAllowlist      replace the installed allowlist with the one beside this file
#>
[CmdletBinding()]
param(
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA 'grip-screen'),
    [string]$Python = '',
    [switch]$ResetAllowlist
)

# Continue, not Stop: Windows PowerShell 5.1 turns a native program's stderr into a terminating error under
# Stop. Every native call below checks $LASTEXITCODE itself.
$ErrorActionPreference = 'Continue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

function Step([string]$text) { Write-Host ''; Write-Host "== $text" }
function Ok([string]$text) { Write-Host "   OK    $text" }
function Warn([string]$text) { Write-Host "   WARN  $text" }
function Fail([string]$text) { Write-Host "   FAIL  $text"; Write-Host ''; Write-Host 'RESULT: install FAILED'; exit 1 }

Step 'Checking Windows and the downloaded files'
if ($env:OS -ne 'Windows_NT') { Fail 'grip-screen runs on Windows only.' }
foreach ($name in 'grip_screen_mcp.py', 'grip_screen_allowlist.json', 'requirements.txt', 'verify_install.py') {
    if (-not (Test-Path -LiteralPath (Join-Path $here $name))) { Fail "$name is missing beside install.ps1. Download the whole repository." }
}
Ok ([Environment]::OSVersion.VersionString)

Step 'Finding a regular 64-bit Python 3.12 or newer'
# No double quotes inside the Python code: Windows PowerShell 5.1 drops them on the way to a native program.
$probe = 'import sys,struct,sysconfig;print(sys.executable);print(sys.version_info[0]);print(sys.version_info[1]);print(struct.calcsize(''P'')*8);print(sysconfig.get_config_var(''Py_GIL_DISABLED'') or 0)'
$candidates = @()
if ($Python) {
    $candidates += , @($Python)
} else {
    foreach ($version in '3.14', '3.13', '3.12') { $candidates += , @('py', "-$version") }
    $candidates += , @('py', '-3')
    $candidates += , @('python')
}
$base = $null
foreach ($candidate in $candidates) {
    $exe = $candidate[0]
    $pre = @()
    if ($candidate.Count -gt 1) { $pre = @($candidate[1..($candidate.Count - 1)]) }
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
    $out = @(& $exe @pre -c $probe 2>$null)
    if ($LASTEXITCODE -ne 0 -or $out.Count -lt 5) { continue }
    $major = [int]$out[1]; $minor = [int]$out[2]
    if ($major -lt 3 -or ($major -eq 3 -and $minor -lt 12)) { Warn "$($out[0]) is Python $major.$minor; grip-screen needs 3.12 or newer."; continue }
    if ($out[3] -ne '64') { Warn "$($out[0]) is 32-bit; grip-screen needs 64-bit Python."; continue }
    if ($out[4] -ne '0') { Warn "$($out[0]) is a free-threaded build; grip-screen needs a regular one."; continue }
    $base = $out[0]; $baseVersion = "$major.$minor"
    Ok "$base (Python $baseVersion, 64-bit)"
    if ($baseVersion -ne '3.14') { Warn "grip-screen is tested on Python 3.14; $baseVersion should work but is untested." }
    break
}
if (-not $base) { Fail 'No regular 64-bit Python 3.12 or newer found. Install one from https://www.python.org/downloads/windows/ or with: winget install Python.Python.3.13 . Then run this again.' }

Step "Installing into $InstallDir"
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
$server = Join-Path $InstallDir 'grip_screen_mcp.py'
Copy-Item -LiteralPath (Join-Path $here 'grip_screen_mcp.py') -Destination $server -Force
if (-not (Test-Path -LiteralPath $server)) { Fail "could not write $server" }
Ok 'grip_screen_mcp.py'
$allow = Join-Path $InstallDir 'grip_screen_allowlist.json'
$shipped = Join-Path $here 'grip_screen_allowlist.json'
$shippedVersion = (Get-Content -LiteralPath $shipped -Raw | ConvertFrom-Json).version
$keep = $false
if ((Test-Path -LiteralPath $allow) -and -not $ResetAllowlist) {
    $installedVersion = $null
    try { $installedVersion = (Get-Content -LiteralPath $allow -Raw | ConvertFrom-Json).version } catch { }
    if ($installedVersion -eq $shippedVersion) {
        $keep = $true
    } else {
        $tag = if ($null -ne $installedVersion) { $installedVersion } else { 'unreadable' }
        $old = Join-Path $InstallDir ('grip_screen_allowlist.v{0}.json' -f $tag)
        if (Test-Path -LiteralPath $old) { (Get-Item -LiteralPath $old).IsReadOnly = $false }
        Copy-Item -LiteralPath $allow -Destination $old -Force
        Warn "the installed allowlist is format version $tag, and this grip-screen reads version $shippedVersion only. Your old file is saved as $old; copy any image_path you changed into the new one."
    }
}
if ($keep) {
    Ok 'grip_screen_allowlist.json kept as it is (-ResetAllowlist replaces it)'
} else {
    if (Test-Path -LiteralPath $allow) { (Get-Item -LiteralPath $allow).IsReadOnly = $false }
    Copy-Item -LiteralPath $shipped -Destination $allow -Force
    Ok 'grip_screen_allowlist.json'
}

Step 'Setting up a private Python environment'
$venv = Join-Path $InstallDir "venv-$baseVersion"
$venvPy = Join-Path $venv 'Scripts\python.exe'
if (Test-Path -LiteralPath $venvPy) {
    & $venvPy -c 'import sys' 2>$null
    if ($LASTEXITCODE -ne 0) { Fail "$venv is broken. Delete that folder and run this again." }
} else {
    & $base -m venv $venv
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $venvPy)) { Fail "python -m venv could not create $venv" }
}
Ok $venvPy
& $venvPy -m pip install --disable-pip-version-check --quiet -r (Join-Path $here 'requirements.txt')
if ($LASTEXITCODE -ne 0) { Fail "pip could not install mcp; its own message is above. Check the internet connection. If the message names pywin32, install Python 3.14 and run this again. If it keeps failing, delete $venv and run this again." }
$mcpVersion = @(& $venvPy -c "import importlib.metadata as m;print(m.version('mcp'))" 2>$null)
Ok "mcp $($mcpVersion[0])"

Step 'Making the allowlist read-only'
(Get-Item -LiteralPath $allow).IsReadOnly = $true
if (-not (Get-Item -LiteralPath $allow).IsReadOnly) { Fail "could not make $allow read-only" }
Ok "$allow (to edit it: attrib -R, edit, attrib +R)"

Step 'Looking for World of Warcraft clients'
try { $config = Get-Content -LiteralPath $allow -Raw | ConvertFrom-Json } catch { Fail "the allowlist is not valid JSON: $($_.Exception.Message)" }
$foundAny = $false
foreach ($target in $config.targets) {
    if (Test-Path -LiteralPath $target.image_path) { Ok ('{0,-18} {1}' -f $target.id, $target.image_path); $foundAny = $true }
    else { Warn ('{0,-18} not installed at {1}' -f $target.id, $target.image_path) }
}
if (-not $foundAny) { Warn 'No client found. If WoW is installed in another folder, edit image_path in the allowlist and run this again.' }

Step 'Starting the server once to check it'
& $venvPy (Join-Path $here 'verify_install.py') $server
if ($LASTEXITCODE -ne 0) { Fail 'the check did not pass; the lines above say why.' }

Step 'Add grip-screen to your AI client'
$cmdJson = $venvPy.Replace('\', '\\')
$argJson = $server.Replace('\', '\\')
$block = @(
    '{',
    '  "mcpServers": {',
    '    "grip-screen": {',
    ('      "command": "' + $cmdJson + '",'),
    ('      "args": ["' + $argJson + '"],'),
    '      "env": { "PYTHONUNBUFFERED": "1" }',
    '    }',
    '  }',
    '}'
) -join "`r`n"
$saved = Join-Path $InstallDir 'client-config.json'
[System.IO.File]::WriteAllText($saved, $block + "`r`n", (New-Object System.Text.UTF8Encoding($false)))
Write-Host 'A local (stdio) MCP server. Most clients take this block, merged into their MCP settings:'
Write-Host ''
Write-Host $block
Write-Host ''
Write-Host "Saved to $saved"
Write-Host ''
Write-Host 'Claude Code, as one command:'
# --env takes several KEY=value pairs, so another option has to sit between it and the server name.
Write-Host ('  claude mcp add --env PYTHONUNBUFFERED=1 --scope user --transport stdio grip-screen -- "' + $venvPy + '" "' + $server + '"')
Write-Host ''
Write-Host 'Then quit the AI client completely and start it again.'
Write-Host 'Scroll Lock ON stops grip-screen at any moment. Touching the mouse or keyboard pauses it.'
Write-Host ''
Write-Host 'RESULT: install OK'
exit 0
