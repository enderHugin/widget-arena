# t220.py
# [PACK220] comportamiento de los widgets animados: papeles, mirar al raton, encima, clic y paseo
import sys, json, os, copy, tempfile, shutil, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
from PySide6.QtGui import QImage, QPainter, QColor, QRegion
from PySide6.QtCore import QSize, Qt, QRect, QPoint
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
mgr._osd = lambda *a, **k: None

class FakeCursor:                                   # el cursor lo pone la prueba
    p = QPoint(0, 0)
    @staticmethod
    def pos():
        return QPoint(FakeCursor.p)
wa.QCursor = FakeCursor

src = tempfile.mkdtemp(prefix='pet_src_')
def frame(color, mark=None):
    im = QImage(60, 60, QImage.Format_ARGB32); im.fill(Qt.transparent)
    p = QPainter(im); p.fillRect(QRect(10, 10, 40, 50), QColor(*color))
    if mark is not None:
        p.fillRect(QRect(12 + mark * 4, 12, 3, 3), QColor(0, 0, 0))
    p.end(); return im
for nm, n, col in (('quieto', 2, (200, 0, 0, 255)), ('andar', 4, (0, 200, 0, 255)), ('mirar', 9, (0, 0, 200, 255)),
                   ('contenta', 2, (200, 200, 0, 255)), ('saltar', 3, (200, 0, 200, 255))):
    os.makedirs(os.path.join(src, nm))
    for i in range(n):
        frame(col, i).save(os.path.join(src, nm, '%02d.png' % i))
json.dump({'inicial': 'quieto', 'actitudes': {'saltar': {'repetir': False, 'luego': 'quieto'}, 'contenta': {'papel': 'encima'}}},
          open(os.path.join(src, 'anim.json'), 'w'))
ok(wa.anim_role_guess('Andar') == 'andar' and wa.anim_role_guess('walk-left') == 'andar_izq' and wa.anim_role_guess('saltar') == 'clic'
   and wa.anim_role_guess('quieto') is None, 'papeles deducidos del nombre')

d = wa.AnimCreateDialog(mgr, None, None)
d.load_folder(src)
roles = {a['name']: a.get('role') for a in d.atts}
ok(roles == {'andar': 'andar', 'contenta': 'encima', 'mirar': 'mirar', 'quieto': None, 'saltar': 'clic'}, 'el dialogo muestra los papeles (%s)' % roles)
d.lst.setCurrentRow([a['name'] for a in d.atts].index('quieto'))
d.cb_role.setCurrentIndex(d.cb_role.findData('clic')); d._on_role(d.cb_role.currentIndex())
roles = {a['name']: a.get('role') for a in d.atts}
ok(roles['quieto'] == 'clic' and roles['saltar'] is None, 'un papel es de una sola actitud')
d.cb_role.setCurrentIndex(0); d._on_role(0)
d.lst.setCurrentRow([a['name'] for a in d.atts].index('saltar')); d.cb_role.setCurrentIndex(d.cb_role.findData('clic')); d._on_role(d.cb_role.currentIndex())
d.lst.setCurrentRow([a['name'] for a in d.atts].index('andar')); d.add_mirror()
ok(d.atts[[a['name'] for a in d.atts].index('andar (espejo)')]['role'] == 'andar_izq', 'el espejo de andar es andar hacia la izquierda')
d.remove_sel()                                      # (quitamos el espejo: el paseo a la izquierda usara andar en espejo)
d.ed_file.setText('pet')
d._accept()
meta = wa.anim_meta_of_file(d.result_path)
ok(wa.anim_roles(meta) == {'andar': 'andar', 'mirar': 'mirar', 'encima': 'contenta', 'clic': 'saltar'}, 'los papeles van en el archivo (%s)' % wa.anim_roles(meta))
wid = mgr.anim_dialog_done(None, d)
settle(10)
win = mgr.widgets[wid]
pet = win._pet
ok(pet is not None and pet.t.isActive(), 'el widget tiene comportamiento y mira el cursor')
pet.next_walk = time.monotonic() + 1e6               # sin paseos solos durante la prueba
g = win.frameGeometry()
lab = win.layer2_label
c = lab.mapToGlobal(QPoint(lab.width() // 2, lab.height() // 2))
def at(dx, dy):
    FakeCursor.p = QPoint(c.x() + dx, c.y() + dy)
    pet._poll()
# mirar
pet.t.stop(); FakeCursor.p = QPoint(c.x() + 500, c.y()); pet.last_cur = QPoint(FakeCursor.p); pet.moved_at = 0; pet.to_idle(); pet._poll()          # sin moverse
ok(pet.state == 'idle' and win._l2_anim_att == 'quieto', 'quieto mientras el raton no se mueve')
at(400, 0)
ok(pet.state == 'look' and win._l2_anim_att == 'mirar' and win._l2_anim_idx == 1, 'raton a la derecha: mira a la derecha (fotograma 2)')
ok(not win._l2_anim_timer.isActive(), '(fotograma fijo)')
at(0, -400)
ok(win._l2_anim_idx == 3, 'arriba: fotograma 4')
at(-300, 300)
ok(win._l2_anim_idx == 6, 'abajo a la izquierda: fotograma 7')
mgr.anim_set(wid, flip=True)
at(-400, 1)
ok(win._l2_anim_idx == 1, 'con el widget en espejo, el fotograma "derecha" mira a la izquierda')
mgr.anim_set(wid, flip=False)
pet.last_cur = QPoint(FakeCursor.p); pet.moved_at = time.monotonic() - 10; pet._poll()
ok(pet.state == 'idle' and win._l2_anim_att == 'quieto' and win._l2_anim_timer.isActive(), 'el raton se para: vuelve a su actitud y se anima')
# encima (zona visible: el rectangulo de color)
win._update_window_mask_now()
FakeCursor.p = lab.mapToGlobal(QPoint(lab.width() // 2, lab.height() // 2 + 5)); pet._poll()
ok(pet.state == 'hover' and win._l2_anim_att == 'contenta', 'raton encima: contenta')
FakeCursor.p = lab.mapToGlobal(QPoint(2, 2)); pet.last_cur = QPoint(FakeCursor.p); pet.moved_at = time.monotonic() - 10; pet._poll()
ok(pet.state == 'idle' and win._l2_anim_att == 'quieto', 'en un pixel transparente no cuenta como encima')
# clic
mgr._last_click = None
pt = lab.mapTo(win, QPoint(lab.width() // 2, lab.height() // 2))
QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, pt); settle(3)
ok(pet.state == 'click' and win._l2_anim_att == 'saltar', 'clic: salta (%s, %s)' % (pet.state, win._l2_anim_att))
ok(not win.layer1_editor.isVisible() and win.layer1_label.testAttribute(Qt.WA_TransparentForMouseEvents), 'y no abre la edicion de la capa de texto vacia')
win._l2_anim_timer.stop()
for _ in range(3):
    win._anim_tick()
ok(win._l2_anim_att == 'quieto', 'el salto acaba y vuelve a quieto')
pet.react_until = 0; FakeCursor.p = QPoint(c.x() + 900, c.y() + 900); pet.last_cur = QPoint(FakeCursor.p); pet.moved_at = time.monotonic() - 10; pet._poll()
ok(pet.state == 'idle', 'y el comportamiento vuelve a estar en reposo')
ok(mgr.global_state[wid]['template_data']['layer2']['anim'].get('att') in (None, 'quieto'), 'nada de esto cambia lo guardado')
# paseo
hist_n = len(win._history)
x0 = win.pos().x()
ok(pet.walk_now(1), 'un paseo a la derecha')
ok(pet.state == 'walk' and win._l2_anim_att == 'andar' and not win._l2_anim_rflip, 'anda con la actitud andar')
pet.walk['t0'] -= pet.walk['dur'] / 2; pet._walk_step()
ok(win.pos().x() > x0, 'se mueve (%d -> %d)' % (x0, win.pos().x()))
pet.walk['t0'] -= pet.walk['dur']; tx = pet.walk['tx']; pet._walk_step()
ok(pet.state == 'idle' and win._l2_anim_att == 'quieto', 'al llegar, vuelve a quieto')
gx = mgr.global_state[wid]['template_data']['geometry']['x']
ok(gx == win.pos().x() and gx > x0, 'su nueva posicion queda guardada (%d)' % gx)
ok(len(win._history) == hist_n, 'sin entrar en deshacer')
scr = wa.QGuiApplication.screenAt(win.frameGeometry().center()).availableGeometry()
ok(scr.contains(win.frameGeometry().topLeft()) and win.frameGeometry().right() <= scr.right() + 1, 'sin salirse de su pantalla')
x1 = win.pos().x()
ok(pet.walk_now(-1) and win._l2_anim_att == 'andar' and win._l2_anim_rflip, 'a la izquierda sin actitud propia: andar en espejo')
pet.walk['t0'] -= pet.walk['dur'] / 3; pet._walk_step()
ok(win.pos().x() < x1, 'hacia la izquierda')
pet.pressed()
ok(pet.state == 'idle' and not win._l2_anim_rflip and mgr.global_state[wid]['template_data']['geometry']['x'] == win.pos().x(), 'cogerlo a medio paseo: se para donde esta')
# raton pulsado / menu abierto: no pasea
pet.next_walk = 0
FakeCursor.p = QPoint(c.x() + 900, c.y() + 900)
mgr.anim_set(wid, walk=False); pet._poll()          # [PACK258] de serie
ok(pet.state != 'walk' and mgr.global_state[wid]['template_data']['layer2']['anim'].get('walk') is None, 'pasear apagado: no pasea')
mgr.anim_set(wid, walk=True, walk_every=15)
ok(abs(pet.cfg()['every'] - 15) < 1e-6, 'cada cuanto pasea')
mgr.anim_set(wid, eyes=False, react=False, walk=False)
ok(not pet.t.isActive(), 'todo apagado: deja de mirar el cursor')
mgr.anim_set(wid, eyes=True, react=True, walk=True)
ok(pet.t.isActive(), 'y vuelve')
mgr.anim_set(wid, paused=True)
ok(not pet.t.isActive(), 'en pausa: tampoco')
mgr.anim_set(wid, paused=False)
win.hide(); settle(2)
ok(not pet.t.isActive(), 'oculto: tampoco')
win.show(); settle(4)
ok(pet.t.isActive(), 'visible: si')
mgr.set_anims_paused_all(True)
ok(not pet.t.isActive(), 'pausar todas las animaciones')
mgr.set_anims_paused_all(False)
ok(pet.t.isActive(), 'reanudar')
# menu
def _walk(m, path=()):
    out = []
    for a in m.actions():
        t = a.text().replace('&', '')
        if a.menu() is not None:
            out += _walk(a.menu(), path + (t,))
        else:
            out.append((path + (t,), a))
    return out
m1 = mgr.build_widget_context_menu(wid)
items = _walk(m1)
names = [p[-1] for p, a in items if 'Animación' in p]
names = [x.replace('\t', ' (') + ')' if '\t' in x else x for x in names]          # [PACK227] el parentesis largo va a la columna de la derecha
ok(all(x in names for x in ('Mirar al ratón', 'Reaccionar al ratón (encima, clic y doble clic)', 'Pasear de vez en cuando', 'Dar un paseo ahora')), 'menu: opciones del comportamiento')
act = next(a for p, a in items if p[-1] == 'Dar un paseo ahora')
act.trigger()
ok(pet.state == 'walk', 'Dar un paseo ahora')
pet.pressed()
# exportar / guardar como modelo: la capa de texto vacia sigue vacia (sin lorem ipsum encima)
ok(mgr._sample_td(mgr.global_state[wid]['template_data'])['layer1']['content'] == '', 'guardar como modelo no pone texto de ejemplo encima de la animacion')
# bandeja: Nuevo widget de otro tipo > Animado
mgr.build_tray_menu(); settle(2)
ti = _walk(mgr.tray_icon.contextMenu())
ok(any(p[-2:] == ('Nuevo widget de otro tipo', 'Animado (fotogramas PNG o GIF)...') for p, a in ti) and
   any(p[-2:] == ('Nuevo widget de otro tipo', 'HTML (una p\u00e1gina tuya)...') for p, a in ti), 'bandeja: Nuevo widget de otro tipo > Animado / HTML')
# una animacion sin papeles no tiene comportamiento
src2 = tempfile.mkdtemp(prefix='pet2_')
for i in range(2):
    frame((10, 10, 10, 255), i).save(os.path.join(src2, 'f%d.png' % i))
d2 = wa.AnimCreateDialog(mgr, None, None); d2.load_folder(src2); d2._accept()
w2 = mgr.anim_dialog_done(None, d2); settle(5)
ok(mgr.widgets[w2]._pet is None, 'sin papeles: sin comportamiento (no mira el cursor)')
m2 = mgr.build_widget_context_menu(w2)
items2 = _walk(m2)
a_w = next(a for p, a in items2 if p[-1] == 'Pasear de vez en cuando')
ok(not a_w.isEnabled(), 'y sus opciones salen apagadas')
shutil.rmtree(src, ignore_errors=True); shutil.rmtree(src2, ignore_errors=True)
print('FIN OK')
