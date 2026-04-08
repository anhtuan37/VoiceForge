# VoiceForge - Tao shortcut tren Desktop
# Chay: chuot phai -> Run with PowerShell

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  VoiceForge - Tao Icon tren Desktop" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

$PYTHONW = "D:\VoiceForge\.venv\Scripts\pythonw.exe"
$APP     = "D:\VoiceForge\voiceforge_app.py"
$ICO     = "D:\VoiceForge\voiceforge.ico"
$LNK     = "$env:USERPROFILE\Desktop\VoiceForge.lnk"

# Kiem tra file ton tai
if (-not (Test-Path $PYTHONW)) {
    Write-Host "  [LOI] Khong tim thay: $PYTHONW" -ForegroundColor Red
    Write-Host "  Hay chay VoiceForge_Setup.py truoc!" -ForegroundColor Yellow
    Read-Host "`nNhan Enter de dong"
    exit 1
}

Write-Host "  Dang tao shortcut..." -ForegroundColor White

try {
    $WS  = New-Object -ComObject WScript.Shell
    $LNKObj = $WS.CreateShortcut($LNK)
    $LNKObj.TargetPath       = $PYTHONW
    $LNKObj.Arguments        = "`"$APP`""
    $LNKObj.WorkingDirectory = "D:\VoiceForge"
    $LNKObj.Description      = "VoiceForge v2.0 - Text to Speech"
    if (Test-Path $ICO) {
        $LNKObj.IconLocation = "$ICO,0"
    }
    $LNKObj.Save()

    if (Test-Path $LNK) {
        Write-Host ""
        Write-Host "  [OK] THANH CONG!" -ForegroundColor Green
        Write-Host "  Icon VoiceForge da xuat hien tren Desktop!" -ForegroundColor Green
        Write-Host "  Bam dup vao icon la mo tool ngay." -ForegroundColor White
    }
} catch {
    Write-Host "  [LOI] $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Read-Host "Nhan Enter de dong"
