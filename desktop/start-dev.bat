@echo off
chcp 65001 >nul
title Trap Studio Pro - Mode Developpement
color 0F

echo.
echo  TRAP STUDIO PRO - Lancement rapide
echo.

:: Install Python deps
cd /d "%~dp0..\backend"
if exist "requirements-desktop.txt" (
    pip install -r requirements-desktop.txt --quiet 2>nul
) else (
    pip install -r requirements.txt --quiet 2>nul
)

:: Build frontend if needed
cd /d "%~dp0..\frontend"
if not exist "build" (
    echo  Construction du frontend...
    set REACT_APP_BACKEND_URL=http://localhost:8001
    call npm install
    call npm run build
    xcopy /s /e /q /y "build\*" "%~dp0..\backend\static\"
)

:: Install Electron deps
cd /d "%~dp0"
if not exist "node_modules" (
    call npm install
)

:: Launch
echo  Lancement de Trap Studio Pro...
call npm start
