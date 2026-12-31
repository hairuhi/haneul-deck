@echo off
chcp 65001 >nul
title 하늘덱 (Haneul Deck) - Windows 11
cd /d "%~dp0"

python -c "import aiohttp, customtkinter, psutil, qrcode, pystray, PIL" 2>nul
if errorlevel 1 (
    echo [하늘덱] 필요한 Python 패키지를 설치하는 중...
    pip install -r requirements.txt
)

python main.py %*
