@echo off
title Testcase Generator GUI
cd /d "%~dp0"

echo Starting Testcase Generator GUI...

where py >nul 2>&1
if %ERRORLEVEL% equ 0 (
    py gui.py
    goto end
)

where python >nul 2>&1
if %ERRORLEVEL% equ 0 (
    python gui.py
    goto end
)

echo [ERROR] Neither 'py' nor 'python' was found in your PATH.
echo Please install Python 3.10+ or add Python to your PATH.
pause

:end
