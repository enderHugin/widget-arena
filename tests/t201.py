import sys, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QColor
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
scr = QApplication.primaryScreen().geometry()
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
wid2 = mgr.add_new_widget(); settle()
A, B = mgr.widgets[wid], mgr.widgets[wid2]
A.move(40, 300); B.move(330, 330); settle()
aid = mgr.add_arrow(wid2, wid)
g = mgr.arrow_style_general(); g.update({'mode': 'always', 'w_near': 14, 'w_far': 10, 'head_size': 40, 'glow': 80, 'glow_size': 20}); mgr.set_arrow_style_general(g)
lay = mgr.arrow_layer; lay.tick(force=True); settle(5)
ov = [o for o in lay.overlays.values() if o.isVisible()][0]
it = [i for i in lay.items if i['id'] == aid][0]
bb = wa._arrow_bounds(it['p0'], it['p1'], it['style'], it['label'], it['lane']).toAlignedRect()
og = ov.geometry()
ok(og.contains(bb.intersected(scr)), 'la ventana de flechas contiene la flecha')
ok(og.width() <= bb.width() + 2 * 215 and og.height() <= bb.height() + 2 * 215, 'se ajusta a la flecha mas su margen, no a la pantalla (%dx%d para una flecha de %dx%d)' % (og.width(), og.height(), bb.width(), bb.height()))
# la flecha se pinta en su sitio
im = ov.grab().toImage()
mid = ((it['p0'] + it['p1']) / 2).toPoint() - og.topLeft()
ok(QColor.fromRgba(im.pixel(mid.x(), mid.y() - 6)).alpha() > 0 or QColor.fromRgba(im.pixel(mid.x(), mid.y() + 6)).alpha() > 0 or QColor.fromRgba(im.pixel(mid.x(), mid.y())).alpha() > 0, 'la flecha se ve en su sitio')
# arrastre: la ventana casi no cambia de tamano (holgura, como los cables)
geos = [0]; _sg = ov.setGeometry
def sg_(*a):
    geos[0] += 1; return _sg(*a)
ov.setGeometry = sg_
B._is_window_dragging = True
for i in range(40):
    B.move(330 + i * 3, 330 + (i % 5)); app.processEvents(); QTest.qWait(16)
B._is_window_dragging = False
ok(geos[0] <= 3, 'al arrastrar la ventana de flechas apenas cambia de tamano (%d veces en 40 movimientos)' % geos[0])
ok(ov.geometry().contains([i for i in lay.items if i['id'] == aid][0]['p0'].toPoint()), 'y sigue cubriendo la flecha')
# si la flecha se va lejos, la ventana la sigue (y no queda nada donde estaba)
B.move(scr.width() - 200, scr.height() - 200); A.move(scr.width() - 600, scr.height() - 220); settle(10)
it2 = [i for i in lay.items if i['id'] == aid][0]
ok(ov.geometry().contains(it2['p1'].toPoint()) and not ov.geometry().contains(QPoint(60, 310)), 'la ventana se va con la flecha y deja libre el sitio de antes')
# raton a 1000 Hz: como mucho ~60 recalculos por segundo
ticks = [0]; _tk = lay.tick
def tk(*a, **k):
    ticks[0] += 1; return _tk(*a, **k)
lay.tick = tk; lay._t.stop()
t0 = time.monotonic()
while time.monotonic() - t0 < 0.25:
    B.move(B.x() + (1 if ticks[0] % 2 else -1), B.y()); app.processEvents()
el = time.monotonic() - t0
ok(ticks[0] <= el * 70 + 2, 'movimientos a toda velocidad: %d recalculos en %.2f s (como mucho ~60 por segundo)' % (ticks[0], el))
ok(ticks[0] >= 5, 'pero si se recalcula mientras se mueve')
print('FIN OK')
