@echo off
setlocal
cd /d "%~dp0"

if not exist "requirements.txt" (
  echo Fehler: requirements.txt nicht gefunden.
  pause
  exit /b 1
)
if not exist "main.py" (
  echo Fehler: main.py nicht gefunden.
  pause
  exit /b 1
)

python -m pip install --upgrade pip
if errorlevel 1 goto :fail
python -m pip install -r requirements.txt
if errorlevel 1 goto :fail

python -m PyInstaller --noconfirm --onefile --windowed --name WebRadio main.py
if errorlevel 1 goto :fail

echo.
echo Build fertig. Executable: "%cd%\dist\WebRadio.exe"
pause
exit /b 0

:fail
echo.
echo Build fehlgeschlagen.
pause
exit /b 1
