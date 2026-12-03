import sys, time, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
import numpy as np
from PySide6.QtGui import QMouseEvent, QGuiApplication, QImage
from PySide6.QtCore import QEvent, QPointF, QPoint, Qt
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
for k, w_ in list(mgr.widgets.items()): w_.hide()
def note(i, **kw):
    p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p.update(dict(color=['#ffb3b3', '#b3c6ff', '#e0ffb3'][i % 3], w=170, h=60))
    p.update(kw); wid = mgr.create_base_note(p); settle(1); return wid

# ---- 1. la silueta del papel no cambia de forma segun la posicion (antes: 1-2 px segun fuera par o impar)
A = note(0); wa_ = mgr.widgets[A]; wa_.move(100, 100); settle(2)
s0 = wa_.paper_shape_global(); b0 = s0.boundingRect()
bad = 0
for dx, dy in ((1, 0), (0, 1), (3, 5), (7, 2), (1, 1), (-5, 3), (2, -7)):
    wa_.move(wa_.pos() + QPoint(dx, dy)); s = wa_.paper_shape_global()
    bad += int(s.boundingRect().size() != b0.size() or s != s0.translated(wa_.pos() - QPoint(100, 100)))
ok(bad == 0, 'la silueta del papel es exactamente la misma, desplazada, se mueva lo que se mueva (%d diferencias)' % bad)

# ---- 2. grupo con flechas: la ventana de las flechas se desplaza con el, sin repintar
R = note(0); mgr.widgets[R].move(300, 150)
K = []
for i in range(5):
    k = note(i + 1); mgr.widgets[k].move(330 + (i % 2) * 120, 260 + i * 90); mgr.set_parent_link(child_id=k, parent_id=R if i < 2 else K[-1]); K.append(k)
X = note(2); mgr.widgets[X].move(900, 300)          # fuera del grupo
settle(5)
for k, w_ in list(mgr.widgets.items()):
    if k not in [R, X] + K: w_.hide()
mgr.global_state['_rope_amount'] = 0
mgr.add_arrow(K[0], K[3]); mgr.add_arrow(K[1], K[4]); mgr.add_arrow(R, K[2])
g = mgr.arrow_style_general(); g.update(mode='always'); mgr.set_arrow_style_general(g)
settle(10)
root = mgr.widgets[R]
lay = mgr.arrow_layer
ap = [0]
from PySide6.QtCore import QObject
class _PF(QObject):
    def eventFilter(self, o, e):
        if e.type() == QEvent.Paint and isinstance(o, wa._ArrowOverlay):
            ap[0] += 1
        return False
_pf = _PF(); app.installEventFilter(_pf)
def start_drag(w):
    w._drag_all_desc = True; w.offset = QPoint(20, 10); w._is_window_dragging = True; w._dragging_children_windows = None
    w._drag_apply_t = 0.0; w._drag_gap = 0.0
def mv(w, gx, gy):
    w.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, QPointF(20, 10), QPointF(gx, gy), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
def release(w, gx, gy):
    w.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, QPointF(20, 10), QPointF(gx, gy), Qt.LeftButton, Qt.NoButton, Qt.NoModifier))
scr = QGuiApplication.primaryScreen()
def shot(ov):
    img = scr.grabWindow(ov.winId()).toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
    return np.frombuffer(img.constBits(), dtype=np.uint8).reshape(img.height(), img.width(), 4).copy()
start_drag(root)
mv(root, 330, 165); settle(6)
ov = [o for o in lay.overlays.values() if o.isVisible()][0]
p0, o0, r0 = ap[0], QPoint(ov.pos()), QPoint(root.pos())
for i in range(1, 14):
    mv(root, 330 + i * 5, 165 + i * 3); settle(3)
ok(ap[0] - p0 <= 1, 'arrastrando el grupo, la ventana de las flechas no se repinta (%d repintados en 13 pasos)' % (ap[0] - p0))
ok(ov.pos() - o0 == root.pos() - r0, 'se desplaza exactamente lo que el grupo (%s)' % ((ov.pos() - o0).toTuple(),))
a = shot(ov); ov.repaint(); settle(3); b = shot(ov)
nd = int((np.abs(a.astype(int) - b.astype(int)).max(axis=2) > 30).sum()); na = int((b[:, :, 3] > 0).sum())
ok(na > 200 and nd == 0, 'y se ve igual que repintandola en su sitio nuevo (%d px distintos de %d)' % (nd, na))
release(root, 330 + 13 * 5, 165 + 13 * 3); settle(5)
# una flecha hacia un widget de fuera: esa si cambia -> se repinta
mgr.add_arrow(K[1], X); settle(5)
start_drag(root); mv(root, 400, 210); settle(5)
p1 = ap[0]
for i in range(1, 8):
    mv(root, 400 + i * 5, 210 + i * 3); settle(3)
ok(ap[0] - p1 >= 5, 'con una flecha hacia un widget que no se mueve, se repinta como siempre (%d)' % (ap[0] - p1))
release(root, 435, 231); settle(5)
app.removeEventFilter(_pf)

# ---- 3. los ocultos que siguen al grupo se colocan al soltar
H = note(1); hw = mgr.widgets[H]; hw.move(500, 700); mgr.set_parent_link(child_id=H, parent_id=K[4]); settle(3)
hw.hide(); settle(2)
hp0 = QPoint(hw.pos())
start_drag(root); mv(root, root.x() + 20, root.y() + 10); settle(2)
r_start = QPoint(root._dragging_self_start)
for i in range(1, 6):
    mv(root, root.x() + 20 + 6, root.y() + 10 + 4); settle(2)
ok(hw.pos() == hp0, 'mientras se arrastra, un widget oculto del grupo no se mueve en cada paso')
d = root.pos() - r_start
release(root, root.x() + 20, root.y() + 10); settle(3)
ok(hw.pos() == hp0 + d, 'al soltar va a su sitio, a la misma distancia de siempre (%s)' % ((hw.pos() - hp0).toTuple(),))
ok(hw.current_template_data['geometry']['x'] == hw.pos().x(), 'y se guarda donde esta')
# si el arrastre acaba sin que llegue el soltar
hp1 = QPoint(hw.pos())
start_drag(root); mv(root, root.x() + 20 + 9, root.y() + 10); settle(2)
d2 = root.pos() - root._dragging_self_start
root.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, QPointF(20, 10), QPointF(root.x() + 20, root.y() + 10), Qt.NoButton, Qt.NoButton, Qt.NoModifier))
ok(hw.pos() == hp1 + d2, 'si el arrastre acaba sin soltar dentro de la ventana, tambien')

# ---- 4. Windows: todas las ventanas a la vez (con un sistema simulado)
import ctypes
class FakeUser32:
    def __init__(self, off=0, fail=False):
        self.calls = []; self.off = off; self.fail = fail
        class F:
            def __init__(s, fn): s.fn = fn; s.argtypes = None; s.restype = None
            def __call__(s, *a): return s.fn(*a)
        self.GetWindowRect = F(self._gwr); self.BeginDeferWindowPos = F(lambda n: 1)
        self.DeferWindowPos = F(self._dwp); self.EndDeferWindowPos = F(lambda h: 1)
        self.wins = {}
    def _gwr(self, hwnd, ref):
        w = self.wins[hwnd]; ref._obj.left = w.x() + self.off; ref._obj.top = w.y(); return 1
    def _dwp(self, h, hwnd, after, x, y, cx, cy, fl):
        if self.fail: return 0
        self.calls.append((hwnd, x, y, fl)); return 1
fake = FakeUser32()
_u = wa._user32_cached
wa._user32_cached = lambda: fake
plat = wa.sys.platform
mgr.global_state['_rope_amount'] = 0
try:
    wa.sys.platform = 'win32'
    vis = [root] + [mgr.widgets[k] for k in K]
    for w in vis + [hw]:
        fake.wins[int(w.winId())] = w
    mgr._batch_moves_off = False
    start_drag(root); mv(root, root.x() + 20 + 4, root.y() + 10 + 2); settle(2)
    n0 = len(fake.calls)
    target = root.pos() + QPoint(10, 6)
    mv(root, target.x() + 20, target.y() + 10); settle(2)
    batch = fake.calls[n0:]
    ok(len(batch) == len(vis) and root._batch_map is True, 'Windows: las %d ventanas visibles se mueven en una sola operacion' % len(batch))
    hw_ = {c[0]: (c[1], c[2]) for c in batch}
    ok(hw_.get(int(root.winId())) == root.pos().toTuple() and all(hw_.get(int(w.winId())) == w.pos().toTuple() for w in vis),
       'cada una a su sitio, y Qt lo sabe (las posiciones coinciden)')
    ok(all(c[3] & 0x4 and c[3] & 0x10 and c[3] & 0x1 for c in batch), 'sin cambiar su orden, su tamano ni el foco')
    release(root, root.x() + 20, root.y() + 10); settle(2)
    # si las cuentas no cuadran con el sistema: de una en una
    fake2 = FakeUser32(off=7); fake2.wins = fake.wins
    wa._user32_cached = lambda: fake2
    start_drag(root); mv(root, root.x() + 25, root.y() + 12); settle(2); mv(root, root.x() + 30, root.y() + 14); settle(2)
    ok(not fake2.calls and root._batch_map is False and root.pos().x() > 0, 'si las coordenadas no cuadran, se mueven de una en una como siempre')
    release(root, root.x() + 20, root.y() + 10); settle(2)
    # si el sistema falla: se apaga y se mueven igual
    fake3 = FakeUser32(fail=True); fake3.wins = fake.wins
    wa._user32_cached = lambda: fake3
    start_drag(root); mv(root, root.x() + 25, root.y() + 12); settle(2)
    tgt = root.pos() + QPoint(9, 9)
    mv(root, tgt.x() + 20, tgt.y() + 10); settle(2)
    ok(mgr._batch_moves_off is True and root.pos() == tgt, 'si el sistema falla, se apaga para la sesion y el arrastre sigue igual')
    release(root, root.x() + 20, root.y() + 10); settle(2)
finally:
    wa.sys.platform = plat
    wa._user32_cached = _u

# ---- 5. un arrastre lento deja su resumen en rendimiento.log
logp = os.path.join(wa.LOG_DIR, 'rendimiento.log')
before = open(logp, encoding='utf-8').read() if os.path.isfile(logp) else ''
_scf = mgr.show_cables_for
def slow(*a, **k):
    time.sleep(0.03); return _scf(*a, **k)
mgr.show_cables_for = slow
start_drag(root)
t0 = time.perf_counter(); i = 0
while time.perf_counter() - t0 < 0.9:
    i += 1; mv(root, 300 + (i % 40) * 3, 200 + (i % 10)); settle(1)
release(root, 300, 200)
mgr.show_cables_for = _scf
after = open(logp, encoding='utf-8').read() if os.path.isfile(logp) else ''
new = after[len(before):]
ok('arrastre de' in new and 'pasos/s' in new and 'mover las ventanas' in new, 'resumen del arrastre lento en rendimiento.log: %s' % [l for l in new.splitlines() if 'arrastre de' in l][-1][22:160])
print('FIN OK')
