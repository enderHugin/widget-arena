# t238.py
# [PACK238] El navegador del mapa (la lupa): un mapa de 7 pantallas (5760x4320) visto en una de 1920x1080.
# El sitio del raton es el mismo % del mapa, los bordes del mapa en los bordes de la pantalla, el zoom del centro (como mucho
# 100 %) y el de la periferia, la curva C1-C3 y tension, solo los widgets o todas las pantallas, suavidad, entrar en un widget
# (al 100 %, quieto) y salir, la rueda, Tab, el dialogo en vivo con Cancelar y la pantalla completa.
import sys, os, json, time, math
D = sys.argv[1]
cfg = os.path.join(D, 'pantalla_1.json')
with open(cfg, 'w') as f:
    json.dump({"screens": [{"name": "P", "x": 0, "y": 0, "width": 1920, "height": 1080, "logicalDpi": 96, "dpr": 1}]}, f)
os.environ['QT_QPA_PLATFORM'] = 'offscreen:configfile=' + cfg
SHOTS = os.environ.get('WA_SHOTS')
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF
from PySide6.QtGui import QImage, QColor, QPainter, QWheelEvent, QFont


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


def shot(w, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        w.grab().save(os.path.join(SHOTS, name))


# ---- 1) la curva y un lado
pf = wa._NavPerfil(0.85, 0.45, 0.15, 0.0)
ok(abs(pf.psi(0) - 1) < 1e-9 and abs(pf.psi(1)) < 1e-9, 'la curva va de 1 (centro) a 0 (borde)')
ok(abs(pf.A1 - (1 + 0.85 + 0.45 + 0.15 + 0) / 5) < 0.002, 'su area es la media de las alturas (%.3f)' % pf.A1)
for q in (0.1, 0.3, 0.6, 0.9):
    w = pf.ancho(q)
    ok(abs(w * pf.Psi(min(1, 1 / w)) - q) < 0.002, 'la anchura de la zona aumentada cuadra (q=%.1f -> w=%.3f)' % (q, w))
lado = wa._NavLado(pf, 2880.0, 960.0, 1.0, 0.15)          # medio mapa de 5760 en media pantalla de 1920
ok(abs(lado(2880.0) - 960.0) < 0.5, 'un lado llena justo su media pantalla')
ok(abs((lado(1.0) - lado(0.0)) - 1.0) < 0.01, 'en el centro, al zoom del centro (100 %)')
ok(abs((lado(2880.0) - lado(2879.0)) - 0.15) < 0.01, 'en el borde, al de la periferia (15 %)')
vals = [lado(x) for x in range(0, 2881, 40)]
ok(all(b >= a for a, b in zip(vals, vals[1:])), 'sin retrocesos: nada se cruza')
ok(abs(wa._NavLado(pf, 500.0, 900.0, 1.0, 0.1)(250.0) - 450.0) < 0.01, 'si sobra pantalla, ese lado se ve tal cual (lineal)')

# ---- 2) el mapa de 7 pantallas en una de 1920x1080
mgr = wa.WidgetManager(app, None)
settle()
mgr._osd = lambda t, *a, **k: None
pant = [{'n': 'M%d' % i, 'r': r, 'a': [r[0], r[1], r[2], r[3] - 40], 'dpr': 1.0, 'p': i == 0} for i, r in enumerate(
    [[0, 0, 1920, 1080], [1920, 0, 1920, 1080], [3840, 0, 1920, 1080], [0, 1080, 1920, 1080], [1920, 1080, 1920, 1080],
     [3840, 1080, 1920, 1080], [1920, 2160, 1920, 2160]])]
wids = []
k = 0
for i, d in enumerate(pant):
    x0, y0 = d['r'][0], d['r'][1]
    for j in range(4):
        wids.append({'id': 'w%02d' % k, 'nombre': 'Nota %d' % k, 'r': [x0 + 120 + 430 * j, y0 + 160 + 90 * (j % 2), 360, 260], 'p': i, 'z': k})
        k += 1
mesa = {'v': 1, 'nativo': True, 'pantallas': pant, 'widgets': wids}
imgs = {}
for w in wids:
    im = QImage(360, 260, QImage.Format_ARGB32_Premultiplied)
    im.fill(QColor.fromHsv((int(w['id'][1:]) * 37) % 360, 120, 245))
    pp = QPainter(im)
    pp.setPen(QColor(30, 30, 30))
    f = QFont()
    f.setPointSize(20)
    pp.setFont(f)
    pp.drawText(im.rect(), Qt.AlignCenter, w['nombre'])
    pp.end()
    imgs[w['id']] = ('h' + w['id'], im)
win = wa.MapaWidgetsWindow(mgr)
win.show()
win.resize(1920, 1080)
settle(10)
lz = win.lienzo
win.equipo = 'pc-grande'                        # (asi no se refresca con la mesa de este equipo: se usa la del PC grande)
win.lienzo.al_clic_foto = win.lienzo.sin_entrar = None          # [PACK253] (se prueba el entrar del mapa; los de otro PC se usan ahi mismo: t253)
win.lienzo.dentro_listo.disconnect()             # (ni copia que abrir: ese PC es de mentira)
lz.set_datos(mesa, lambda wid: imgs.get(wid), encuadrar=True)
win.pantalla_completa(True)
settle(10)
lz.resize(1920, 1080)                           # (offscreen: la ventana no siempre toma la pantalla entera)
settle(5)
W, H = lz.width(), lz.height()
ok((W, H) == (1920, 1080), 'el mapa ocupa la pantalla de 1920x1080')
ok(not win._bar2.isVisible() and not win.estado.isVisible(), 'en pantalla completa solo se ve el mapa')
ok(abs(lz.mundo.width() - 5760) < 1 and abs(lz.mundo.height() - 4320) < 1, 'el mapa completo: 5760x4320')
lz.set_nav_params({'zona': 'pantallas', 'centro': 1.0, 'periferia': 0.15, 'suave': 0.0, 'auto': False})  # (pararse encima: t242)
lz.set_lupa(True)


def ir(x, y):
    QTest.mouseMove(lz, QPoint(int(x), int(y)))
    lz.raton = QPointF(x, y)
    lz._arrancar()
    esperar(lambda: not lz._timer.isActive(), 4)


ir(W * 0.25, H * 0.75)
P = lz._proy()
B = lz.dominio()
ok(B == lz.mundo, 'el navegador recorre todas las pantallas')
# [PACK242] la lupa es redonda: el mapa entero a la vista y, alrededor del raton, un circulo que aumenta
a, ox, oy = lz._base()
c00, c11 = (ox + a * B.left(), oy + a * B.top()), (ox + a * B.right(), oy + a * B.bottom())
ok(c00[0] >= 0 and c00[1] >= 0 and c11[0] <= W and c11[1] <= H and (c11[0] - c00[0] > W - 30 or c11[1] - c00[1] > H - 30),
   'el mapa entero cabe en la pantalla, sin deformar (%.0fx%.0f)' % (c11[0] - c00[0], c11[1] - c00[1]))
q = P.pt(B.right(), B.top())
ok(abs(q[0] - c11[0]) < 0.5 and abs(q[1] - c00[1]) < 0.5, 'lejos de la lupa, todo en su sitio del mapa entero')
fx, fy = P.fx, P.fy
X, Y = P.pt(fx, fy)
ok(abs(X - W * 0.25) < 0.5 and abs(Y - H * 0.75) < 0.5, 'lo que hay bajo el raton (en el mapa entero) se queda bajo el raton')
z = (P.pt(fx + 2, fy)[0] - P.pt(fx - 2, fy)[0]) / 4
zy = (P.pt(fx, fy + 2)[1] - P.pt(fx, fy - 2)[1]) / 4
ok(abs(z - 1.0) < 0.02 and abs(zy - 1.0) < 0.02, 'bajo el raton, al 100 %% (%.2f, %.2f)' % (z, zy))
R = lz.radio_lupa()
ok(abs(R - 0.36 * H) < 0.5, 'la lupa: un circulo de radio %.0f px' % R)
ds = []
for ang in range(0, 360, 30):
    t_ = math.radians(ang)
    X2, Y2 = P.pt(fx + 0.5 * R / a * math.cos(t_), fy + 0.5 * R / a * math.sin(t_))
    ds.append(math.hypot(X2 - X, Y2 - Y))
ok(max(ds) - min(ds) < 0.5, 'redonda: a la misma distancia, lo mismo en todas direcciones (%.1f-%.1f)' % (min(ds), max(ds)))
for k_ in (1.0001, 1.3):
    X2, Y2 = P.pt(fx + k_ * R / a, fy)
    ok(abs(X2 - (ox + a * (fx + k_ * R / a))) < 0.5, 'fuera del circulo, nada cambia (%.2f R)' % k_)
ze = (P.pt(fx + 0.99 * R / a, fy)[0] - P.pt(fx + 0.98 * R / a, fy)[0]) / (0.01 * R / a)
ok(abs(ze - wa.MAPA_VALLE * a) < 0.02, 'justo antes del borde de la lupa, algo por debajo del zoom del mapa, para que quepa (%.2f) [PACK249]' % ze)
vals = [math.hypot(*(lambda p_: (p_[0] - X, p_[1] - Y))(P.pt(fx + r_ / a, fy))) for r_ in range(0, int(1.3 * R), 4)]
ok(all(b >= a_ - 1e-6 for a_, b in zip(vals, vals[1:])), 'sin retrocesos: nada se cruza')
shot(win, 'n1_raton_25_75.png')
ir(W * 0.78, H * 0.1)
P = lz._proy()
ok(P.fx > 3840 and P.fy < 1080, 'con el raton arriba a la derecha, la lupa esta en la 3.a pantalla (%.0f, %.0f)' % (P.fx, P.fy))
shot(win, 'n2_raton_78_10.png')
# el zoom del centro como mucho 100 %, y el del borde hasta 0 %
lz.set_nav_params({'centro': 0.5})
esperar(lambda: not lz._timer.isActive(), 3)
P = lz._proy()
z = (P.pt(P.fx + 2, P.fy)[0] - P.pt(P.fx - 2, P.fy)[0]) / 4
ok(abs(z - 0.5) < 0.02, 'zoom del centro al 50 %% (%.2f)' % z)
lz.set_nav_params({'centro': 1.0, 'periferia': 0.0})
esperar(lambda: not lz._timer.isActive(), 3)
ok(abs(lz._base()[0] - a) < 1e-9, 'borde al 0 %%: el mapa, entero (el zoom del borde es el del mapa) [PACK249]')
lz.set_nav_params({'periferia': 0.15})
# solo donde hay widgets
lz.set_nav_params({'zona': 'widgets'})
esperar(lambda: not lz._timer.isActive(), 3)
Bw = lz.dominio()
ok(Bw.width() * Bw.height() < 0.8 * lz.mundo.width() * lz.mundo.height() and all(Bw.contains(QRectF(*w['r'])) for w in wids) and lz.mundo.contains(Bw),
   'solo donde hay widgets: un mapa mas peque\u00f1o (%.0fx%.0f) con todos ellos' % (Bw.width(), Bw.height()))
a2 = lz._base()[0]
ok(a2 > a and (a2 * Bw.width() > W - 30 or a2 * Bw.height() > H - 30), 'y se ve mas grande, llenando la pantalla')
# suavidad: el foco no salta, se desliza
lz.set_nav_params({'suave': 0.12})
ir(W * 0.5, H * 0.5)
lz.raton = QPointF(W * 0.1, H * 0.5)
lz._arrancar()
QTest.qWait(40)
app.processEvents()
ok(W * 0.1 + 5 < lz.cur_s.x() < W * 0.5 - 5, 'con suavidad, la lupa va hacia el raton sin saltar (%.0f)' % lz.cur_s.x())
ok(esperar(lambda: abs(lz.cur_s.x() - W * 0.1) < 0.5, 3), 'y llega')
# coste de dibujar 28 widgets con la lupa
t0 = time.perf_counter()
for _ in range(10):
    lz.repaint()
t_paint = (time.perf_counter() - t0) / 10 * 1000
t0 = time.perf_counter()
for _ in range(50):
    P = lz._proy()
    [P.rect(w['r']) for w in lz.items]
t_proy = (time.perf_counter() - t0) / 50 * 1000
print('   un fotograma: %.1f ms (la proyeccion de 28 widgets: %.2f ms)' % (t_paint, t_proy))
ok(t_paint < 40, 'se dibuja deprisa (%.1f ms por fotograma)' % t_paint)

# ---- 3) entrar en un widget y salir
lz.set_nav_params({'zona': 'pantallas', 'centro': 0.6})
ir(W * 0.42, H * 0.38)
w_obj = None
for it_, rr_ in lz._pint:
    if rr_.contains(QPointF(W * 0.42, H * 0.38)):
        w_obj = it_
if w_obj is None:                                              # (si justo no hay ninguno bajo el raton, el mas cercano)
    w_obj, rr_ = min(lz._pint, key=lambda t: (t[1].center().x() - W * 0.42) ** 2 + (t[1].center().y() - H * 0.38) ** 2)
    ir(rr_.center().x(), rr_.center().y())
rr0 = next(r for i, r in lz._pint if i['id'] == w_obj['id'])
QTest.mouseClick(lz, Qt.LeftButton, Qt.NoModifier, rr0.center().toPoint())
ok(lz.dentro is not None and lz.dentro['id'] == w_obj['id'], 'un clic en un widget entra en el (%s)' % w_obj['nombre'])
ok(esperar(lambda: lz.dentro['e'] == 1.0 and not lz._timer.isActive(), 3), 'y se pone suave al 100 %')
settle(3)
rr1 = lz.rect_dentro()
ok(abs(rr1.width() - 360) < 2 and abs(rr1.height() - 260) < 2, 'dentro, el widget al 100 %% (%.0fx%.0f) aunque el centro este al 60 %%' % (rr1.width(), rr1.height()))
ok(QRectF(0, 0, W, H).contains(rr1), 'entero en la pantalla')
shot(win, 'n3_dentro.png')
antes = QRectF(rr1)
for dx, dy in ((40, 20), (-60, 35), (90, -50)):                # moverse dentro del widget: el mapa no se mueve
    QTest.mouseMove(lz, (rr1.center() + QPointF(dx, dy)).toPoint())
    lz.raton = rr1.center() + QPointF(dx, dy)
    lz.mouseMoveEvent(type('E', (), {'position': lambda s, p=lz.raton: p})())
    settle(3)
ok(lz.rect_dentro() == antes and lz.dentro['obj'] == 1.0, 'moviendo el raton dentro del widget, todo se queda quieto (para apuntar)')
fuera = QPointF(rr1.right() + 80, rr1.center().y())
lz.raton = fuera
lz.mouseMoveEvent(type('E', (), {'position': lambda s, p=fuera: p})())
ok(lz.dentro is not None and lz.dentro['obj'] == 0.0, 'al sacar el raton del widget, se sale')
ok(esperar(lambda: lz.dentro is None and not lz._timer.isActive(), 3), 'y la lupa vuelve a seguir al raton')
QTest.mouseClick(lz, Qt.LeftButton, Qt.NoModifier, lz._pint[5][1].center().toPoint())
esperar(lambda: lz.dentro is not None and lz.dentro['e'] == 1.0, 3)
QTest.keyClick(lz, Qt.Key_Escape)
ok(lz.dentro is None or lz.dentro['obj'] == 0.0, 'Esc tambien sale')
esperar(lambda: lz.dentro is None, 3)
ok(win.isFullScreen(), 'Esc saliendo de un widget no cierra la pantalla completa')
# Tab: entra en el siguiente
lz.sel = None
QTest.keyClick(lz, Qt.Key_Tab)
ok(lz.dentro is not None and lz.dentro['id'] == lz._orden[0], 'Tab entra en el primer widget')
esperar(lambda: lz.dentro['e'] == 1.0, 3)
QTest.keyClick(lz, Qt.Key_Tab)
ok(lz.dentro['id'] == lz._orden[1], 'y otra vez, en el siguiente')
esperar(lambda: not lz._timer.isActive(), 3)
ok(abs(lz.rect_dentro().width() - 360) < 2, 'tambien al 100 %')
lz.salir()
esperar(lambda: lz.dentro is None, 3)

# ---- 4) la rueda cambia el zoom del centro (con Mayusculas, el de la periferia)
c0, p0 = lz.np['centro'], lz.np['periferia']
app.sendEvent(lz, QWheelEvent(QPointF(500, 500), lz.mapToGlobal(QPointF(500, 500)), QPoint(0, 0), QPoint(0, 240), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
ok(abs(lz.np['centro'] - min(1.0, c0 + 0.1)) < 1e-6, 'la rueda sube el zoom del centro (%.2f -> %.2f)' % (c0, lz.np['centro']))
for _ in range(12):
    app.sendEvent(lz, QWheelEvent(QPointF(500, 500), lz.mapToGlobal(QPointF(500, 500)), QPoint(0, 0), QPoint(0, 120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
ok(lz.np['centro'] == 1.0, 'sin pasar del 100 %')
app.sendEvent(lz, QWheelEvent(QPointF(500, 500), lz.mapToGlobal(QPointF(500, 500)), QPoint(0, 0), QPoint(0, -120), Qt.NoButton, Qt.ShiftModifier, Qt.NoScrollPhase, False))
ok(abs(lz.np['periferia'] - max(0.0, p0 - 0.05)) < 1e-6, 'con Mayusculas, la de la periferia (%.2f -> %.2f)' % (p0, lz.np['periferia']))
ok(lz.aviso is not None and 'mapa' in lz.aviso[0], 'y lo dice un momento arriba (%s)' % lz.aviso[0])

# ---- 5) el dialogo, en vivo, y Cancelar
antes = dict(lz.np)
dlg = wa.MapaLupaDialog(lz, win)
dlg.s_cen.setValue(40)
dlg.s_c2.setValue(90)
dlg.c_zona.setCurrentIndex(0)
ok(lz.np['centro'] == 0.4 and lz.np['c2'] == 90 and lz.np['zona'] == 'widgets', 'el dialogo cambia el mapa en vivo')
dlg.graf.repaint()
if SHOTS:
    dlg.adjustSize()
    dlg.grab().save(os.path.join(SHOTS, 'n4_dialogo.png'))
dlg.reject()
ok(lz.np == antes, 'Cancelar lo deja como estaba')

# ---- 6) se recuerda y la pantalla completa se quita
win._guardar_ya()
cm = json.load(open(wa.DISP_FILE)).get('mapa') or {}
ok(cm.get('lupa') is True and cm.get('nav', {}).get('centro') == lz.np['centro'], 'el navegador y sus ajustes se recuerdan')
QTest.keyClick(lz, Qt.Key_Escape)
ok(not win.isFullScreen() and win._bar2.isVisible(), 'Esc quita la pantalla completa')
lz.ver_todo(quitar_lupa=True)
ok(not lz.lupa and win.b_lupa.isChecked() is False, 'Ver todo quita la lupa')
print('FIN OK')
