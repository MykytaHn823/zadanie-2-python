@echo off
setlocal
if not exist ".venv\Scripts\python.exe" (
    echo Chyba: Virtualne prostredie .venv nebolo najdene.
    exit /b 1
)

".venv\Scripts\python.exe" build_exe.py
if errorlevel 1 exit /b %errorlevel%

echo Hotovo: dist\Zadanie2_Python.exe
