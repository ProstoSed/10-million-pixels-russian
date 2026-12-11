@echo off
cd /d "%~dp0"
if "%~1"=="" (
    "10MP-Russian.exe" install
) else (
    "10MP-Russian.exe" install "%~1"
)
pause
