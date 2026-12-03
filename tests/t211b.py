import sys, time, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(240, exit=True)
import numpy as np
from PySide6.QtGui import QMouseEvent, QRegion, QGuiApplication, QImage
from PySide6.QtCore import QEvent, QPointF, QPoint, Qt, QObject, QRect
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
for k, w_ in list(mgr.widgets.items()): w_.hide()
def note(i, **kw):
    p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p.update(dict(color=['#ffb3b3', '#b3c6ff', '#e0ffb3', '#ffe0a0'][i % 4], w=170, h=60))
    p.update(kw); wid = mgr.create_base_note(p); settle(1); return wid
VD = QRect()
for s_ in QGuiApplication.screens(): VD = VD.united(s_.geometry())
def shot(win):
    img = (win.screen() or QGuiApplication.primaryScreen()).grabWindow(win.winId()).toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
    return np.frombuffer(img.constBits(), dtype=np.uint8).reshape(img.height(), img.width(), 4).copy()
def composite(wins):
    can = np.zeros((VD.height(), VD.width(), 4), dtype=np.float32)
    for win in wins:
        if win is None or not win.isVisible():
            continue
        a_ = shot(win).astype(np.float32) / 255.0
        hs = getattr(win, '_home_scr', None)
        g = win.geometry().intersected(hs.geometry() if hs is not None else VD); x0, y0 = g.x() - win.x(), g.y() - win.y()
        a_ = a_[y0:y0 + g.height(), x0:x0 + g.width()]
        sub = can[g.y():g.y() + g.height(), g.x():g.x() + g.width()]
        sub[:] = a_ + sub * (1 - a_[:, :, 3:4])
    return can
two = len(QGuiApplication.screens()) > 1
X = 1300 if two else 300
P00 = note(3); P0 = note(2); R = note(0)
mgr.widgets[P00].move(X + 1300 if two else 700, 500); mgr.widgets[P0].move(X + 800 if two else 650, 60); mgr.widgets[R].move(X, 150)
K = []
for i in range(5):
    k = note(i + 1); mgr.widgets[k].move(X + 30 + (i % 2) * 120, 260 + i * 90); mgr.set_parent_link(child_id=k, parent_id=R if i < 2 else K[-1]); K.append(k)
mgr.set_parent_link(child_id=R, parent_id=P0); mgr.set_parent_link(child_id=P0, parent_id=P00)
big = note(1, color='#88ccff', color_a=40, color2_a=40, w=500, h=700)
settle(5)
for k, w_ in list(mgr.widgets.items()):
    if k not in [R, P0, P00, big] + K: w_.hide()
bw = mgr.widgets[big]; bw.show(); bw.move(X - 150, 80); bw.raise_(); mgr.veil_raised(bw)
mgr.global_state['_rope_amount'] = 0
mgr.global_state['_under_blur'] = 5
settle(8)
root = mgr.widgets[R]
grp = mgr.connector_overlay
cnt = {}
full = {}
class _PF(QObject):
    def eventFilter(self, o, e):
        if e.type() == QEvent.Paint and isinstance(o, wa.ConnectorOverlay):
            cnt[id(o)] = cnt.get(id(o), 0) + 1
            if e.rect().contains(o.rect()): full[id(o)] = full.get(id(o), 0) + 1
        return False
_pf = _PF(); app.installEventFilter(_pf)
def start_drag(w):
    w._drag_all_desc = True; w.offset = QPoint(20, 10); w._is_window_dragging = True; w._dragging_children_windows = None
    w._drag_apply_t = 0.0; w._drag_gap = 0.0
def mv(w, gx, gy):
    w.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, QPointF(20, 10), QPointF(gx, gy), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
def release(w, gx, gy):
    w.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, QPointF(20, 10), QPointF(gx, gy), Qt.LeftButton, Qt.NoButton, Qt.NoModifier))
start_drag(root)
x0, y0 = X + 20, 160
mv(root, x0, y0); settle(4); mv(root, x0 + 2, y0 + 1); settle(4)
vis = [o for o in grp.overlays.values() if o.isVisible()]
print('     ventanas de cables:', len(vis), [o.geometry().getRect() for o in vis])
c0 = dict(cnt); f0 = dict(full)
for i in range(1, 13):
    mv(root, x0 + 2 + i * 5, y0 + 1 + i * 2); settle(2)
settle(30); QTest.qWait(300); settle(10)          # (los repintados que esperan su hueco)
ok(getattr(grp, '_split', None) is None, 'un transparente quieto encima de casi todos los cables del grupo: sin capa partida')
nf = sum(full.get(id(o), 0) - f0.get(id(o), 0) for o in vis)
np_ = sum(cnt.get(id(o), 0) - c0.get(id(o), 0) for o in vis)
d = getattr(mgr, '_split_diag', None) or {}
ok(d.get('strip', 0) >= 10 and nf <= 4, 'cada ventana repinta solo la franja de los cables que cambian (%d parciales, %d completos)' % (d.get('strip', 0), nf))
A = composite(vis)
for o in vis: o.repaint()
settle(3)
B = composite(vis)
diff = np.abs(A - B).max(axis=2) > 0.12
na = int((B[:, :, 3] > 0.05).sum())
ok(na > 400 and diff.sum() <= max(25, na // 250), 'y se ve igual que repintandolas enteras (%d px distintos de %d)' % (diff.sum(), na))
release(root, root.x() + 20, root.y() + 10); settle(10)
app.removeEventFilter(_pf)
print('FIN OK')
