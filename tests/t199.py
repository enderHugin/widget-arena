import sys, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QPointF, Qt, QRectF
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
FAT = dict(wa.ARROW_DEFAULTS); FAT.update({'w_near': 14, 'w_far': 14, 'head_size': 40, 'glow': 80, 'glow_size': 12, 'curve': 0})
def layer(st, fast=True, size=(700, 200), p0=(40, 100), p1=(660, 100)):
    img = QImage(*size, QImage.Format_ARGB32_Premultiplied); img.fill(0)
    p = QPainter(img); wa.paint_arrow(p, QPointF(*p0), QPointF(*p1), st, '', fast=fast); p.end(); return img
def A(img, x, y): return QColor.fromRgba(img.pixel(x, y)).alpha()
# sin esqueleto, sin imagen intermedia
for name, ex in (("gorda", {}), ("afilada gorda", {'w_start': 60, 'w_end': 300}), ("gorda con puntos", {'dash': 'dot'})):
    st = dict(FAT, op_near=35, op_far=35, **ex)
    img = layer(st)
    mx = max(A(img, x, y) for y in range(0, 200, 1) for x in range(0, 700, 3))
    ok(mx <= 0.35 * 255 + 3, '%s al 35 %%: nada mas opaco que la flecha (sin esqueleto, max %d)' % (name, mx))
st = dict(FAT, op_near=35, op_far=35); img = layer(st)
ok(abs(A(img, 300, 100) - 89) <= 3 and abs(A(img, 650, 100) - 89) <= 6, 'trazo y punta exactamente a su opacidad (%d / %d)' % (A(img, 300, 100), A(img, 650, 100)))
# resplandor como el de los cables: dos franjas alrededor (sin difuminado)
img = layer(dict(FAT, op_near=100, op_far=100))
inner, outer, out = A(img, 300, 100 - 7 - 4), A(img, 300, 100 - 7 - 9), A(img, 300, 100 - 7 - 16)
ok(inner > outer > 0 and out == 0, 'resplandor de dos franjas como los cables: %d (cerca) > %d (lejos) > %d (fuera)' % (inner, outer, out))
ok(A(img, 667, 100) > 0, 'el borde rodea tambien la punta')
# flechas que se cruzan: la de encima no borra a la de debajo
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
settle()
wid = next(w for w, s in mgr.global_state.items() if isinstance(s, dict) and 'template_data' in s)
ids = [wid] + [mgr.add_new_widget() for _ in range(3)]; settle()
W = [mgr.widgets[i] for i in ids]
W[0].move(10, 330); W[1].move(600, 330); W[2].move(330, 10); W[3].move(330, 620); settle()
g = mgr.arrow_style_general(); g.update({'mode': 'always', 'w_near': 10, 'w_far': 10, 'glow': 80, 'glow_size': 14, 'curve': 0, 'op_near': 60, 'op_far': 60, 'color': '#ff4040'}); mgr.set_arrow_style_general(g)
a1 = mgr.add_arrow(ids[0], ids[1]); a2 = mgr.add_arrow(ids[2], ids[3]); settle()
lay = mgr.arrow_layer; lay.tick(force=True); settle(5)
ov = [o for o in lay.overlays.values() if o.isVisible()][0]
its = {i['id']: i for i in lay.items}
h, v = its[a1], its[a2]
y = int(round(h['p0'].y())); x = int(round(v['p0'].x()))
im = ov.grab().toImage()
off = ov.geometry().topLeft()
probe = [A(im, x - off.x() + d, y - off.y()) for d in (-14, -10, 10, 14)]          # sobre el trazo horizontal, dentro del halo de la vertical
ref = A(im, x - off.x() + 120, y - off.y())                                         # el mismo trazo lejos del cruce
ok(min(probe) >= ref - 3, 'dos flechas que se cruzan: la de encima no borra a la de debajo (%s >= %d)' % (probe, ref))
# las vistas previas (fondo opaco) siguen bien
bg = QImage(400, 120, QImage.Format_ARGB32_Premultiplied); bg.fill(QColor(20, 20, 30))
p = QPainter(bg); wa.paint_arrow(p, QPointF(20, 60), QPointF(380, 60), dict(FAT, op_near=50, op_far=50)); p.end()
ok(A(bg, 200, 60) == 255 and A(bg, 200, 5) == 255, 'vista previa sobre fondo opaco: no deja agujeros')
# rendimiento: flecha gorda en diagonal, pantalla al 150 %
dpr = 1.5
cv = QImage(int(2000 * dpr), int(1100 * dpr), QImage.Format_ARGB32_Premultiplied); cv.setDevicePixelRatio(dpr); cv.fill(0)
st = dict(FAT, glow_size=25, w_start=60, w_end=300, op_near=70, op_far=70, curve=25)
def t(fast, n=8):
    t0 = time.perf_counter()
    for i in range(n):
        p = QPainter(cv); p.setRenderHint(QPainter.Antialiasing); wa.paint_arrow(p, QPointF(1500 - i * 3, 400), QPointF(300, 600), st, '', fast=fast); p.end()
    return (time.perf_counter() - t0) / n * 1000
tf = t(True)
ok(tf < 20, 'flecha gorda afilada con resplandor, en diagonal, pantalla al 150 %%: %.1f ms (antes 55)' % tf)
print('FIN OK')
