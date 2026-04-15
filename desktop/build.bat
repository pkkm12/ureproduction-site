@echo off
chcp 65001 >nul
title Trap Studio Pro - Installation
color 0F

echo.
echo  ========================================
echo   TRAP STUDIO PRO - Installation
echo  ========================================
echo.

:: Verify Python
echo [1/5] Verification de Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  ERREUR: Python n'est pas installe !
    echo  Telecharge Python depuis: https://www.python.org/downloads/
    echo  IMPORTANT: Coche "Add Python to PATH" pendant l'installation
    echo.
    pause
    exit /b 1
)
python --version
echo  OK
echo.

:: Verify Node.js
echo [2/5] Verification de Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  ERREUR: Node.js n'est pas installe !
    echo  Telecharge Node.js depuis: https://nodejs.org/
    echo  Prends la version LTS
    echo.
    pause
    exit /b 1
)
node --version
echo  OK
echo.

:: Install Python dependencies
echo [3/5] Installation des dependances Python...
cd /d "%~dp0..\backend"
if exist "requirements-desktop.txt" (
    pip install -r requirements-desktop.txt --quiet
) else (
    pip install -r requirements.txt --quiet
)
if errorlevel 1 (
    echo  ERREUR: Probleme installation Python
    pause
    exit /b 1
)
echo  OK
echo.

:: Build React frontend
echo [4/5] Construction du frontend React...
cd /d "%~dp0..\frontend"
if not exist "node_modules" (
    call npm install
)
set REACT_APP_BACKEND_URL=http://localhost:8001
call npm run build
if errorlevel 1 (
    echo  ERREUR: Build frontend echoue
    pause
    exit /b 1
)

:: Copy build to backend/static
echo  Copie des fichiers...
if exist "%~dp0..\backend\static" rmdir /s /q "%~dp0..\backend\static"
xcopy /s /e /q /y "%~dp0..\frontend\build\*" "%~dp0..\backend\static\"
echo  OK
echo.

:: Install Electron dependencies and build
echo [5/5] Construction de l'application desktop...
cd /d "%~dp0"
if not exist "node_modules" (
    call npm install
)
call npm run build:win
if errorlevel 1 (
    echo  ERREUR: Build Electron echoue
    pause
    exit /b 1
)

echo.
echo  ========================================
echo   INSTALLATION TERMINEE !
echo  ========================================
echo.
echo  L'installateur se trouve dans:
echo  %~dp0dist\
echo.
echo  Double-clique sur "Trap Studio Pro Setup.exe"
echo  pour installer l'application.
echo.
echo  ========================================
echo.

:: Open the dist folder
explorer "%~dp0dist"
pause
