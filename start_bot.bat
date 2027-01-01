@echo off
chcp 65001 > nul
title Discord Music Bot

echo ========================================================
echo        Discord Music Bot is Starting...
echo ========================================================
echo.

REM 1. Check and install Python dependencies
echo [1/3] Checking dependencies...
python -m pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install Python packages.
    pause
    exit /b %errorlevel%
)
echo [OK] Dependencies checked.

REM 2. Check and download FFmpeg if missing
echo.
echo [2/3] Checking FFmpeg for audio streaming...
python download_ffmpeg.py
echo.

REM 3. Run Discord Bot
echo [3/3] Starting bot...
echo ========================================================
python main.py
echo ========================================================
echo.
pause
