@echo off
title PDF Converter - Launching Backend and Frontend
echo Starting Flask Backend on http://127.0.0.1:5000 ...
start "PDF Converter - Flask Backend" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe app.py"
timeout /t 2 /nobreak >nul
echo Starting Vite Frontend on http://localhost:5173 ...
start "PDF Converter - Vite Frontend" cmd /k "cd /d "%~dp0frontend" && npm.cmd run dev"
echo.
echo Both servers are starting in separate windows.
echo Open http://localhost:5173 in your browser.
