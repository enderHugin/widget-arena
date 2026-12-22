# t242.py
# [PACK242] El mapa, mas sencillo: la lupa redonda (el mapa entero a la vista y, alrededor del raton, un circulo que aumenta), los
# recuadros de las pantallas suaves (o nada, o con su numero) y pararse encima de un widget lo abre a su tamano, sin clic y sin
# apagar lo demas; al irse de el, se vuelve. Ctrl + rueda: el tamano de la lupa. El dialogo y el menu de Mas opciones.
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

ok(lz.np['recuadros'] == 'suaves' and lz.np['auto'] is True and abs(lz.np['tam'] - 0.36) < 1e-9, 'de entrada: recuadros suaves, pararse encima abre, lupa del 36 %')
lz.set_nav_params({'zona': 'pantallas', 'centro': 1.0, 'periferia': 0.15, 'suave': 0.0})
lz.set_lupa(True)
a, ox, oy = lz._base()


def mover(x, y, pausa=0):
    QTest.mouseMove(lz, QPoint(int(x), int(y)))
    app.processEvents()
    if pausa:
        QTest.qWait(pausa)


def scr(wx, wy):
    return ox + a * wx, oy + a * wy


# ---- 1) los recuadros de las pantallas
mover(W - 5, H - 5)                                 # (la lupa lejos, fuera del mapa)
esperar(lambda: not lz._timer.isActive(), 3)
px, py = scr(960, 900)                              # pantalla 1, donde no hay widgets
col = {}
for v in ('no', 'suaves', 'si'):
    lz.set_nav_params({'recuadros': v})
    esperar(lambda: not lz._timer.isActive(), 2)
    im = lz.grab().toImage()
    col[v] = im.pixelColor(int(px), int(py))
    if v == 'suaves':
        shot(win, 'r1_suaves.png')
fondo = wa.MAPA_FONDO
ok(abs(col['no'].red() - fondo.red()) <= 2 and abs(col['no'].blue() - fondo.blue()) <= 2, 'sin recuadros: solo el fondo')
d_su = col['suaves'].red() - col['no'].red()
d_si = col['si'].red() - col['no'].red()
ok(1 <= d_su <= 8, 'suaves: apenas una mancha mas clara (+%d)' % d_su)
ok(d_si > d_su, 'con recuadro: se ven mas (+%d)' % d_si)
lz.set_nav_params({'recuadros': 'suaves'})
# donde se tocan dos pantallas no se ve una raya ni una mancha doble
qx, qy = scr(1920, 540)
im = lz.grab().toImage()
c_borde = im.pixelColor(int(qx), int(qy))
ok(abs(c_borde.red() - col['suaves'].red()) <= 2, 'donde se tocan dos pantallas, ni raya ni doble mancha')

# ---- 2) pararse encima de un widget lo abre, sin clic
it = next(w for w in lz.items if w['id'] == 'w05')
cx, cy = scr(it['r'].center().x(), it['r'].center().y())
mover(cx - 300, cy, 40)
for k_ in range(1, 6):                               # se acerca deprisa...
    mover(cx - 300 + 60 * k_, cy, 30)
t0 = time.monotonic()
ok(lz.dentro is None, 'pasando por encima deprisa, no se abre nada')
ok(esperar(lambda: lz.dentro is not None, 3), '...y al pararse encima, se abre solo (a los %.2f s)' % (time.monotonic() - t0))
ok(lz.dentro['id'] == 'w05', 'el que estaba bajo el raton (%s)' % lz.item(lz.dentro['id'])['nombre'])
ok(esperar(lambda: lz.dentro['e'] == 1.0 and not lz._timer.isActive(), 3), 'sale suave a su tama\u00f1o')
rt = lz.rect_dentro()
ok(abs(rt.width() - 360) < 2 and abs(rt.height() - 260) < 2, 'al 100 %% (%.0fx%.0f)' % (rt.width(), rt.height()))
ok(rt.contains(QPointF(cx, cy)) and abs(rt.center().x() - cx) < 3 and (abs(rt.center().y() - cy) < 3 or abs(rt.top() - 4) < 0.5),
   'con el raton en el mismo punto del widget (o lo mas cerca, sin salirse de la pantalla)')
ok(lz._pint[-1][0]['id'] == 'w05', 'encima de todo lo demas')
im_dentro = lz.grab().toImage()
shot(win, 'r2_dentro.png')
lejos = scr(5400, 3800)                              # (fuera de la lupa y del widget)
c1 = im_dentro.pixelColor(int(lejos[0]), int(lejos[1]))
lz.dentro = None
lz.repaint()
c0 = lz.grab().toImage().pixelColor(int(lejos[0]), int(lejos[1]))
ok(abs(c1.red() - c0.red()) <= 2 and abs(c1.green() - c0.green()) <= 2, 'lo demas no se oscurece')
lz.entrar('w05')
esperar(lambda: lz.dentro['e'] == 1.0, 3)
rt = lz.dentro['rt']
for dx, dy in ((100, 60), (-150, -90), (170, 110)):  # moverse por dentro: quieto, para usarlo
    mover(rt.center().x() + dx, rt.center().y() + dy, 30)
ok(lz.dentro is not None and lz.dentro['obj'] == 1.0 and lz.dentro['rt'] == rt, 'moviendo el raton por dentro, se queda quieto para usarlo')
QTest.qWait(500)
app.processEvents()
ok(lz.dentro['id'] == 'w05' and lz.dentro['obj'] == 1.0, 'y quieto dentro, sigue siendo el mismo')
mover(rt.right() + 60, rt.center().y(), 30)
ok(lz.dentro is None or lz.dentro['obj'] == 0.0, 'al irse del widget, vuelve a su sitio')
ok(esperar(lambda: lz.dentro is None, 3), 'y la lupa sigue al raton')

# ---- 3) sin "pararse encima": con un clic
lz.set_nav_params({'auto': False})
it = next(w for w in lz.items if w['id'] == 'w17')
cx, cy = scr(it['r'].center().x(), it['r'].center().y())
mover(cx, cy, 700)
ok(lz.dentro is None, 'sin la opcion, pararse encima no abre nada')
QTest.mouseClick(lz, Qt.LeftButton, Qt.NoModifier, QPoint(int(cx), int(cy)))
ok(lz.dentro is not None and lz.dentro['id'] == 'w17', 'y un clic si')
lz.salir()
esperar(lambda: lz.dentro is None, 3)
lz.set_nav_params({'auto': True})

# ---- 4) Ctrl + rueda: el tamano de la lupa
R0 = lz.radio_lupa()
ev = QWheelEvent(QPointF(500, 500), lz.mapToGlobal(QPointF(500, 500)), QPoint(0, 0), QPoint(0, 240), Qt.NoButton, Qt.ControlModifier, Qt.NoScrollPhase, False)
app.sendEvent(lz, ev)
ok(abs(lz.np['tam'] - 0.42) < 1e-6 and lz.radio_lupa() > R0, 'Ctrl + rueda agranda la lupa (%.0f -> %.0f px)' % (R0, lz.radio_lupa()))
ok(lz.aviso is not None and 'lupa' in lz.aviso[0], 'y lo dice: "%s"' % lz.aviso[0])
for _ in range(30):
    app.sendEvent(lz, QWheelEvent(QPointF(500, 500), lz.mapToGlobal(QPointF(500, 500)), QPoint(0, 0), QPoint(0, -120), Qt.NoButton, Qt.ControlModifier, Qt.NoScrollPhase, False))
ok(abs(lz.np['tam'] - 0.12) < 1e-6, 'sin bajar del 12 %')
lz.set_nav_params({'tam': 0.36})

# ---- 5) el dialogo
antes = dict(lz.np)
dlg = wa.MapaLupaDialog(lz, win)
dlg.s_tam.setValue(50)
dlg.c_rec.setCurrentIndex(1)
dlg.k_auto.setChecked(False)
ok(lz.np['tam'] == 0.5 and lz.np['recuadros'] == 'no' and lz.np['auto'] is False, 'el dialogo cambia tama\u00f1o, recuadros y pararse encima, en vivo')
dlg.graf.repaint()
if SHOTS:
    dlg.adjustSize()
    dlg.grab().save(os.path.join(SHOTS, 'r3_dialogo.png'))
dlg.reject()
ok(lz.np == antes, 'Cancelar lo deja como estaba')
lz.set_nav_params({'recuadros': 'no', 'tam': 0.3})
win._guardar_ajustes()
win._guardar_ya()
nav = (json.load(open(wa.DISP_FILE)).get('mapa') or {}).get('nav') or {}
ok(nav.get('recuadros') == 'no' and nav.get('tam') == 0.3 and nav.get('auto') is True, 'se recuerda')
lz.set_nav_params({'recuadros': 'suaves', 'tam': 0.36})

# ---- 6) el menu sencillo: Mas opciones > Recuadros de las pantallas
menus = []


def _cerrar_menu():
    m_ = app.activePopupWidget()
    if m_ is not None:
        menus.append(m_)
        m_.close()


from PySide6.QtCore import QTimer
win.modo_sencillo(True)
QTimer.singleShot(300, _cerrar_menu)
win._menu_sencillo('w05', QPoint(10, 10))
m = menus[-1]
txt = [x.text() for x in m.actions()]
ok(any(t_.startswith('Abrir ') for t_ in txt), 'en el menu del widget: %s' % txt[0])
mas = next(x.menu() for x in m.actions() if x.menu() is not None and 'opciones' in x.text())
rp = next(x.menu() for x in mas.actions() if x.menu() is not None and 'Recuadros' in x.text())
acc = {x.text(): x for x in rp.actions()}
ok(set(acc) == {'Suaves', 'No se ven', 'Con su recuadro y su n\u00famero'} and acc['Suaves'].isChecked(), 'Mas opciones > Recuadros de las pantallas: %s' % ', '.join(acc))
acc['No se ven'].trigger()
ok(lz.np['recuadros'] == 'no', 'y se cambia desde ahi')
print('FIN OK')
