@echo off
setlocal
set "PYTHONIOENCODING=utf-8"
set "DELL_BUNDLED_PYTHON=%~dp0dell\python\python.exe"
if exist "%~dp0dell\python314\python.exe" set "DELL_BUNDLED_PYTHON=%~dp0dell\python314\python.exe"
"%DELL_BUNDLED_PYTHON%" "%~dp0dell\dell_cli.py" %*
exit /b %errorlevel%
