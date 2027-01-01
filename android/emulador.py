# emulador.py - lo comun de las pruebas de la app (probar.py y probar_actualizar.py): adb, pantalla y comprobaciones
import os, re, subprocess, sys, time
import xml.etree.ElementTree as ET
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
PK = 'io.github.enderhugin.widgetarena'
WEB = 'https://enderhugin.github.io/widget-arena/'
COD = 'WA-ANDR-01DP-RVEB-A7XT-ESTN'          # inventado: no es de nadie
mal = []


def adb(*a, bin=False):
    try:
        r = subprocess.run(['adb'] + list(a), capture_output=True, timeout=90)
    except subprocess.TimeoutExpired:
        print('      (sin respuesta: adb %s)' % ' '.join(a)[:80], flush=True)
        return b'' if bin else ''
    return r.stdout if bin else r.stdout.decode('utf-8', 'replace')


def sh(c):
    return adb('shell', c)


def foto(n):
    with open(os.path.join(OUT, n + '.png'), 'wb') as f:
        f.write(adb('exec-out', 'screencap', '-p', bin=True))


def nodos():
    for _ in range(4):
        sh('uiautomator dump /sdcard/v.xml')
        x = sh('cat /sdcard/v.xml')
        i = x.find('<hierarchy')
        if i >= 0:
            try:
                return list(ET.fromstring(x[i:x.rindex('>') + 1]).iter('node'))
            except Exception:
                pass
        time.sleep(2)
    return []


def caja(n):
    return [int(v) for v in re.findall(r'-?\d+', n.get('bounds'))]


def busca(pat, clase=None):
    for n in nodos():
        if re.search(pat, (n.get('text') or '') + ' ' + (n.get('content-desc') or ''), re.I) and (not clase or clase in n.get('class')):
            return n


def espera(pat, s=60, clase=None):
    t = time.time()
    while time.time() - t < s:
        n = busca(pat, clase)
        if n is not None:
            return n
        quita_avisos()
        time.sleep(2)


def quita_avisos():
    n = busca(r'^(Wait|Esperar) ')                # "System UI isn't responding", del emulador recien encendido
    if n is not None:
        toca(n)


def toca(n):
    a, b, c, d = caja(n)
    sh('input tap %d %d' % ((a + c) // 2, (b + d) // 2))


def delante():
    return PK in ''.join(l for l in sh('dumpsys activity activities').splitlines() if 'ResumedActivity' in l)


def bien(c, t):
    print(('ok    ' if c else 'FALLO ') + t, flush=True)
    if not c:
        mal.append(t)
