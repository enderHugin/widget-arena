# t251.py
# [PACK251] "Ver mi otro ordenador": mientras llega lo de tus ordenadores lo dice (sin un error), con uno lo abre y con varios te deja
# elegir; y al pararte encima de un widget de otro PC, su copia de verdad sustituye a su foto (la foto no se dibuja debajo).
import sys, os, time, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QImage, QColor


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


ok(wa.APP_PACK >= 251, 'APP_PACK %s' % wa.APP_PACK)
mgr = wa.WidgetManager(app, None)
esperar(lambda: False, 0.3)
mgr._osd = lambda *a, **k: None
link = mgr.disp_link()
link.cfg['codigo'] = wa.disp_codigo_nuevo()
link.enlazado = lambda: True
link.arrancar = lambda: True
con = {'v': False}
link.conectado = lambda: con['v']
link.equipos = {}
abiertos = []
mgr.show_mapa = lambda e=None, sencillo=False: abiertos.append((e, sencillo))
wa.ElegirOrdenadorDialog.ESPERA_TRAS_CONECTAR = 0.4

# ---- 1) sin conexion todavia: lo dice, sin error
ok(mgr.ver_otro_ordenador() is None, 'Ver mi otro ordenador no da un error')
d = mgr._elegir_dlg
ok(d is not None and d.isVisible() and 'Buscando' in d.titulo.text(), 'mientras conecta: "%s"' % d.titulo.text())
con['v'] = True
esperar(lambda: False, 0.15)
ok('Buscando' in d.titulo.text(), 'recien conectado, espera un momento a lo que tus ordenadores dejaron en el servidor')
ok(esperar(lambda: 'Todav' in d.titulo.text(), 3) and d.b_enlazar.isVisible(), 'si no llega nada: "%s", con el boton de enlazar' % d.titulo.text())
link.equipos['pc1'] = {'info': {'nombre': 'Portatil', 'online': True, 'visto': int(time.time())}, 'mesa': {'widgets': []}, 'imgs': {}}
ok(esperar(lambda: abiertos, 3) and abiertos[-1] == ('pc1', True), 'en cuanto llega uno, lo abre (%s)' % abiertos)
ok(esperar(lambda: getattr(mgr, '_elegir_dlg', None) is None or not d.isVisible(), 2), 'y el aviso se cierra')

# ---- 2) con varios, a elegir
link.equipos['pc2'] = {'info': {'nombre': 'Sobremesa', 'online': False, 'visto': int(time.time()) - 7200}, 'mesa': {'widgets': []}, 'imgs': {}}
del abiertos[:]
mgr.ver_otro_ordenador()
d = mgr._elegir_dlg
ok(esperar(lambda: len(d._botones) == 2, 3), 'con dos ordenadores, un boton por cada uno')
ok(not abiertos, 'y no abre ninguno solo')
txt = sorted(b.text() for b in d._botones.values())
ok(any('Portatil' in t and 'encendido' in t for t in txt) and any('Sobremesa' in t and 'apagado' in t and 'hace 2 h' in t for t in txt),
   'cada uno con su nombre y si esta encendido o cuando se le vio: %s' % txt)
d._botones['pc2'].click()
ok(esperar(lambda: abiertos, 2) and abiertos[-1] == ('pc2', True), 'elegir uno lo abre (%s)' % abiertos)

# ---- 3) la copia de verdad sustituye a la foto
del mgr.show_mapa
win = wa.MapaWidgetsWindow(mgr)
win.show()
win.resize(1200, 800)
esperar(lambda: False, 0.3)
im = QImage(200, 150, QImage.Format_ARGB32_Premultiplied)
im.fill(QColor(250, 200, 40))
mesa = {'v': 1, 'nativo': True, 'pantallas': [{'n': 'P', 'r': [0, 0, 1920, 1080], 'a': [0, 0, 1920, 1040], 'dpr': 1.0, 'p': True}],
        'widgets': [{'id': 'nb', 'nombre': 'Nota', 'r': [800, 400, 200, 150], 'p': 0, 'z': 0}]}
win.equipo = 'otro'
lz = win.lienzo
lz.set_datos(mesa, lambda wid: ('h', im), encuadrar=True)
lz.set_lupa(True)
esperar(lambda: not lz._timer.isActive(), 3)
P = lz._proy()
r = P.rect(QRectF(800, 400, 200, 150))
c = r.center()
g = lz.grab().toImage()
ok(g.pixelColor(int(c.x()), int(c.y())).red() > 200, 'la foto del widget se ve en el mapa')
lz.tapado = 'nb'
g = lz.grab().toImage()
ok(g.pixelColor(int(c.x()), int(c.y())).red() < 80, 'con su copia de verdad encima, la foto no se dibuja debajo (no se ven las dos)')
lz.tapado = None
# ---- 4) si no se puede usar aqui, lo dice en el mapa
mesa['widgets'].append({'id': 'tb', 'nombre': 'De la tienda', 'r': [200, 200, 200, 150], 'p': 0, 'z': 1, 'tienda': True})
lz.set_datos(mesa, lambda wid: ('h', im))
lz.aviso = None
win._abrir_espejo('tb', QRectF(0, 0, 200, 150))
ok(lz.aviso is not None and 'tienda' in lz.aviso[0], 'un widget de la tienda: dice que aqui solo se ve (%s)' % (lz.aviso[0] if lz.aviso else ''))
lz.aviso = None
win._abrir_espejo('nb', QRectF(0, 0, 200, 150))
ok(lz.aviso is not None and 'no ha llegado' in lz.aviso[0], 'uno cuya copia aun no ha llegado: lo dice (%s)' % (lz.aviso[0] if lz.aviso else ''))
win.close()
print('FIN OK')
