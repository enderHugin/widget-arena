# t224.py
# [PACK224] un widget animado no lleva el tinte de resaltado (una foto quieta encima de la animacion)
import sys, os, tempfile, shutil
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtGui import QImage, QColor
from PySide6.QtCore import Qt, QRect
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle(); mgr._osd = lambda *a, **k: None
src = tempfile.mkdtemp()
for i in range(3):
    im = QImage(60, 60, QImage.Format_ARGB32); im.fill(Qt.transparent)
    from PySide6.QtGui import QPainter
    p = QPainter(im); p.fillRect(QRect(10 + i * 5, 10, 30, 40), QColor(30, 120, 200)); p.end(); im.save(os.path.join(src, '%d.png' % i))
d = wa.AnimCreateDialog(mgr, None, None); d.load_folder(src); d._accept()
wid = mgr.anim_dialog_done(None, d); settle(5)
w0 = mgr.add_new_widget(); settle(5)
mgr.widgets[w0]._set_hierarchy_highlighted(True); settle(3)
ok(mgr.widgets[w0].hierarchy_border.isVisible(), 'un widget normal se resalta (tinte)')
win = mgr.widgets[wid]
win._set_hierarchy_highlighted(True); settle(3)
ok(not win.hierarchy_border.isVisible(), 'uno animado no: no queda una foto quieta encima de la animacion')
mgr.set_hierarchy_highlight(wid, True); settle(3)
ok(not win.hierarchy_border.isVisible(), 'tampoco al pasar el raton (resaltado de su familia)')
shutil.rmtree(src, ignore_errors=True)
print('FIN OK')
