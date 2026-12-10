@echo off
setlocal EnableExtensions
cd /d "%~dp0"

call :find_python
if defined PYTHON_EXE goto :python_ready

echo.
echo Python 3.10 or newer was not found. Attempting to install Python 3.12 automatically...
where winget >nul 2>&1
if errorlevel 1 goto :winget_missing

winget install --id Python.Python.3.12 --exact --silent --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto :install_failed

call :find_python
if defined PYTHON_EXE goto :python_ready
goto :install_failed

:winget_missing
echo.
echo Windows Package Manager (winget) is not available on this PC.
echo Install Python 3.10 or newer from the page opened in your browser.
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1

:install_failed
echo.
echo Python could not be installed automatically.
echo Install Python 3.10 or newer from the page opened in your browser, then run build.bat again.
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1

:python_ready
echo Using Python command: %PYTHON_EXE%

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    call %PYTHON_EXE% -m venv .venv
    if errorlevel 1 goto :failed
)

set "VENV_PYTHON=.venv\Scripts\python.exe"
echo Updating pip...
"%VENV_PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto :failed

echo Installing build dependencies...
"%VENV_PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 goto :failed

echo Creating application icon...
"%VENV_PYTHON%" create_icon.py
if errorlevel 1 goto :failed

echo Building WT Battle Timer.exe...
"%VENV_PYTHON%" -m PyInstaller --noconfirm --clean --onefile --windowed --name "WT Battle Timer" --icon=icon.ico --add-data "icon.ico;." main.py
if errorlevel 1 goto :failed

copy /y "dist\WT Battle Timer.exe" "WT Battle Timer.exe" >nul
if errorlevel 1 goto :exe_in_use
echo.
echo Build completed successfully.
echo File created: "%CD%\WT Battle Timer.exe"
pause
exit /b 0

:exe_in_use
echo.
echo The new EXE was built, but the old "WT Battle Timer.exe" is still running.
echo Close WT Battle Timer completely from its tray menu, then run build.bat again.
pause
exit /b 1

:find_python
set "PYTHON_EXE="
for %%V in (3.13 3.12 3.11 3.10) do (
    if not defined PYTHON_EXE (
        py -%%V -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
        if not errorlevel 1 set "PYTHON_EXE=py -%%V"
    )
)
if defined PYTHON_EXE exit /b 0

python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PYTHON_EXE=python"
exit /b 0

:failed
echo.
echo Build failed. Read the messages above and run build.bat again after fixing the issue.
pause
exit /b 1
