import sys
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QPointF
import numpy as np
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
worst = 0
for st_ex in ({}, {'glow': 80, 'glow_size': 25}, {'w_near': 14, 'w_far': 14, 'head_size': 60, 'glow': 80, 'glow_size': 30, 'w_start': 60, 'w_end': 300},
              {'head': 'open', 'w_end': 400, 'glow': 100, 'glow_size': 30}, {'tail': 'diamond', 'head': 'circle', 'head_size': 50, 'curve': 200, 'glow': 50},
              {'curve': -300, 'curve_far': 400, 'w_near': 8}, {'dash': 'dot', 'w_start': 400, 'w_end': 50, 'glow': 60, 'glow_size': 20}):
    for (p0, p1) in (((300, 300), (900, 420)), ((300, 300), (320, 700)), ((800, 600), (350, 250)), ((300, 300), (380, 330))):
        st = dict(wa.ARROW_DEFAULTS); st.update({'op_near': 100, 'op_far': 100}); st.update(st_ex)
        img = QImage(1200, 1000, QImage.Format_ARGB32_Premultiplied); img.fill(0)
        p = QPainter(img); wa.paint_arrow(p, QPointF(*p0), QPointF(*p1), st, 'etiqueta larga de prueba', fast=True); p.end()
        a = np.frombuffer(img.constBits(), dtype=np.uint8).reshape((1000, 1200, 4))[:, :, 3]
        ys, xs = np.nonzero(a)
        b = wa._arrow_bounds(QPointF(*p0), QPointF(*p1), st, 'etiqueta larga de prueba', False)
        inside = (xs >= b.left() - 1) & (xs <= b.right() + 1) & (ys >= b.top() - 1) & (ys <= b.bottom() + 1)
        out = int((~inside).sum())
        worst = max(worst, out)
ok(worst == 0, 'el rectangulo de cada flecha contiene todo lo que se pinta (punta, cola, resplandor, etiqueta, curvas): %d pixeles fuera' % worst)
print('FIN OK')
