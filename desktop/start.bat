@echo off
chcp 65001 >nul
title Trap Studio Pro
color 0F

echo.
echo  ============================================
echo       TRAP STUDIO PRO - Lancement
echo  ============================================
echo.

:: Check if frontend is built
if not exist "%~dp0..\backend\static\index.html" (
    echo  Le frontend n'est pas compile.
    echo  Lance d'abord: build.bat
    echo.
    pause
    exit /b 1
)

:: Find Python
set PYTHON_CMD=python
python --version >nul 2>&1
if errorlevel 1 (
    set PYTHON_CMD=py
    py --version >nul 2>&1
    if errorlevel 1 (
        echo  ERREUR: Python non trouve
        echo  Installe Python depuis python.org
        pause
        exit /b 1
    )
)

:: Start backend
echo  Demarrage du serveur...
echo.
cd /d "%~dp0..\backend"

:: Set desktop mode
set DESKTOP_MODE=true
set CORS_ORIGINS=*
set TRAP_DATA_DIR=%USERPROFILE%\.trapstudiopro

:: Create data dir
if not exist "%TRAP_DATA_DIR%" mkdir "%TRAP_DATA_DIR%"

:: Load .env if exists
if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
        set "%%a=%%b"
    )
)

echo  Serveur: http://localhost:8001
echo  Ouvre ton navigateur sur cette adresse
echo.
echo  Pour arreter: ferme cette fenetre
echo.

:: Open browser after 3 seconds
start "" /b cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:8001"

:: Start server (blocking)
%PYTHON_CMD% -m uvicorn server:app --host 127.0.0.1 --port 8001

pause
