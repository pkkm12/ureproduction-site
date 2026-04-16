@echo off
chcp 65001 >nul
title BeatmakerKiller
color 0F

echo.
echo  ============================================
echo       BEATMAKERKILLER - Lancement
echo  ============================================
echo.

:: Check frontend build
if not exist "%~dp0..\backend\static\index.html" (
    echo  ERREUR: Le frontend n'est pas compile.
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
        echo  ERREUR: Python non installe
        echo  Telecharge: https://www.python.org/downloads/
        echo  Coche "Add Python to PATH"
        pause
        exit /b 1
    )
)

:: Set environment
cd /d "%~dp0..\backend"
set DESKTOP_MODE=true
set CORS_ORIGINS=*
set TRAP_DATA_DIR=%USERPROFILE%\.beatmakerkiller

:: Create data dir
if not exist "%TRAP_DATA_DIR%" mkdir "%TRAP_DATA_DIR%"

:: Load .env.desktop if exists
if exist ".env.desktop" (
    for /f "usebackq tokens=1,* delims==" %%a in (".env.desktop") do (
        if not "%%a"=="" if not "%%b"=="" set "%%a=%%b"
    )
)

:: Load .env for API keys
if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
        if not "%%a"=="" if not "%%b"=="" set "%%a=%%b"
    )
)

echo  Serveur: http://localhost:8001
echo.

:: Open browser after 3 seconds
start "" /b cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:8001"

echo  BeatmakerKiller demarre...
echo  Ferme cette fenetre pour arreter.
echo.

:: Start server
%PYTHON_CMD% -m uvicorn server:app --host 127.0.0.1 --port 8001

pause
