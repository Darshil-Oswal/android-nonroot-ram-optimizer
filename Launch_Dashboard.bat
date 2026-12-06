@echo off
setlocal EnableExtensions
title Vivo ^& iQOO Non-Root Optimizer Dashboard

cd /d "%~dp0"

echo ================================================================
echo   Vivo ^& iQOO Non-Root Performance Optimizer (Zero-Dependency)
echo ================================================================
echo.

REM --- 1. Locate Python 3.10+ ---
set "PY_CMD="
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PY_CMD=python"
) else (
    py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        set "PY_CMD=py -3"
    )
)

if not defined PY_CMD (
    echo [ERROR] Python 3.10 or newer was not found on this PC.
    echo.
    echo How to fix in 1 minute:
    echo   1. Download Python 3.10+ from: https://www.python.org/downloads/
    echo   2. Run the installer and CHECK "Add python.exe to PATH".
    echo   3. Double-click Launch_Dashboard.bat again.
    echo.
    pause
    exit /b 1
)

for /f "delims=" %%v in ('%PY_CMD% -c "import sys; print(sys.version.split()[0])"') do set "PY_VER=%%v"
echo [OK] Python %PY_VER% detected (%PY_CMD%).

REM --- 2. Locate ADB (platform-tools\, bin\, or PATH) ---
set "ADB_FOUND="
if exist "%~dp0platform-tools\adb.exe" set "ADB_FOUND=%~dp0platform-tools\adb.exe"
if not defined ADB_FOUND if exist "%~dp0bin\adb.exe" set "ADB_FOUND=%~dp0bin\adb.exe"
if not defined ADB_FOUND (
    for /f "delims=" %%a in ('where adb 2^>nul') do (
        if not defined ADB_FOUND set "ADB_FOUND=%%a"
    )
)

if not defined ADB_FOUND (
    echo [ERROR] Android Platform Tools ^(adb.exe^) was not found.
    echo.
    echo How to fix in 1 minute:
    echo   1. Download official Android Platform Tools for Windows:
    echo      https://developer.android.com/tools/releases/platform-tools
    echo   2. Extract the zip so "platform-tools\adb.exe" sits inside this folder:
    echo      %~dp0platform-tools\adb.exe
    echo      ^(OR add your platform-tools folder to Windows PATH^)
    echo   3. On your phone: Enable USB Debugging in Developer Options,
    echo      plug in USB, and tap "Allow USB debugging".
    echo   4. Double-click Launch_Dashboard.bat again.
    echo.
    pause
    exit /b 1
)

echo [OK] ADB detected: %ADB_FOUND%
echo.
echo Starting local dashboard at http://127.0.0.1:8765 ...
echo ^(Press Ctrl+C in this window to stop the server^)
echo.

%PY_CMD% start.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Dashboard exited with error code %ERRORLEVEL%.
    pause
    exit /b %ERRORLEVEL%
)

endlocal
