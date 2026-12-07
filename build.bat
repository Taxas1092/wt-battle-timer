@echo off
setlocal EnableExtensions
cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo Python 3.10 or newer was not found.
    echo Install Python from the page opened in your browser, then run this file again.
    start "" "https://www.python.org/downloads/windows/"
    pause
    exit /b 1
)

for /f "tokens=2" %%V in ('python --version 2^>^&1') do set PYTHON_VERSION=%%V
for /f "tokens=1,2 delims=." %%A in ("%PYTHON_VERSION%") do (
    set PY_MAJOR=%%A
    set PY_MINOR=%%B
)
if not "%PY_MAJOR%"=="3" goto :version_error
if %PY_MINOR% LSS 10 goto :version_error
goto :version_ok

:version_error
echo.
echo Python 3.10 or newer is required. Detected: %PYTHON_VERSION%
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1

:version_ok
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 goto :failed
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto :failed
echo Updating pip...
python -m pip install --upgrade pip
if errorlevel 1 goto :failed
echo Installing build dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 goto :failed

echo Creating application icon...
python create_icon.py
if errorlevel 1 goto :failed

pyinstaller --noconfirm --clean --onefile --windowed --name "WT Battle Timer" --icon=icon.ico --add-data "icon.ico;." main.py
if errorlevel 1 goto :failed

copy /y "dist\WT Battle Timer.exe" "WT Battle Timer.exe" >nul
if errorlevel 1 goto :failed
echo.
echo Build completed successfully.
echo File created: "%CD%\WT Battle Timer.exe"
pause
exit /b 0

:failed
echo.
echo Build failed. Read the messages above and run build.bat again after fixing the issue.
pause
exit /b 1
