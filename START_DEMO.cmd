@echo off
cd /d "%~dp0"
set "DEMO_PYTHON=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%DEMO_PYTHON%" set "DEMO_PYTHON=python"
"%DEMO_PYTHON%" scripts\launch_demo.py
if errorlevel 1 (
  echo.
  echo The demo could not start. Check the message above.
  pause
)
