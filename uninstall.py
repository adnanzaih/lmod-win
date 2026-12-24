from pathlib import Path
import os, sys, winreg, json, subprocess
from tkinter import messagebox
root=Path(__file__).resolve().parent
key=r'Software\Microsoft\Windows\CurrentVersion\Uninstall\LmodWin'
with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as reg:
    if Path(winreg.QueryValueEx(reg,'InstallLocation')[0])!=root: sys.exit(1)
if messagebox.askyesno('Uninstall Lmod','Remove the installed Lmod files? Back up edited examples first.'):
    link=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Lmod for Windows.lnk'
    link.unlink(missing_ok=True)
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER,key)
    # Wait until the embedded interpreter releases its DLLs. Keep user-added files.
    script=r"""
Wait-Process -Id $env:LMOD_UNINSTALL_PID -ErrorAction SilentlyContinue
$root = $env:LMOD_UNINSTALL_ROOT
$files = Get-Content -LiteralPath (Join-Path $root 'files.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$dirs = @()
foreach ($name in $files) {
    $file = [IO.Path]::GetFullPath((Join-Path $root $name))
    if (!$file.StartsWith($root + '\',[StringComparison]::OrdinalIgnoreCase)) { continue }
    Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
    $dir = [IO.Path]::GetDirectoryName($file)
    while ($dir.Length -gt $root.Length) {
        $dirs += $dir
        $dir = [IO.Path]::GetDirectoryName($dir)
    }
}
$dirs | Sort-Object -Unique -Descending | ForEach-Object { try { [IO.Directory]::Delete($_) } catch {} }
try { [IO.Directory]::Delete($root) } catch {}
"""
    subprocess.Popen([os.path.join(os.environ['SystemRoot'],'System32','WindowsPowerShell','v1.0','powershell.exe'),
                      '-NoProfile','-NonInteractive','-Command',script],cwd=os.environ['TEMP'],
                      env=dict(os.environ,LMOD_UNINSTALL_ROOT=str(root),LMOD_UNINSTALL_PID=str(os.getpid())),
                      creationflags=subprocess.CREATE_NO_WINDOW)

