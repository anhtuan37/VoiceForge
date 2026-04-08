@echo off
title Cai Dat bitsandbytes cho VoiceForge
color 0A
echo.
echo  ================================================
echo   Cai dat bitsandbytes (8-bit quantization)
echo   Giam VRAM tu ~16GB xuong ~8GB cho Clone Voice
echo  ================================================
echo.

set "PIP=D:\VoiceForge\.venv\Scripts\pip.exe"

if not exist "%PIP%" (
    echo  [LOI] Khong tim thay pip tai: %PIP%
    pause & exit
)

echo  Dang cai bitsandbytes...
"%PIP%" install bitsandbytes -q
echo  Dang cai accelerate...
"%PIP%" install accelerate -q

echo.
echo  [OK] Hoan tat! Khoi dong lai VoiceForge.
echo.
pause
