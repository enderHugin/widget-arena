# t239.py
# [PACK239] El mapa se cine a una sola pantalla: solo esa pantalla y sus widgets, con y sin lupa; teclas 1-9 y 0, botones
# Todas / 1 / 2 / 3, y se recuerda para cada equipo.
import sys, os, json, time
D = sys.argv[1]
cfg = os.path.join(D, 'pantalla_1.json')
with open(cfg, 'w') as f:
    json.dump({"screens": [{"name": "P", "x": 0, "y": 0, "width": 1920, "height": 1080, "logicalDpi": 96, "dpr": 1}]}, f)
os.environ['QT_QPA_PLATFORM'] = 'offscreen:configfile=' + cfg
SHOTS = os.environ.get('WA_SHOTS')
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF


def ok(c, msg):
    assert c, msg
    print('ok  ', msg)


def esperar(cond, seg=5.0):
    t = time.monotonic()
    while time.monotonic() - t < seg:
        app.processEvents()
        if cond():
            return True
        QTest.qWait(15)
    return bool(cond())


mgr = wa.WidgetManager(app, None)
mgr._osd = lambda t, *a, **k: None
pant = [{'n': 'M%d' % i, 'r': [1920 * i, 0, 1920, 1080], 'a': [1920 * i, 0, 1920, 1040], 'dpr': 1.0, 'p': i == 0} for i in range(3)]
wids = [{'id': 'w%d' % k, 'nombre': 'Nota %d' % k, 'r': [1920 * (k % 3) + 200 + 300 * (k // 3), 300, 260, 200], 'p': k % 3, 'z': k} for k in range(9)]
mesa = {'v': 1, 'nativo': True, 'pantallas': pant, 'widgets': wids}
link = mgr.disp_link()
link.equipos['grande'] = {'info': {'online': True, 'nombre': 'PC grande'}, 'mesa': mesa, 'imgs': {}, 'rx': time.time()}
win = mgr.show_mapa()
win.resize(1400, 800)
esperar(lambda: False, 0.3)
win.ver_equipo('grande')
lz = win.lienzo
esperar(lambda: not lz._timer.isActive(), 3)
ok(len(lz.pantallas) == 3 and len(lz.items) == 9 and lz.solo is None, 'de entrada, todas: 3 pantallas y 9 widgets')
botones = win._g_pants.buttons()
ok([b.text() for b in botones] == ['Todas', '1', '2', '3'] and botones[0].isChecked(), 'botones Todas, 1, 2, 3')
botones[2].click()
ok(lz.solo == 1 and len(lz.pantallas) == 1 and {it['id'] for it in lz.items} == {'w1', 'w4', 'w7'}, 'el boton 2: solo la pantalla 2 y sus 3 widgets')
ok(lz.mundo == QRectF(1920, 0, 1920, 1080), 'el mapa es esa pantalla')
ok(esperar(lambda: lz.vuelo is None, 3), 'y se encuadra')
r = lz._proy().rect(lz.pantallas[0]['r'])
ok(abs(r.center().x() - lz.width() / 2) < 3 and (r.width() > lz.width() * 0.8 or r.height() > lz.height() * 0.8), 'ocupando el mapa')
ok(botones[2].isChecked() and not botones[0].isChecked(), 'el boton queda marcado')
ok('solo la pantalla 2 de 3' in win.estado.text(), 'el estado lo dice')
# con la lupa: recorre solo esa pantalla
lz.set_nav_params({'zona': 'pantallas', 'suave': 0.0})
lz.set_lupa(True)
lz.raton = QPointF(lz.width() * 0.5, lz.height() * 0.5)
lz._arrancar()
esperar(lambda: not lz._timer.isActive(), 3)
P = lz._proy()
B = lz.dominio()
ok(B == QRectF(1920, 0, 1920, 1080), 'la lupa recorre solo esa pantalla')
a_, ox_, oy_ = lz._base()                     # [PACK242] la lupa es redonda: el mapa (esa pantalla) entero, encajado
ok(a_ * B.width() > lz.width() - 30 or a_ * B.height() > lz.height() - 30, 'esa pantalla llena la tuya (encajada)')
lz.set_nav_params({'zona': 'widgets'})
ok(lz.dominio().width() < 1920 and lz.dominio().contains(QRectF(1920 + 200, 300, 260, 200)), 'o solo donde estan sus widgets')
# teclas
lz.setFocus()
QTest.keyClick(lz, Qt.Key_3)
ok(lz.solo == 2 and {it['id'] for it in lz.items} == {'w2', 'w5', 'w8'} and win._g_pants.buttons()[3].isChecked(), 'tecla 3: la tercera')
QTest.keyClick(lz, Qt.Key_9)
ok(lz.solo == 2, 'una pantalla que no hay no hace nada')
win._guardar_ya()
ok((json.load(open(wa.DISP_FILE)).get('mapa') or {}).get('solo', {}).get('grande') == 2, 'se recuerda para ese equipo')
win.ver_equipo(None)
ok(lz.solo is None, 'este equipo tiene la suya (todas)')
win.ver_equipo('grande')
ok(lz.solo == 2 and len(lz.items) == 3, 'y al volver al otro, sigue en la tercera')
QTest.keyClick(lz, Qt.Key_0)
ok(lz.solo is None and len(lz.items) == 9 and win._g_pants.buttons()[0].isChecked(), 'tecla 0: todas')
win._guardar_ya()
ok('grande' not in ((json.load(open(wa.DISP_FILE)).get('mapa') or {}).get('solo') or {}), 'y eso tambien se recuerda')
lz.set_solo(1)
win.b_todo.click()
ok(lz.solo is None and not lz.lupa, 'Ver todo vuelve a todas y quita la lupa')
if SHOTS:
    lz.set_solo(0, animado=False)
    esperar(lambda: not lz._timer.isActive(), 2)
    os.makedirs(SHOTS, exist_ok=True)
    win.grab().save(os.path.join(SHOTS, 's1_solo_pantalla1.png'))
print('FIN OK')
