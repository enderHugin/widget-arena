# t245.py
# [PACK245] Linux/X11 (Xfce...): subir una ventana le da el foco, y eso disparaba otra reordenacion de la familia: miles de cambios de foco
# por segundo. Ademas, la ventana de los cables recogia el raton (Qt olvida "no recibe el raton" al recrearla) y los margenes transparentes
# de las notas se tragaban los clics.
# 1) La logica (sin X11): una activacion provocada por el propio programa no reordena, y el foco vuelve a la nota elegida.
# 2) En un X11 de verdad (Xvfb + xfwm4, si estan en este equipo): sin tormenta de foco, los cables no recogen el raton, el clic en una
#    hija la deja con el foco, y el clic en el margen transparente de una nota llega a la de debajo.
import sys, os, time, shutil, subprocess, tempfile, re
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import QEvent, Qt
mgr = wa.WidgetManager(app, None)


def settle(n=10):
    for _ in range(n):
        app.processEvents()
        QTest.qWait(5)


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


settle()
ok(not mgr.activacion_propia(list(mgr.widgets.values())[0]), 'fuera de X11 (aqui, sin pantalla) no cambia nada')
ov = wa.ConnectorOverlay(mgr)
ok(bool(ov.windowFlags() & Qt.WindowDoesNotAcceptFocus) == (sys.platform != 'win32'), 'la ventana de los cables no acepta el foco (fuera de Windows)')
ov.deleteLater()

# ---- 1) la logica, haciendo como si fuera X11
wa._es_x11 = lambda: True
focos = []
wa._x11_foco = lambda winid: focos.append(int(winid)) or True
for k_, w_ in list(mgr.widgets.items()):
    w_.hide()
p = dict(wa.BASE_NOTE_DEFAULTS)
p['corners'] = list(p['corners'])
P = mgr.create_base_note(dict(p))
H = mgr.create_base_note(dict(p))
mgr.set_parent_link(child_id=H, parent_id=P)
settle(10)
wp, wh = mgr.widgets[P], mgr.widgets[H]
wp._subida_propia_t = wh._subida_propia_t = -9.0
ok(not mgr.activacion_propia(wh), 'el usuario activa la hija: es suya (se reordena)')
ok(mgr._foco_querido[0] is wh, 'y es la nota que debe tener el foco')
wp.raise_()
ok(mgr.activacion_propia(wp), 'la madre se activa justo despues de que el programa la subiera: es del programa (no se reordena)')
ok(focos and focos[-1] == int(wh.winId()), 'y el foco vuelve a la hija sin subirla')
for i in range(10):
    wp.raise_()
    mgr.activacion_propia(wp)
_v = len([f for f in focos if f == int(wh.winId())])
ok(_v <= 6, 'como mucho 6 vueltas seguidas (%d)' % _v)
time.sleep(0.7)
ok(not mgr.activacion_propia(wp), 'pasado el momento, una activacion de la madre vuelve a ser del usuario')
# la zona que recoge el raton: lo que agarra la nota
llam = []


class _FakeShape:
    def xcb_shape_rectangles(self, con, op, kind, order, xid, x, y, n, arr):
        llam.append((op, kind, xid, [(arr[i].x, arr[i].y, arr[i].width, arr[i].height) for i in range(n)]))


class _FakeLib:
    def xcb_flush(self, con):
        pass


wa._xcb = lambda: {'lib': _FakeLib(), 'libc': None, 'con': 1, 'shape': _FakeShape()}
wh._x11_forma = None
wh._hit_win = wa.QRegion(10, 20, 30, 40)
ok(wa._x11_forma_entrada(wh) and llam and llam[-1][0] == 0 and llam[-1][1] == 2, 'la nota fija su zona de entrada (SHAPE, INPUT)')
ok(llam[-1][3] == [(10, 20, 30, 40)], 'con lo que agarra: %s' % llam[-1][3])
n0 = len(llam)
wa._x11_forma_entrada(wh)
ok(len(llam) == n0, 'si no cambia, no se vuelve a mandar')

# ---- 2) en un X11 de verdad
need = ('Xvfb', 'xfwm4', 'dbus-run-session', 'xprop', 'xdotool')
if not all(shutil.which(x) for x in need):
    print('     (sin %s en este equipo: solo la logica)' % ', '.join(x for x in need if not shutil.which(x)))
    print('FIN OK')
    raise SystemExit(0)
disp = ':%d' % (40 + os.getpid() % 50)
xv = subprocess.Popen(['Xvfb', disp, '-screen', '0', '1366x768x24'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
env = dict(os.environ, DISPLAY=disp)
env.pop('QT_QPA_PLATFORM', None)
wm = subprocess.Popen(['dbus-run-session', '--', 'xfwm4', '--compositor=off'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2.5)
try:
    datos = tempfile.mkdtemp(prefix='wa_t245_')
    d2 = tempfile.mkdtemp(prefix='wa_t245_app_')
    for f in os.listdir(D):
        if f.endswith('.py'):
            shutil.copy(os.path.join(D, f), d2)
    e2 = dict(env, WIDGET_ARENA_DATA=datos)
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'escena245_x11.py'), d2], env=e2,
                       capture_output=True, text=True, timeout=150)
    out = r.stdout
    def val(k):
        m = re.search(r'^%s (.*)$' % k, out, re.M)
        return m.group(1).split() if m else None
    print('     ' + '\n     '.join(l for l in out.splitlines() if l.split(' ')[0] in ('CLIC_R', 'HOVER', 'CABLES_RECOGEN', 'CLIC_B', 'CLIC_MARGEN', 'BLOQUEOS')))
    ok(val('HOVER') is not None, 'el escenario X11 ha corrido' + ('' if val('HOVER') else ': ' + (out + r.stderr)[-1500:]))
    cr, hv, cb, cm = val('CLIC_R'), val('HOVER'), val('CLIC_B'), val('CLIC_MARGEN')
    ok(cr[2] == 'R', 'clic en la madre: se queda con el foco (%s)' % cr[2])
    ok(int(hv[0]) <= 3 and float(hv[1]) < 0.5, 'raton quieto sobre el solape: %s cambios de foco, el programa no se para (hueco %s s)' % (hv[0], hv[1]))
    ok(val('CABLES_RECOGEN') == ['0'], 'la ventana de los cables no recoge el raton')
    ok(cb[2] == 'B' and int(cb[0]) <= 12 and float(cb[1]) < 0.5, 'clic en una hija: se queda con el foco (%s), %s cambios, sin pararse' % (cb[2], cb[0]))
    ok(cm[2] == 'C' and cm[4] == '0' and cm[5] == '1', 'la nota de encima (C) tiene el foco, y el punto es margen suyo sobre el cuerpo de la de debajo (B)')
    ok(cm[3] == 'B', 'clic en ese margen transparente: lo recibe la de debajo (%s)' % cm[3])
    ok(int(val('BLOQUEOS')[0]) < 1000, 'ningun bloqueo largo (%s ms el mayor)' % val('BLOQUEOS')[0])
finally:
    wm.terminate()
    xv.terminate()
print('FIN OK')
