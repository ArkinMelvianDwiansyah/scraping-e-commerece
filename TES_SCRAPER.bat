@echo off
title APS Multi-Marketplace Scraper (Tokopedia & Shopee) - Live Test
cls
echo ============================================================
echo         APS (Automated Price Scraping) - TEST RUNNER
echo ============================================================
echo.

set BASE_DIR=%~dp0
set PYTHON_EXE=%BASE_DIR%..\.venv\Scripts\python.exe
if not exist "%PYTHON_EXE%" set PYTHON_EXE=%BASE_DIR%.venv\Scripts\python.exe
set SCRIPT_PATH=%BASE_DIR%run_scrape.py

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual Environment Python tidak ditemukan di:
    echo %PYTHON_EXE%
    echo Pastikan virtual environment .venv sudah terpasang.
    pause
    exit /b
)

set PYTHONPATH=%BASE_DIR%

"%PYTHON_EXE%" "%SCRIPT_PATH%" %*

echo.
echo ============================================================
echo Pengujian selesai. Tekan sembarang tombol untuk keluar.
echo ============================================================
pause >nul
