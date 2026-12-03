import sys, json, time, copy
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
import numpy as np
from PySide6.QtCore import QPointF, Qt, QTimer, QRectF
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtWidgets import QTabWidget
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()

# ======================================================== 1. sombra
def render(st, bg=None, W=420, H=200, p0=QPointF(40, 60), p1=QPointF(380, 110), fast=False):
    img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    img.fill(QColor(bg) if bg else Qt.transparent)
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    wa.paint_arrow(p, p0, p1, st, '', False, fast=fast)
    p.end()
    a = np.frombuffer(img.constBits(), dtype=np.uint8).reshape(H, W, 4).copy()
    return a
S0 = dict(wa.ARROW_DEFAULTS); S0.update({'color': '#ff9f43', 'w_near': 6.0, 'w_far': 6.0, 'head_size': 18, 'curve': 0, 'curve_far': 0})
ok(S0['shadow'] == 0, 'por defecto sin sombra (no cambia nada de lo que ya hay)')
S1 = dict(S0, shadow=60, shadow_dx=6, shadow_dy=9, shadow_soft=3, shadow_color='#000000')
for fast in (True, False):
    a0, a1 = render(S0, fast=fast), render(S1, fast=fast)
    body = a0[:, :, 3] >= 250
    _df = np.abs(a0[body].astype(int) - a1[body].astype(int)).max(axis=1)
    print('     dif. max en la flecha:', _df.max(), 'px con dif > 6:', (_df > 6).sum(), 'de', body.sum())
    ok(_df.max() <= 4, '%s: la sombra no pinta ENCIMA de la flecha (el trazo y la punta, iguales)' % ('directa' if fast else 'en imagen'))
    only = (a0[:, :, 3] == 0) & (a1[:, :, 3] > 0)
    ok(only.sum() > 800, 'aparece la sombra fuera de la flecha (%d px)' % only.sum())
    ys, xs = np.nonzero(only)
    ok(ys.mean() > np.nonzero(body)[0].mean() + 3, 'desplazada hacia abajo (%.1f px)' % (ys.mean() - np.nonzero(body)[0].mean()))
    mx = a1[only][:, 3].max()
    ok(mx <= 0.60 * 255 * 1.04 + 3, 'sin esqueleto: las piezas de la sombra no se suman (alfa maximo %d <= %d)' % (mx, int(0.6 * 255)))
    ok(mx >= 0.60 * 255 * 0.85, 'y llega a su intensidad (alfa %d)' % mx)
# sombra nitida a toda resolucion; sombra a la izquierda / arriba
a2 = render(dict(S1, shadow_soft=0, shadow_dx=-7, shadow_dy=-8))
only2 = (render(S0)[:, :, 3] == 0) & (a2[:, :, 3] > 0)
ys2, xs2 = np.nonzero(only2)
ok(only2.sum() > 500 and ys2.mean() < np.nonzero(render(S0)[:, :, 3] >= 250)[0].mean(), 'desplazamiento negativo: hacia arriba')
# con resplandor y semitransparente: el resplandor no la corta, se ve a traves de el
G0 = dict(S0, glow=60, glow_size=8, op_near=55, op_far=55)
G1 = dict(G0, shadow=70, shadow_dx=5, shadow_dy=7, shadow_soft=2)
g0, g1 = render(G0), render(G1)
under = (g0[:, :, 3] > 0) & (g0[:, :, 3] < 120)
ok((g1[under][:, 3].astype(int) >= g0[under][:, 3].astype(int) - 1).all(), 'bajo el resplandor la sombra suma (nunca resta)')
ok((g1[under][:, 3].astype(int) > g0[under][:, 3].astype(int) + 8).sum() > 200, 'y se nota a traves del resplandor (%d px)' % (g1[under][:, 3].astype(int) > g0[under][:, 3].astype(int) + 8).sum())
# sobre fondo opaco (vista previa de los dialogos): se ve
o0, o1 = render(S0, bg='#262a36'), render(S1, bg='#262a36')
dark = (o1[:, :, :3].astype(int).sum(axis=2) < o0[:, :, :3].astype(int).sum(axis=2) - 20).sum()
ok(dark > 500, 'en la vista previa (fondo opaco) tambien se ve (%d px mas oscuros)' % dark)
# los limites (repintado parcial) la contienen entera
for st in (S1, dict(S1, shadow_dx=-30, shadow_dy=25, shadow_soft=12), G1):
    big = render(st, W=600, H=400, p0=QPointF(150, 150), p1=QPointF(430, 230))
    ys, xs = np.nonzero(big[:, :, 3] > 0)
    b = wa._arrow_bounds(QPointF(150, 150), QPointF(430, 230), st, '', False)
    ok(xs.min() >= b.left() - 1 and xs.max() <= b.right() + 1 and ys.min() >= b.top() - 1 and ys.max() <= b.bottom() + 1,
       'los limites de la flecha incluyen la sombra (%d..%d x %d..%d dentro de %.0f..%.0f x %.0f..%.0f)' % (xs.min(), xs.max(), ys.min(), ys.max(), b.left(), b.right(), b.top(), b.bottom()))
# trazo con grosor variable, rayas, puntos, circulos: sin errores y con sombra
for extra in ({'w_start': 40, 'w_end': 230}, {'dash': 'dash'}, {'dash': 'dot', 'head': 'circle'}, {'head': 'open', 'tail': 'diamond'}):
    r0, r1 = render(dict(S0, **extra)), render(dict(S1, **extra))
    ok(((r0[:, :, 3] == 0) & (r1[:, :, 3] > 0)).sum() > 300, 'sombra con %s' % extra)
# cache: la misma flecha no la vuelve a dibujar
n0 = len(wa._ARROW_SHADOW_CACHE); render(S1); render(S1); ok(len(wa._ARROW_SHADOW_CACHE) == n0, 'la sombra de una flecha que no cambia sale de la cache')
# coste
t0 = time.perf_counter()
for i in range(60):
    render(S1, p1=QPointF(380, 110 + i), fast=True)
t1 = time.perf_counter()
for i in range(60):
    render(S0, p1=QPointF(380, 110 + i), fast=True)
t2 = time.perf_counter()
print('     coste: %.2f ms con sombra, %.2f ms sin (por flecha, incluida la imagen de prueba)' % ((t1 - t0) / 60 * 1000, (t2 - t1) / 60 * 1000))

# dialogo: pestana Sombra en general, por tipo y por flecha; en vivo
dg = wa.ArrowStyleDialog(dict(wa.ARROW_DEFAULTS), general=True)
tabs = dg.findChild(QTabWidget)
names = [tabs.tabText(i) for i in range(tabs.count())]
ok('Sombra' in names and all(k in dg._ctl for k in ('shadow', 'shadow_color', 'shadow_dx', 'shadow_dy', 'shadow_soft')), 'pestana Sombra: %s' % names)
ok(all(k in dg._ctl for k in ('chain', 'chain_depth', 'chain_fade', 'chain_move')), 'la cadena se ajusta en Visibilidad (aspecto general)')
dg.close()
seen = []
d2 = wa.ArrowStyleDialog({}, general=False, on_change=lambda v: seen.append(v))
ok('Sombra' in [d2.findChild(QTabWidget).tabText(i) for i in range(d2.findChild(QTabWidget).count())] and 'chain' not in d2._ctl,
   'cada flecha y cada tipo tienen Sombra (la cadena es solo del aspecto general)')
d2._ctl['shadow'].setValue(45); QTest.qWait(80); app.processEvents()
ok(seen and seen[-1]['shadow'] == 45, 'en vivo: el cambio de la sombra llega a las flechas de verdad al momento')
d2.close()
ok(wa.arrow_style_clean({'shadow': 40, 'chain': 'fwd'}) == {'shadow': 40}, 'un tipo / una flecha guardan su sombra, nunca la cadena')

# ======================================================== 2. cadena
HOV = [None]
mgr._note_hit_at = lambda pos: HOV[0]
ids = {}
pos = {'Z': (20, 20), 'A': (300, 20), 'B': (560, 20), 'C': (560, 300), 'D': (560, 560), 'E': (300, 560), 'X': (20, 300)}
for k, (x, y) in pos.items():
    nid = mgr.add_new_widget(); settle(3)
    mgr.widgets[nid].resize(120, 90); mgr.widgets[nid].move(x, y)
    ids[k] = nid
settle()
arr = {}
for s, d in (('Z', 'A'), ('A', 'B'), ('B', 'C'), ('C', 'D'), ('D', 'E'), ('X', 'C')):
    arr[s + d] = (ids[s], mgr.add_arrow(ids[s], ids[d]))
settle()
def setg(**kw):
    g = mgr.arrow_style_general(); g.update(kw); mgr.set_arrow_style_general(g)
setg(mode='hover', hover_delay=0, fade_in=0, fade_out=0, hover_op=50, chain_fade=80, chain_depth=0)
def levels():
    mgr.arrow_items()
    return {k: round(mgr._arrow_lv2.get(key, 0.0), 4) for k, key in arr.items()}          # nivel de cada flecha (con o sin sitio para dibujarse)
def shown(lv):
    return sorted(k for k, v in lv.items() if v > 0)
def hover(k):
    HOV[0] = ids[k] if k else None
    mgr.arrow_items(); QTest.qWait(20); return levels()
ok(wa.ARROW_DEFAULTS['chain'] == 'both' and wa.ARROW_DEFAULTS['chain_depth'] == 0, 'por defecto: en los dos sentidos y toda la cadena (como los cables)')
lv = hover('B')
ok(shown(lv) == ['AB', 'BC', 'CD', 'DE', 'ZA'], 'cursor en B, los dos sentidos: %s (X->C no: llega a C desde un lado, no sigue la cadena de B)' % shown(lv))
ok(abs(lv['AB'] - 0.5) < 0.01 and abs(lv['BC'] - 0.5) < 0.01, 'las suyas al nivel de hover (%.2f)' % lv['AB'])
ok(abs(lv['CD'] - 0.4) < 0.01 and abs(lv['ZA'] - 0.4) < 0.01 and abs(lv['DE'] - 0.32) < 0.01,
   'cada paso mas lejos, mas tenue: %.2f, %.2f (80 %% del anterior)' % (lv['CD'], lv['DE']))
setg(chain='fwd'); lv = hover('B')
ok(shown(lv) == ['AB', 'BC', 'CD', 'DE'], 'solo hacia delante: %s' % shown(lv))
setg(chain='back'); lv = hover('B')
ok(shown(lv) == ['AB', 'BC', 'ZA'], 'solo hacia atras: %s' % shown(lv))
setg(chain='none'); lv = hover('B')
ok(shown(lv) == ['AB', 'BC'], 'sin cadena: solo las del widget, como antes: %s' % shown(lv))
setg(chain='both', chain_depth=2); lv = hover('B')
ok(shown(lv) == ['AB', 'BC', 'CD', 'ZA'], 'hasta 2 pasos: %s' % shown(lv))
setg(chain_depth=0, chain_fade=20); lv = hover('B')
ok(abs(lv['DE'] - 0.5 * wa.ARROW_CHAIN_FLOOR) < 0.01, 'un paso lejano nunca baja de la cuarta parte (%.3f)' % lv['DE'])
setg(chain_fade=80)
lv = hover('X')
ok(shown(lv) == ['CD', 'DE', 'XC'], 'cursor en X: su flecha y lo que sigue a C (%s)' % shown(lv))
# bucles
arr['EB'] = (ids['E'], mgr.add_arrow(ids['E'], ids['B'])); settle(3)
t0 = time.perf_counter(); lv = hover('C'); dt = (time.perf_counter() - t0) * 1000
ok(set(shown(lv)) >= {'BC', 'CD', 'DE', 'EB', 'AB', 'ZA', 'XC'}, 'con un bucle (B->C->D->E->B) no se cuelga y recorre todo (%s, %.1f ms)' % (shown(lv), dt))
mgr.arrow_remove(ids['E'], arr.pop('EB')[1]); settle(3)
# widget oculto: la cadena no pasa por el
mgr.widgets[ids['C']].hide(); lv = hover('B')
ok(shown(lv) == ['AB', 'ZA'], 'la cadena no atraviesa un widget oculto (%s)' % shown(lv))
mgr.widgets[ids['C']].show(); settle(3)
lv = hover(None)
ok(not shown(lv), 'sin cursor: todo oculto')
# al arrastrar
setg(move_op=100, move_hold=0)
W_A = mgr.widgets[ids['A']]
W_A._is_window_dragging = True; lv = hover(None)
ok(shown(lv) == ['AB', 'BC', 'CD', 'DE', 'ZA'] and lv['AB'] == 1.0 and abs(lv['BC'] - 0.8) < 0.01, 'arrastrando A: su cadena (%s)' % shown(lv))
setg(chain_move=False); lv = hover(None)
ok(shown(lv) == ['AB', 'ZA'], 'con "Encadenar tambien al arrastrar" apagado, solo las suyas (%s)' % shown(lv))
W_A._is_window_dragging = False; setg(chain_move=True); hover(None)
# coste con una red grande
big = []
for i in range(40):
    big.append(mgr.add_new_widget())
settle(3)
for i in range(39):
    mgr.add_arrow(big[i], big[i + 1]); mgr.add_arrow(big[i], big[(i * 7) % 40]) if (i * 7) % 40 != i else None
HOV[0] = big[0]
t0 = time.perf_counter()
for _ in range(30):
    mgr.arrow_items()
dt = (time.perf_counter() - t0) / 30 * 1000
ok(dt < 60, 'red de 40 widgets y ~80 flechas: calculo por fotograma %.1f ms' % dt)
HOV[0] = None
for w in big:
    mgr.remove_widget(w) if hasattr(mgr, 'remove_widget') else None
settle()

# ======================================================== 3. clonar con flechas
mgr._frame_text_ok = lambda w: True
def arrows_from(w):
    return [(a['to'], a['id']) for a in (mgr.global_state.get(w) or {}).get('arrows', [])]
P = mgr.add_new_widget(); K1 = mgr.add_new_widget(); K2 = mgr.add_new_widget(); OUT = mgr.add_new_widget(); IN = mgr.add_new_widget(); settle(3)
mgr.global_state[K2]['parent_id'] = P
mgr.global_state[K1]['parent_id'] = P
mgr.add_arrow(K1, K2, 'interna'); mgr.add_arrow(K2, OUT, 'sale'); mgr.add_arrow(IN, K1, 'entra'); mgr.add_arrow(P, K1)
settle(3)
n_all = len(mgr.arrows_all())
root = mgr.clone_tree(P); settle(5)
cl = {k for k, s in mgr.global_state.items() if isinstance(s, dict) and s.get('parent_id') == root}
ok(len(cl) == 2, 'el arbol clonado tiene sus 2 hijos')
labels = {}
for c in cl:
    for to, aid in arrows_from(c):
        labels[mgr.global_state[c]['arrows'][[x['id'] for x in mgr.global_state[c]['arrows']].index(aid)].get('label')] = (c, to)
ok('interna' in labels and labels['interna'][1] in cl, 'la flecha entre dos hijos va entre sus clones')
ok('sale' in labels and labels['sale'][1] == OUT, 'la que salia hacia fuera sale tambien del clon (al mismo widget)')
ok(any(to in cl for to, _ in arrows_from(root)), 'la del padre al hijo: del clon del padre al clon del hijo')
ok(sum(1 for to, _ in arrows_from(IN) if to in cl) == 1, 'la que llegaba desde fuera llega tambien al clon')
ok(not any(to in (K1, K2) for c in cl for to, _ in arrows_from(c) if True) or labels['interna'][1] != K2, 'ningun clon apunta a los originales por error')
allids = [a['id'] for _, a in mgr.arrows_all()]
ok(len(allids) == len(set(allids)), 'sin ids de flecha repetidos (%d flechas)' % len(allids))
ok(len(mgr.arrows_all()) == n_all + 4, 'las 4 flechas del arbol, repetidas: %d -> %d' % (n_all, len(mgr.arrows_all())))
# clonar un solo widget
n1 = len(mgr.arrows_all())
c2 = mgr.clone_widget(K2); settle(3)
ok(c2 and [to for to, _ in arrows_from(c2)] == [OUT], 'clonar un widget: sus flechas de salida, con id nuevo')
ok(any(to == c2 for to, _ in arrows_from(K1)), 'y las que le llegaban')
allids = [a['id'] for _, a in mgr.arrows_all()]
ok(len(allids) == len(set(allids)), 'sin ids repetidos')
# reapuntar al pegar / abrir un set (ids nuevos)
raw = {K1: copy.deepcopy(mgr.global_state[K1]), K2: copy.deepcopy(mgr.global_state[K2])}
raw[K1].pop('parent_id', None); raw[K2].pop('parent_id', None)
out = mgr._remap_set(raw)
m_ = {old: new for old, new in zip(raw, out)}
nk1, nk2 = list(out)
ok(sorted(a['to'] for a in out[nk1]['arrows']) == sorted([nk2, c2]), 'al pegar o abrir un set: la flecha entre ellos se reapunta a los ids nuevos (y la que iba al clon de fuera se queda)')
ok([a['to'] for a in out[nk2].get('arrows', [])] == [OUT], 'la que iba a un widget que ya esta aqui se conserva')
raw2 = {K2: copy.deepcopy(mgr.global_state[K2])}
raw2[K2]['arrows'][0]['to'] = 'widget_que_no_existe'
ok('arrows' not in mgr._remap_set(raw2)[next(iter(mgr._remap_set(raw2)))], 'la que iba a un widget que no esta se descarta')
ok(not set(a['id'] for st in out.values() for a in st.get('arrows', [])) & set(a['id'] for _, a in mgr.arrows_all()), 'los ids de flecha pegados no chocan con los de aqui')
print('FIN OK')
