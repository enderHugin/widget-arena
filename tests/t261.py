# t261.py
# [PACK261] En el mapa de otro PC, los widgets a su distancia real entre ellos: todo a la misma escala (100 % = su tamano de verdad),
# desplazado por el raton si no cabe; la rueda cambia esa escala. El mapa de este equipo sigue con su lupa.
import sys, os, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF, QEvent
from PySide6.QtGui import QImage, QColor, QMouseEvent, QWheelEvent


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


ok(wa.APP_PACK >= 261, 'APP_PACK %s' % wa.APP_PACK)
mgr = wa.WidgetManager(app, None)
esperar(lambda: False, 0.3)
mgr._osd = lambda *a, **k: None
link = mgr.disp_link()
GRIS = QImage(200, 150, QImage.Format_ARGB32_Premultiplied)
GRIS.fill(QColor(120, 120, 120))
link.imagen = lambda e, wid: ('foto-' + wid, GRIS)
mesa = {'v': 1, 'nativo': True, 'pantallas': [{'n': 'P', 'r': [0, 0, 1920, 1080], 'a': [0, 0, 1920, 1040], 'dpr': 1.0, 'p': True},
                                               {'n': 'Q', 'r': [1920, 0, 1920, 1080], 'a': [1920, 0, 1920, 1040], 'dpr': 1.0, 'p': False}],
        'widgets': [{'id': 'a', 'nombre': 'A', 'r': [100, 100, 300, 200], 'p': 0, 'z': 0, 'tienda': True},
                    {'id': 'b', 'nombre': 'B', 'r': [700, 400, 200, 150], 'p': 0, 'z': 1, 'tienda': True},
                    {'id': 'c', 'nombre': 'C', 'r': [2600, 700, 400, 250], 'p': 1, 'z': 2, 'tienda': True}]}
link.equipos = {'otro': {'info': {'nombre': 'Portatil', 'online': True, 'visto': int(time.time()), 'pack': 261}, 'mesa': mesa, 'imgs': {}}}
win = wa.MapaWidgetsWindow(mgr)
win.resize(1300, 800)
win.show()
esperar(lambda: False, 0.3)
lz = win.lienzo
ok(not lz.plano, 'el mapa de este equipo sigue con su lupa')
win.ver_equipo('otro')
lz.set_lupa(True)
ok(lz.plano, 'el de otro PC es plano')
GP = lz.mapToGlobal(QPoint(0, 0))


def mover(p):
    p = QPointF(p)
    QApplication.sendEvent(lz, QMouseEvent(QEvent.MouseMove, p, QPointF(GP) + p, Qt.NoButton, Qt.NoButton, Qt.NoModifier))


def comprobar(donde):
    esperar(lambda: not lz._timer.isActive(), 4)
    lz.repaint()
    rr = {it['id']: QRectF(r) for it, r in lz._pint}
    ws = {it['id']: it['r'] for it in lz.items}
    ws = {k_: v_ for k_, v_ in ws.items() if k_ in rr}          # (los que se ven: al 100 % no cabe todo)
    if len(rr) < 2:
        return 'solo se ven %s' % sorted(rr)
    esc = [rr[k].width() / ws[k].width() for k in rr] + [rr[k].height() / ws[k].height() for k in rr]
    if max(esc) - min(esc) > 0.01 * max(esc):
        return 'escalas distintas: %s' % esc
    k0 = esc[0]
    for a_ in rr:
        for b_ in rr:
            dx_s, dx_w = rr[b_].center().x() - rr[a_].center().x(), ws[b_].center().x() - ws[a_].center().x()
            dy_s, dy_w = rr[b_].center().y() - rr[a_].center().y(), ws[b_].center().y() - ws[a_].center().y()
            if abs(dx_s - dx_w * k0) > 1.0 or abs(dy_s - dy_w * k0) > 1.0:
                return 'distancia %s-%s: %.1f,%.1f en vez de %.1f,%.1f' % (a_, b_, dx_s, dy_s, dx_w * k0, dy_w * k0)
    return k0


W, H = lz.width(), lz.height()
lz.np['centro'] = 0.3
for p in (QPointF(W * 0.15, H * 0.3), QPointF(W * 0.5, H * 0.5), QPointF(W * 0.92, H * 0.8)):
    mover(p)
    if lz._vb is not None:
        lz._vivo_fuera()
    k = comprobar(p)
    ok(isinstance(k, float), 'con el raton en %d,%d: todos a la misma escala y a sus distancias de verdad (%s)' % (p.x(), p.y(), k))
lz.np['centro'] = 1.0
mover(QPointF(W * 0.05, H * 0.3))
k = comprobar(None)
ok(isinstance(k, float) and abs(k - lz.z100()) < 0.01 * lz.z100(), 'al 100 %%, su tamano real y sus distancias reales (%s / %.3f)' % (k, lz.z100()))
mover(QPointF(W * 0.02, H * 0.5))
esperar(lambda: not lz._timer.isActive(), 4)
lz.repaint()
izq = {it['id'] for it, r in lz._pint}
mover(QPointF(W * 0.98, H * 0.5))
esperar(lambda: not lz._timer.isActive(), 4)
lz.repaint()
der = {it['id'] for it, r in lz._pint}
ok('a' in izq and 'c' not in izq and 'c' in der and 'a' not in der,
   'si no cabe, el raton lo recorre: a la izquierda, lo de la izquierda (%s); a la derecha, lo de la derecha (%s)' % (sorted(izq), sorted(der)))
p_ = QPointF(W * 0.5, H * 0.95)
mover(p_)
for _ in range(12):
    QApplication.sendEvent(lz, QWheelEvent(p_, QPointF(GP) + p_, QPoint(0, 0), QPoint(0, -120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
av = lz.aviso[0] if lz.aviso else ''
k2 = comprobar(p_)
ok(isinstance(k2, float) and k2 < k * 0.8, 'la rueda cambia la escala de todo a la vez (%.3f -> %s)' % (k, k2))
ok('Zoom' in av, 'y lo dice: %s' % av)
win.ver_equipo(None)
ok(not lz.plano, 'al volver a este equipo, su lupa')
win.close()

# ---- la pagina web (movil/navegador): tambien plana; arrastrar la mueve, la rueda (o pellizcar) cambia el zoom de todo a la vez
try:
    from playwright.sync_api import sync_playwright
except Exception as e:
    sync_playwright = None
    print('     (sin playwright: %s)' % e)
R_ = os.environ.get('WA_REPO')
if sync_playwright is not None and R_ and os.path.exists(os.path.join(R_, 'site', 'ver', 'index.html')):
    import subprocess, tempfile, shutil, socket, json
    sitio = tempfile.mkdtemp(prefix='wa_sitio_')
    shutil.copytree(os.path.join(R_, 'site', 'ver'), os.path.join(sitio, 'ver'))
    so = socket.socket()
    so.bind(('127.0.0.1', 0))
    puerto = so.getsockname()[1]
    so.close()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(puerto), '--bind', '127.0.0.1'], cwd=sitio, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.6)
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pg = b.new_page(viewport={'width': 900, 'height': 600})
            errores = []
            pg.on('pageerror', lambda e: errores.append(str(e)))
            pg.goto('http://127.0.0.1:%d/ver/' % puerto)
            pg.wait_for_timeout(400)
            pg.evaluate("""(m) => { const S = window.WAVER; S.equipos = {x: {mesa: m, imgs: {}, info: {nombre: 'X', online: true}, recs: {}}};
                           S.sel = 'x'; S.pant = -1; document.querySelectorAll('.capa').forEach(c_ => { c_.style.display = 'none'; });
                           window.dispatchEvent(new Event('resize')); }""", mesa)
            pg.wait_for_timeout(200)

            def lineal():
                h = pg.evaluate("window.WAVER.hit.map(h => [h[0].id, h[0].r, h[1]])")
                if len(h) < 2:
                    return None
                k = [rr[2] / r[2] for _i, r, rr in h]
                if max(k) - min(k) > 1e-6:
                    return None
                for _a, ra, sa in h:
                    for _b, rb, sb in h:
                        if abs((sb[0] - sa[0]) - (rb[0] - ra[0]) * k[0]) > 0.5 or abs((sb[1] - sa[1]) - (rb[1] - ra[1]) * k[0]) > 0.5:
                            return None
                return k[0]
            k1 = lineal()
            ok(k1 is not None, 'la pagina: todos a la misma escala y a sus distancias de verdad (%s)' % k1)
            pg.mouse.move(300, 300)
            pg.wait_for_timeout(100)
            ok(lineal() == k1, 'mover el raton no deforma nada (ya no hay lupa)')
            pg.mouse.wheel(0, -600)
            pg.wait_for_timeout(200)
            k2 = lineal()
            ok(k2 is not None and k2 > k1 * 1.5, 'la rueda acerca todo a la vez (%.3f -> %s)' % (k1, k2))
            h0 = pg.evaluate("window.WAVER.hit.map(h => h[1][0])")
            pg.mouse.move(450, 300)
            pg.mouse.down()
            pg.mouse.move(350, 300, steps=5)
            pg.mouse.up()
            pg.wait_for_timeout(150)
            h1 = pg.evaluate("window.WAVER.hit.map(h => h[1][0])")
            ok(lineal() is not None and h1 and abs((h1[0] - h0[0]) + 100) < 2, 'arrastrar mueve el mapa (%s -> %s)' % (h0[:1], h1[:1]))
            ok(not errores, 'sin errores de JavaScript (%s)' % errores[:2])
            b.close()
    finally:
        srv.terminate()
print('FIN OK')
