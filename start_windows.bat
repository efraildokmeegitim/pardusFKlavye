@echo off
setlocal
cd /d "%~dp0"

python -c "import PyQt6" >nul 2>&1
if errorlevel 1 (
    echo PyQt6 bulunamadi. Kuruluyor...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Kurulum basarisiz oldu. Lutfen Python 3.10+ ve pip kurulu oldugundan emin olun.
        pause
        exit /b 1
    )
)

python run.py
