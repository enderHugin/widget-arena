# hacer_exe.py
"""Hace un .exe de un instalador .cmd de py-installer: python3 hacer_exe.py instalar-arbol.cmd dibujo.png "Instalar el arbol de Navidad" salida.exe
Necesita Pillow y x86_64-w64-mingw32-gcc / windres."""
import os, subprocess, sys, tempfile
from PIL import Image
cmd, png, nombre, salida = sys.argv[1:5]
AQUI = os.path.dirname(os.path.abspath(__file__))
t = open(cmd, encoding='utf-8-sig', newline='').read()
i = t.index('#' + '#PS##')
d = tempfile.mkdtemp()
open(os.path.join(d, 'g.ps1'), 'wb').write(b'\xef\xbb\xbf' + t[i:].encode('utf-8'))
im = Image.open(png).convert('RGBA'); im = im.crop(im.getbbox()); L = max(im.size); q = Image.new('RGBA', (L, L)); q.paste(im, ((L - im.width) // 2, (L - im.height) // 2))
q.resize((256, 256), Image.LANCZOS).save(os.path.join(d, 'i.ico'), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
open(os.path.join(d, 'm.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">'
    '<trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges><requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security></trustInfo>'
    '<compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1"><application><supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/></application></compatibility></assembly>')
esc = lambda s: ''.join(c if ord(c) < 128 else '\\x%04x' % ord(c) for c in s)
open(os.path.join(d, 'r.rc'), 'w').write('''1 ICON "i.ico"
1 RCDATA "g.ps1"
1 24 "m.xml"
1 VERSIONINFO
FILEVERSION 1,0,0,0
PRODUCTVERSION 1,0,0,0
{ BLOCK "StringFileInfo" { BLOCK "0C0A04B0" {
VALUE "CompanyName", L"Valivan"
VALUE "FileDescription", L"%s"
VALUE "ProductName", L"%s"
VALUE "FileVersion", L"1.0"
VALUE "LegalCopyright", L"Valivan" } }
BLOCK "VarFileInfo" { VALUE "Translation", 0x0C0A, 1200 } }
''' % (esc(nombre), esc(nombre)))
P = 'x86_64-w64-mingw32-'
subprocess.run([P + 'windres', 'r.rc', '-O', 'coff', '-o', 'r.o'], cwd=d, check=True)
subprocess.run([P + 'gcc', '-O2', '-s', '-municode', '-mwindows', '-static', os.path.join(AQUI, 'instalador.c'), 'r.o', '-o', os.path.abspath(salida)], cwd=d, check=True)
print(salida, os.path.getsize(salida), 'bytes')
