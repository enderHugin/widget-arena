import sys
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QPointF, QRect
img = QImage(900, 620, QImage.Format_ARGB32_Premultiplied); img.fill(QColor(38, 42, 54))
p = QPainter(img)
base = dict(wa.ARROW_DEFAULTS); base['w_near'] = 6; base['w_far'] = 6
rows = [
  ("igual 100/100", {}),
  ("afilada 40->200", {'w_start': 40, 'w_end': 200}),
  ("gruesa->fina 300->30", {'w_start': 300, 'w_end': 30, 'head': 'open'}),
  ("rayas 50->250", {'w_start': 50, 'w_end': 250, 'dash': 'dash'}),
  ("puntos 300->60 + glow", {'w_start': 300, 'w_end': 60, 'dash': 'dot', 'glow': 60}),
  ("colores de los widgets + degradado", {'color_from': 'src', 'color2_from': 'dst', 'grad': True, 'w_start': 150, 'w_end': 60}),
  ("opacidad 50% afilada curva", {'op_near': 50, 'op_far': 50, 'w_start': 30, 'w_end': 250, 'curve': 120}),
]
for i, (name, d) in enumerate(rows):
    st = dict(base); st.update(d)
    st = wa.arrow_resolve_colors(st, '#fef08a', '#74c0fc')
    y = 50 + i * 82
    p.setPen(QColor(220, 220, 230)); p.drawText(10, y - 18, name)
    wa.paint_arrow(p, QPointF(60, y), QPointF(820, y + 10), st, '')
p.end(); img.save('/tmp/arrows192.png'); print('ok')
