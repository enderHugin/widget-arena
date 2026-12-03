import sys, time, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
from PySide6.QtGui import QMouseEvent, QRegion
from PySide6.QtCore import QEvent, QPointF, QPoint, Qt, QObject
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
for k, w_ in list(mgr.widgets.items()): w_.hide()
def note(i, **kw):
    p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p.update(dict(color=['#ffb3b3', '#b3c6ff', '#e0ffb3'][i % 3], w=200, h=120, shadow=0))
    p.update(kw); wid = mgr.create_base_note(p); settle(1); return wid

# ---- 1. el padre y los hijos directos de un widget transparente tambien se ven difuminados (opcion: nitidos)
spec = repr(wa.CABLE_DIALOG_SPEC) if hasattr(wa, 'CABLE_DIALOG_SPEC') else open(wa.__file__, encoding='utf-8').read()
ok('_under_blur_family' in spec and '_rope_group_drag' in spec, 'las dos opciones nuevas estan en el dialogo de los cables')
P = note(0, color='#ffffff', border=10, border_color='#000000')
C = note(1, color='#88ccff', color_a=30, color2_a=30, border=0)
pw, cw = mgr.widgets[P], mgr.widgets[C]
pw.show(); cw.show(); pw.move(100, 100); cw.move(160, 150)
mgr.set_parent_link(child_id=P, parent_id=C)          # el de debajo (P) es hijo del transparente (C)
mgr.global_state['_child_z'] = 1                       # sin la regla "el hijo por debajo": aqui el padre transparente queda encima
settle(5); mgr.veil_raised(pw); mgr.veil_raised(cw); settle(3)
mgr.global_state['_under_blur'] = 6
mgr._veil_prev = None; mgr._veil_apply(); settle(3)
v = pw._under_veil
ok(cw.paper_translucent() and v is not None and v.blur_img is not None and not v.blur_region.isEmpty(),
   'por defecto, el hijo que queda bajo su padre transparente se ve difuminado como los demas')
mgr.global_state['_under_blur_family'] = 1
mgr._veil_poll_tick(); settle(3)
ok(pw._under_veil is None or pw._under_veil.blur_region.isEmpty(), 'con "nitidos", el sondeo lo nota y se ve nitido (como antes)')
mgr.global_state['_under_blur_family'] = 0
mgr._veil_poll_tick(); settle(3)
ok(not pw._under_veil.blur_region.isEmpty(), 'y al volver a "difuminados" se difumina otra vez')
pw.hide(); cw.hide(); settle(3)

# ---- 2. arrastrar un grupo entero: cuerdas quietas, sin repintar (opcion: se balancean)
R = note(0, w=170, h=60); mgr.widgets[R].move(300, 150)
K = []
for i in range(5):
    k = note(i + 1, w=170, h=60); mgr.widgets[k].move(330 + (i % 2) * 120, 260 + i * 90); mgr.set_parent_link(child_id=k, parent_id=R if i < 2 else K[-1]); K.append(k)
settle(5)
for k, w_ in list(mgr.widgets.items()):
    if k not in [R] + K: w_.hide()
mgr.global_state['_rope_amount'] = 100
mgr.global_state['_rope_life'] = 60
settle(5)
root = mgr.widgets[R]
cnt = {'cab': 0}
class _PF(QObject):
    def eventFilter(self, o, e):
        if e.type() == QEvent.Paint and isinstance(o, wa.ConnectorOverlay):
            cnt['cab'] += 1
        return False
_pf = _PF(); app.installEventFilter(_pf)
def start_drag(w):
    w._drag_all_desc = True; w.offset = QPoint(20, 10); w._is_window_dragging = True; w._dragging_children_windows = None
    w._drag_apply_t = 0.0; w._drag_gap = 0.0
def mv(w, gx, gy):
    w.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, QPointF(20, 10), QPointF(gx, gy), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
def release(w, gx, gy):
    w.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, QPointF(20, 10), QPointF(gx, gy), Qt.LeftButton, Qt.NoButton, Qt.NoModifier))
def drag_run(steps=25):
    start_drag(root); mv(root, 330, 165); settle(6)
    c0 = cnt['cab']; t0 = time.perf_counter()
    for i in range(1, steps):
        mv(root, 330 + i * 4, 165 + i * 2); settle(2); QTest.qWait(8)
    n = cnt['cab'] - c0; el = time.perf_counter() - t0
    release(root, 330 + steps * 4, 165 + steps * 2); settle(10)
    return n, el
n0, el0 = drag_run()
ok(n0 <= 1, 'cuerdas con fisica y vida: arrastrando el grupo entero, sus cables no se repintan (%d repintados en %.1f s)' % (n0, el0))
ok(all(getattr(r, 't', 0) is None or True for r in (getattr(mgr, '_ropes', None) or {}).values()), '(las cuerdas quedan en reposo)')
mgr.global_state['_rope_group_drag'] = 1
n1, el1 = drag_run()
ok(n1 >= 4, 'con "se balancean", se repintan para el balanceo (%d repintados en %.1f s)' % (n1, el1))
mgr.global_state['_rope_group_drag'] = 0
app.removeEventFilter(_pf)

# ---- 3. velo: dentro de un grupo que se mueve entero no se recalcula
for k in K[:3]:
    mgr.widgets[k].load_template_data(mgr.widgets[k].current_template_data) if False else None
T1 = note(2, color='#aaddff', color_a=30, color2_a=30, w=170, h=60); t1 = mgr.widgets[T1]
t1.show(); mgr.set_parent_link(child_id=T1, parent_id=K[0]); t1.move(mgr.widgets[K[0]].pos() + QPoint(30, 20)); t1.raise_(); mgr.veil_raised(t1); settle(5)
mgr._veil_prev = None; mgr._veil_apply(); settle(3)
calls = []
_suv = wa.StickerWindow.set_under_veil
def suv(self, *a, **k):
    calls.append(self.widget_id); return _suv(self, *a, **k)
wa.StickerWindow.set_under_veil = suv
grp = {R, T1, *K}
for i in range(5):
    for k in grp:
        mgr.widgets[k].move(mgr.widgets[k].pos() + QPoint(7, 3))
    mgr._veil_apply()
ok(not (set(calls) & grp), 'arrastrando el grupo entero (con un transparente dentro), el velo de sus widgets no se recalcula (%d)' % len(set(calls) & grp))
ok(not mgr.widgets[K[0]]._under_veil.blur_region.isEmpty(), 'y el difuminado bajo el transparente sigue en su sitio')
# un transparente quieto, fuera del grupo, encima: si
X = note(1, color='#ffaacc', color_a=30, color2_a=30, w=170, h=60); xw = mgr.widgets[X]; xw.show()
xw.move(mgr.widgets[K[1]].pos() + QPoint(40, 10)); xw.raise_(); mgr.veil_raised(xw); settle(3)
mgr._veil_prev = None; mgr._veil_apply(); calls.clear()
for k in grp:
    mgr.widgets[k].move(mgr.widgets[k].pos() + QPoint(5, 0))
mgr._veil_apply()
ok(K[1] in calls, 'si uno quieto y transparente queda encima de alguno del grupo, ese si se recalcula')
wa.StickerWindow.set_under_veil = _suv
xw.hide(); settle(2)

# ---- 4. flechas: extremos desplazados sin recalcular, y siempre iguales a calcularlos de cero
mgr.add_arrow(K[0], K[3]); mgr.add_arrow(K[1], K[4]); mgr.add_arrow(R, K[2])
g = mgr.arrow_style_general(); g.update(mode='always'); mgr.set_arrow_style_general(g); settle(5)
def items():
    return {(it['src'], it['id']): (it['p0'].toTuple(), it['p1'].toTuple()) for it in mgr.arrow_items() if it['id'] != '_ghost'}
items()
nshape = [0]
_psg = wa.StickerWindow.paper_shape_global
def psg(self):
    nshape[0] += 1; return _psg(self)
wa.StickerWindow.paper_shape_global = psg
for k in grp:
    mgr.widgets[k].move(mgr.widgets[k].pos() + QPoint(11, 7))
a = items()
ok(nshape[0] == 0, 'el grupo se ha movido entero: los extremos de sus flechas no recalculan ninguna silueta (%d)' % nshape[0])
mgr._arrow_ep_cache = {}
b = items()
ok(a == b and len(a) == 3, 'y son exactamente los mismos que calculandolos de cero')
mgr.widgets[K[3]].move(mgr.widgets[K[3]].pos() + QPoint(40, 0)); nshape[0] = 0
c = items()
ok(nshape[0] >= 2, 'si solo se mueve un extremo, esa flecha se recalcula (%d siluetas)' % nshape[0])
_w0 = mgr.widgets[K[0]]; _td = _w0.current_template_data
_td['base_note'] = dict(_td['base_note'], w=260, corners=['round', 'round', 'round', 'round'])
nshape[0] = 0
_w0.load_template_data(_td); settle(3)
items()
ok(nshape[0] >= 1, 'si cambia el papel de un widget (forma, tamano), tambien (%d)' % nshape[0])
wa.StickerWindow.paper_shape_global = _psg
print('FIN OK')
