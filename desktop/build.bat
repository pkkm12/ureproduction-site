@echo off
chcp 65001 >nul
title BeatmakerKiller - Build
color 0F

echo.
echo  ============================================
echo       BEATMAKERKILLER - Build
echo  ============================================
echo.

:: ---- Check Python ----
echo  [1/3] Python...
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo  ERREUR: Python manquant
        echo  Telecharge: https://www.python.org/downloads/
        echo  Coche "Add Python to PATH"
        pause
        exit /b 1
    )
)
echo  OK
echo.

:: ---- Check Node ----
echo  [2/3] Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo  ERREUR: Node.js manquant
    echo  Telecharge: https://nodejs.org/ (LTS)
    pause
    exit /b 1
)
echo  OK
echo.

:: ---- Python deps ----
echo  [3/3] Dependances Python...
cd /d "%~dp0..\backend"
pip install -r requirements-desktop.txt -q
echo  OK
echo.

:: ---- Frontend ----
if not exist "%~dp0..\backend\static\index.html" (
    echo  Construction du frontend...
    cd /d "%~dp0"
    node build-frontend.js
    if errorlevel 1 (
        echo  ERREUR: Build echoue
        pause
        exit /b 1
    )
) else (
    echo  Frontend deja compile.
)

echo.
echo  ============================================
echo   BUILD TERMINE !
echo.
echo   Lance start.bat pour demarrer.
echo  ============================================
echo.
pause
