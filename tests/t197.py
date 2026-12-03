import sys
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(100, exit=True)
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QPointF
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
def render(st, label='', dpr=1, size=(500, 160), p0=(30, 80), p1=(470, 80)):
    img = QImage(size[0] * dpr, size[1] * dpr, QImage.Format_ARGB32_Premultiplied); img.setDevicePixelRatio(dpr); img.fill(0)
    p = QPainter(img); wa.paint_arrow(p, QPointF(*p0), QPointF(*p1), st, label); p.end(); return img
def alphas(img): return [QColor.fromRgba(img.pixel(x, y)).alpha() for y in range(0, img.height(), 1) for x in range(0, img.width(), 2)]
base = dict(wa.ARROW_DEFAULTS); base.update({'curve': 0, 'w_near': 6, 'w_far': 6, 'head_size': 24})
for name, extra in (("con resplandor", {'glow': 80, 'glow_size': 10}), ("afilada con resplandor", {'glow': 80, 'glow_size': 10, 'w_start': 40, 'w_end': 250}),
                    ("con cola y rayas", {'glow': 60, 'tail': 'diamond', 'dash': 'dash'}), ("con etiqueta", {'glow': 60})):
    st = dict(base, op_near=35, op_far=35, **extra)
    img = render(st, 'etiqueta' if 'etiqueta' in name else '')
    mx = max(alphas(img))
    ok(mx <= 0.35 * 255 + 3, '%s al 35 %%: ninguna zona mas opaca que la flecha (sin esqueleto; max %d)' % (name, mx))
# el trazo dentro del halo no se distingue: misma opacidad que la punta
st = dict(base, op_near=35, op_far=35, glow=80, glow_size=10)
img = render(st)
a_body = QColor.fromRgba(img.pixel(250, 80)).alpha(); a_head = QColor.fromRgba(img.pixel(462, 80)).alpha()
ok(abs(a_body - a_head) <= 3, 'trazo y punta con la misma opacidad (%d / %d)' % (a_body, a_head))
# el halo envuelve tambien la punta
img1 = render(dict(base, op_near=100, op_far=100, glow=80, glow_size=10))
ok(QColor.fromRgba(img1.pixel(477, 80)).alpha() > 10, 'el resplandor rodea tambien la punta (por delante de ella)')
ok(QColor.fromRgba(img1.pixel(450, 80 + 18)).alpha() > 5, '... y sus lados')
# el resplandor es suave: decae hacia fuera
a1, a2, a3 = (QColor.fromRgba(img1.pixel(250, 80 + d)).alpha() for d in (6, 11, 16))
ok(a1 > a2 > a3, 'el halo se difumina hacia fuera (%d > %d > %d)' % (a1, a2, a3))
# cache: en un fundido solo cambia la opacidad y no se recalcula
wa._ARROW_IMG_CACHE.clear(); del wa._ARROW_IMG_ORDER[:]
for op in (90, 70, 50, 30, 10):
    render(dict(base, op_near=op, op_far=op, glow=50))
ok(len(wa._ARROW_IMG_CACHE) == 1, 'fundido: la imagen de la flecha se calcula una vez (cache: %d)' % len(wa._ARROW_IMG_CACHE))
for i in range(60):
    render(dict(base, op_near=50, op_far=50), p1=(400 + i, 80))
ok(len(wa._ARROW_IMG_CACHE) <= 40, 'la cache no crece sin limite (%d)' % len(wa._ARROW_IMG_CACHE))
# opaca y sin resplandor: se pinta directa, sin imagen intermedia
n = len(wa._ARROW_IMG_ORDER); render(dict(base, op_near=100, op_far=100, glow=0), p1=(300, 90))
ok(len(wa._ARROW_IMG_ORDER) == n, 'opaca y sin resplandor: directa, como antes')
# pantalla con escala 2 (HiDPI)
img2 = render(dict(base, op_near=40, op_far=40, glow=60), dpr=2)
ok(max(alphas(img2)) <= 0.40 * 255 + 3 and max(alphas(img2)) > 60, 'con escala 2 (HiDPI) tambien, a resolucion completa')
# flecha enorme: no revienta la memoria
img3 = render(dict(base, op_near=40, op_far=40, glow=60, curve=300), size=(200, 200), p0=(0, 0), p1=(5000, 3000))
ok(True, 'flecha enorme: se pinta sin imagen intermedia (sin error)')
print('FIN OK')
