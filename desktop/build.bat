@echo off
chcp 65001 >nul
title Trap Studio Pro - Build Desktop
color 0F

echo.
echo  ========================================
echo   TRAP STUDIO PRO - Build Desktop .exe
echo  ========================================
echo.

:: ---- STEP 1: Check Python ----
echo [1/6] Verification de Python...
python --version >nul 2>&1
if errorlevel 1 (
    py --version >nul 2>&1
    if errorlevel 1 (
        echo.
        echo  ERREUR: Python n'est pas installe !
        echo.
        echo  1. Va sur https://www.python.org/downloads/
        echo  2. Telecharge Python 3.10 ou plus recent
        echo  3. IMPORTANT: Coche "Add Python to PATH"
        echo  4. Relance ce script apres l'installation
        echo.
        pause
        exit /b 1
    )
)
python --version 2>nul || py --version 2>nul
echo  [OK]
echo.

:: ---- STEP 2: Check Node.js ----
echo [2/6] Verification de Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  ERREUR: Node.js n'est pas installe !
    echo.
    echo  1. Va sur https://nodejs.org/
    echo  2. Telecharge la version LTS
    echo  3. Installe avec les options par defaut
    echo  4. Relance ce script apres l'installation
    echo.
    pause
    exit /b 1
)
node --version
echo  [OK]
echo.

:: ---- STEP 3: Install Python dependencies ----
echo [3/6] Installation des dependances Python...
cd /d "%~dp0..\backend"
if exist "requirements-desktop.txt" (
    echo  Fichier: requirements-desktop.txt
    pip install -r requirements-desktop.txt
) else (
    echo  Fichier: requirements.txt
    pip install -r requirements.txt
)
if errorlevel 1 (
    echo.
    echo  ERREUR: Installation Python echouee
    echo  Essaye: pip install --upgrade pip
    pause
    exit /b 1
)
echo  [OK]
echo.

:: ---- STEP 4: Build React frontend ----
echo [4/6] Construction du frontend React...
cd /d "%~dp0..\frontend"
if not exist "node_modules" (
    echo  npm install en cours...
    call npm install
    if errorlevel 1 (
        echo  ERREUR: npm install echoue
        pause
        exit /b 1
    )
)
echo  Build React en cours (1-2 minutes)...
set REACT_APP_BACKEND_URL=
call npm run build
if errorlevel 1 (
    echo.
    echo  ERREUR: Build frontend echoue
    pause
    exit /b 1
)
echo  [OK]
echo.

:: ---- STEP 5: Copy frontend build to backend/static ----
echo [5/6] Copie du frontend dans backend...
cd /d "%~dp0"
if exist "%~dp0..\backend\static" (
    rmdir /s /q "%~dp0..\backend\static"
)
mkdir "%~dp0..\backend\static"
xcopy /s /e /q /y "%~dp0..\frontend\build\*" "%~dp0..\backend\static\" >nul
if errorlevel 1 (
    echo  ERREUR: Copie echouee
    pause
    exit /b 1
)
echo  Frontend copie dans backend\static\
echo  [OK]
echo.

:: ---- STEP 6: Build Electron app ----
echo [6/6] Construction de l'application Electron...
cd /d "%~dp0"
if not exist "node_modules" (
    echo  npm install Electron...
    call npm install
    if errorlevel 1 (
        echo  ERREUR: npm install Electron echoue
        pause
        exit /b 1
    )
)
echo  Build .exe en cours (3-5 minutes)...
call npm run build:win
if errorlevel 1 (
    echo.
    echo  ERREUR: Build Electron echoue
    pause
    exit /b 1
)

echo.
echo  ========================================
echo.
echo   BUILD TERMINE AVEC SUCCES !
echo.
echo   L'installateur se trouve dans :
echo   %~dp0dist\
echo.
echo   Cherche le fichier :
echo   "Trap Studio Pro Setup 4.0.0.exe"
echo.
echo   Double-clique dessus pour installer.
echo.
echo  ========================================
echo.

start "" "%~dp0dist"
pause
