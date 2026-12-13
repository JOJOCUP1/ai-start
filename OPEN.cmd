@echo off
setlocal
cd /d "%~dp0"
cd /d "%~dp0dashboard"
if not exist "node_modules" (
  call npm install
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
call npm run dev -- --hostname 127.0.0.1
if errorlevel 1 pause
