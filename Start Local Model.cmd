@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" local_model.py
if errorlevel 1 pause
