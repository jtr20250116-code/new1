@echo off
setlocal

where py >nul 2>nul
if %errorlevel% neq 0 (
  echo [ERROR] Python launcher ^("py"^) not found. Install Python 3.10+ first.
  exit /b 1
)

py -m pip install --upgrade pip
if %errorlevel% neq 0 exit /b 1

py -m pip install -r requirements.txt
if %errorlevel% neq 0 exit /b 1

py -m PyInstaller --onefile --name GameAudioAutoClicker main.py
if %errorlevel% neq 0 exit /b 1

echo.
echo Build success. EXE is in dist\GameAudioAutoClicker.exe
endlocal
