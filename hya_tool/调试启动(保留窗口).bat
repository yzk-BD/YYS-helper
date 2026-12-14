@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "..\runtime\python312\python.exe" "..\runtime\python312\python.exe" "..\_bootstrap.py"
"..\refs_oas\.venv\Scripts\python.exe" "%~dp0main.py"
pause