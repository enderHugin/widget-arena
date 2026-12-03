import sys, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
import numpy as np
from PySide6.QtGui import QRegion, QGuiApplication
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
settle()
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
def note(**kw):
    p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p.update(kw)
    wid = mgr.create_base_note(p); settle(3); return wid
for k, w_ in list(mgr.widgets.items()):
    w_.hide()
W = note(color='#ffffff', border=24, border_color='#000000', shadow=0, w=300, h=300)
U = note(color='#88ccff', color_a=25, color2_a=25, border=0, shadow=0, w=200, h=200)
w, u = mgr.widgets[W], mgr.widgets[U]
w.show(); u.show(); w.move(100, 100); u.move(150, 150); settle()
mgr.veil_raised(w); mgr.veil_raised(u); settle(); mgr._veil_apply(); settle()
scr = QGuiApplication.primaryScreen()
def shot():
    img = scr.grabWindow(w.winId()).toImage().convertToFormat(wa.QImage.Format_ARGB32_Premultiplied)
    return np.frombuffer(img.constBits(), dtype=np.uint8).reshape(img.height(), img.width(), 4).copy()
for i in range(10):
    u.move(150 + i * 9, 150 + (i % 3) * 7); mgr._veil_apply(); settle(2)
a = shot()
w._under_veil.update(); settle(5)
b = shot()
ok(a.shape == b.shape and a.size > 0, 'captura de la ventana %s' % (a.shape,))
d = np.abs(a.astype(int) - b.astype(int)).max()
ok(d <= 2, 'tras repintar solo las franjas, la ventana de W queda igual que repintandola entera (dif. max %d)' % d)
w._under_veil.hide(); settle(5); c = shot(); w._under_veil.show(); settle(3)
ok(np.abs(a.astype(int) - c.astype(int)).max() > 30, '(la prueba tiene sentido: con el velo se ve distinto que sin el)')
print('FIN OK')
