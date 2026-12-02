@echo off
setlocal
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    python -m venv venv
    if errorlevel 1 exit /b 1
    venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 exit /b 1
)

venv\Scripts\python.exe manage.py migrate
if errorlevel 1 exit /b 1

venv\Scripts\python.exe manage.py setup_demo_accounts
if errorlevel 1 exit /b 1

echo.
echo Open http://127.0.0.1:8000/ in your browser.
set "FORENSIC_LAN_IP="
for /f "delims=" %%I in ('powershell -NoProfile -Command "(Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.IPv4Address } | Select-Object -First 1).IPv4Address[0].IPAddress"') do set "FORENSIC_LAN_IP=%%I"
if defined FORENSIC_LAN_IP (
    echo For phones on the same Wi-Fi, use http://%FORENSIC_LAN_IP%:8000/
    echo.
)
venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
