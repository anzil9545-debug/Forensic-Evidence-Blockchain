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
venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
