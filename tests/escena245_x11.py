# escena245_x11.py
# Escenario de t245 en un X11 de verdad (lo lanza t245.py dentro de Xvfb con xfwm4): una familia de notas que se solapan; pasar el raton
# por encima y hacer clic. Imprime lo medido (t245.py lo comprueba).
import sys, os, time, subprocess
D = sys.argv[1]
os.environ['QT_QPA_PLATFORM'] = 'xcb'
exec(open(D + '/head.py').read())
from PySide6.QtCore import QTimer, Qt
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None


def settle(seg):
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        QTest.qWait(10)


settle(1.0)
for k_, w_ in list(mgr.widgets.items()):
    w_.hide()


def note(i, x, y, padre=None):
    p = dict(wa.BASE_NOTE_DEFAULTS)
    p['corners'] = list(p['corners'])
    p.update(dict(color=['#ffb3b3', '#b3c6ff', '#e0ffb3'][i % 3], w=200, h=160))
    wid = mgr.create_base_note(p)
    settle(0.1)
    mgr.widgets[wid].move(x, y)
    if padre:
        mgr.set_parent_link(child_id=wid, parent_id=padre)
    return wid


R = note(0, 700, 300)                 # como en el portatil: madre, hija encima, nieta y bisnietas que se solapan
A = note(1, 610, 300, R)
B = note(2, 140, 300, A)
C = note(0, 330, 300, B)
E = note(1, 80, 120, B)
F = note(2, 230, 170, B)
settle(2.5)
ws = {n: mgr.widgets[w] for n, w in (('R', R), ('A', A), ('B', B), ('C', C), ('E', E), ('F', F))}
print('GEOM', {n: w.geometry().getRect() for n, w in ws.items()}, flush=True)
gaps = [0.0]
last = [time.monotonic()]


def beat():
    t = time.monotonic()
    gaps[0] = max(gaps[0], t - last[0])
    last[0] = t


hb = QTimer()
hb.timeout.connect(beat)
hb.start(20)


def cambios_de_foco(seg, accion):
    spy = subprocess.Popen(['xprop', '-root', '-spy', '_NET_ACTIVE_WINDOW'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    settle(0.3)
    gaps[0] = 0.0
    last[0] = time.monotonic()
    accion()
    settle(seg)
    spy.terminate()
    out = spy.communicate()[0]
    return max(0, len(out.splitlines()) - 1), gaps[0]


def cuerpo(w):
    """Un punto de lo que agarra la nota que no agarre ninguna otra (asi el clic es para ella, este donde este en el orden)."""
    hr = getattr(w, '_hit_win', None)
    br = hr.boundingRect() if hr is not None and not hr.isEmpty() else w.rect()
    for fy in (0.5, 0.35, 0.65, 0.2, 0.8):
        for fx in (0.5, 0.8, 0.2, 0.9, 0.1, 0.65, 0.35):
            p = wa.QPoint(int(br.x() + br.width() * fx), int(br.y() + br.height() * fy))
            if hr is not None and not hr.contains(p):
                continue
            g = w.mapToGlobal(p)
            if any(o is not w and o.isVisible() and getattr(o, '_hit_win', None) is not None and o._hit_win.contains(o.mapFromGlobal(g))
                   for o in ws.values()):
                continue
            return g.x(), g.y()
    g = w.mapToGlobal(br.center())
    return g.x(), g.y()


def activa():
    o = subprocess.run(['xprop', '-root', '_NET_ACTIVE_WINDOW'], capture_output=True, text=True).stdout.split()
    try:
        x = int(o[-2].rstrip(','), 16)
    except Exception:
        return None
    for n, w in ws.items():
        if int(w.windowHandle().winId()) == x:
            return n
    return hex(x)


def raton(x, y):
    subprocess.run(['xdotool', 'mousemove', str(x), str(y)])


def clic(x, y):
    raton(x, y)
    settle(0.3)
    subprocess.run(['xdotool', 'mousedown', '1'])
    settle(0.1)
    subprocess.run(['xdotool', 'mouseup', '1'])


raton(5, 5)
settle(1.0)
# 1) un clic en la madre (el programa pasa a tener el foco) y despues el raton quieto encima del solape de madre e hija
n, g = cambios_de_foco(2.0, lambda: clic(*cuerpo(ws['R'])))
print('CLIC_R', n, round(g, 2), activa(), flush=True)
ax, ay = cuerpo(ws['A'])
rx, ry = cuerpo(ws['R'])
n, g = cambios_de_foco(4.0, lambda: raton((ax + rx) // 2, ay))
print('HOVER', n, round(g, 2), flush=True)
# 2) la ventana de los cables no recoge el raton: en el hueco entre notas, el raton esta sobre el escritorio
out = subprocess.run(['xdotool', 'getmouselocation', '--shell'], capture_output=True, text=True).stdout
under = int([l for l in out.splitlines() if l.startswith('WINDOW=')][0].split('=')[1])
ovs = [int(o.windowHandle().winId()) for o in mgr.connector_overlay.overlays.values() if o.isVisible() and o.windowHandle()]
print('CABLES_RECOGEN', int(under in ovs), flush=True)
# 3) clic en una nota hija: se queda con el foco, sin tormenta
n, g = cambios_de_foco(3.0, lambda: clic(*cuerpo(ws['B'])))
print('CLIC_B', n, round(g, 2), activa(), flush=True)
# 4) clic en el margen transparente de una nota que tapa a otra: lo recibe la de debajo
clic(*cuerpo(ws['C']))                          # C pasa arriba (y se queda con el foco)
settle(1.5)
a0 = activa()
gc = ws['C'].geometry()
by = cuerpo(ws['B'])[1]
mx, my = gc.x() + 8, by                          # margen izquierdo de C (fuera de lo que agarra), sobre el cuerpo de B
hc, hb_ = ws['C']._hit_win, ws['B']._hit_win
dentro_de_c = hc is not None and hc.contains(ws['C'].mapFromGlobal(wa.QPoint(mx, my)))
dentro_de_b = hb_ is not None and hb_.contains(ws['B'].mapFromGlobal(wa.QPoint(mx, my)))
n, g = cambios_de_foco(2.0, lambda: clic(mx, my))
print('CLIC_MARGEN', n, round(g, 2), a0, activa(), int(dentro_de_c), int(dentro_de_b), flush=True)
rl = os.path.join(wa.LOG_DIR, 'rendimiento.log')
blo = [l for l in open(rl, encoding='utf-8')] if os.path.isfile(rl) else []
print('BLOQUEOS', max([int(l.split('bloqueado ')[1].split(' ms')[0]) for l in blo if 'bloqueado' in l] or [0]), flush=True)
os._exit(0)
