# t243.py
# [PACK243] Linux con Wayland: Widget Arena se abre con XWayland (xcb) para poder colocar sus ventanas, con Wayland de reserva si xcb no
# carga ("xcb;wayland"). Sin tocar nada en X11, en Windows/macOS, si ya se eligio una plataforma o con WIDGET_ARENA_WAYLAND=1.
# Si hay weston y Xwayland en este equipo, tambien se abre de verdad en una sesion Wayland de prueba y se mira que plataforma usa.
import sys, os, shutil, subprocess, tempfile, time
D = sys.argv[1]
src = open(os.path.join(D, 'widget_arena.py'), encoding='utf-8').read()


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


i = src.index('def _wa_plataforma_linux():')
j = src.index('# --- Main Execution ---')
ok("if __name__ == '__main__':\n    _wa_plataforma_linux()\n" in src, 'se elige antes que nada, al arrancar el programa')
ns = {'os': os, 'sys': sys}
exec(src[i:j], ns)
f = ns['_wa_plataforma_linux']
CLAVES = ('QT_QPA_PLATFORM', 'WAYLAND_DISPLAY', 'XDG_SESSION_TYPE', 'DISPLAY', 'WIDGET_ARENA_WAYLAND')
guardado = {k: os.environ.get(k) for k in CLAVES}


def caso(env, plat='linux'):
    for k in CLAVES:
        os.environ.pop(k, None)
    os.environ.update(env)
    antes = sys.platform
    sys.platform = plat
    try:
        r = f()
    finally:
        sys.platform = antes
    return r, os.environ.get('QT_QPA_PLATFORM')


ok(caso({'XDG_SESSION_TYPE': 'wayland', 'WAYLAND_DISPLAY': 'wayland-0', 'DISPLAY': ':0'}) == ('xcb;wayland', 'xcb;wayland'),
   'sesion Wayland con XWayland: xcb, y Wayland si xcb no carga')
ok(caso({'WAYLAND_DISPLAY': 'wayland-0', 'DISPLAY': ':0'})[1] == 'xcb;wayland', 'tambien si solo esta WAYLAND_DISPLAY')
ok(caso({'XDG_SESSION_TYPE': 'x11', 'DISPLAY': ':0'}) == (None, None), 'en X11 no cambia nada')
ok(caso({'XDG_SESSION_TYPE': 'wayland', 'WAYLAND_DISPLAY': 'wayland-0'}) == (None, None), 'Wayland sin XWayland: se queda en Wayland')
ok(caso({'XDG_SESSION_TYPE': 'wayland', 'DISPLAY': ':0', 'QT_QPA_PLATFORM': 'wayland'}) == (None, 'wayland'), 'si ya se eligio una plataforma, se respeta')
ok(caso({'XDG_SESSION_TYPE': 'wayland', 'DISPLAY': ':0', 'WIDGET_ARENA_WAYLAND': '1'}) == (None, None), 'WIDGET_ARENA_WAYLAND=1: Wayland de verdad')
ok(caso({'XDG_SESSION_TYPE': 'wayland', 'DISPLAY': ':0'}, 'win32') == (None, None), 'en Windows no hace nada')
ok(caso({'XDG_SESSION_TYPE': 'wayland', 'DISPLAY': ':0'}, 'darwin') == (None, None), 'en macOS no hace nada')
for k, v in guardado.items():
    if v is None:
        os.environ.pop(k, None)
    else:
        os.environ[k] = v

# de verdad, si se puede: weston sin pantalla, con XWayland
if shutil.which('weston') and shutil.which('Xwayland') and os.path.isdir('/tmp/.X11-unix'):
    rt = tempfile.mkdtemp(prefix='wa_wl_')
    os.chmod(rt, 0o700)
    sock = 'wa-t243-%d' % os.getpid()
    env = dict(os.environ, XDG_RUNTIME_DIR=rt)
    env.pop('QT_QPA_PLATFORM', None)
    antes = set(os.listdir('/tmp/.X11-unix'))
    wl = subprocess.Popen(['weston', '--backend=headless', '--socket=' + sock, '--width=1366', '--height=768', '--xwayland'],
                          env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    nuevo = None
    for _ in range(80):                         # el XWayland de este weston: el enchufe X nuevo
        time.sleep(0.1)
        nuevo = sorted(set(os.listdir('/tmp/.X11-unix')) - antes)
        if nuevo and os.path.exists(os.path.join(rt, sock)):
            break
    time.sleep(0.5)
    try:
        import re
        ok(bool(nuevo), 'weston de prueba con su XWayland (%s)' % nuevo)
        disp = ':' + nuevo[0].lstrip('X')
        sonda = os.path.join(rt, 'sonda.py')
        with open(sonda, 'w') as fh:
            fh.write("import runpy, sys, threading, os, time\n"
                     "def mira():\n"
                     "    time.sleep(10)\n"
                     "    from PySide6.QtWidgets import QApplication\n"
                     "    a = QApplication.instance()\n"
                     "    print('PLATAFORMA', a.platformName() if a else None, flush=True)\n"
                     "    os._exit(0)\n"
                     "threading.Thread(target=mira, daemon=True).start()\n"
                     "sys.argv = [%r]\n"
                     "runpy.run_path(%r, run_name='__main__')\n" % (os.path.join(D, 'widget_arena.py'), os.path.join(D, 'widget_arena.py')))
        datos = tempfile.mkdtemp(prefix='wa_wl_datos_')
        for n in sorted(os.listdir('/tmp/.X11-unix'), reverse=True):
            disp = ':' + n.lstrip('X')
            break
        e2 = dict(env, XDG_SESSION_TYPE='wayland', WAYLAND_DISPLAY=sock, DISPLAY=disp, WIDGET_ARENA_DATA=datos, WIDGET_ARENA_NO_BOOTSTRAP='1',
                  QTWEBENGINE_DISABLE_SANDBOX='1', WA_OFFLINE='1', WA_NO_FONT_PROMPT='1')
        r = subprocess.run([sys.executable, sonda], env=e2, capture_output=True, text=True, timeout=60)
        plat = re.findall(r'PLATAFORMA (\w+)', r.stdout)
        ok(plat and plat[0] in ('xcb', 'wayland'), 'en una sesion Wayland de prueba se abre (con %s)' % (plat[0] if plat else r.stdout[-400:] + r.stderr[-400:]))
        if plat and plat[0] == 'wayland':
            print('     (aqui xcb no carga, por ejemplo sin libxcb-cursor0: se ha quedado en Wayland, como debe)')
    finally:
        wl.terminate()
else:
    print('     (sin weston/Xwayland en este equipo: solo los casos de arriba)')
print('FIN OK')
