# t222.py
# [PACK222] pixel art: se detecta, se guarda en la hoja, se escala sin suavizar y un widget nuevo sale a un multiplo exacto
import sys, json, os, tempfile, shutil
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QSize, Qt, QRect
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
mgr._osd = lambda *a, **k: None
PAL = [(115, 115, 115), (89, 50, 69), (0, 0, 0), (48, 48, 48)]
src = tempfile.mkdtemp(prefix='px_')
def sprite(i):
    im = QImage(20, 24, QImage.Format_ARGB32); im.fill(Qt.transparent)
    for y in range(4, 24):
        for x in range(3, 17):
            im.setPixel(x, y, QColor(*PAL[(x + y + i) % 4]).rgba())
    return im
for att, n in (('quieto', 2), ('andar', 4)):
    os.makedirs(os.path.join(src, att))
    for i in range(n):
        sprite(i).save(os.path.join(src, att, '%d.png' % i))
ok(wa.anim_is_pixel_art([sprite(0)]), 'pocos colores y transparencia de todo o nada: pixel art')
soft = QImage(40, 40, QImage.Format_ARGB32); soft.fill(QColor(10, 20, 30, 128))
ok(not wa.anim_is_pixel_art([soft]), 'con semitransparencias: no')
d = wa.AnimCreateDialog(mgr, None, None)
d.load_folder(src)
ok(d.pixel(), 'el dialogo marca Pixel art solo')
d.ed_file.setText('px'); d._accept()
meta = wa.anim_meta_of_file(d.result_path)
ok(meta['pixel'] is True, 'va en la descripcion de la hoja')
wid = mgr.anim_dialog_done(None, d); settle(8)
win = mgr.widgets[wid]
g = mgr.global_state[wid]['template_data']['layer2']['geometry']
ok((g['w'], g['h']) == (20 * 10, 24 * 10), 'widget nuevo a un multiplo exacto del dibujo (x10: %dx%d)' % (g['w'], g['h']))
img = win.layer2_label.pixmap().toImage()
cols = set()
for y in range(0, img.height(), 3):
    for x in range(0, img.width(), 3):
        p = img.pixel(x, y)
        if (p >> 24) & 0xFF:
            cols.add(p & 0xFFFFFF)
ok(cols <= set(QColor(*c).rgb() & 0xFFFFFF for c in PAL), 'escalado sin suavizar: solo los colores del dibujo (%d colores)' % len(cols))
c1 = QColor.fromRgba(img.pixel(3 * 10 + 1, 4 * 10 + 1)); c2 = QColor.fromRgba(img.pixel(3 * 10 + 8, 4 * 10 + 8))
ok(c1 == c2, 'cada pixel es un cuadrado de 10x10')
mgr.anim_set(wid, pixel=False); settle(2)
img2 = win.layer2_label.pixmap().toImage()
cols2 = set(img2.pixel(x, y) & 0xFFFFFF for y in range(0, img2.height(), 3) for x in range(0, img2.width(), 3) if (img2.pixel(x, y) >> 24) & 0xFF)
ok(len(cols2) > len(cols), 'quitandolo en el menu, se suaviza (%d colores)' % len(cols2))
ok(mgr.global_state[wid]['template_data']['layer2']['anim'].get('pixel') is False, 'y se guarda')
mgr.anim_set(wid, pixel=True)
# anim.json puede decirlo (o quitarlo)
json.dump({'pixel': False}, open(os.path.join(src, 'anim.json'), 'w'))
d2 = wa.AnimCreateDialog(mgr, None, None); d2.load_folder(src)
ok(not d2.pixel(), 'el anim.json manda ("pixel": false)')
# menu
m = mgr.build_widget_context_menu(wid)
def _walk(m, path=()):
    out = []
    for a in m.actions():
        t = a.text().replace('&', '')
        out += _walk(a.menu(), path + (t,)) if a.menu() is not None else [(path + (t,), a)]
    return out
it = [(p, a) for p, a in _walk(m) if p[-1] == 'Pixel art (sin suavizar al escalar)']
ok(it and it[0][1].isChecked(), 'menu: Pixel art (marcado)')
shutil.rmtree(src, ignore_errors=True)
print('FIN OK')
