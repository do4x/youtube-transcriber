@echo off
echo ============================================
echo   PyTranscriber - Setup
echo ============================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ from python.org
    pause
    exit /b 1
)

:: Create venv
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

:: Activate and install
echo Installing dependencies...
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt

:: Check ffmpeg
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo.
    echo [WARNING] ffmpeg not found on PATH.
    echo   yt-dlp needs ffmpeg to extract audio.
    echo   Install via:  winget install ffmpeg
    echo            or:  choco install ffmpeg
    echo.
)

echo.
echo ============================================
echo   Setup complete!
echo   Run the app:  venv\Scripts\activate.bat ^&^& python main.py
echo ============================================
pause
