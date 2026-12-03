@echo off
title PDF Converter Launcher

set "ROOT=%~dp0"

echo Starting PDF Converter...

echo Starting Flask Backend...
start "PDF Backend" cmd /k "cd /d ""%ROOT%backend"" && ""%ROOT%backend\.venv\Scripts\python.exe"" app.py"

timeout /t 3 /nobreak >nul

echo Starting React Frontend...
start "PDF Frontend" cmd /k "cd /d ""%ROOT%frontend"" && npm.cmd run dev"

echo Waiting for website...
timeout /t 10 /nobreak >nul

echo Opening PDF Converter...
start "" "http://localhost:5173"

echo Website launched!
exit