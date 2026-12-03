import sys, time, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
import numpy as np
from PySide6.QtGui import QMouseEvent, QRegion, QGuiApplication, QImage, QPainter, QColor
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
scr = QGuiApplication.primaryScreen()
def shot(win):
    img = scr.grabWindow(win.winId()).toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
    return np.frombuffer(img.constBits(), dtype=np.uint8).reshape(img.height(), img.width(), 4).copy()

# ---- 1. un transparente bajo otro: se atenua SOLO la parte que queda debajo (tambien cuando ademas se difumina)
U = note(0, color='#330022', color_a=40, color2_a=40, w=260, h=140)
W = note(1, color='#103010', color_a=40, color2_a=40, w=200, h=200)
u, w = mgr.widgets[U], mgr.widgets[W]
u.show(); w.show(); u.move(100, 100); settle(3)
pu = u.paper_shape_global().boundingRect()
w.move(110, pu.bottom() - 20 - (w.paper_shape_global().boundingRect().top() - w.y())); settle(3)
mgr.set_parent_link(child_id=W, parent_id=U); settle(3)
mgr.veil_raised(w); mgr.veil_raised(u); settle(3)
for blur in (5, 0):
    mgr.global_state['_under_blur'] = blur
    mgr._veil_prev = None; mgr._veil_apply(); settle(5)
    v = w._under_veil
    a = shot(w); v.hide(); settle(4); b = shot(w); v.show(); settle(3)
    H = a.shape[0]
    top = [int(a[y, :, 3].max()) < int(b[y, :, 3].max()) for y in range(int(H * 0.05), int(H * 0.12))]
    low = [abs(int(a[y, :, 3].max()) - int(b[y, :, 3].max())) <= 2 for y in range(int(H * 0.3), int(H * 0.9))]
    ok(any(top) and all(low), 'difuminado %d px: se atenua la franja que queda debajo y el resto del widget no (%d de %d filas iguales)' % (blur, sum(low), len(low)))
u.hide(); w.hide(); settle(3)
mgr.global_state['_under_blur'] = 5

# ---- 2. arrastrar un grupo cuyo padre se queda quieto: los cables del grupo se desplazan, los de fuera se repintan aparte
P00 = note(3); P0 = note(2); R = note(0)
mgr.widgets[P00].move(900, 420); mgr.widgets[P0].move(700, 60); mgr.widgets[R].move(300, 150)
K = []
for i in range(5):
    k = note(i + 1); mgr.widgets[k].move(330 + (i % 2) * 120, 260 + i * 90); mgr.set_parent_link(child_id=k, parent_id=R if i < 2 else K[-1]); K.append(k)
mgr.set_parent_link(child_id=R, parent_id=P0); mgr.set_parent_link(child_id=P0, parent_id=P00)
settle(5)
for k, w_ in list(mgr.widgets.items()):
    if k not in [R, P0, P00] + K: w_.hide()
mgr.global_state['_rope_amount'] = 0
settle(5)
root = mgr.widgets[R]
grp = mgr.connector_overlay
cnt = {'ov': 0, 'fx': 0}
class _PF(QObject):
    def eventFilter(self, o, e):
        if e.type() == QEvent.Paint and isinstance(o, wa.ConnectorOverlay):
            cnt['fx' if o is getattr(grp, '_fixed_ov', None) else 'ov'] += 1
        return False
_pf = _PF(); app.installEventFilter(_pf)
def start_drag(w):
    w._drag_all_desc = True; w.offset = QPoint(20, 10); w._is_window_dragging = True; w._dragging_children_windows = None
    w._drag_apply_t = 0.0; w._drag_gap = 0.0
def mv(w, gx, gy):
    w.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, QPointF(20, 10), QPointF(gx, gy), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
def release(w, gx, gy):
    w.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, QPointF(20, 10), QPointF(gx, gy), Qt.LeftButton, Qt.NoButton, Qt.NoModifier))
# primero el cursor encima (cables tenues), despues el arrastre: los cables pasan a opacidad plena
mgr.show_cables_for(R, faint=True); settle(10)
start_drag(root)
mv(root, 320, 160); settle(4); mv(root, 323, 162); settle(4)
ov = [o for o in grp.overlays.values() if o.isVisible()][0]
ok(not ov.faint and ov._disp_key is not None and ov._disp_key[2] is False, 'al empezar a arrastrar, los cables dejan el modo tenue (se repintan a opacidad plena)')
fx = getattr(grp, '_fixed_ov', None)
ok(getattr(grp, '_split', None) is not None and fx is not None and fx.isVisible(), 'el padre se queda quieto: los cables se reparten en dos ventanas')
c0 = dict(cnt); o0 = QPoint(ov.pos()); r0 = QPoint(root.pos())
for i in range(1, 16):
    mv(root, 323 + i * 6, 162 + i * 3); settle(2)
ok(cnt['ov'] - c0['ov'] == 0, 'la ventana de los cables del grupo no se repinta (%d) y se desplaza con el (%s)' % (cnt['ov'] - c0['ov'], (ov.pos() - o0).toTuple()))
ok(ov.pos() - o0 == root.pos() - r0, 'exactamente lo que el grupo')
ok(8 <= cnt['fx'] - c0['fx'] <= 20, 'la otra repinta una vez por paso, solo la franja de los cables que cambian (%d)' % (cnt['fx'] - c0['fx']))
# lo que se ve (las dos ventanas juntas) es lo mismo que repintandolo todo en una
def composite():
    can = np.zeros((1080, 1920, 4), dtype=np.float32)
    for win in [o for o in (ov, fx) if o.isVisible()]:
        a_ = shot(win).astype(np.float32) / 255.0
        g = win.geometry(); x0, y0 = g.x(), g.y(); hh, ww = a_.shape[:2]
        sub = can[y0:y0 + hh, x0:x0 + ww]
        al = a_[:, :, 3:4]
        sub[:] = a_[:hh, :ww] + sub * (1 - al)
    return can
settle(10); QTest.qWait(150); settle(5)          # (un paso del arrastre que esperaba su hueco)
A = composite()
mgr._cable_split_end()
ov.repaint(); settle(3)
B = composite()
_sg = scr.geometry()
A = A[_sg.top():_sg.bottom() + 1, _sg.left():_sg.right() + 1]; B = B[_sg.top():_sg.bottom() + 1, _sg.left():_sg.right() + 1]      # lo que se ve en la pantalla
diff = np.abs(A - B).max(axis=2) > 0.12
na = int((B[:, :, 3] > 0.05).sum())
ok(na > 500 and diff.sum() <= max(20, na // 300), 'las dos ventanas juntas se ven igual que una sola repintada (%d px distintos de %d)' % (diff.sum(), na))
mv(root, 323 + 16 * 6, 162 + 16 * 3); settle(3)
release(root, 323 + 17 * 6, 162 + 17 * 3); settle(10)
ok(getattr(grp, '_split', None) is None and not (fx.isVisible() if fx else False), 'al soltar, una sola ventana otra vez')
ovs = [o for o in grp.overlays.values() if o.isVisible()]
ok(not ovs or ovs[0].edge_filter is None, 'que pinta todos los cables')
app.removeEventFilter(_pf)
print('FIN OK')
