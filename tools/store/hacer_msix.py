# hacer_msix.py
"""Hace la carpeta del paquete de la Microsoft Store (Python y Qt van dentro: no se baja nada al instalar). En Windows:
    python tools/store/hacer_msix.py carpeta WidgetArena.exe
Nombre, editor y autor salen de tools/store/identidad.json (los da Partner Center al reservar el nombre)."""
import compileall
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

PY = '3.12.10'
# versiones fijas: el paquete que se manda es el mismo que se ha probado. Para subirlas, cambiar aqui y dejar que store.yml lo pruebe
W = '4!10.0.28000.3231'
DEPS = ['PySide6==6.12.1', 'numpy==2.6.0', 'certifi==2026.11.20', 'typing_extensions==4.16.0', 'winrt-runtime==4.2.1'] + [
    'winrt-Windows.%s==%s' % (x, W) for x in ('ApplicationModel', 'Foundation', 'Foundation.Collections', 'Storage.Streams')]
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
# de Qt no se usa (y pesa): herramientas de desarrollo, QML suelto, 3D, graficas...
SOBRA_DIR = {'qml', 'typesystems', 'glue', 'include', 'metatypes', 'examples', 'support', 'scripts', 'doc', 'lib', 'QtAsyncio'}
SOBRA = re.compile(r'^(Qt6?)(3D|Charts|DataVisualization|Graphs|Quick3D|Designer|Bluetooth|Nfc|Sensors|SerialPort|SerialBus|TextToSpeech|RemoteObjects|Scxml|'
                   r'StateMachine|SpatialAudio|Location|HttpServer|Test|Help|Sql|ShaderTools|VirtualKeyboard|Labs|UiTools|AxContainer|CanvasPainter)', re.I)


def tam(d):
    return sum(os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(d) for f in fs) / 1e6


def python(dst):
    with urllib.request.urlopen('https://www.python.org/ftp/python/%s/python-%s-embed-amd64.zip' % (PY, PY), timeout=60) as r:
        zipfile.ZipFile(io.BytesIO(r.read())).extractall(dst)
    sp = os.path.join(dst, 'Lib', 'site-packages')
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', '--only-binary', ':all:', '--platform', 'win_amd64', '--python-version', '3.12', '--target', sp] + DEPS)
    pth = [f for f in os.listdir(dst) if f.endswith('._pth')][0]
    with open(os.path.join(dst, pth), 'w') as f:
        f.write('%s.zip\n.\nLib\\site-packages\n..\\app\n' % pth[:-5])
    print('Qt antes: %.0f MB' % tam(sp))
    qt = os.path.join(sp, 'PySide6')
    for n in os.listdir(qt):
        p = os.path.join(qt, n)
        if os.path.isdir(p):
            if n in SOBRA_DIR:
                shutil.rmtree(p)
        elif SOBRA.match(n) or n.endswith(('.pyi', '.lib', '.pdb')) or (n.endswith('.exe') and n != 'QtWebEngineProcess.exe') or 'debug' in n.lower():
            os.remove(p)
    for r, _d, fs in os.walk(qt):
        for f in fs:
            q = os.path.join(r, f)
            if f.endswith('.qm') and not re.search(r'_(es|en)\.qm$', f) or f.endswith('.pyi') or 'devtools' in f or '.debug.' in f \
                    or (f.endswith('.pak') and 'locales' in r and not f.startswith(('es', 'en'))):
                os.remove(q)
    for r, ds, fs in os.walk(os.path.join(sp, 'numpy')):
        for d in [d for d in ds if d in ('tests',)]:
            shutil.rmtree(os.path.join(r, d))
            ds.remove(d)
    shutil.rmtree(os.path.join(sp, 'bin'), ignore_errors=True)
    print('Qt despues: %.0f MB' % tam(sp))
    compileall.compile_dir(sp, quiet=2, force=True, invalidation_mode=__import__('py_compile').PycInvalidationMode.UNCHECKED_HASH) if sys.version_info[:2] == (3, 12) else None


def dibujos(dst):
    from PIL import Image
    os.makedirs(dst)
    ico = Image.open(os.path.join(RAIZ, 'assets', 'icon.png')).convert('RGBA')

    def pon(nombre, w, h, k):
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        n = max(1, round(min(w, h) * k))
        im.alpha_composite(ico.resize((n, n), Image.LANCZOS), ((w - n) // 2, (h - n) // 2))
        im.save(os.path.join(dst, nombre))
    for e in (100, 200):
        pon('Square150x150Logo.scale-%d.png' % e, 150 * e // 100, 150 * e // 100, .62)
        pon('Square44x44Logo.scale-%d.png' % e, 44 * e // 100, 44 * e // 100, .9)
        pon('Wide310x150Logo.scale-%d.png' % e, 310 * e // 100, 150 * e // 100, .7)
        pon('StoreLogo.scale-%d.png' % e, 50 * e // 100, 50 * e // 100, 1)
    for n in (16, 24, 32, 48, 256):
        for x in ('', '_altform-unplated', '_altform-lightunplated'):
            pon('Square44x44Logo.targetsize-%d%s.png' % (n, x), n, n, 1)


def main():
    out, exe = sys.argv[1:3]
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    shutil.copy(exe, os.path.join(out, 'WidgetArena.exe'))
    app = os.path.join(out, 'app')
    os.makedirs(app)
    for f in ('widget_arena.py', 'LICENSE', 'LICENCIAS.md'):          # (ni herramientas.py ni pyi_update.py: instalan y actualizan, y aqui lo hace la tienda)
        shutil.copy(os.path.join(RAIZ, f), app)
    shutil.copytree(os.path.join(RAIZ, 'defaults'), os.path.join(app, 'defaults'))
    shutil.copytree(os.path.join(AQUI, 'licencias'), os.path.join(app, 'licencias'))
    with open(os.path.join(app, 'store.txt'), 'w') as f:
        f.write('Version de la Microsoft Store\n')
    python(os.path.join(out, 'python'))
    dibujos(os.path.join(out, 'Assets'))
    with open(os.path.join(RAIZ, 'widget_arena.py'), encoding='utf-8') as f:
        s = f.read()
    pack = int(re.search(r'^APP_PACK = (\d+)', s, re.M).group(1))
    with open(os.path.join(AQUI, 'identidad.json'), encoding='utf-8') as f:
        ide = json.load(f)
    with open(os.path.join(AQUI, 'AppxManifest.xml'), encoding='utf-8') as f:
        m = f.read()
    for k, v in (('NOMBRE', ide['nombre']), ('EDITOR', ide['editor']), ('AUTOR', ide['autor']), ('TITULO', ide['titulo']), ('VERSION', '1.%d.0.0' % pack)):
        m = m.replace('@%s@' % k, v)
    with open(os.path.join(out, 'AppxManifest.xml'), 'w', encoding='utf-8') as f:
        f.write(m)
    print('paquete 1.%d.0.0: %.0f MB sin comprimir' % (pack, tam(out)))


if __name__ == '__main__':
    main()
