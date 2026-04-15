@echo off
chcp 65001 >nul
title Trap Studio Pro - Build
color 0F

echo.
echo  ============================================
echo       TRAP STUDIO PRO - Build Desktop
echo  ============================================
echo.

:: ---- Check Python ----
echo  [1/4] Python...
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo.
        echo  ERREUR: Python manquant
        echo  Telecharge: https://www.python.org/downloads/
        echo  Coche "Add Python to PATH" !
        echo.
        pause
        exit /b 1
    )
)
python --version 2>nul || py --version 2>nul
echo.

:: ---- Check Node ----
echo  [2/4] Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  ERREUR: Node.js manquant
    echo  Telecharge: https://nodejs.org/ (version LTS)
    echo.
    pause
    exit /b 1
)
node --version
echo.

:: ---- Python deps ----
echo  [3/4] Dependances Python...
cd /d "%~dp0..\backend"
if exist "requirements-desktop.txt" (
    pip install -r requirements-desktop.txt -q
) else (
    pip install -r requirements.txt -q
)
echo  OK
echo.

:: ---- Frontend build (via Node script) ----
echo  [4/4] Construction du frontend...
echo  (Peut prendre 3-5 minutes la premiere fois)
echo.
cd /d "%~dp0"
node build-frontend.js
if errorlevel 1 (
    echo.
    echo  ERREUR: Build frontend echoue
    echo.
    echo  Essaye manuellement:
    echo    cd frontend
    echo    npm install --legacy-peer-deps
    echo    npx craco build
    echo.
    pause
    exit /b 1
)

echo.
echo  ============================================
echo.
echo   BUILD TERMINE !
echo.
echo   Pour lancer l'application:
echo     Double-clique sur start.bat
echo.
echo  ============================================
echo.
pause
