@echo off
setlocal
rem ONE-TIME setup. Run once from this folder, then use run-dataset-explorer.bat.
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 goto :error
)
call ".venv\Scripts\activate.bat"

echo Installing Python packages...
pip install -r backend\requirements.txt nodeenv
if errorlevel 1 goto :error

if not exist ".venv\Scripts\node.exe" (
    echo Installing Node.js into the virtual environment...
    nodeenv -p --node=20.18.0
    if errorlevel 1 goto :error
    call ".venv\Scripts\deactivate.bat"
    call ".venv\Scripts\activate.bat"
)

echo Installing frontend packages...
cd frontend
call npm install
if errorlevel 1 goto :error

echo.
echo Setup complete. Now run run-dataset-explorer.bat
goto :end

:error
echo.
echo Something went wrong. See the messages above.

:end
pause
endlocal
