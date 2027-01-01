@echo off
rem 学习钟内网网页（独立启动，无需先开学习钟主程序）
start "" pythonw.exe "%~dp0web.py"
timeout /t 1 /nobreak >nul
start "" http://127.0.0.1:8765
