@echo off
title APS - Setup Database (Admin & Sales)
cls
set BASE_DIR=%~dp0
set PYTHON_EXE=%BASE_DIR%..\.venv\Scripts\python.exe
if not exist "%PYTHON_EXE%" set PYTHON_EXE=%BASE_DIR%.venv\Scripts\python.exe

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Virtual Environment Python tidak ditemukan!
    pause
    exit /b 1
)

set PYTHONPATH=%BASE_DIR%
"%PYTHON_EXE%" "%BASE_DIR%setup_database.py"
echo.
pause
