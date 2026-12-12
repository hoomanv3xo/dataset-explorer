@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    echo Run setup-dataset-explorer.bat first.
    pause
    exit /b 1
)

rem Flask API in its own window (close that window to stop it)
start "Dataset explorer API" cmd /k "call .venv\Scripts\activate.bat && cd backend && python app.py"

rem Vue dev server in this window
call ".venv\Scripts\activate.bat"
cd frontend
call npm run dev -- --open

pause
endlocal
