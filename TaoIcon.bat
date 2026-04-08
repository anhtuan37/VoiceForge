@echo off
title Tao Icon VoiceForge tren Desktop
color 0A
echo.
echo  Dang tao icon VoiceForge tren Desktop...
echo.

set "PYTHONW=D:\VoiceForge\.venv\Scripts\pythonw.exe"
set "APP=D:\VoiceForge\voiceforge_app.py"
set "ICO=D:\VoiceForge\voiceforge.ico"
set "LNK=%USERPROFILE%\Desktop\VoiceForge.lnk"

if not exist "%PYTHONW%" (
    echo  [LOI] Khong tim thay: %PYTHONW%
    echo  Vui long chay VoiceForge_Setup.py truoc!
    pause & exit
)

echo  Tao shortcut...

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%LNK%'); $s.TargetPath = '%PYTHONW%'; $s.Arguments = '\"%APP%\"'; $s.WorkingDirectory = 'D:\VoiceForge'; $s.IconLocation = '%ICO%,0'; $s.Description = 'VoiceForge v2.0'; $s.Save()"

if exist "%LNK%" (
    echo.
    echo  [OK] Icon VoiceForge da xuat hien tren Desktop!
    echo  Bam dup vao icon la mo tool ngay.
) else (
    echo  [LOI] Tao icon that bai!
)
echo.
pause
