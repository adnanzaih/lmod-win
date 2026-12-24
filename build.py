from pathlib import Path
import json, sys, zipfile, subprocess
from io import BytesIO
import lupa.lua54

home=Path(sys.base_prefix)
def tree(z,folder,target):
    for p in Path(folder).rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts:
            z.write(p,(Path(target)/p.relative_to(folder)).as_posix())

Path('build').mkdir(exist_ok=True)
Path('dist').mkdir(exist_ok=True)
with zipfile.ZipFile('build/runtime.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in ['engine.py','windows.lua','desktop.py','uninstall.py','shell.ps1','Lmod.psm1','README.md']:
        z.write(f)
    for f in ['python.exe','pythonw.exe','python314.dll','python3.dll','vcruntime140.dll',
              'vcruntime140_1.dll','LICENSE.txt']:
        z.write(home/f,f)
    z.writestr('python314._pth','python314.zip\nDLLs\n.\n')
    std=BytesIO()
    with zipfile.ZipFile(std,'w') as lib:
        for p in (home/'Lib').rglob('*.py'):
            rel=p.relative_to(home/'Lib')
            if rel.parts[0] not in ('site-packages','test','idlelib','ensurepip','venv','turtledemo'):
                lib.write(p,rel.as_posix())
    z.writestr('python314.zip',std.getvalue())
    for f in ['zlib1.dll','_tkinter.pyd','tk86t.dll','tcl86t.dll','_hashlib.pyd','libcrypto-3.dll',
              'unicodedata.pyd','_socket.pyd','select.pyd','_bz2.pyd','_lzma.pyd','_queue.pyd','_ctypes.pyd','libffi-8.dll']:
        if (home/'DLLs'/f).exists(): z.write(home/'DLLs'/f,'DLLs/'+f)
    for folder in ('tcl8.6','tk8.6','tcl8'):
        tree(z,home/'tcl'/folder,'tcl/'+folder)
    for folder in ('modules','vendor'): tree(z,folder,folder)
    lua=Path(lupa.lua54.__file__)
    for f in (lua.name,'__init__.py','version.py'): z.write(lua.parent/f,'lupa/'+f)
    z.write(next(lua.parent.parent.glob('lupa-*.dist-info/licenses/LICENSE.txt')),'lupa/LICENSE.txt')
    z.writestr('files.json',json.dumps(z.namelist()+['files.json']))
subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe','/nologo','/target:winexe',
                '/resource:build/runtime.zip,payload','/r:System.IO.Compression.dll',
                '/r:System.IO.Compression.FileSystem.dll','/out:dist/LmodSetup.exe','Setup.cs'],check=True)



