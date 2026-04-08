import os, sys, subprocess
from pathlib import Path

PYTHONW = Path("D:/VoiceForge/.venv/Scripts/pythonw.exe")
APP     = Path("D:/VoiceForge/voiceforge_app.py")
ICO     = Path("D:/VoiceForge/voiceforge.ico")
DESKTOP = Path.home() / "Desktop"
LNK     = DESKTOP / "VoiceForge.lnk"

print("="*50)
print("  Tao Icon VoiceForge tren Desktop")
print("="*50)

# Kiem tra files ton tai
if not PYTHONW.exists():
    print(f"\n[LOI] Khong tim thay:\n  {PYTHONW}")
    print("  -> Vui long chay VoiceForge_Setup.py truoc!")
    input("\nNhan Enter de dong...")
    sys.exit(1)

if not APP.exists():
    print(f"\n[LOI] Khong tim thay:\n  {APP}")
    input("\nNhan Enter de dong...")
    sys.exit(1)

print(f"\n  pythonw.exe : {PYTHONW}")
print(f"  app         : {APP}")
print(f"  icon        : {ICO}")
print(f"  desktop     : {DESKTOP}")

# Phuong phap 1: dung pywin32 neu co
try:
    import win32com.client
    ws  = win32com.client.Dispatch("WScript.Shell")
    lnk = ws.CreateShortcut(str(LNK))
    lnk.TargetPath       = str(PYTHONW)
    lnk.Arguments        = f'"{APP}"'
    lnk.WorkingDirectory = "D:\\VoiceForge"
    lnk.Description      = "VoiceForge v2.0 - Text to Speech"
    if ICO.exists():
        lnk.IconLocation = f"{ICO},0"
    lnk.Save()
    print("\n  [OK] Dung win32com - thanh cong!")
except ImportError:
    # Phuong phap 2: dung PowerShell
    print("\n  Dung PowerShell...")
    ico_str = str(ICO).replace("\\","\\\\") if ICO.exists() else ""
    ps = f"""
$ws  = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut('{str(LNK).replace("'","''")}')
$lnk.TargetPath       = '{str(PYTHONW).replace("'","''")}'
$lnk.Arguments        = '"{str(APP).replace("'","''")}"'
$lnk.WorkingDirectory = 'D:\\VoiceForge'
$lnk.Description      = 'VoiceForge v2.0'
$lnk.IconLocation     = '{str(ICO).replace("'","''")+",0"}'
$lnk.Save()
Write-Host "OK"
"""
    r = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        capture_output=True, text=True
    )
    if r.returncode == 0:
        print("  [OK] Dung PowerShell - thanh cong!")
    else:
        print("  PowerShell loi:", r.stderr.strip())
        # Phuong phap 3: viet thu cong file .lnk binary
        print("\n  Thu viet file .lnk thu cong...")
        # Tao VBS launcher thay the
        vbs = DESKTOP / "VoiceForge.vbs"
        vbs_txt = f'CreateObject("WScript.Shell").Run Chr(34) & "{PYTHONW}" & Chr(34) & " " & Chr(34) & "{APP}" & Chr(34), 0, False'
        vbs.write_text(vbs_txt)
        print(f"  [OK] Tao VoiceForge.vbs tren Desktop")
        print("  -> Bam dup vao VoiceForge.vbs la mo tool!")

# Ket qua
if LNK.exists():
    print(f"\n{'='*50}")
    print(f"  HOAN TAT!")
    print(f"  Icon 'VoiceForge.lnk' da xuat hien tren Desktop")
    print(f"  Bam dup vao icon la mo tool ngay!")
    print(f"{'='*50}")
elif (DESKTOP / "VoiceForge.vbs").exists():
    print(f"\n  VoiceForge.vbs da tao tren Desktop")
    print(f"  Bam dup de mo tool!")
else:
    print("\n  [LOI] Khong tao duoc shortcut!")

input("\nNhan Enter de dong...")
