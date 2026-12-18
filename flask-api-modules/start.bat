@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    echo Python launcher "py" was not found. Install Python 3 and add it to PATH.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3 -m venv .venv
    if errorlevel 1 goto error
)

.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error

.venv\Scripts\python.exe -m flask --app main init-db
if errorlevel 1 goto error

echo.
echo Application is starting: http://127.0.0.1:5000
echo Press Ctrl+C to stop.
.venv\Scripts\python.exe main.py
goto end

:error
echo.
echo Startup failed. Check the error messages above.
pause
:end
endlocal
