@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" launch.py
if errorlevel 1 (
  pause
  exit /b 1
)
