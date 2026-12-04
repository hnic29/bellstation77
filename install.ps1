# BS77 one-line installer for Windows (PowerShell).
#   irm https://raw.githubusercontent.com/hnic29/bellstation77/main/install.ps1 | iex
# Downloads BS77 from GitHub into your user folder, then runs setup.py (builds the launcher and installs it on your box).
# Needs Python 3 and Java (a JDK, version 11 or newer). Read this file first if you like: it is short.
$ErrorActionPreference = "Stop"
$dest = Join-Path $env:USERPROFILE "bellstation77"
$zip = Join-Path $env:TEMP "bellstation77.zip"
$tmp = Join-Path $env:TEMP "bellstation77-unpack"

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Write-Host "Python 3 is not installed. Get it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run this again."
    return
}

Write-Host "Downloading BS77..."
Invoke-WebRequest "https://github.com/hnic29/bellstation77/archive/refs/heads/main.zip" -OutFile $zip
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
Expand-Archive $zip -DestinationPath $tmp -Force
Remove-Item $zip -Force

# Keep the signing key and box address from an earlier install, so updates keep installing over the old copy.
$keep = @("launcher\signing", "box.json", ".sdk")
$new = Join-Path $tmp "bellstation77-main"
if (Test-Path $dest) {
    # A previous run leaves this window inside the folder and adb running from it; both block the delete.
    Set-Location $env:USERPROFILE
    Get-Process adb -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Get-Process java -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$dest*" } | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
    foreach ($k in $keep) {
        $old = Join-Path $dest $k
        if (Test-Path $old) { Move-Item $old (Join-Path $env:TEMP ("bs77keep-" + ($k -replace "[\\.]", "_"))) -Force }
    }
    for ($i = 0; $i -lt 5 -and (Test-Path $dest); $i++) {
        Remove-Item $dest -Recurse -Force -ErrorAction SilentlyContinue
        if (Test-Path $dest) { Start-Sleep -Seconds 2 }
    }
    if (Test-Path $dest) {
        Write-Host "Could not replace $dest because something is using it. Close other PowerShell/Explorer windows open in that folder and run this again."
        return
    }
}
Move-Item $new $dest
foreach ($k in $keep) {
    $saved = Join-Path $env:TEMP ("bs77keep-" + ($k -replace "[\\.]", "_"))
    if (Test-Path $saved) { Move-Item $saved (Join-Path $dest $k) -Force }
}
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue

Set-Location $dest
Write-Host "Starting setup in $dest"
python setup.py
