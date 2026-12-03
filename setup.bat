@echo off
rem Double-click to set up BS77. Needs Python 3 and Java (a JDK, version 11 or newer).
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3 is not installed. Get it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^), then double-click this again.
  pause
  exit /b 1
)
python setup.py %*
