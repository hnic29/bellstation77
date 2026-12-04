# BS77 one-line installer for Windows (PowerShell).
#   irm https://raw.githubusercontent.com/hnic29/bellstation77/main/install.ps1 | iex
# Downloads BS77 from GitHub into your user folder, then runs setup.py (builds the launcher and installs it on your box).
# Needs Python 3 and Java (a JDK, version 11 or newer). Read this file first if you like: it is short.
$ErrorActionPreference = "Stop"
$dest = Join-Path $env:USERPROFILE "bellstation77"
$zip = Join-Path $env:TEMP "bellstation77.zip"
$tmp = Join-Path $env:TEMP "bellstation77-unpack"

function Update-PathNow {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}
function Test-Works($exe, $arg) {
    $old = $ErrorActionPreference; $ErrorActionPreference = "SilentlyContinue"
    try { $null = & $exe $arg 2>&1; return ($LASTEXITCODE -eq 0) } catch { return $false } finally { $ErrorActionPreference = $old }
}
function Install-IfMissing($name, $exe, $arg, $wingetId) {
    if (Test-Works $exe $arg) { return $true }
    Write-Host "$name is not installed. Installing it for you (Windows may ask permission)..."
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        winget install --id $wingetId -e --silent --accept-package-agreements --accept-source-agreements | Out-Null
        Update-PathNow
        if (Test-Works $exe $arg) { return $true }
        # Fresh installs can sit in their usual folders before PATH catches up
        foreach ($g in @("$env:ProgramFiles\Eclipse Adoptium\*\bin", "$env:LOCALAPPDATA\Programs\Python\Python3*", "$env:ProgramFiles\Python3*")) {
            foreach ($d in (Get-ChildItem $g -Directory -ErrorAction SilentlyContinue)) { $env:Path = "$($d.FullName);$env:Path" }
            foreach ($d in (Get-Item $g -ErrorAction SilentlyContinue)) { $env:Path = "$($d.FullName);$env:Path" }
        }
        if (Test-Works $exe $arg) { return $true }
    }
    Write-Host "Could not install $name automatically. Install it by hand, then run this again."
    return $false
}
if (-not (Install-IfMissing "Python 3" "python" "--version" "Python.Python.3.12")) { Write-Host "Get Python from https://www.python.org/downloads/ (tick 'Add python.exe to PATH')."; return }
if (-not (Install-IfMissing "Java (JDK 17)" "javac" "-version" "EclipseAdoptium.Temurin.17.JDK")) { Write-Host "Get Java from https://adoptium.net/"; return }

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
