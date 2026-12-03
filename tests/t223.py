# t223.py
# [PACK223] escala de un widget nuevo y mirar desde la cabeza (sin ir y venir al darse la vuelta)
import sys, json, os, tempfile, shutil, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
from PySide6.QtGui import QImage, QColor
from PySide6.QtCore import QSize, Qt, QRect, QPoint
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
mgr._osd = lambda *a, **k: None
class FakeCursor:
    p = QPoint(0, 0)
    @staticmethod
    def pos():
        return QPoint(FakeCursor.p)
wa.QCursor = FakeCursor
src = tempfile.mkdtemp(prefix='sc_')
def fr(col):
    im = QImage(200, 160, QImage.Format_ARGB32); im.fill(Qt.transparent)
    from PySide6.QtGui import QPainter
    p = QPainter(im); p.setRenderHint(QPainter.Antialiasing); p.setBrush(QColor(*col)); p.setPen(Qt.NoPen); p.drawEllipse(20, 20, 160, 130); p.end()
    return im
for att, n in (('quieto', 2), ('mirar', 9)):
    os.makedirs(os.path.join(src, att))
    for i in range(n):
        fr((40 + i * 20, 90, 140, 255)).save(os.path.join(src, att, '%02d.png' % i))
json.dump({'escala': 0.5, 'mirar_centro': [0.8, 0.25]}, open(os.path.join(src, 'anim.json'), 'w'))
d = wa.AnimCreateDialog(mgr, None, None); d.load_folder(src)
ok(d.sp_scale.value() == 50 and d.extra() == {'scale': 0.5, 'look': [0.8, 0.25]}, 'el dialogo toma escala y mirar_centro del anim.json')
d._accept()
meta = wa.anim_meta_of_file(d.result_path)
ok(meta['scale'] == 0.5 and meta['look'] == [0.8, 0.25], 'van en la descripcion')
wid = mgr.anim_dialog_done(None, d); settle(6)
g = mgr.global_state[wid]['template_data']['layer2']['geometry']
ok((g['w'], g['h']) == (100, 80), 'un widget nuevo sale a la mitad (%dx%d)' % (g['w'], g['h']))
win = mgr.widgets[wid]; pet = win._pet; pet.t.stop()
lab = win.layer2_label
head = lab.mapToGlobal(QPoint(int(lab.width() * 0.8), int(lab.height() * 0.25)))
ok(pet._look_index('mirar', head) == 0, 'el puntero sobre la cabeza: de frente')
center = lab.mapToGlobal(QPoint(lab.width() // 2, lab.height() // 2))
ok(pet._look_index('mirar', center + QPoint(0, 0)) != 0, 'sobre el centro del dibujo (lejos de la cabeza): no')
mid = lab.mapToGlobal(QPoint(int(lab.width() * 0.6), int(lab.height() * 0.25)))
i1 = pet._look_index('mirar', mid)
ok(i1 in (1, 2, 8), 'entre el centro y la cabeza, a la derecha del centro: mira a la derecha (%d)' % i1)
mid2 = lab.mapToGlobal(QPoint(int(lab.width() * 0.4), int(lab.height() * 0.25)))
i2 = pet._look_index('mirar', mid2)
ok(i2 in (4, 5, 6), 'a la izquierda del centro: a la izquierda (%d)' % i2)
# sin "escala" ni "mirar_centro" sigue como antes
json.dump({}, open(os.path.join(src, 'anim.json'), 'w'))
d2 = wa.AnimCreateDialog(mgr, None, None); d2.load_folder(src); d2.chk_pixel.setChecked(False); d2._accept()
w2 = mgr.anim_dialog_done(None, d2); settle(4)
g2 = mgr.global_state[w2]['template_data']['layer2']['geometry']
ok((g2['w'], g2['h']) == (200, 160) and wa.anim_meta_of_file(d2.result_path)['scale'] is None, 'sin escala: a su tamano (%dx%d)' % (g2['w'], g2['h']))
shutil.rmtree(src, ignore_errors=True)
print('FIN OK')
