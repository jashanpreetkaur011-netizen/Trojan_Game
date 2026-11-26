@echo off
setlocal
cd /d "%~dp0"

echo ================================================
echo PythonSuperMario - Windows build
echo ================================================

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Windows virtual environment not found.
    echo Create it with: py -m venv .venv
    exit /b 1
)

".venv\Scripts\python.exe" -m pip show pygame >nul 2>&1
if errorlevel 1 (
    echo ERROR: pygame is not installed in .venv.
    echo Install the project's dependencies first.
    exit /b 1
)

".venv\Scripts\python.exe" -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo ERROR: PyInstaller is not installed in .venv.
    exit /b 1
)

".venv\Scripts\python.exe" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    SuperMario.spec

if errorlevel 1 (
    echo ERROR: Build failed.
    exit /b 1
)

if exist "dist\SuperMario\_internal\resources" (
    xcopy /E /I /Y "dist\SuperMario\_internal\resources" "dist\SuperMario\resources" >nul 2>&1
)
if exist "dist\SuperMario\_internal\source" (
    xcopy /E /I /Y "dist\SuperMario\_internal\source" "dist\SuperMario\source" >nul 2>&1
)

if not exist "dist\SuperMario\SuperMario.exe" (
    echo ERROR: Expected executable was not created.
    exit /b 1
)

echo.
echo Build succeeded.
echo Executable: dist\SuperMario\SuperMario.exe
echo.
pause