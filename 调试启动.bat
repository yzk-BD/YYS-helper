@echo off
chcp 936 >nul
set "PKG=%~dp0"
set "PY=%PKG%runtime\python312\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" "%PKG%_bootstrap.py"
"%PY%" "%PKG%helper_720p\main.py"
pause