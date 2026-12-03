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
scr = QGuiApplication.primaryScreen()
def shot(win):
    img = scr.grabWindow(win.winId()).toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
    return np.frombuffer(img.constBits(), dtype=np.uint8).reshape(img.height(), img.width(), 4).copy()
SG = scr.geometry()
def composite(wins):
    can = np.zeros((SG.height(), SG.width(), 4), dtype=np.float32)
    for win in wins:
        if win is None or not win.isVisible():
            continue
        a_ = shot(win).astype(np.float32) / 255.0
        g = win.geometry().intersected(SG); x0, y0 = g.x() - win.x(), g.y() - win.y()
        a_ = a_[y0:y0 + g.height(), x0:x0 + g.width()]
        sub = can[g.y():g.y() + g.height(), g.x():g.x() + g.width()]
        sub[:] = a_ + sub * (1 - a_[:, :, 3:4])
    return can

# ---- escena: un grupo (raiz y descendientes), su padre fuera y un widget transparente quieto encima de parte de sus cables
P0 = note(3); R = note(0)
mgr.widgets[P0].move(900, 60); mgr.widgets[R].move(300, 150)
K = []
for i in range(6):
    k = note(i + 1); mgr.widgets[k].move(330 + (i % 2) * 140, 260 + i * 90); mgr.set_parent_link(child_id=k, parent_id=R if i < 2 else K[-2]); K.append(k)
mgr.set_parent_link(child_id=R, parent_id=P0)
T = note(2, color='#88ccff', color_a=40, color2_a=40, w=180, h=150)
tw = mgr.widgets[T]
settle(5)
for k, w_ in list(mgr.widgets.items()):
    if k not in [R, P0, T] + K: w_.hide()
tw.show(); tw.move(560, 520); tw.raise_(); mgr.veil_raised(tw)
mgr.global_state['_rope_amount'] = 0
mgr.global_state['_under_blur'] = 5
settle(8)
ok(tw.paper_translucent(), '(un widget transparente quieto)')
root = mgr.widgets[R]
grp = mgr.connector_overlay
cnt = {}
class _PF(QObject):
    def eventFilter(self, o, e):
        if e.type() == QEvent.Paint and isinstance(o, wa.ConnectorOverlay):
            cnt[id(o)] = cnt.get(id(o), 0) + 1
        return False
_pf = _PF(); app.installEventFilter(_pf)
def start_drag(w):
    w._drag_all_desc = True; w.offset = QPoint(20, 10); w._is_window_dragging = True; w._dragging_children_windows = None
    w._drag_apply_t = 0.0; w._drag_gap = 0.0
def mv(w, gx, gy):
    w.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, QPointF(20, 10), QPointF(gx, gy), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
def release(w, gx, gy):
    w.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, QPointF(20, 10), QPointF(gx, gy), Qt.LeftButton, Qt.NoButton, Qt.NoModifier))

# ---- 1. el transparente quieto encima de unos cables del grupo: esos se repintan aparte, los demas se desplazan
rig = []
_r = mgr._cable_drag_rigid
mgr._cable_drag_rigid = lambda wid, src: (rig.append(_r(wid, src)) or rig[-1])
start_drag(root)
mv(root, 320, 160); settle(4); mv(root, 322, 161); settle(4)
sp = getattr(grp, '_split', None)
ok(sp is not None, 'la capa partida empieza aunque haya un transparente quieto encima de algunos cables')
edges = sp['edges']; S0 = set(sp['S'])
under = [e for e in edges if e[0] in sp['M'] and e[1] in sp['M'] and e not in S0]
ok(len(S0) >= 3 and len(under) >= 1, 'los cables que pasan bajo el transparente se repintan aparte (%d) y los demas van con el grupo (%d)' % (len(under), len(S0)))
ov = sp['ov']; fx = sp['fx']
c0 = cnt.get(id(ov), 0); o0 = QPoint(ov.pos()); r0 = QPoint(root.pos())
rig.clear()
starts = 0
for i in range(1, 13):
    b = getattr(grp, '_split', None)
    mv(root, 322 + i * 5, 161 + i * 2); settle(2)
    if b is None and getattr(grp, '_split', None) is not None: starts += 1
ok(all(rig) and starts == 0, 'cada paso se resuelve sin deshacer la capa partida (%d de %d, %d reinicios)' % (sum(rig), len(rig), starts))
nre = cnt.get(id(ov), 0) - c0
ok(nre <= 2, 'la ventana que se desplaza apenas se repinta (%d, solo al pasar algun cable a la otra)' % nre)
ok(ov.pos() - o0 == root.pos() - r0, 'y se mueve exactamente lo que el grupo')
settle(10); QTest.qWait(150); settle(5)          # (un paso del arrastre que esperaba su hueco)
A = composite([ov, fx] + [o for o in grp.overlays.values() if o is not ov])
mgr._cable_split_end()
for o in grp.overlays.values():
    if o.isVisible(): o.repaint()
settle(3)
B = composite([o for o in grp.overlays.values()])
diff = np.abs(A - B).max(axis=2) > 0.12
na = int((B[:, :, 3] > 0.05).sum())
ok(na > 500 and diff.sum() <= max(25, na // 250), 'lo que se ve es lo mismo que repintandolo todo (%d px distintos de %d)' % (diff.sum(), na))
release(root, 400, 200); settle(10)
mgr._cable_drag_rigid = _r

# ---- 1b. al arrastrar, unos cables del grupo entran bajo el transparente: pasan a la ventana quieta (sin deshacer nada)
tw.move(root.x() + 420, root.y() + 120); tw.raise_(); mgr.veil_raised(tw); settle(5)
rig.clear(); mgr._cable_drag_rigid = lambda wid, src: (rig.append(_r(wid, src)) or rig[-1])
start_drag(root)
x0, y0 = root.x() + 20, root.y() + 10
mv(root, x0 + 1, y0); settle(4); mv(root, x0 + 2, y0); settle(4)
sp = getattr(grp, '_split', None)
ok(sp is not None, '(capa partida)')
ov = sp['ov']; s_start = len(sp['S']); c0 = cnt.get(id(ov), 0); starts = 0
for i in range(1, 25):
    b = getattr(grp, '_split', None)
    mv(root, x0 + 2 + i * 9, y0 + i); settle(2)
    if b is None and getattr(grp, '_split', None) is not None: starts += 1
sp = getattr(grp, '_split', None)
ok(sp is not None and len(sp['S']) < s_start and starts == 0, 'al entrar bajo el transparente, %d cables pasan a la ventana quieta sin deshacer la capa partida' % (s_start - len(sp['S']) if sp else -1))
nre = cnt.get(id(ov), 0) - c0
ok(1 <= nre <= s_start - len(sp['S']) + 1, 'la que se desplaza solo se repinta para borrarlos (%d)' % nre)
settle(10); QTest.qWait(150); settle(5)
sp = getattr(grp, '_split', None)
A = composite([sp['ov'], sp['fx']] + [o for o in grp.overlays.values() if o is not sp['ov']])
mgr._cable_split_end()
for o in grp.overlays.values():
    if o.isVisible(): o.repaint()
settle(3)
B = composite([o for o in grp.overlays.values()])
diff = np.abs(A - B).max(axis=2) > 0.12
na = int((B[:, :, 3] > 0.05).sum())
ok(na > 200 and diff.sum() <= max(25, na // 250), 'y lo que se ve sigue siendo lo mismo que repintandolo todo (%d px distintos de %d)' % (diff.sum(), na))
release(root, root.x() + 20, root.y() + 10); settle(10)
mgr._cable_drag_rigid = _r

# ---- 2. si ningun cable puede ir con el grupo, no se empieza y se acaba en cada paso
big = note(1, color='#88ccff', color_a=40, color2_a=40, w=900, h=900); bw = mgr.widgets[big]
bw.show(); bw.move(150, 50); bw.raise_(); mgr.veil_raised(bw); settle(5)
st = {'s': 0, 'e': 0}
_ss = mgr._cable_fx_open
def fxo(*a, **k):
    st['s'] += 1; return _ss(*a, **k)
mgr._cable_fx_open = fxo
start_drag(root)
for i in range(12):
    mv(root, root.x() + 20 + 6, root.y() + 10 + 3); settle(2)
ok(st['s'] == 0 and getattr(grp, '_split', None) is None, 'un transparente enorme encima de todo: no se intenta partir ni una vez (%d)' % st['s'])
release(root, root.x() + 20, root.y() + 10); settle(10)
mgr._cable_fx_open = _ss
bw.hide(); settle(3)

# ---- 3. el difuminado a traves de un transparente: la imagen intermedia solo del tamano del cable, y se ve igual
mgr.show_cables_for(R); settle(10)
ovs = [o for o in grp.overlays.values() if o.isVisible()]
o1 = ovs[0]
sizes = []
_pb = wa._paint_blurred_through_body
def pbb(painter, region, clip_rect, r, paint_fn, opacity=1.0, hints=None, clip_op=None, hint=None):
    ub = region.boundingRect().intersected(clip_rect)
    if hint is not None:
        ub = ub.intersected(hint.adjusted(-3 * int(r) - 4, -3 * int(r) - 4, 3 * int(r) + 4, 3 * int(r) + 4))
    sizes.append(ub.width() * ub.height())
    return _pb(painter, region, clip_rect, r, paint_fn, opacity, hints, clip_op, hint)
wa._paint_blurred_through_body = pbb
o1.repaint(); settle(2)
a1 = shot(o1); s_hint = sum(sizes); sizes.clear()
def pbb0(painter, region, clip_rect, r, paint_fn, opacity=1.0, hints=None, clip_op=None, hint=None):
    sizes.append(region.boundingRect().intersected(clip_rect).width() * region.boundingRect().intersected(clip_rect).height())
    return _pb(painter, region, clip_rect, r, paint_fn, opacity, hints, clip_op, None)
wa._paint_blurred_through_body = pbb0
o1.repaint(); settle(2)
a0 = shot(o1); s_nohint = sum(sizes)
wa._paint_blurred_through_body = _pb
nd = int((np.abs(a1.astype(int) - a0.astype(int)).max(axis=2) > 8).sum())
ok(s_hint > 0 and s_hint <= s_nohint and nd <= 6, 'difuminado a traves: %d px de imagen intermedia (antes %d) y la misma imagen (%d px distintos)' % (s_hint, s_nohint, nd))

# ---- 4. editando el texto de un widget transparente, lo de debajo sigue difuminado (sin atenuar, como hasta ahora)
mgr.hide_cables(); settle(3)
for k in [R, P0] + K: mgr.widgets[k].hide()
U = note(0, color='#330022', color_a=40, color2_a=40, w=260, h=140)
Wb = note(1, color='#ffffff', w=200, h=200)
u, w = mgr.widgets[U], mgr.widgets[Wb]
w.show(); u.show(); w.move(100, 100); u.move(150, 160); u.raise_(); settle(3)
mgr.veil_raised(w); mgr.veil_raised(u); settle(3)
mgr._veil_prev = None; mgr._veil_apply(); settle(3)
v = w._under_veil
ok(v is not None and not v.blur_region.isEmpty(), '(sin editar: difuminado debajo)')
u._start_inline_edit_l1(); settle(40)
ok(u.layer1_editor.isVisible(), '(editando el texto)')
mgr._veil_poll_tick(); settle(5)
v = w._under_veil
ok(v is not None and not v.blur_region.isEmpty(), 'editando el texto del transparente, lo de debajo sigue difuminado')
ok(u in mgr.under_blur_windows(Wb), 'y los cables y flechas que pasan por debajo tambien')
u.layer1_editor.editing_finished.emit(None) if hasattr(u.layer1_editor, 'editing_finished') else u._on_layer1_editing_finished(None)
settle(10)
mgr._veil_poll_tick(); settle(5)
ok(not w._under_veil.blur_region.isEmpty(), 'y al acabar de editar, igual')
u.hide(); w.hide(); settle(3)

# ---- 5. vistas previas: mover una nota no obliga a dibujar otra vez su imagen
td = dict(mgr.widgets[K[0]].current_template_data)
a_ = wa._pv_note_image(td)
td2 = dict(td); td2['geometry'] = dict(td.get('geometry') or {}, x=1234, y=567)
b_ = wa._pv_note_image(td2)
ok(a_ is b_, 'la imagen de una nota para la vista previa no depende de donde este (la misma, sin volver a dibujarla)')

# ---- 6. rendimiento.log cuenta que ha pasado con la capa partida
for k in [R, P0] + K: mgr.widgets[k].show()
tw.show(); settle(5)
logf = wa._perf_log_path() if hasattr(wa, '_perf_log_path') else None
lines = []
_pl = wa._perf_log
wa._perf_log = lambda s: (lines.append(s), _pl(s))
mgr.show_cables_for(R); settle(5)
start_drag(root); root._drag_stats = None
mv(root, root.x() + 20 + 3, root.y() + 10 + 1); settle(3)
t_end = time.perf_counter() + 1.0
i = 0
while time.perf_counter() < t_end:
    i += 1
    mv(root, root.x() + 20 + 2, root.y() + 10 + (i % 3) - 1); settle(1); time.sleep(0.03)
release(root, root.x() + 20, root.y() + 10); settle(5)
wa._perf_log = _pl
dl = [l for l in lines if l.startswith('arrastre de')]
print('     ', dl[-1] if dl else lines[-3:])
ok(dl and 'capa partida:' in dl[-1], 'la linea del arrastre en rendimiento.log dice si se usaron las dos ventanas de cables y por que no')
app.removeEventFilter(_pf)
print('FIN OK')
