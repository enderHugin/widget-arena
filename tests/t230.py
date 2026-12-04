# t230.py
# [PACK230] con el raton de la cintura para abajo, el personaje mira abajo (al raton); de la cintura para arriba, "encima"
import sys, json, os, tempfile, shutil, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtGui import QImage, QColor, QPainter
from PySide6.QtCore import Qt, QPoint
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
src = tempfile.mkdtemp(prefix='cin_')
def fr(col):
    im = QImage(200, 160, QImage.Format_ARGB32); im.fill(Qt.transparent)
    p = QPainter(im); p.setBrush(QColor(*col)); p.setPen(Qt.NoPen); p.drawRect(20, 10, 160, 145); p.end()
    return im
for att, n in (('quieto', 2), ('mirar', 25), ('contento', 3)):
    os.makedirs(os.path.join(src, att))
    for i in range(n):
        fr((40 + i * 8, 90, 140, 255)).save(os.path.join(src, att, '%02d.png' % i))
json.dump({'mirar_centro': [0.6, 0.3], 'cintura': 0.75}, open(os.path.join(src, 'anim.json'), 'w'))
d = wa.AnimCreateDialog(mgr, None, None); d.load_folder(src); d.chk_pixel.setChecked(False)
ok(d.extra().get('waist') == 0.75, 'el dialogo toma la cintura del anim.json')
d._accept()
meta = wa.anim_meta_of_file(d.result_path)
ok(meta['waist'] == 0.75, 'va en la descripcion')
wid = mgr.anim_dialog_done(None, d); settle(6)
win = mgr.widgets[wid]; pet = win._pet; pet.t.stop()
lab = win.layer2_label
def at(fx, fy):
    FakeCursor.p = lab.mapToGlobal(QPoint(int(lab.width() * fx), int(lab.height() * fy)))
    pet.last_cur = QPoint(FakeCursor.p)
    pet._poll()
at(0.5, 0.9)
ok(pet.state == 'look' and win._l2_anim_att == 'mirar', 'raton encima, por debajo de la cintura: mira (%s, %s)' % (pet.state, win._l2_anim_att))
i_mid = win._l2_anim_idx
ok(i_mid in (18, 19, 20, 21, 22), 'abajo (fotograma %d)' % (i_mid + 1))
at(0.25, 0.9)
i_l = win._l2_anim_idx
at(0.85, 0.9)
i_r = win._l2_anim_idx
ok(i_l < i_r, 'abajo a la izquierda y abajo a la derecha, cada uno a su lado (%d, %d)' % (i_l + 1, i_r + 1))
at(0.5, 0.4)
ok(pet.state == 'hover' and win._l2_anim_att == 'contento', 'de la cintura para arriba: contento')
at(0.5, 0.85)
ok(pet.state == 'look' and win._l2_anim_att == 'mirar', 'y otra vez abajo: mira')
FakeCursor.p = lab.mapToGlobal(QPoint(-400, -400)); pet.last_cur = QPoint(FakeCursor.p); pet.moved_at = time.monotonic() - 10; pet._poll()
ok(pet.state == 'idle' and win._l2_anim_att == 'quieto', 'fuera (y el raton quieto): vuelve a lo suyo')
mgr.anim_set(wid, react=False); settle(2)
pet.t.stop(); pet.moved_at = time.monotonic() - 10
at(0.5, 0.9)
ok(pet.state == 'idle' and win._l2_anim_att == 'quieto', 'con "reaccionar" quitado, no hace nada')
# sin cintura: como antes (encima en todo)
json.dump({'mirar_centro': [0.6, 0.3]}, open(os.path.join(src, 'anim.json'), 'w'))
d2 = wa.AnimCreateDialog(mgr, None, None); d2.load_folder(src); d2.chk_pixel.setChecked(False); d2._accept()
ok('waist' not in d2.extra() and wa.anim_meta_of_file(d2.result_path)['waist'] is None, 'sin cintura en el anim.json: nada')
w2 = mgr.anim_dialog_done(None, d2); settle(4)
win2 = mgr.widgets[w2]; pet2 = win2._pet; pet2.t.stop()
lab2 = win2.layer2_label
FakeCursor.p = lab2.mapToGlobal(QPoint(lab2.width() // 2, int(lab2.height() * 0.9))); pet2.last_cur = QPoint(FakeCursor.p); pet2._poll()
ok(pet2.state == 'hover' and win2._l2_anim_att == 'contento', 'y abajo sigue siendo "encima"')
shutil.rmtree(src, ignore_errors=True)
print('FIN OK')
