@echo off
title Cap Nhat VoiceForge Backend
color 0A
echo.
echo  =========================================
echo   VoiceForge - Cap nhat Backend
echo  =========================================
echo.

set "APP=D:\VoiceForge"
set "DL=%USERPROFILE%\Downloads"
set "SRC=%DL%\voiceforge_backend.py"

if not exist "%SRC%" (
    echo  [LOI] Khong tim thay voiceforge_backend.py trong Downloads!
    pause & exit
)

echo  Tat process cu...
taskkill /f /im pythonw.exe 2>nul
timeout /t 3 /nobreak >nul

echo  Cap nhat backend...
copy /y "%SRC%" "%APP%\voiceforge_backend.py"
echo  [OK] Cap nhat xong!

echo  Mo lai VoiceForge...
timeout /t 1 /nobreak >nul
"%APP%\.venv\Scripts\pythonw.exe" "%APP%\voiceforge_app.py"

echo.
pause
