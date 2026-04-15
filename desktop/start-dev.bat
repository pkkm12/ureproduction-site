@echo off
chcp 65001 >nul
title Trap Studio Pro - Electron
color 0F

echo.
echo  TRAP STUDIO PRO - Mode Electron
echo.

:: Check frontend build
if not exist "%~dp0..\backend\static\index.html" (
    echo  Frontend non compile, lance build.bat d'abord
    pause
    exit /b 1
)

:: Install Electron if needed
cd /d "%~dp0"
if not exist "node_modules" (
    echo  Installation d'Electron...
    call npm install
)

echo  Lancement...
call npm start
