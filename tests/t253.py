# t253.py
# [PACK253] Los widgets de otro PC, vivos en el mapa y usados ahi mismo: cada uno es su copia de verdad sin ventana en pantalla; en el
# mapa se ve su imagen de cada momento (sin foto que se cambie al pararse encima); el raton y el teclado van a su copia (escribir,
# arrastrar = moverlo en su PC, doble clic = ocultarlo alli, clic derecho = su menu); al pararse encima, la lupa se queda quieta.
import sys, os, time, copy
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF, QEvent, QObject, Signal
from PySide6.QtGui import QImage, QColor, QMouseEvent, QKeyEvent
from PySide6.QtWidgets import QMessageBox


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def esperar(cond, seg=6.0):
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        if cond():
            return True
        QTest.qWait(20)
    return bool(cond())


ok(wa.APP_PACK >= 253, 'APP_PACK %s' % wa.APP_PACK)
mgr = wa.WidgetManager(app, None)
esperar(lambda: False, 0.3)
mgr._osd = lambda *a, **k: None
bd = dict(wa.BASE_NOTE_DEFAULTS)
bd['corners'] = list(bd['corners'])
loc = mgr.create_base_note(dict(bd))
esperar(lambda: False, 0.2)
ST = copy.deepcopy(mgr.global_state[loc])
mgr.widgets[loc].hide()


class FakeSync(QObject):
    replica_nueva = Signal(str, str)
    cambiado = Signal()

    def __init__(self):
        super().__init__()
        self.recs = {'a': {'v': 1, 'por': 'otro', 'h': 'ha'}, 'c': {'v': 1, 'por': 'otro', 'h': 'hc'}}
        self.ediciones = []
        self.creadas = 0

    def replica_lista(self, casa, wid):
        return casa == 'otro' and wid in self.recs

    def estado(self, casa, wid):
        return dict(self.recs[wid]) if wid in self.recs else None

    def materializar(self, rec):
        self.creadas += 1
        return copy.deepcopy(ST)

    def editar(self, casa, wid, st):
        self.ediciones.append((wid, st))
        r = self.recs[wid]
        r['v'] += 1
        r['por'] = 'yo'
        r['h'] = 'h%s%d' % (wid, r['v'])
        return True

    def versiones(self, casa, wid):
        return []

    def __getattr__(self, k):
        return lambda *a, **kw: None


fake = FakeSync()
mgr.disp_sync = lambda: fake
link = mgr.disp_link()
AZUL = QImage(286, 286, QImage.Format_ARGB32_Premultiplied)
AZUL.fill(QColor(30, 60, 250))
link.imagen = lambda e, wid: ('foto-' + wid, AZUL)
mesa = {'v': 1, 'nativo': True, 'pantallas': [{'n': 'P', 'r': [0, 0, 1920, 1080], 'a': [0, 0, 1920, 1040], 'dpr': 1.0, 'p': True}],
        'widgets': [{'id': 'a', 'nombre': 'Nota A', 'r': [150, 300, 286, 286], 'p': 0, 'z': 0},
                    {'id': 'b', 'nombre': 'De la tienda', 'r': [800, 300, 286, 286], 'p': 0, 'z': 1, 'tienda': True},
                    {'id': 'c', 'nombre': 'Nota C', 'r': [1450, 300, 286, 286], 'p': 0, 'z': 2}]}
link.equipos = {'otro': {'info': {'nombre': 'Portatil', 'online': True, 'visto': int(time.time()), 'pack': 253}, 'mesa': mesa, 'imgs': {}}}
link.mirar = lambda *a, **k: None

win = wa.MapaWidgetsWindow(mgr)
win.resize(1400, 820)
win.show()
esperar(lambda: False, 0.3)
ordenes = []
win.mandar_orden = lambda casa, op, wid, datos: ordenes.append((casa, op, wid, datos)) or True
win.ver_equipo('otro')
lz = win.lienzo
lz.set_lupa(True)
W, H = lz.width(), lz.height()
GP = lz.mapToGlobal(QPoint(0, 0))


def raton(tipo, p, boton=Qt.NoButton, botones=Qt.NoButton, mods=Qt.NoModifier):
    p = QPointF(p)
    ev = QMouseEvent(tipo, p, QPointF(GP) + p, boton, botones, mods)
    QApplication.sendEvent(lz, ev)


def mover(p, botones=Qt.NoButton):
    raton(QEvent.MouseMove, p, Qt.NoButton, botones)


def clic(p, boton=Qt.LeftButton):
    raton(QEvent.MouseButtonPress, p, boton, boton)
    raton(QEvent.MouseButtonRelease, p, boton, Qt.NoButton)


def tecla(k, txt=''):
    QApplication.sendEvent(lz, QKeyEvent(QEvent.KeyPress, k, Qt.NoModifier, txt))
    QApplication.sendEvent(lz, QKeyEvent(QEvent.KeyRelease, k, Qt.NoModifier, txt))


VACIO = QPointF(W * 0.5, H * 0.93)                      # (abajo, sin widgets)
mover(VACIO)
esperar(lambda: not lz._timer.isActive(), 3)

# ---- 1) vivos desde el principio, sin pararse encima
ok(esperar(lambda: set(win._vivos) == {'a', 'c'}, 4), 'los widgets de ese PC tienen su copia viva en cuanto se ven (%s); el de la tienda no' % sorted(win._vivos))
ok(all(v['w'].testAttribute(Qt.WA_DontShowOnScreen) and v['w'].isVisible() for v in win._vivos.values()), 'sin ventana en pantalla (el mapa la pinta)')
ok(win._espejo is None, 'y sin abrir ninguna ventana encima (no hay cambio de foto a copia)')
ok(esperar(lambda: all(v['img'] is not None for v in win._vivos.values()), 3), 'cada una con su imagen de ahora')
esperar(lambda: False, 0.2)


def color(wid):
    rr = lz._rr_de(wid)
    g = lz.grab().toImage()
    return g.pixelColor(int(rr.center().x()), int(rr.center().y()))


ca, cb = color('a'), color('b')
ok(ca.red() > ca.blue() + 60, 'en el mapa se ve el widget vivo, no su foto (%s)' % (ca.getRgb(),))
ok(cb.blue() > cb.red() + 60, 'el de la tienda, su foto (%s)' % (cb.getRgb(),))

# ---- 2) encima: la lupa quieta, el raton es suyo
ra = QRectF(lz._rr_de('a'))
wa_ = win._vivos['a']['w']
esperar(lambda: False, 0.3)
p_txt = ra.center()
mover(p_txt)
ok(lz._vb == 'a', 'al pararse encima, el widget es del raton')
esperar(lambda: False, 0.25)
mover(p_txt + QPointF(25, 18))
esperar(lambda: False, 0.4)
ok(lz._rr_de('a') == ra, 'y la lupa se queda quieta: el widget no se mueve bajo el raton (%s / %s)' % (lz._rr_de('a'), ra))
ok(wa_._is_hovered, 'la copia sabe que el raton esta encima (Enter)')
from PySide6.QtGui import QWheelEvent
c0 = lz.np['centro']
q_ = p_txt + QPointF(25, 18)
QApplication.sendEvent(lz, QWheelEvent(q_, QPointF(GP) + q_, QPoint(0, 0), QPoint(0, -120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
ok(lz.np['centro'] != c0, 'la rueda que el widget no usa es la del mapa (zoom del centro %.2f -> %.2f)' % (c0, lz.np['centro']))

# ---- 3) escribir en el, como en su PC
n0 = win._vivos['a']['n']
clic(p_txt)
ok(esperar(lambda: getattr(wa_, '_inline_editing', False), 2), 'un clic en su texto: a escribir')
ok(esperar(lambda: lz._vfoco is not None and lz._vfoco[0] is wa_, 1), 'el teclado va a su texto (%s)' % type(wa_.focusWidget()).__name__)
for ch, k in (('x', Qt.Key_X), ('y', Qt.Key_Y)):
    tecla(k, ch)
esperar(lambda: False, 0.2)
ok(wa_.layer1_editor.toPlainText().endswith('xy'), 'lo que se escribe llega (%r)' % wa_.layer1_editor.toPlainText()[-10:])
ok(esperar(lambda: win._vivos['a']['n'] > n0, 2), 'y el mapa lo ensena (su imagen se rehace)')
clic(VACIO)
ok(esperar(lambda: not getattr(wa_, '_inline_editing', False), 2), 'clic fuera: se deja de escribir')
ok(esperar(lambda: fake.ediciones, 4), 'lo escrito se guarda y se envia a su PC')
ok('xy' in str(((fake.ediciones[-1][1].get('template_data') or {}).get('layer1') or {}).get('content', '')), 'con el texto nuevo')
ok(win._vivos.get('a', {}).get('w') is wa_, 'y su copia sigue siendo la misma (no se rehace por su propio cambio)')

# ---- 4) clic derecho: su menu, ya
menus = []
lz.vivo_menu = lambda w, g: menus.append(w)
esperar(lambda: not lz._timer.isActive(), 2)
rc = lz._rr_de('c')
mover(rc.center())
raton(QEvent.MouseButtonPress, rc.center(), Qt.RightButton, Qt.RightButton)
raton(QEvent.MouseButtonRelease, rc.center(), Qt.RightButton, Qt.NoButton)
ok(menus and menus[-1] is win._vivos['c']['w'], 'clic derecho en otro: su menu, sobre su copia viva, sin esperar')

# ---- 5) arrastrarlo lo mueve en su PC
mover(VACIO)
esperar(lambda: not lz._timer.isActive(), 2)
ra = QRectF(lz._rr_de('a'))
p0 = QPointF(ra.left() + ra.width() * 0.5, ra.top() + ra.height() * 0.85)
mover(p0)
esperar(lambda: lz._vb == 'a' and not lz._timer.isActive(), 2)
ra = QRectF(lz._rr_de('a'))                     # (donde esta con el raton encima: el mapa ya no se mueve)
raton(QEvent.MouseButtonPress, p0, Qt.LeftButton, Qt.LeftButton)
for i in range(1, 9):
    mover(p0 + QPointF(10 * i, 4 * i), Qt.LeftButton)
    esperar(lambda: False, 0.03)
esperar(lambda: False, 0.1)
rmov = QRectF(lz._rr_de('a'))
raton(QEvent.MouseButtonRelease, p0 + QPointF(80, 32), Qt.LeftButton, Qt.NoButton)
esperar(lambda: False, 0.1)
mv = [o for o in ordenes if o[1] == 'mover']
kx = ra.width() / wa_.width()
ok(mv and mv[-1][2] == 'a' and abs(mv[-1][3]['dx'] - 80 / kx) < 6 and abs(mv[-1][3]['dy'] - 32 / kx) < 6,
   'arrastrarlo lo mueve en su PC, lo arrastrado a su escala (%s; esperado ~%d, %d)' % (mv[-1:] if mv else None, 80 / kx, 32 / kx))
ok(abs(rmov.left() - ra.left() - 80) < 8, 'mientras se arrastra, se ve donde va (%.0f -> %.0f)' % (ra.left(), rmov.left()))

# ---- 6) los que aqui no se pueden usar lo dicen; ninguno se cambia por una ventana al pararse encima
mover(VACIO)
esperar(lambda: not lz._timer.isActive(), 2)
rb = lz._rr_de('b')
lz.aviso = None
mover(rb.center())
esperar(lambda: False, 0.7)
ok(lz.dentro is None and win._espejo is None, 'pararse encima del de la tienda no abre nada')
clic(rb.center())
ok(lz.aviso is not None and 'tienda' in lz.aviso[0], 'y un clic dice por que solo se ve (%s)' % (lz.aviso[0] if lz.aviso else ''))

# ---- 7) una version nueva desde su PC: la copia se rehace sola
mover(VACIO)
esperar(lambda: not lz._timer.isActive(), 2)
wc = win._vivos['c']['w']
fake.recs['c'].update(v=5, h='nueva')
fake.replica_nueva.emit('otro', 'c')
ok(esperar(lambda: win._vivos.get('c') is not None and win._vivos['c']['w'] is not wc, 2), 'llega una version nueva de su PC: su copia se rehace')
ok(win._vivos['c'].get('img') is not None, 'sin quedarse un momento sin imagen')

# ---- 8) doble clic: ocultarlo en su PC
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
esperar(lambda: False, 0.3)
rc = lz._rr_de('c')
pc = QPointF(rc.center().x(), rc.top() + rc.height() * 0.85)
mover(pc)
esperar(lambda: False, 0.1)
del ordenes[:]
raton(QEvent.MouseButtonPress, pc, Qt.LeftButton, Qt.LeftButton)
raton(QEvent.MouseButtonRelease, pc, Qt.LeftButton, Qt.NoButton)
raton(QEvent.MouseButtonDblClick, pc, Qt.LeftButton, Qt.LeftButton)
raton(QEvent.MouseButtonRelease, pc, Qt.LeftButton, Qt.NoButton)
ok(esperar(lambda: any(o[1:3] == ('mostrar', 'c') and o[3].get('on') is False for o in ordenes), 2), 'doble clic: se oculta en su PC (%s)' % ordenes)
ok(not [o for o in ordenes if o[1] == 'mover'], 'sin moverlo (%s)' % ordenes)
win.mandar_orden = wa.MapaWidgetsWindow.mandar_orden.__get__(win)
win._quitar_del_mapa('c')
ok(lz.item('c') is None and 'c' not in win._vivos, 'y sale del mapa')

# ---- 9) al cerrar, nada queda
win.close()
esperar(lambda: False, 0.2)
ok(not win._vivos, 'al cerrar el mapa, las copias se cierran')
print('FIN OK')
