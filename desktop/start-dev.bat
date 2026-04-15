@echo off
chcp 65001 >nul
title Trap Studio Pro - Lancement rapide
color 0F

echo.
echo  ========================================
echo   TRAP STUDIO PRO - Lancement rapide
echo  ========================================
echo.

:: Install Python deps
echo  Installation des dependances Python...
cd /d "%~dp0..\backend"
if exist "requirements-desktop.txt" (
    pip install -r requirements-desktop.txt -q
) else (
    pip install -r requirements.txt -q
)
echo  [OK]
echo.

:: Build frontend if not already done
cd /d "%~dp0..\frontend"
if not exist "build" (
    echo  Premiere utilisation : build du frontend...
    if not exist "node_modules" (
        call npm install
    )
    set REACT_APP_BACKEND_URL=http://localhost:8001
    call npm run build
    if exist "%~dp0..\backend\static" rmdir /s /q "%~dp0..\backend\static"
    xcopy /s /e /q /y "build\*" "%~dp0..\backend\static\" >nul
    echo  [OK]
) else (
    if not exist "%~dp0..\backend\static" (
        xcopy /s /e /q /y "build\*" "%~dp0..\backend\static\" >nul
    )
)
echo.

:: Install Electron deps
cd /d "%~dp0"
if not exist "node_modules" (
    echo  Installation d'Electron...
    call npm install
)

:: Launch
echo  Lancement de Trap Studio Pro...
echo  (Ferme cette fenetre pour arreter l'application)
echo.
call npm start
