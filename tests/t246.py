# t246.py
# [PACK246] X11 (Xfce): al pulsar una nota de una familia, el programa ordenaba la familia en ese mismo momento; subir ventanas le da el
# foco a cada una, la nota pulsada perdia el foco y el arrastre se cancelaba: "no la cogia" a la primera. Ahora, en X11, el orden se
# aplica pasado el doble clic, o al soltar si se esta arrastrando.
# 1) La logica (sin X11). 2) En un X11 de verdad (Xvfb + xfwm4, si estan): 10 arrastres seguidos de notas sin el foco, todos a la primera.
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
wa._es_x11 = lambda: True
wa._x11_foco = lambda winid: True
for k_, w_ in list(mgr.widgets.items()):
    w_.hide()
p = dict(wa.BASE_NOTE_DEFAULTS)
p['corners'] = list(p['corners'])
P = mgr.create_base_note(dict(p))
H = mgr.create_base_note(dict(p))
mgr.set_parent_link(child_id=H, parent_id=P)
settle(10)
wh = mgr.widgets[H]
ordenes = []
mgr.veil_raised = lambda win, activated=False: ordenes.append((win.widget_id, activated))
wh.isActiveWindow = lambda: True
boton = [False]
wa._boton_izquierdo = lambda: boton[0]
mgr.orden_tras_clic(wh)
settle(2)
ok(ordenes == [], 'al activarla con un clic, la familia no se ordena en ese momento (no se le quita el foco a mitad del clic)')
QTest.qWait(600)
settle(3)
ok(ordenes == [(H, True)], 'pasado el doble clic, si (%s)' % ordenes)
ordenes.clear()
boton[0] = True                                  # pulsa y arrastra
mgr.orden_tras_clic(wh)
QTest.qWait(600)
settle(3)
ok(ordenes == [] and mgr._orden_al_soltar, 'si el boton sigue pulsado (arrastrando), se espera a soltar')
boton[0] = False
mgr._orden_aplicar()
ok(ordenes == [(H, True)] and not mgr._orden_al_soltar, 'y al soltar, se ordena')

# ---- 2) en un X11 de verdad
need = ('Xvfb', 'xfwm4', 'dbus-run-session', 'xprop', 'xdotool')
if not all(shutil.which(x) for x in need):
    print('     (sin %s en este equipo: solo la logica)' % ', '.join(x for x in need if not shutil.which(x)))
    print('FIN OK')
    raise SystemExit(0)
disp = ':%d' % (100 + os.getpid() % 50)
xv = subprocess.Popen(['Xvfb', disp, '-screen', '0', '1366x768x24'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
env = dict(os.environ, DISPLAY=disp)
env.pop('QT_QPA_PLATFORM', None)
wm = subprocess.Popen(['dbus-run-session', '--', 'xfwm4', '--compositor=off'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2.5)
try:
    datos = tempfile.mkdtemp(prefix='wa_t246_')
    d2 = tempfile.mkdtemp(prefix='wa_t246_app_')
    for f in os.listdir(D):
        if f.endswith('.py'):
            shutil.copy(os.path.join(D, f), d2)
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'escena246_x11.py'), d2],
                       env=dict(env, WIDGET_ARENA_DATA=datos), capture_output=True, text=True, timeout=200)
    out = r.stdout
    print('     ' + '\n     '.join(l for l in out.splitlines() if l.startswith(('ARRASTRE', 'FALLOS'))))
    m = re.search(r'^FALLOS (\d+) (\d+)$', out, re.M)
    ok(m is not None, 'el escenario X11 ha corrido' + ('' if m else ': ' + (out + r.stderr)[-1500:]))
    ok(m.group(1) == '0', 'X11 (xfwm4): %s arrastres de notas sin el foco, todos a la primera (fallos: %s)' % (m.group(2), m.group(1)))
finally:
    wm.terminate()
    xv.terminate()
print('FIN OK')
