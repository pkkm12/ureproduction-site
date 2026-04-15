@echo off
chcp 65001 >nul
title Trap Studio Pro
color 0F

echo.
echo  TRAP STUDIO PRO - Lancement rapide
echo.

:: Python deps
echo  [1/3] Dependances Python...
cd /d "%~dp0..\backend"
if exist "requirements-desktop.txt" (
    pip install -r requirements-desktop.txt -q 2>nul
) else (
    pip install -r requirements.txt -q 2>nul
)
echo  [OK]

:: Build frontend if needed
echo  [2/3] Verification du frontend...
if not exist "%~dp0..\backend\static\index.html" (
    echo  Frontend non compile, build en cours...
    cd /d "%~dp0..\frontend"
    if not exist "node_modules" call npm install
    set REACT_APP_BACKEND_URL=
    call npm run build
    if exist "%~dp0..\backend\static" rmdir /s /q "%~dp0..\backend\static"
    mkdir "%~dp0..\backend\static"
    xcopy /s /e /q /y "build\*" "%~dp0..\backend\static\" >nul
    echo  Frontend compile !
) else (
    echo  Frontend deja compile [OK]
)

:: Electron deps
echo  [3/3] Lancement...
cd /d "%~dp0"
if not exist "node_modules" call npm install

echo.
echo  Trap Studio Pro demarre...
echo  (Ferme cette fenetre pour arreter)
echo.
call npm start
