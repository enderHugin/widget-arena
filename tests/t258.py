# t258.py
# [PACK258] Tim no pasea solo; con Ctrl + clic camina hacia el puntero mientras no se suelta Ctrl. El interruptor "Con sonido" se guarda.
# "Que se asome Tim ahora" en el arbol, tambien si ya lo tienes. Sonidos nuevos: asoma, tienda, sigue.
import sys, os, time, shutil
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
from PySide6.QtCore import QPoint, Qt, QPointF, QEvent
from PySide6.QtGui import QImage, QMouseEvent
R = os.environ['WA_REPO']
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
app.setQuitOnLastWindowClosed(False)
mgr = wa.WidgetManager(app, None); settle()
webs, suena = [], []
wa.tienda_abrir_web = lambda u=None: webs.append(u)
sonar0 = wa.sonar
wa.sonar = lambda q, p, bucle=False: suena.append((q, p))

w = mgr.regalo_poner('arbol'); settle(20)
win = mgr.widgets[w]; pet = win._pet
an = lambda: mgr.global_state[w]['template_data']['layer2']['anim']
def acciones(m, out=None):
    out = [] if out is None else out
    for a in m.actions():
        acciones(a.menu(), out) if a.menu() is not None else out.append(a)
    return out
def menu():
    from PySide6.QtWidgets import QMenu
    m = QMenu(); mgr._anim_menu(m, w, win._l2_anim, mgr.global_state[w]['template_data']['layer2']); menu.m = m
    return {a.text(): a for a in acciones(m)}

# ---- el arbol no sabe andar: Ctrl + clic no cambia
ok(not pet.sigue() and pet.state == 'idle', 'quien no sabe andar no sigue a nadie')

# ---- con sonido / sin sonido
mgr.anim_set(w, sound=False); suena.clear(); pet.suena('clic')
ok(an().get('sound') is False and not suena and not menu()['Con sonido'].isChecked(), 'sin sonido: se guarda y no suena')
mgr.anim_set(w, sound=True); pet.suena('clic')
ok('sound' not in an() and suena == [('arbol', 'clic')], 'con sonido otra vez')

# ---- que se asome Tim ahora, aunque ya lo tengas
wa.tienda_compras_guardar({'tim': {'codigo': 'x'}}); suena.clear()
menu()['Que se asome Tim ahora'].trigger()
ok(win._l2_anim_att == 'asoma' and suena == [('tim', 'asoma')], 'se asoma cuando se le pide')
b = lambda x: [os.path.basename(f) for f in wa.sonidos_de('tim', x)]
ok(b('asoma') == ['tim-asoma.wav'] and b('tienda') == ['tim-tienda.wav'] and len(b('sigue')) == 3 and len(b('encima')) == 3 == len(b('coge')), '[PACK263] la voz de Tim, en cada papel')
vz = wa.SONIDOS_WEB.pop('tim-asoma.wav'); wa._SONIDO_OK.clear()
ok(b('asoma') == b('encima'), 'si no hubiera el de asomarse, el de encima')
wa.SONIDOS_WEB['tim-asoma.wav'] = vz; wa._SONIDO_OK.clear()
# una instalacion de antes: los chillidos viejos (mismo nombre u otro) no se usan, y se bajan los nuevos
os.makedirs(D + '/viejo/defaults/sonidos'); shutil.copy(R + '/defaults/sonidos/tim-andar-1.wav', D + '/viejo/defaults/sonidos/')
for f in ('tim-llega.wav', 'tim-clic-1.wav', 'tim-clic-3.wav'): open(D + '/viejo/defaults/sonidos/' + f, 'wb').write(b'RIFFviejo')
app0, wa.APP_DIR = wa.APP_DIR, D + '/viejo'; os.makedirs(wa.SONIDOS_DIR, exist_ok=True); open(wa.SONIDOS_DIR + '/tim-doble-1.wav', 'wb').write(b'RIFFviejo')
ok(b('llega') == [] and b('clic') == [] and b('doble') == [] and b('andar') == ['tim-andar-1.wav'], 'los viejos no suenan')
off = os.environ.pop('WA_OFFLINE', None); ped = []
get0, wa._tienda_get = wa._tienda_get, lambda u, lim: ped.append(u) or open(R + '/defaults/sonidos/' + u.rsplit('/', 1)[1], 'rb').read()
wa.sonidos_traer('tim').join(20); wa._tienda_get = get0; os.environ['WA_OFFLINE'] = off or '1'
ok(len(ped) == len(wa.SONIDOS_WEB) - 1 and b('llega') == ['tim-llega.wav'] and len(b('clic')) == 3 == len(b('doble')), 'y se cambian por los nuevos')
wa.APP_DIR = app0
os.makedirs(wa.DATA_DIR + '/sonidos', exist_ok=True); shutil.copy(R + '/defaults/sonidos/tim-salir.wav', wa.DATA_DIR + '/sonidos/tim-asoma.wav')
ok(os.path.basename(wa.sonidos_de('tim', 'asoma')[0]) == 'tim-asoma.wav', 'y cuando los tiene, los suyos')

# ---- un personaje que sabe andar (el mismo dibujo, con otros papeles)
import copy
meta = copy.deepcopy(win._l2_anim)
for a in meta['att']:
    a.pop('role', None)
    if a['name'] == 'rapidas': a['role'] = 'andar'
win._l2_anim = meta; win._pet_sync()
ok('andar' in wa.anim_roles(meta), 'sabe andar')
class Cur:
    p = QPoint(5, 5)
    @staticmethod
    def pos(): return QPoint(Cur.p)
wa.QCursor = Cur
ok(pet.cfg()['walk'] is False and not menu()['Pasear de vez en cuando'].isChecked(), 'de serie no pasea solo')
pet.to_idle(); pet.next_walk = 0; pet.last_cur = QPoint(Cur.p); pet.moved_at = 0; pet._poll()
ok(pet.state == 'idle', 'ni aunque pase el tiempo')
menu()['Pasear de vez en cuando'].trigger(); win._l2_anim = meta
ok(an().get('walk') is True and pet.cfg()['walk'], 'pero se puede encender')
mgr.anim_set(w, walk=False); win._l2_anim = meta; ok('walk' not in an(), 'y apagar')

# ---- Ctrl + clic
ctrl = [True]; pet._ctrl = lambda: ctrl[0]
ag = app.primaryScreen().availableGeometry()
win.move(ag.right() - win.width() - 20, ag.bottom() - win.height() - 20); settle(5)
def raton(tipo, botones, mods=Qt.ControlModifier):
    p = QPointF(win.width() * .42, win.height() * .5)
    e = QMouseEvent(tipo, p, QPointF(win.mapToGlobal(p.toPoint())), Qt.LeftButton if tipo != QEvent.MouseMove else Qt.NoButton, botones, mods)
    {QEvent.MouseButtonPress: win.mousePressEvent, QEvent.MouseMove: win.mouseMoveEvent, QEvent.MouseButtonRelease: win.mouseReleaseEvent}[tipo](e)
def centro(): return win.layer2_label.mapToGlobal(QPoint(win.layer2_label.width() // 2, win.layer2_label.height() // 2))
suena.clear(); x0, c0 = win.pos().x(), centro(); hist = len(win._history)
Cur.p = QPoint(ag.left() + 60, c0.y())
raton(QEvent.MouseButtonPress, Qt.LeftButton)
ok(pet.state == 'sigue', 'Ctrl + clic: sigue al puntero')
raton(QEvent.MouseMove, Qt.LeftButton); ok(not win._is_link_dragging and win._potential_drag_target is None, 'y no se pone a enlazar')
raton(QEvent.MouseButtonRelease, Qt.NoButton); ok(pet.state == 'sigue' and not win._sigue_btn, 'soltar el boton no lo para')
settle(40)
ok(win.pos().x() < x0 and win._l2_anim_att == 'rapidas' and win._l2_anim_rflip, 'camina hacia la izquierda (%d -> %d), mirando hacia alli' % (x0, win.pos().x()))
ok(win._l2_anim_paso > 1, 'deprisa si esta lejos')
# [PACK265] un paso por pisada
suena.clear(); pet._paso_t = -1e9; n = [a for a in meta['att'] if a['name'] == 'rapidas'][0]['count']
for i in range(n):
    pet._paso_t = -1e9; pet._pisada(i)
ok(suena == [('arbol', 'andar')] * 2, 'dos pasos en cada vuelta, cuando pisa')
pet._paso_t = time.monotonic(); pet._pisada(0); ok(len(suena) == 2, 'nunca demasiado seguidos')
Cur.p = QPoint(ag.right() - 5, c0.y()); x1 = win.pos().x(); settle(40)
ok(win.pos().x() > x1 and not win._l2_anim_rflip, 'el puntero cambia de lado: se da la vuelta')
Cur.p = QPoint(centro().x(), ag.top() + 10); y1 = win.pos().y(); settle(30)
ok(win.pos().y() < y1, 'tambien hacia arriba')
Cur.p = centro() - QPoint(30, 0); settle(20); p1 = win.pos()
ok(not pet._sg['anda'] and win._l2_anim_att == 'quieto', 'al llegar, se para')
settle(20); ok(win.pos() == p1 and pet.state == 'sigue', 'y espera')
Cur.p = QPoint(ag.left(), ag.bottom())
for _ in range(400):
    pet._sg['t'] -= .1; pet._sigue_step()
ok(ag.contains(win.frameGeometry()), 'en una esquina, no se sale de la pantalla (%s)' % win.frameGeometry())
Cur.p = QPoint(ag.center()); settle(10); ctrl[0] = False; settle(15)
g = mgr.global_state[w]['template_data']['geometry']
ok(pet.state == 'idle' and not pet.wt.isActive() and win._l2_anim_paso == 1.0, 'al soltar Ctrl se queda ahi')
ok((g['x'], g['y']) == (win.pos().x(), win.pos().y()) and len(win._history) == hist, 'y su sitio queda guardado, sin entrar en deshacer')
# dos Ctrl + clic seguidos no ocultan nada
ctrl[0] = True; ocultar = []; win._confirm_hide = lambda c: ocultar.append(c)
for _ in range(2): raton(QEvent.MouseButtonPress, Qt.LeftButton); raton(QEvent.MouseButtonRelease, Qt.NoButton)
settle(5); ok(not ocultar and pet.state == 'sigue', 'dos seguidos no preguntan si ocultar todo')
raton(QEvent.MouseButtonPress, Qt.LeftButton, Qt.NoModifier); ok(pet.state == 'idle', 'cogerlo sin Ctrl: se para')
raton(QEvent.MouseButtonRelease, Qt.NoButton, Qt.NoModifier)
# llevarlo a un sitio: se rie
win.move(300, 200); settle(3); suena.clear(); wa._SONIDO_T.clear()
raton(QEvent.MouseButtonPress, Qt.LeftButton, Qt.NoModifier)
q = QPointF(win.width() * .42, win.height() * .5); g = QPointF(win.mapToGlobal(q.toPoint()))
for k in (12, 30, 60): win.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, q + QPointF(k, 0), g + QPointF(k, 0), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
ok(win._is_window_dragging and suena == [('arbol', 'coge')], 'al llevarlo a otro sitio se rie, una vez')
raton(QEvent.MouseButtonRelease, Qt.NoButton, Qt.NoModifier)
pet._pisada(0); ok(suena == [('arbol', 'coge')], 'arrastrado no suenan pasos')
print('FIN OK')
