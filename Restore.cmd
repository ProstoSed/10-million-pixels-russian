@echo off
cd /d "%~dp0"
if "%~1"=="" (
    "10MP-Russian.exe" restore
) else (
    "10MP-Russian.exe" restore "%~1"
)
pause
