@echo off
title APS Web Dashboard & API Server (Port 8000)
cls
echo ============================================================
echo      APS PLATFORM - WEB DASHBOARD DAN REST API SERVER
echo ============================================================
echo.

set BASE_DIR=%~dp0
set PYTHON_EXE=%BASE_DIR%..\.venv\Scripts\python.exe
if not exist "%PYTHON_EXE%" set PYTHON_EXE=%BASE_DIR%.venv\Scripts\python.exe

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual Environment Python tidak ditemukan!
    echo Jalankan instalasi dependensi terlebih dahulu.
    pause
    exit /b
)

set PYTHONPATH=%BASE_DIR%

if exist "%BASE_DIR%node_modules" (
    echo [*] Memeriksa kompilasi Tailwind CSS lokal...
    call npm run build:css
)

echo [*] Menjalankan APS Web Server di http://localhost:8000 ...
echo [*] Membuka browser otomatis...
start http://localhost:8000

"%PYTHON_EXE%" -m uvicorn aps.web.app:app --host 127.0.0.1 --port 8000 --reload
pause
