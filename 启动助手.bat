@echo off
chcp 936 >nul
setlocal
set "PKG=%~dp0"
set "PY=%PKG%runtime\python312\python.exe"
set "PYW=%PKG%runtime\python312\pythonw.exe"
if not exist "%PY%" goto :nopy
"%PY%" "%PKG%_bootstrap.py"
start "" "%PYW%" "%PKG%helper_720p\main.py"
exit /b
:nopy
where pythonw >nul 2>nul || goto :fail
pythonw "%PKG%helper_720p\main.py"
exit /b
:fail
echo 找不到内置 Python（runtime\python312\pythonw.exe），系统里也没有 pythonw。
echo 请确认整个文件夹完整拷贝，不要只拷贝这个 bat。
pause