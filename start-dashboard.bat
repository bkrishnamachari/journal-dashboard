@echo off
:: Project Journal Dashboard — launcher
:: Starts the server if not already running, then opens the browser.

netstat -ano | findstr ":5555.*LISTENING" >nul 2>&1
if %errorlevel% neq 0 (
    start "" /min pythonw "%~dp0dashboard.py"
    timeout /t 2 /nobreak >nul
)
start "" "http://localhost:5555"
