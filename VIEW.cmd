@echo off
setlocal
cd /d "%~dp0"
start "" "dashboard\index.html"
if errorlevel 1 pause
