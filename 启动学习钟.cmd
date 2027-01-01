@echo off
cd /d "%~dp0"
if exist "%USERPROFILE%\.workbuddy\binaries\python\versions\3.13.12\pythonw.exe" (
start "" "%USERPROFILE%\.workbuddy\binaries\python\versions\3.13.12\pythonw.exe" "%~dp0clock.pyw"
) else (
start "" pythonw.exe "%~dp0clock.pyw"
)
