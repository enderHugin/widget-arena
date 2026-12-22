# escena248_x11.py
# Escenario de t248 en un X11 de verdad (lo lanza t248.py dentro de Xvfb con xfwm4). Una familia de notas normales, otra con el padre
# "siempre encima", y la ventana de otro programa tapando parte de ellas. Cada linea RES dice que ha pasado.
import sys, os, time, subprocess, atexit
D = sys.argv[1]
os.environ['QT_QPA_PLATFORM'] = 'xcb'
exec(open(D + '/head.py').read())
from PySide6.QtCore import QRect
mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None
AJENA = '''
import sys
from PySide6.QtWidgets import QApplication, QLabel
app = QApplication(sys.argv)
w = QLabel("otro programa")
w.setWindowTitle("AJENA248")
w.setStyleSheet("background:#3355aa;color:white;font-size:30px;")
w.setGeometry(40, 40, 760, 600)
w.show()
app.exec()
'''


def settle(seg):
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        QTest.qWait(10)


def xdo(*a):
    subprocess.run(['xdotool'] + [str(v) for v in a])


def pila():
    o = subprocess.run(['xprop', '-root', '_NET_CLIENT_LIST_STACKING'], capture_output=True, text=True).stdout
    return [int(t.rstrip(','), 16) for t in o.split('#')[-1].split()] if '#' in o else []


def xid(w):
    return int(w.windowHandle().winId()) & 0xffffffff


settle(1.0)
for k_ in list(mgr.widgets):
    mgr.remove_widget(k_)
settle(0.3)


def note(i, x, y, padre=None, aot=False):
    p = dict(wa.BASE_NOTE_DEFAULTS)
    p['corners'] = list(p['corners'])
    p.update(dict(color=['#ffb3b3', '#b3c6ff', '#e0ffb3', '#ffe0b3'][i % 4], w=170, h=130))
    wid = mgr.create_base_note(p)
    settle(0.1)
    w = mgr.widgets[wid]
    w.move(x, y)
    if aot:
        w.set_always_on_top(True)
    if padre:
        mgr.set_parent_link(child_id=wid, parent_id=padre)
    return wid


TAPA = QRect(40, 40, 760, 600)
R = note(0, 100, 100)                    # familia normal: R y A tapadas, B a la vista
A = note(1, 400, 300, R)
B = note(2, 950, 120, A)
P = note(3, 1000, 420, aot=True)         # padre "siempre encima" a la vista, con un hijo normal tapado
H = note(0, 300, 480, P)
settle(1.5)
X = {k: xid(w) for k, w in mgr.widgets.items()}
N = {v: k for k, v in X.items()}
nombre = {R: 'R', A: 'A', B: 'B', P: 'P', H: 'H'}

aj = subprocess.Popen([sys.executable, '-c', AJENA], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(aj.kill)
settle(3.0)
xdo('mousemove', 700, 620, 'click', 1)
settle(1.0)
aid = None
for x in pila():
    if 'AJENA248' in subprocess.run(['xprop', '-id', hex(x), 'WM_NAME'], capture_output=True, text=True).stdout:
        aid = x
print('RES ajena', bool(aid), flush=True)


def propias():
    ovs = {xid(o) for o in mgr.connector_overlay.overlays.values() if o.isVisible()}
    cw = getattr(mgr, '_crown_win', None)
    return ovs, (xid(cw) if cw is not None and cw.isVisible() else None)


def encima_de_ajena():
    L = pila()
    if aid not in L:
        return ['?']
    ovs, cw = propias()
    out = []
    for x in L[L.index(aid) + 1:]:
        if x in N and mgr.widgets[N[x]].geometry().intersects(TAPA) and not mgr.widgets[N[x]].always_on_top:
            out.append(nombre[N[x]])
        elif x in ovs:
            out.append('cables')
        elif x == cw:
            out.append('corona')
    return out


# 1) el raton por encima de las notas tapadas: ni cables, ni corona por encima de la otra ventana (antes salian)
mal = []
for k in (R, A, H):
    c = mgr.widgets[k].geometry().center()
    xdo('mousemove', c.x(), c.y())
    settle(1.0)
    mal += encima_de_ajena()
xdo('mousemove', 1300, 740)
settle(0.8)
print('RES tapadas_raton %s' % (','.join(mal) or 'nada'), flush=True)

# 2) clic en la nota a la vista de la familia normal: los cables justo debajo de la nota implicada mas baja, la corona justo encima de R
c = mgr.widgets[B].geometry().center()
xdo('mousemove', c.x(), c.y())
settle(0.5)
xdo('click', 1)
settle(1.5)
L = pila()
ovs, cw = propias()
ov_ok = bool(ovs) and all(L.index(o) < min(L.index(X[R]), L.index(X[A])) for o in ovs if o in L)
cw_ok = cw is not None and cw in L and L.index(cw) == L.index(X[R]) + 1
print('RES clic_visible cables_debajo %s corona_encima_de_R %s encima_de_ajena %s' % (ov_ok, cw_ok, ','.join(encima_de_ajena()) or 'nada'), flush=True)
xdo('mousemove', 700, 620, 'click', 1)
settle(1.5)

# 3) arrastrar el padre "siempre encima" (con un hijo normal): el arrastre llega al final y los cables se van al soltar
w = mgr.widgets[P]
p0 = w.pos()
c = w.geometry().center()
xdo('mousemove', c.x(), c.y())
settle(0.4)
xdo('mousedown', 1)
settle(0.2)
for i in range(1, 11):
    xdo('mousemove', c.x() + 5 * i, c.y() + 3 * i)
    settle(0.05)
xdo('mouseup', 1)
settle(1.0)
d = w.pos() - p0
xdo('mousemove', 700, 620, 'click', 1)
settle(1.5)
g = mgr.connector_overlay
print('RES arrastre_aot movido %d,%d cables_tras_soltar %s' % (d.x(), d.y(), bool(g.drag_id) and any(o.isVisible() for o in g.overlays.values())), flush=True)

# 4) el mapa de widgets a pantalla completa (el modo sencillo), cerrado con Esc: ninguna nota queda por encima de todo
mgr.show_mapa(sencillo=True)
settle(2.5)
mw = mgr._mapa_win
L = pila()
mx = xid(mw)
sobre_mapa = [nombre[N[x]] for x in L[L.index(mx) + 1:] if x in N] if mx in L else ['?']
fs = mw.isFullScreen()
xdo('key', 'Escape')
settle(1.5)
if mw.isVisible():
    mw.close()
    settle(1.0)
xdo('mousemove', 700, 620, 'click', 1)
settle(1.5)
print('RES mapa pantalla_completa %s notas_sobre_el_mapa %s tras_cerrarlo_encima_de_ajena %s' % (
    fs, ','.join(sobre_mapa) or 'nada', ','.join(encima_de_ajena()) or 'nada'), flush=True)
aj.kill()
print('RES fin', flush=True)
os._exit(0)
