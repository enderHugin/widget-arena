import sys, time, os
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(200, exit=True)
import numpy as np
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtCore import QPoint, QRect
mgr = wa.WidgetManager(app, None)
def settle(n=10):
    for _ in range(n): app.processEvents(); QTest.qWait(5)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
for k, w_ in list(mgr.widgets.items()): w_.hide()
dpr = QGuiApplication.primaryScreen().devicePixelRatio()
print('     escala de la pantalla:', dpr)
def note(**kw):
    p = dict(wa.BASE_NOTE_DEFAULTS); p['corners'] = list(p['corners']); p.update(kw); wid = mgr.create_base_note(p); settle(1); return wid
W = note(color='#ffffff', w=320, h=260, shadow=0, text='MMMM WWWW', text_color='#000000')
U = note(color='#2040ff', color_a=25, color2_a=25, w=220, h=220, shadow=0, text='')
w, u = mgr.widgets[W], mgr.widgets[U]
w.show(); u.show(); w.move(200, 150); u.move(330, 200); u.raise_(); settle(5)
mgr.global_state['_under_blur'] = 3
mgr.veil_raised(w); mgr.veil_raised(u); settle(3)
mgr._veil_prev = None; mgr._veil_apply(); settle(5)
v = w._under_veil
ok(v is not None and v.blur_img is not None and not v.blur_region.isEmpty(), '(difuminado bajo el transparente)')
cw = w.central_widget
_g = cw.grab(); print('     captura:', _g.width(), _g.height(), _g.devicePixelRatio(), 'imagen difuminada:', v.blur_img.width(), v.blur_img.height(), v.blur_img.devicePixelRatio())
bw = v.blur_img.width() / v.blur_img.devicePixelRatio(); bh = v.blur_img.height() / v.blur_img.devicePixelRatio()
ok(abs(bw - cw.width()) <= 1 and abs(bh - cw.height()) <= 1, 'la imagen difuminada mide lo mismo que el widget (%.0fx%.0f / %dx%d) en una pantalla al %d %%' % (bw, bh, cw.width(), cw.height(), round(dpr * 100)))
def img_of(win):
    im = win.grab().toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
    im = im.scaled(win.width(), win.height())
    return np.frombuffer(im.constBits(), np.uint8).reshape(im.height(), im.bytesPerLine() // 4, 4)[:, :win.width()].astype(float)
a = img_of(cw)                       # con el velo (difuminado)
v.hide(); settle(2)
b = img_of(cw)                       # sin velo (nitido)
v.show(); settle(2)
br = v.blur_region.boundingRect().intersected(QRect(0, 0, cw.width(), cw.height()))
def centroid(x):
    sub = x[br.top():br.bottom() + 1, br.left():br.right() + 1, :3].mean(axis=2)
    ink = np.clip(255 - sub, 0, None)
    ys, xs = np.mgrid[0:sub.shape[0], 0:sub.shape[1]]
    s = ink.sum()
    return (float((xs * ink).sum() / s), float((ys * ink).sum() / s), s)
ca, cb = centroid(a), centroid(b)
ok(cb[2] > 1000, '(hay texto debajo del transparente)')
ok(abs(ca[0] - cb[0]) <= 2.5 and abs(ca[1] - cb[1]) <= 2.5, 'lo difuminado queda en su sitio: centro del texto nitido (%.1f, %.1f) y difuminado (%.1f, %.1f)' % (cb[0], cb[1], ca[0], ca[1]))
# al cambiar de monitor (otra escala), se vuelve a capturar
_k = v._bkey_done
ok(_k is not None and abs(_k[3] - dpr) < 0.01, 'la escala del monitor forma parte de lo que decide si hay que capturar otra vez (%s)' % (_k,))
print('FIN OK')
