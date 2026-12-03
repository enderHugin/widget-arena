import sys, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QRect
styles = [dict(), dict(head='open', dash='dash', curve=-60, color='#6ee7b7'), dict(head='diamond', tail='circle', grad=True, color='#ff5f6d', color2='#ffc371', w_near=4, glow=60),
          dict(head='circle', dash='dot', curve=0, color='#7aa2ff', w_near=3), dict(head='none', tail='triangle', dash='dashdot', curve=120, color='#f0abfc')]
img = QImage(900, 120 * len(styles), QImage.Format_ARGB32); img.fill(QColor(38, 42, 54))
p = QPainter(img)
for i, s in enumerate(styles):
    st = dict(wa.ARROW_DEFAULTS); st.update(s)
    ra = QRect(30, i * 120 + 30, 120, 60); rb = QRect(750, i * 120 + 30, 120, 60)
    p.setPen(wa.Qt.NoPen); p.setBrush(QColor(254, 240, 138)); p.drawRoundedRect(ra, 8, 8); p.drawRoundedRect(rb, 8, 8)
    ep = wa.arrow_endpoints(ra, rb, st['gap'])
    wa.paint_arrow(p, ep[0], ep[1], st, 'depende de' if i % 2 == 0 else '')
p.end(); img.save('/tmp/arrows_demo.png'); print('saved')
