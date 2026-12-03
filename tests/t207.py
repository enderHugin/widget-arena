import sys, time, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
import numpy as np
from PySide6.QtGui import QMouseEvent, QRegion, QGuiApplication, QImage
from PySide6.QtCore import QEvent, QPointF, QPoint, Qt, QRect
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
R = note(0); mgr.widgets[R].move(300, 200)
K = []
for i in range(5):
    k = note(i + 1); mgr.widgets[k].move(330 + (i % 2) * 40, 290 + i * 80); mgr.set_parent_link(child_id=k, parent_id=R if i < 2 else K[-1]); K.append(k)
settle(10)
for k, w_ in list(mgr.widgets.items()):
    if k not in [R] + K: w_.hide()
mgr.global_state['_rope_amount'] = 0
settle(5)
root = mgr.widgets[R]
grp = mgr.connector_overlay
paints = [0]
_pe = wa.ConnectorOverlay.paintEvent
def pe(self, ev):
    paints[0] += 1; return _pe(self, ev)
wa.ConnectorOverlay.paintEvent = pe
def start_drag(w, all_desc=True):
    w._drag_all_desc = all_desc; w.offset = QPoint(20, 10); w._is_window_dragging = True; w._dragging_children_windows = None
    w._drag_apply_t = 0.0; w._drag_gap = 0.0
def mv(w, gx, gy):
    w.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, QPointF(20, 10), QPointF(gx, gy), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
def release(w, gx, gy):
    w.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, QPointF(20, 10), QPointF(gx, gy), Qt.LeftButton, Qt.NoButton, Qt.NoModifier))
scr = QGuiApplication.primaryScreen()
def ovshot(ov):
    img = scr.grabWindow(ov.winId()).toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
    return np.frombuffer(img.constBits(), dtype=np.uint8).reshape(img.height(), img.width(), 4).copy()

# ---- 1. arrastrar el grupo entero: los cables se desplazan con el, sin repintar
start_drag(root)
mv(root, 320, 210); settle(8)
ovs = [o for o in grp.overlays.values() if o.isVisible()]
ok(len(ovs) == 1, 'cables a la vista')
ov = ovs[0]
p0, o0 = paints[0], QPoint(ov.pos())
rig = []
_r = mgr._cable_drag_rigid
mgr._cable_drag_rigid = lambda wid, src: (rig.append(_r(wid, src)) or rig[-1])
for i in range(1, 16):
    mv(root, 320 + i * 7, 210 + i * 3); settle(2)
ok(all(rig) and len(rig) >= 10, 'grupo entero: cada paso se resuelve desplazando la ventana de los cables (%d de %d)' % (rig.count(True), len(rig)))
ok(paints[0] - p0 == 0, 'sin repintar nada (cuerdas sin fisica): %d repintados' % (paints[0] - p0))
d = root.pos() - QPoint(320 - 20, 210 - 10)
ok(ov.pos() - o0 == d, 'la ventana de los cables se ha movido exactamente lo que el grupo (%s)' % (d.toTuple(),))
a = ovshot(ov)
ov.repaint(); settle(3)
b = ovshot(ov)
ndiff = int((np.abs(a.astype(int) - b.astype(int)).max(axis=2) > 30).sum()) if a.shape == b.shape else -1
ncab = int((b[:, :, 3] > 0).sum())
ok(0 <= ndiff <= max(12, ncab // 500) and ncab > 0, 'lo que se ve es lo mismo que repintarlos en su sitio nuevo (%d px distintos de %d)' % (ndiff, ncab))
cw = getattr(mgr, '_crown_win', None)
if cw is not None and cw.isVisible():
    c0 = QPoint(cw.pos()); r0 = QPoint(root.pos()); mv(root, 420, 280); settle(3)
    ok(cw.pos() - c0 == root.pos() - r0 and root.pos() != r0, 'la corona tambien acompana (%s)' % ((cw.pos() - c0).toTuple(),))
else:
    print('     (sin corona a la vista)')
# con fisica de cuerdas: se repinta, pero poco
mgr.global_state['_rope_amount'] = 100
p1 = paints[0]; t0 = time.perf_counter(); pt = [0.0]
_pe2 = wa.ConnectorOverlay.paintEvent
def pe2(self, ev):
    a_ = time.perf_counter(); r_ = _pe2(self, ev); pt[0] += time.perf_counter() - a_; return r_
wa.ConnectorOverlay.paintEvent = pe2
for i in range(30):
    mv(root, 420 + i * 4, 280 + (i % 5)); settle(1); QTest.qWait(10)
el = time.perf_counter() - t0
wa.ConnectorOverlay.paintEvent = pe
ok(pt[0] / el <= 0.35, 'con fisica de cuerdas se repinta para el balanceo, sin pasar de un tercio del tiempo (%.0f %%, %.0f repintados/s)' % (pt[0] / el * 100, (paints[0] - p1) / el))
mgr.global_state['_rope_amount'] = 0
release(root, 540, 285); settle(10)
mgr._cable_drag_rigid = _r

# ---- 2. no vale si el grupo no es entero o si hay un widget transparente quieto encima de los cables
sub = mgr.widgets[K[2]]
rig.clear(); mgr._cable_drag_rigid = lambda wid, src: (rig.append(_r(wid, src)) or rig[-1])
start_drag(sub)
for i in range(6):
    mv(sub, 500 + i * 5, 520 + i * 2); settle(2)
ok(rig and all(rig), '[PACK210] arrastrar una rama (su padre se queda): los cables de la rama se desplazan y el de su padre se repinta aparte')
release(sub, 530, 532); settle(10)
T = note(2, color_a=40, color2_a=40); tw = mgr.widgets[T]; tw.show()
tw.move(root.x() + 40, root.y() + 60); tw.raise_(); mgr.veil_raised(tw); settle(5)
ok(tw.paper_translucent(), '(un widget transparente encima)')
rig.clear(); start_drag(root)
for i in range(6):
    mv(root, root.x() + 20 + 5, root.y() + 10 + 2); settle(2)
_sp = getattr(grp, '_split', None)
ok(rig and all(rig) and _sp is not None and len(_sp['S']) < len(_sp['edges']), '[PACK211] con un widget transparente quieto encima de unos cables: esos se repintan aparte y los demas se desplazan (%d de %d van con el grupo)' % (len(_sp['S']) if _sp else -1, len(_sp['edges']) if _sp else -1))
release(root, root.x() + 20, root.y() + 10); settle(10)
tw.hide(); settle(3)
mgr._cable_drag_rigid = _r

# ---- 3. el arrastre se aplica a un ritmo sostenible y el soltar deja la ultima posicion
applied = [0]
_ap = wa.StickerWindow._drag_apply_pending
def ap(self, final=False):
    if getattr(self, '_drag_pending', None) is not None: applied[0] += 1
    return _ap(self, final)
wa.StickerWindow._drag_apply_pending = ap
start_drag(root); root._drag_gap = 0.02; root._drag_apply_t = time.perf_counter()
x0 = root.x()
for i in range(40):
    mv(root, 200 + i, 300)          # 40 movimientos seguidos, sin dar tiempo a nada
ok(applied[0] <= 2, '40 movimientos del raton seguidos: se aplican %d (se juntan en uno)' % applied[0])
settle(5)
ok(applied[0] >= 1 and root.pos() == QPoint(200 + 39 - 20, 300 - 10), 'y el que se aplica es el ultimo (%s)' % (root.pos().toTuple(),))
mv(root, 260, 330)
release(root, 260, 330)
ok(root.pos() == QPoint(240, 320), 'al soltar se aplica la ultima posicion pedida aunque estuviera esperando (%s)' % (root.pos().toTuple(),))
ok(root.current_template_data['geometry']['x'] == 240, 'y es la que se guarda')
wa.StickerWindow._drag_apply_pending = _ap
settle(10)

# ---- 4. silueta y region del papel: calculadas una vez, correctas tras mover y tras cambiar la forma
w = mgr.widgets[K[0]]
def fresh_shape(w):
    w._pshape_cache = None; w._pshape_last = None; w._bp_json_memo = None; w._body_note_cache = None
    return w.paper_shape_global()
s1 = w.paper_shape_global(); r1 = w.body_region()
w.move(w.pos() + QPoint(37, 11)); settle(2)
s2 = w.paper_shape_global(); r2 = w.body_region()
f2 = fresh_shape(w)
print('     ', s1.count(), s2.count(), f2.count(), s2 == f2, s2 == s1.translated(37, 11), [s1[i].toTuple() for i in range(3)], [s2[i].toTuple() for i in range(3)], [f2[i].toTuple() for i in range(3)])
ok(s2 == f2, 'tras moverlo, la silueta guardada es la misma que calculandola de cero')
ok(r2 == QRegion(f2.translated(-w.geometry().topLeft())), 'y su region (en la ventana) es la correcta')
td = w.current_template_data
td['base_note'] = dict(td['base_note'], corners=['round', 'round', 'round', 'round'], corner_r=40) if isinstance(td.get('base_note'), dict) else td.get('base_note')
w.load_template_data(td); settle(3)
s3 = w.paper_shape_global()
ok(s3 == fresh_shape(w), 'si cambia la forma del papel, la silueta se recalcula')
t0 = time.perf_counter()
for i in range(200):
    w.body_region()
ms = (time.perf_counter() - t0) / 200 * 1000
ok(ms < 0.3, 'pedir la region otra vez cuesta %.3f ms' % ms)

# ---- 5. un cable solo se difumina a traves de un widget transparente si pasa por debajo
calls = [0]
_pb = wa._paint_blurred_through
def pb(*a, **k):
    calls[0] += 1; return _pb(*a, **k)
wa._paint_blurred_through = pb
mgr.global_state['_under_blur'] = 5
tw.show(); tw.move(root.x() + 900, root.y() + 400); mgr.veil_raised(tw); settle(5)   # cerca (menos de 300 px) pero sin cables por debajo
mgr.show_cables_for(R); settle(10)
ov = [o for o in grp.overlays.values() if o.isVisible()][0]
ov.repaint(); calls[0] = 0; ov.repaint()
far = calls[0]
c = mgr.widgets[K[0]]
tw.move(int((root.x() + c.x()) / 2) - 40, int((root.y() + c.y()) / 2) - 20); tw.raise_(); mgr.veil_raised(tw); settle(5)
mgr.show_cables_for(R); settle(5)
ov = [o for o in grp.overlays.values() if o.isVisible()][0]
ov.repaint(); calls[0] = 0; ov.repaint()
ok(far == 0 and calls[0] >= 1, 'sin cables debajo no se difumina nada (%d); con un cable debajo, si (%d)' % (far, calls[0]))
wa._paint_blurred_through = _pb
tw.hide(); mgr.hide_cables(); settle(5)

# ---- 6. sin widgets transparentes a la vista no se calcula velo
sv = [0]
_suv = wa.StickerWindow.set_under_veil
def suv(self, *a, **k):
    sv[0] += 1; return _suv(self, *a, **k)
wa.StickerWindow.set_under_veil = suv
mgr._veil_prev = None; mgr._veil_apply()          # el primero quita los velos que quedaban
sv[0] = 0
mgr._veil_prev = None; mgr._veil_apply()
ok(sv[0] == 0 and not any(getattr(getattr(x, '_under_veil', None), 'isVisible', lambda: False)() for x in mgr.widgets.values()),
   'sin widgets transparentes a la vista: no se calcula ningun velo (%d)' % sv[0])
wa.StickerWindow.set_under_veil = _suv
print('FIN OK')
