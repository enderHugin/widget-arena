# t244.py
# [PACK244] Pasar el raton por una nota resalta su familia cuando el raton se asienta (70 ms), no en cada aviso de entrada/salida: una
# lluvia de avisos (en Linux/X11 puede llegar sin mover el raton) no cuesta casi nada y los temporizadores siguen. La lluvia se apunta en
# rendimiento.log con lo que habia bajo el raton y lo ultimo que se subio o activo; y el vigilante de bloqueos dice si en realidad atendia
# avisos del raton. La pastilla de plegar no se vuelve a dibujar si no cambia.
import sys, os, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import QEvent, QPointF, QPoint, Qt
from PySide6.QtGui import QEnterEvent, QFocusEvent
mgr = wa.WidgetManager(app, None)


def settle(n=10):
    for _ in range(n):
        app.processEvents()
        QTest.qWait(5)


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


settle()
mgr._osd = lambda *a, **k: None
for k_, w_ in list(mgr.widgets.items()):
    w_.hide()


def note(i):
    p = dict(wa.BASE_NOTE_DEFAULTS)
    p['corners'] = list(p['corners'])
    p.update(dict(color=['#ffb3b3', '#b3c6ff', '#e0ffb3'][i % 3], w=200, h=90))
    wid = mgr.create_base_note(p)
    settle(1)
    return wid


A = note(0)
mgr.widgets[A].move(200, 200)
B = note(1)
mgr.widgets[B].move(260, 320)
mgr.set_parent_link(child_id=B, parent_id=A)
C = note(2)
mgr.widgets[C].move(700, 200)
settle(20)
a, b, c = mgr.widgets[A], mgr.widgets[B], mgr.widgets[C]
tints = [0]
_bt = wa.StickerWindow._build_hierarchy_tint_pixmap


def bt(self, col):
    tints[0] += 1
    return _bt(self, col)


wa.StickerWindow._build_hierarchy_tint_pixmap = bt
badges = [0]
_rb = wa.StickerWindow._render_badge_pixmap


def rb(self, *a_, **k_):
    badges[0] += 1
    return _rb(self, *a_, **k_)


wa.StickerWindow._render_badge_pixmap = rb


def entra(w):
    w.enterEvent(QEnterEvent(QPointF(20, 20), QPointF(20, 20), QPointF(w.x() + 20, w.y() + 20)))


def sale(w):
    w.leaveEvent(QEvent(QEvent.Leave))


def tintada(w):
    return w.hierarchy_border.isVisible()


# ---- 1) el resaltado llega cuando el raton se asienta
entra(a)
ok(not tintada(a) and tints[0] == 0, 'al entrar, en el acto no se calcula nada')
QTest.qWait(120)
settle(3)
ok(tintada(a) and tintada(b) and not tintada(c), 'a los 70 ms, la nota y su hija se resaltan (y la otra no)')
n0 = tints[0]
ok(n0 == 2, 'dos tintes: la nota y su hija (%d)' % n0)

# ---- 2) una lluvia de avisos sin mover el raton: casi no cuesta
t0 = time.perf_counter()
for i in range(40):
    sale(a)
    entra(a)
dt = (time.perf_counter() - t0) * 1000
QTest.qWait(150)
settle(3)
ok(tints[0] - n0 == 0, '40 salidas y entradas seguidas: ningun tinte nuevo (%d)' % (tints[0] - n0))
ok(dt < 400, 'y atenderlas cuesta poco: %.0f ms las 80' % dt)
ok(tintada(a) and tintada(b), 'sigue resaltada')
log = open(os.path.join(wa.LOG_DIR, 'rendimiento.log'), encoding='utf-8').read()
ok('lluvia de avisos del raton' in log, 'la lluvia se apunta en rendimiento.log')
lin = log[log.index('lluvia de avisos del raton'):].split('\n')
print('     ' + '\n     '.join(lin[:5]))
ok('entradas' in lin[0] and 'salidas' in lin[0] and A in lin[0], 'con cuantas entradas y salidas, y en que nota')
ok(any('ventanas que tocan ese punto' in x for x in lin[:5]) and any('ultimas subidas y activaciones' in x for x in lin[:5]),
   'y que ventanas habia bajo el raton y lo ultimo que se subio o activo')
for i in range(40):
    sale(a)
    entra(a)
log2 = open(os.path.join(wa.LOG_DIR, 'rendimiento.log'), encoding='utf-8').read()
ok(log2.count('lluvia de avisos del raton') == 1, 'como mucho una vez por minuto')

# ---- 3) salir: se quita (al doble de tiempo); pasar de una nota a otra
sale(a)
QTest.qWait(80)
settle(2)
ok(tintada(a), 'recien salido, aun resaltada (por si vuelve enseguida)')
QTest.qWait(150)
settle(3)
ok(not tintada(a) and not tintada(b), 'al rato, sin resaltar')
entra(a)
QTest.qWait(120)
settle(3)
sale(a)
entra(c)
QTest.qWait(120)
settle(3)
ok(tintada(c) and not tintada(a) and not tintada(b), 'de una nota a otra: se resalta la nueva y se apaga la anterior')
# perder el foco apaga el resaltado; volver a entrar lo pone otra vez
c.focusOutEvent(QFocusEvent(QEvent.FocusOut))
ok(not tintada(c), 'al perder el foco se apaga')
sale(c)
entra(c)
QTest.qWait(120)
settle(3)
ok(tintada(c), 'y al volver a entrar se resalta otra vez')

# ---- 4) la pastilla de plegar (la madre tiene una hija): no se vuelve a dibujar si no cambia
sale(c)
badges[0] = 0
for i in range(10):
    entra(a)
    sale(a)
ok(badges[0] <= 1, 'la pastilla de plegar: dibujada %d vez en 10 pasadas' % badges[0])
QTest.qWait(200)
settle(3)

# ---- 5) el vigilante de bloqueos dice si atendia avisos del raton
sw = wa._StallWatch(os.path.join(wa.LOG_DIR, 'rendimiento.log'))
sw.stop = True
sw.ev0 = dict(wa._EV_CUENTA)
wa._EV_CUENTA['entradas'] += 120
wa._EV_CUENTA['salidas'] += 118
sw.caps = [(0.4, '  File "x", line 1, in <module>\n')]
sw.beat_t = time.monotonic() - 2.0
sw._beat()
sw.timer.stop()
log3 = open(os.path.join(wa.LOG_DIR, 'rendimiento.log'), encoding='utf-8').read()
ok('entretanto atendio 120 avisos de entrada y 118 de salida' in log3, 'un "bloqueo" que en realidad atendia avisos del raton lo dice')
print('FIN OK')
