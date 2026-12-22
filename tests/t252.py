# t252.py
# [PACK252] Los cables como deben verse. En el mapa: dentro de los dos widgets que une no se ven (ajuste "opacidad dentro") y bajo otro
# widget transparente se ven difuminados (ajuste "difuminado"). En el escritorio con X11: la ventana de cables no pinta hasta estar detras
# de sus notas, y el orden de las ventanas (para el difuminado) es el de verdad.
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


ok(wa.APP_PACK >= 252, 'APP_PACK %s' % wa.APP_PACK)
mgr = wa.WidgetManager(app, None)
esperar(lambda: False, 0.3)
mgr._osd = lambda *a, **k: None

# ---- 1) el mapa
def foto(alfa):
    im = QImage(300, 200, QImage.Format_ARGB32_Premultiplied)
    im.fill(QColor(255, 255, 255, alfa))
    return im


fotos = {'pa': foto(90), 'hi': foto(90), 'tr': foto(90)}
mesa = {'v': 1, 'nativo': True, 'pantallas': [{'n': 'P', 'r': [0, 0, 1920, 1080], 'a': [0, 0, 1920, 1040], 'dpr': 1.0, 'p': True}],
        'widgets': [{'id': 'pa', 'nombre': 'Madre', 'r': [100, 100, 300, 200], 'p': 0, 'z': 0, 'col': '#ff2020'},
                    {'id': 'hi', 'nombre': 'Hija', 'r': [1300, 100, 300, 200], 'p': 0, 'z': 1, 'padre': 'pa', 'col': '#ff2020'},
                    {'id': 'tr', 'nombre': 'Encima', 'r': [700, 100, 300, 200], 'p': 0, 'z': 2}]}
win = wa.MapaWidgetsWindow(mgr)
win.show()
win.resize(1400, 800)
esperar(lambda: False, 0.3)
lz = win.lienzo
win.equipo = 'otro'
lz.set_datos(mesa, lambda wid: ('h' + wid, fotos[wid]), encuadrar=True)
lz.ver_todo(animado=False)
esperar(lambda: not lz._timer.isActive(), 2)
P = lz._proy()
pa_c = P.pt(250, 200)
mid = P.pt(850, 200)
afuera = P.pt(550, 200)


def roja(img, q, r=3):
    """Lo rojo que hay alrededor del punto (cuanto mas rojo que verde)."""
    m = 0
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            c = img.pixelColor(int(q[0]) + dx, int(q[1]) + dy)
            m = max(m, c.red() - c.green())
    return m


def ver(op, bl):
    lz.cparams = {'_cable_inside_op': op, '_under_blur': bl}
    return lz.grab().toImage()


g = ver(0, 5)
ok(roja(g, afuera) > 60, 'entre los widgets, el cable se ve (%d)' % roja(g, afuera))
ok(roja(g, pa_c) < 15, 'dentro de su widget (transparente), con "opacidad dentro" al 0 %%, no se ve (%d)' % roja(g, pa_c))
g100 = ver(100, 5)
ok(roja(g100, pa_c) > 25, 'con "opacidad dentro" al 100 %%, se ve a traves (%d)' % roja(g100, pa_c))
g0 = ver(0, 0)
gb = ver(0, 12)
ok(roja(g0, mid) > 25, 'bajo otro widget transparente, sin difuminado: se ve nitido a traves (%d)' % roja(g0, mid))
ok(roja(gb, mid, 0) < roja(g0, mid, 0) and roja(gb, (mid[0], mid[1] + 6), 0) > roja(g0, (mid[0], mid[1] + 6), 0),
   'con difuminado: mas tenue en la linea y mas ancho a su alrededor (%d < %d)' % (roja(gb, mid, 0), roja(g0, mid, 0)))
win.close()

# ---- 2) X11: la ventana de cables no pinta hasta estar en su sitio
wa._es_x11 = lambda: True
p_ = dict(wa.BASE_NOTE_DEFAULTS)
p_['corners'] = list(p_['corners'])
A = mgr.create_base_note(dict(p_))
B = mgr.create_base_note(dict(p_))
mgr.set_parent_link(child_id=B, parent_id=A)
esperar(lambda: False, 0.3)
ov = list(mgr.connector_overlay.overlays.values())[0]
resp = {'v': False}
mgr._x11_cables_bajo = lambda src, o: resp['v']
mgr._place_overlay_under(mgr.widgets[A], ov)
ok(getattr(ov, '_x11_espera', None) is not None, 'aun no esta detras de sus notas: espera, transparente')
resp['v'] = True
mgr._place_overlay_under(mgr.widgets[A], ov)
ok(getattr(ov, '_x11_espera', None) is None, 'en cuanto esta en su sitio, pinta')
resp['v'] = False
mgr._place_overlay_under(mgr.widgets[A], ov)
ov._x11_espera = time.monotonic() - 1.0
mgr._place_overlay_under(mgr.widgets[A], ov)
ok(getattr(ov, '_x11_espera', None) is None and ov._x11_rendido, 'si el gestor no la coloca, al rato pinta igual')
mgr._place_overlay_under(mgr.widgets[A], ov)
ok(getattr(ov, '_x11_espera', None) is None, 'y ya no vuelve a esperar (no parpadea)')
# el orden de verdad
ws = [w for w in mgr.widgets.values() if w.isVisible()]
falsa = [wa._xid(w) for w in reversed(ws)]
wa._x11_pila = lambda: list(falsa)
mgr._zord_cache_x = None
orden = mgr._veil_order()
ok([wa._xid(w) for w in orden] == falsa, 'el orden de las ventanas es el del gestor de ventanas, no el que se cree el programa')
print('FIN OK')
