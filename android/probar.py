# probar.py - prueba la app instalada en un emulador o un movil: python3 android/probar.py <carpeta para las capturas>
import os, re, subprocess, sys, time
import xml.etree.ElementTree as ET
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
PK = 'io.github.enderhugin.widgetarena'
WEB = 'https://enderhugin.github.io/widget-arena/'
COD = 'WA-ANDR-01DP-RVEB-A7XT-ESTN'          # inventado: no es de nadie
mal = []


def adb(*a, bin=False):
    r = subprocess.run(['adb'] + list(a), capture_output=True, timeout=90)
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


api = int(sh('getprop ro.build.version.sdk') or 0)
print('Android', sh('getprop ro.build.version.release').strip(), 'API', api, '·', re.search(r'versionName=\S+', sh('dumpsys package ' + PK)).group(0))
sh('logcat -c')
sh('am start -W -n %s/.MainActivity' % PK)
ent = espera(r'^Entrar', 120)
foto('1-inicio')
bien(ent is not None, 'se abre y carga la pagina de verdad')
if ent is None:
    print([(n.get('class'), n.get('text')) for n in nodos()][:30])
web = [n for n in nodos() if n.get('class') == 'android.webkit.WebView']
if web:
    a, b, c, d = caja(web[0])
    w, h = [int(v) for v in re.findall(r'(\d+)x(\d+)', sh('wm size'))[-1]]
    print('      pagina', (a, b, c, d), 'pantalla', (w, h))
    bien(b > 0 and d <= h, 'la pagina queda por debajo de la barra de estado')
qr = espera('Escanear el QR', 10, 'Button')
if qr is not None:
    toca(qr)
    time.sleep(3)
    per = espera(r'^\s*(while using|only this time|mientras)', 15, 'Button')
    foto('2-permiso')
    bien(per is not None or 'granted=true' in sh('dumpsys package %s | grep "CAMERA: granted"' % PK), 'al escanear, Android pide la camara')
    if per is not None:
        toca(per)
        time.sleep(5)
        foto('3-camara')
        bien(delante() and 'granted=true' in sh('dumpsys package %s | grep "CAMERA: granted"' % PK), 'con el permiso, sigue abierta con la camara')
else:
    bien(False, 'esta el boton de escanear')
for ruta, t in (('ver/', 'el enlace de Mis widgets'), ('m/', 'el QR de «Usar en el movil»')):
    sh('am force-stop ' + PK)
    sh("am start -W -a android.intent.action.VIEW -d '%s#%s' %s" % (WEB + ruta, COD, PK))
    time.sleep(12)
    foto('4-' + ruta.strip('/'))
    v = [(n.get('text') or '') + (n.get('content-desc') or '') for n in nodos()]
    bien(delante() and len(v) > 5 and not any(re.match(r'\s*Entrar\b', x) for x in v), t + ' entra con el codigo, sin volver a pedirlo')
sh('am force-stop ' + PK)
sh('am start -W -n %s/.MainActivity' % PK)
time.sleep(6)
sh('input keyevent 4')
time.sleep(3)
bien(not delante(), 'el gesto de atras en la primera pagina sale de la app')
foto('5-atras')
sh('settings put system accelerometer_rotation 0; settings put system user_rotation 1')
sh('am start -W -n %s/.MainActivity' % PK)
time.sleep(6)
foto('6-tumbado')
bien(delante(), 'tumbado sigue abierta')
sh('settings put system user_rotation 0')
log = adb('logcat', '-d', '-b', 'crash') + '\n'.join(l for l in adb('logcat', '-d').splitlines() if 'FATAL EXCEPTION' in l)
with open(os.path.join(OUT, 'logcat.txt'), 'w') as f:
    f.write(adb('logcat', '-d'))
bien(PK not in log, 'sin ningun cierre inesperado')
if PK in log:
    print(log[-3000:])
print('fallos: %d' % len(mal))
sys.exit(1 if mal else 0)
