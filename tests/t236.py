# t236.py
# [PACK236] Un widget "siempre encima" con hijos que no lo son: al pasar al frente (tocarlo) o al empezar a arrastrarlo, sus hijos
# normales suben tambien (arriba de las ventanas normales), en el mismo orden entre ellos. Los de su banda, como siempre.
import sys, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtWidgets import QMessageBox
from PySide6.QtCore import Qt, QPoint
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
mgr._osd = lambda t, *a, **k: None
avisos = []
QMessageBox.warning = staticmethod(lambda parent, title, text, *a, **k: avisos.append((title, text)) or QMessageBox.Ok)

while len(mgr.widgets) < 5:
    mgr.add_new_widget()
    settle(3)
ids = list(mgr.widgets)
ok(len(ids) >= 5, 'hay widgets para probar (%d)' % len(ids))
P, H1, H2, N1, F = ids[:5]                      # padre, dos hijos, un nieto, y uno de fuera
for c, p in ((H1, P), (H2, P), (N1, H1)):
    mgr.set_parent_link(c, p)
settle()
ok(set(mgr.get_descendants(P)) == {H1, H2, N1}, 'el arbol: padre > 2 hijos > nieto')
W = mgr.widgets
def banda(wid, top):
    W[wid].always_on_top = top
banda(P, True); banda(H1, False); banda(H2, True); banda(N1, False); banda(F, False)

subidas = []
for wid, w in W.items():
    w.raise_ = (lambda w=w: subidas.append(w.widget_id))

# 1) el padre "siempre encima" pasa al frente: suben sus descendientes normales (H1 y N1), y el de su banda (H2) como siempre
W[P]._zstamp, W[H2]._zstamp = 1, 100            # (el hijo de su banda, encima del padre: el bloque esta por rehacer)
mgr._zord_cache = None
mgr._tree_raise(W[P])
ok(H1 in subidas and N1 in subidas, 'padre siempre encima: sus hijos normales suben tambien (%s)' % subidas)
ok(F not in subidas, 'los de fuera, no')
ok(H2 in subidas and subidas[-1] == P, 'los de su banda, como siempre: el bloque, con el padre arriba (%s)' % subidas)
# el orden entre los normales se respeta (el que estaba mas abajo sube primero)
for w, z in ((H1, 50), (N1, 10)):
    W[w]._zstamp = z
mgr._zord_cache = None
subidas.clear()
n = mgr._tree_raise_normals(W[P])
ok(n == 2 and subidas == [N1, H1], 'suben los dos normales, el de mas abajo primero: siguen en su orden (%s)' % subidas)

# 2) padre normal con hijos "siempre encima": nada nuevo (esos ya estan encima de todo)
banda(P, False); banda(H1, True); banda(N1, True)
subidas.clear()
ok(mgr._tree_raise_normals(W[P]) == 0 and not subidas, 'padre normal: no sube a los "siempre encima" por su cuenta')
banda(P, True); banda(H1, False); banda(N1, False)

# 3) por el camino de siempre: se activa el padre
subidas.clear()
mgr.veil_raised(W[P], True)
ok(H1 in subidas and N1 in subidas, 'al tocarlo (se activa): sus hijos normales suben')

# 4) al empezar a arrastrarlo (aunque ya estuviera activo)
w = W[P]
w.show(); settle(3)
subidas.clear()
w._is_window_dragging = True
w.offset = QPoint(0, 0)
w._dragging_children_windows = None
w._drag_pending = (w.pos() + QPoint(5, 5), Qt.NoModifier)
w._drag_apply_pending()
ok(H1 in subidas and N1 in subidas, 'al empezar a arrastrarlo: sus hijos normales suben (%s)' % subidas)
subidas.clear()
w._drag_pending = (w.pos() + QPoint(9, 9), Qt.NoModifier)
w._drag_apply_pending()
ok(not subidas, 'y solo al empezar, no en cada paso')
w._is_window_dragging = False
w._dragging_children_windows = None

# 5) con "cada widget por su cuenta" (ajuste), no se toca nada al arrastrar
mgr.get_cable_param_orig = mgr.get_cable_param
mgr.get_cable_param = lambda k, *a, **kw: 1 if k == '_tree_z' else mgr.get_cable_param_orig(k, *a, **kw)
subidas.clear()
w._is_window_dragging = True
w._drag_pending = (w.pos() + QPoint(3, 3), Qt.NoModifier)
w._drag_apply_pending()
ok(not subidas, 'con "cada widget por su cuenta", al arrastrar no sube a nadie')
w._is_window_dragging = False
ok(not avisos, 'sin avisos: %s' % avisos)
print('FIN OK')
