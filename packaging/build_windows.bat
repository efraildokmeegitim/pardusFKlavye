@echo off
setlocal
cd /d "%~dp0\.."

python -m pip install --upgrade pyinstaller PyQt6
if errorlevel 1 (
    echo PyInstaller veya PyQt6 kurulumu basarisiz oldu.
    pause
    exit /b 1
)

python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --noconsole ^
  --onefile ^
  --name "PardusFKlavye" ^
  --icon "assets\pardus-f-klavye.ico" ^
  --add-data "pardus_f_klavye\data\adalet_metinleri.json;pardus_f_klavye\data" ^
  --add-data "assets\pardus-f-klavye.svg;assets" ^
  --add-data "assets\pardus-f-klavye.ico;assets" ^
  run.py

echo.
echo Windows EXE olusturuldu: dist\PardusFKlavye.exe
pause
