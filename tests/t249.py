# t249.py
# [PACK249] La lupa del mapa: el zoom del borde es el del lienzo (100 % = tamano real; si no cabe, se sale y el raton lo desplaza);
# sin recuadro ni etiqueta al pasar con la lupa; los widgets de otro PC se usan ahi mismo (se entra y se sale sin animacion, y su copia
# preparada se guarda); y los cables de cada widget a su padre, tambien en el mapa (y su color viaja en la mesa).
import sys, os, json, time, math, copy
D = sys.argv[1]
cfg = os.path.join(D, 'pantalla_1.json')
with open(cfg, 'w') as f:
    json.dump({"screens": [{"name": "P", "x": 0, "y": 0, "width": 1366, "height": 768, "logicalDpi": 96, "dpr": 1}]}, f)
os.environ['QT_QPA_PLATFORM'] = 'offscreen:configfile=' + cfg
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF
from PySide6.QtGui import QImage, QColor, QPainter


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def settle(n=10):
    for _ in range(n):
        app.processEvents()
        QTest.qWait(10)


def esperar(cond, seg=6.0):
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        if cond():
            return True
        QTest.qWait(15)
    return bool(cond())


ok(wa.APP_PACK >= 249, 'APP_PACK %s' % wa.APP_PACK)
mgr = wa.WidgetManager(app, None)
settle()
mgr._osd = lambda t, *a, **k: None

# tres pantallas de 1920x1080 en una de 1366x768: al 100 % no cabe
pant = [{'n': 'M%d' % i, 'r': [1920 * i, 0, 1920, 1080], 'a': [1920 * i, 0, 1920, 1040], 'dpr': 1.0, 'p': i == 0} for i in range(3)]
wids = [{'id': 'pa', 'nombre': 'Madre', 'r': [300, 300, 300, 220], 'p': 0, 'z': 0, 'col': '#f0c040'},
        {'id': 'hi', 'nombre': 'Hija', 'r': [2600, 600, 300, 220], 'p': 1, 'z': 1, 'padre': 'pa', 'col': '#4080f0'},
        {'id': 'su', 'nombre': 'Suelta', 'r': [4500, 200, 300, 220], 'p': 2, 'z': 2}]
mesa = {'v': 1, 'nativo': True, 'pantallas': pant, 'widgets': wids}
imgs = {}
for w in wids:
    im = QImage(300, 220, QImage.Format_ARGB32_Premultiplied)
    im.fill(QColor(w.get('col') or '#cccccc'))
    imgs[w['id']] = ('h' + w['id'], im)
win = wa.MapaWidgetsWindow(mgr)
win.show()
win.resize(1366, 768)
settle(10)
lz = win.lienzo
win.equipo = 'otro-pc'
lz.set_datos(mesa, lambda wid: imgs.get(wid), encuadrar=True)
win.pantalla_completa(True)
settle(5)
lz.resize(1366, 768)
settle(5)
W, H = lz.width(), lz.height()
lz.set_nav_params({'zona': 'pantallas', 'centro': 1.0, 'periferia': 0.15, 'suave': 0.0})
lz.set_lupa(True)
settle(5)

# ---- 1) el zoom del borde: por debajo del de verlo entero, entero; por encima, el lienzo crece y se sale
ze = lz.zoom_encaje()
ok(0.2 < ze < 0.3, 'el mapa de 5760 cabe entero en 1366 a un %d %%' % round(ze * 100))
a, ox, oy = lz._base()
ok(abs(a - ze) < 1e-9, 'con el borde al 15 %% (menos que %d %%), se ve entero' % round(ze * 100))
lz.set_nav_params({'periferia': 1.0})
lz.cur_s = QPointF(0, H / 2.0)
a, ox, oy = lz._base()
ok(abs(a - 1.0) < 1e-9, 'con el borde al 100 %, el lienzo a tamano real')
ok(abs(ox + a * lz.dominio().left() - 14.0) < 0.6, 'con el raton a la izquierda, se ve el borde izquierdo del mapa (x=%.1f)' % (ox + a * lz.dominio().left()))
lz.cur_s = QPointF(W, H / 2.0)
a, ox, oy = lz._base()
ok(abs(ox + a * lz.dominio().right() - (W - 14.0)) < 0.6, 'y a la derecha, el derecho (x=%.1f de %d)' % (ox + a * lz.dominio().right(), W))
lz.cur_s = QPointF(W / 2.0, H / 2.0)
a1, ox1, _o = lz._base()
lz.cur_s = QPointF(W / 2.0 + 100, H / 2.0)
a2, ox2, _o = lz._base()
ok(ox2 < ox1 - 100, 'al mover el raton, el lienzo se desplaza al reves y mas deprisa (%.0f px por 100)' % (ox1 - ox2))
for x, y in ((300, 400), (2900, 700), (5000, 100)):
    X, Y = lz._pantalla_de_mundo(x, y)
    lz.cur_s = QPointF(X, Y)
    a, ox, oy = lz._base()
    ok(abs(ox + a * x - X) < 0.5 and abs(oy + a * y - Y) < 0.5, 'el raton en (%d, %d) deja bajo el el punto (%d, %d) del mapa' % (X, Y, x, y))
lz.set_nav_params({'periferia': 0.4, 'centro': 1.0})
lz.cur_s = QPointF(W / 2.0, H / 2.0)
P = lz._proy(1.0)
ok(abs(P.mag() - 1.0) < 1e-6 and P.lado is not None, 'con el borde al 40 % y el centro al 100 %, la lupa aumenta (100 % en el centro)')
fx, fy = P.fx, P.fy
c0 = P.pt(fx, fy)
c1 = P.pt(fx + 1.0, fy)
ok(abs((c1[0] - c0[0]) - 1.0) < 0.02, 'en el centro de la lupa, al 100 %')
r_ = P.R / P.a * 1.02
q = P.pt(fx + r_, fy)
ok(abs(q[0] - (P.Fx + P.R * 1.02)) < 0.6, 'fuera de la lupa, el mapa a su zoom (40 %), sin saltos')
q = P.pt(fx + P.R / P.a * 0.999, fy)
ok(abs(q[0] - (P.Fx + P.R * 0.999)) < 2.0, 'y justo en su borde, lo de dentro casa con lo de fuera')
lz.set_nav_params({'periferia': 1.0, 'centro': 0.6})
P = lz._proy(1.0)
ok(P.lado is None, 'con el borde por encima del centro, no hay lupa: el lienzo tal cual, que se recorre con el raton')
dlg = wa.MapaLupaDialog(lz, win)
dlg.s_per.setValue(10)
ok(dlg.l_per.text().startswith('entero'), 'el dialogo: por debajo, "entero" (%s)' % dlg.l_per.text())
dlg.s_per.setValue(80)
ok(dlg.l_per.text() == '80 %', 'y por encima, su zoom (%s)' % dlg.l_per.text())
dlg.reject()
lz.set_nav_params({'periferia': 0.15, 'centro': 1.0})

# ---- 2) con la lupa, sin recuadro ni etiqueta al pasar
lz.cur_s = QPointF(W / 2.0, H / 2.0)
lz.raton = QPointF(W / 2.0, H / 2.0)
esperar(lambda: not lz._timer.isActive(), 2)
lz.hover = None
lz.sel = None
im0 = lz.grab().toImage()
lz.hover = 'hi'
lz.sel = 'hi'
im1 = lz.grab().toImage()
ok(im0 == im1, 'con la lupa, pasar por encima de un widget no le pone recuadro ni etiqueta')
lz.set_lupa(False)
esperar(lambda: not lz._timer.isActive() and lz.lv == 0.0, 3)
lz.hover = None
lz.sel = None
lz.ver_todo(animado=False)
im0 = lz.grab().toImage()
lz.hover = 'pa'
im1 = lz.grab().toImage()
ok(im0 != im1, 'sin la lupa (el mapa con sus botones) sigue el recuadro del que se mira')
lz.hover = None

# ---- 3) los cables, en el mapa
P = lz._proy()
a_, b_ = lz.item('pa')['r'].center(), lz.item('hi')['r'].center()
mid = wa._cable_path(a_, b_, 1.0).pointAtPercent(0.5)
mx, my = P.pt(mid.x(), mid.y())
im = lz.grab().toImage()
c = im.pixelColor(int(round(mx)), int(round(my)))
fondo = wa.MAPA_FONDO
ok(abs(c.red() - fondo.red()) + abs(c.green() - fondo.green()) + abs(c.blue() - fondo.blue()) > 120, 'entre la madre y la hija se ve un cable (%s)' % c.name())
mesa2 = copy.deepcopy(mesa)
mesa2['widgets'][1].pop('padre')
lz.set_datos(mesa2, lambda wid: imgs.get(wid))
im = lz.grab().toImage()
c = im.pixelColor(int(round(mx)), int(round(my)))
ok(abs(c.red() - fondo.red()) + abs(c.green() - fondo.green()) + abs(c.blue() - fondo.blue()) < 40, 'sin padre, no hay cable')
lz.set_datos(mesa, lambda wid: imgs.get(wid))
p_ = dict(wa.BASE_NOTE_DEFAULTS)
p_['corners'] = list(p_['corners'])
n1 = mgr.create_base_note(dict(p_))
n2 = mgr.create_base_note(dict(p_))
mgr.set_parent_link(child_id=n2, parent_id=n1)
settle(10)
ml = wa.disp_mesa_local(mgr)
m2 = next(w for w in ml['widgets'] if w['id'] == n2)
ok(m2.get('padre') == n1 and str(m2.get('col') or '').startswith('#'), 'la mesa lleva el padre y el color de cada nota (%s)' % m2.get('col'))

# ---- 4) los widgets de otro PC: se entra y se sale sin animacion
win.ver_equipo(None)
ok(lz.directo is False, 'en el mapa de este PC, como siempre (con su animacion)')
win.equipo = 'otro-pc'
lz.directo = True
lz.set_datos(mesa, lambda wid: imgs.get(wid))
lz.set_lupa(True)
esperar(lambda: not lz._timer.isActive(), 3)
listos = []
lz.dentro_listo.connect(lambda wid, rr: listos.append(wid))
ok(lz.entrar('su') and lz.dentro['e'] == 1.0, 'entrar en un widget de otro PC: ya esta a su tamano, sin animacion')
esperar(lambda: listos, 1.0)
ok(listos == ['su'], 'y enseguida esta listo para usarlo (su copia de verdad se abre encima)')
lz.salir()
ok(lz.dentro is None or lz.dentro['e'] == 0.0, 'al salir, igual: sin animacion')
esperar(lambda: lz.dentro is None, 1.0)

# su copia preparada se guarda: volver a pasar por encima no la vuelve a preparar
cuentas = {'mat': 0}
st_nota = copy.deepcopy(mgr.global_state[n1])


class _Sy:
    def replica_lista(self, casa, wid):
        return True

    def estado(self, casa, wid):
        return {'v': 3, 'por': 'otro-pc'}

    def materializar(self, rec):
        cuentas['mat'] += 1
        return copy.deepcopy(st_nota)

    def editar(self, casa, wid, st):
        return False

    def versiones(self, casa, wid):
        return []


real_sync = mgr.disp_sync
mgr.disp_sync = lambda: _Sy()
win._abrir_espejo('su', QRectF(100, 100, 250, 250))
ok(win._espejo is not None, 'se abre la copia de verdad del widget')
win._cerrar_espejo()
win._abrir_espejo('su', QRectF(100, 100, 250, 250))
ok(win._espejo is not None and cuentas['mat'] == 1, 'la segunda vez sale de la copia ya preparada (preparada %d vez)' % cuentas['mat'])
win._cerrar_espejo()
mgr.disp_sync = real_sync
win.close()
print('FIN OK')
