@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "..\runtime\python312\python.exe" "..\runtime\python312\python.exe" "..\_bootstrap.py"
start "" "..\refs_oas\.venv\Scripts\pythonw.exe" "%~dp0main.py"