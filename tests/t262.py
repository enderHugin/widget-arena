# t262.py
# [PACK262] La lupa del mapa como deformacion de malla: cada widget se dibuja deformado con la misma malla que el mapa (su tamano y su
# distancia a los demas varian juntos, sin encogerlo para guardar su forma), en el mapa de otro PC y en la pagina del movil; y el
# raton sobre un widget vivo va a su punto de verdad (deshaciendo la lupa).
import sys, os, time, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QPointF, QRectF, QEvent
from PySide6.QtGui import QImage, QColor, QPainter, QMouseEvent
from PySide6.QtWidgets import QWidget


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


COL = [(230, 40, 40), (40, 200, 60), (40, 80, 230), (240, 200, 30)]          # arriba izq, arriba der, abajo izq, abajo der


def cuadrantes(w, h):
    im = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    p = QPainter(im)
    for k, (x, y) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        p.fillRect(x * w // 2, y * h // 2, w - w // 2 if x else w // 2, h - h // 2 if y else h // 2, QColor(*COL[k]))
    p.end()
    return im


def cuadrante_de(fx, fy):
    return (1 if fx >= 0.5 else 0) + (2 if fy >= 0.5 else 0)


def parecido(c, k, tol=60):
    return all(abs(a - b) <= tol for a, b in zip(c, COL[k]))


ok(wa.APP_PACK >= 262, 'APP_PACK %s' % wa.APP_PACK)
mgr = wa.WidgetManager(app, None)
esperar(lambda: False, 0.3)
mgr._osd = lambda *a, **k: None
link = mgr.disp_link()
IMG = cuadrantes(300, 200)
link.imagen = lambda e, wid: ('foto-' + wid, IMG)
mesa = {'v': 1, 'nativo': True, 'pantallas': [{'n': 'P', 'r': [0, 0, 1920, 1080], 'a': [0, 0, 1920, 1040], 'dpr': 1.0, 'p': True}],
        'widgets': [{'id': 'a', 'nombre': 'A', 'r': [300, 300, 300, 200], 'p': 0, 'z': 0, 'tienda': True},
                    {'id': 'b', 'nombre': 'B', 'r': [640, 300, 300, 200], 'p': 0, 'z': 1, 'tienda': True},
                    {'id': 'c', 'nombre': 'C', 'r': [300, 540, 300, 200], 'p': 0, 'z': 2, 'tienda': True},
                    {'id': 'd', 'nombre': 'D', 'r': [1300, 600, 300, 200], 'p': 0, 'z': 3, 'tienda': True}]}
link.equipos = {'otro': {'info': {'nombre': 'Portatil', 'online': True, 'visto': int(time.time()), 'pack': 262}, 'mesa': mesa, 'imgs': {}}}
win = wa.MapaWidgetsWindow(mgr)
win.resize(1200, 720)
win.show()
esperar(lambda: False, 0.3)
win.ver_equipo('otro')
lz = win.lienzo
lz.set_lupa(True)
esperar(lambda: not lz._timer.isActive(), 3)
lz.repaint()
GP = lz.mapToGlobal(QPoint(0, 0))
ra = next(r for it, r in lz._pint if it['id'] == 'a')
foco = QPointF(ra.right() + 6, ra.bottom() + 6)                 # la lupa en el hueco entre a, b y c
QApplication.sendEvent(lz, QMouseEvent(QEvent.MouseMove, foco, QPointF(GP) + foco, Qt.NoButton, Qt.NoButton, Qt.NoModifier))
ok(esperar(lambda: not lz._timer.isActive(), 4), 'la lupa se pone en su sitio')
lz.repaint()
P = lz._proy()
ok(P.deformado(), 'el mapa de otro PC tiene su lupa (deforma)')
ok(all(abs(rr.width() - P.rect(it['r']).width()) < 0.5 and abs(rr.height() - P.rect(it['r']).height()) < 0.5 for it, rr in lz._pint),
   'cada widget ocupa entero su sitio deformado (no se encoge para guardar su forma)')
g = lz.grab().toImage()
dpr = g.devicePixelRatio()
malos, n = [], 0
for wid in ('a', 'b', 'c'):
    r = lz.item(wid)['r']
    if not P.toca_lupa(r):
        continue
    for fx in (0.08, 0.3, 0.7, 0.92):
        for fy in (0.1, 0.35, 0.65, 0.9):
            X, Y = P.pt(r.x() + r.width() * fx, r.y() + r.height() * fy)
            c = g.pixelColor(int(X * dpr), int(Y * dpr)).getRgb()[:3]
            n += 1
            if not parecido(c, cuadrante_de(fx, fy)):
                malos.append((wid, fx, fy, c))
ok(n >= 24 and not malos, 'la imagen de cada widget sigue la malla de la lupa: cada punto suyo esta donde la lupa lo pone (%d puntos; mal: %s)' % (n, malos[:4]))
err = 0.0
for wid in ('a', 'b', 'c'):
    r = lz.item(wid)['r']
    for fx in (0.1, 0.5, 0.9):
        for fy in (0.1, 0.5, 0.9):
            x, y = r.x() + r.width() * fx, r.y() + r.height() * fy
            X, Y = P.pt(x, y)
            x2, y2 = P.mundo_de(X, Y)
            err = max(err, abs(x2 - x), abs(y2 - y))
ok(err < 0.5, 'y se puede deshacer: del lienzo al punto de verdad (error %.3f)' % err)
w = QWidget()
w.resize(300, 200)
w._espejo = ('otro', 'a')
r = lz.item('a')['r']
X, Y = P.pt(r.x() + 75, r.y() + 150)
loc, _g = lz._a_copia(w, QPointF(X, Y))
ok(loc is not None and abs(loc.x() - 75) < 1.0 and abs(loc.y() - 150) < 1.0, 'el raton sobre un widget vivo va a su punto de verdad (%s)' % loc)
win.close()

# ---- la pagina del movil: la misma malla
try:
    from playwright.sync_api import sync_playwright
except Exception as e:
    sync_playwright = None
    print('     (sin playwright: %s)' % e)
R_ = os.environ.get('WA_REPO')
if sync_playwright is not None and R_ and os.path.exists(os.path.join(R_, 'site', 'ver', 'index.html')):
    import subprocess, tempfile, shutil, socket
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
            pg = b.new_page(viewport={'width': 1000, 'height': 650})
            errores = []
            pg.on('pageerror', lambda e: errores.append(str(e)))
            pg.goto('http://127.0.0.1:%d/ver/' % puerto)
            pg.wait_for_timeout(400)
            pg.evaluate("""async (m) => {
                const c = document.createElement('canvas'); c.width = 300; c.height = 200; const g = c.getContext('2d');
                const COL = ['rgb(230,40,40)', 'rgb(40,200,60)', 'rgb(40,80,230)', 'rgb(240,200,30)'];
                [[0, 0], [150, 0], [0, 100], [150, 100]].forEach((q, k) => { g.fillStyle = COL[k]; g.fillRect(q[0], q[1], 150, 100); });
                const bmp = await createImageBitmap(c);
                const imgs = {}; m.widgets.forEach(w => { imgs[w.id] = {bmp: bmp, h: 'x'}; });
                const S = window.WAVER; S.equipos = {x: {mesa: m, imgs: imgs, info: {nombre: 'X', online: true}, recs: {}}};
                S.sel = 'x'; S.pant = -1; S.zoom = 0.9; document.querySelectorAll('.capa').forEach(c_ => { c_.style.display = 'none'; });
                window.dispatchEvent(new Event('resize')); }""", mesa)
            pg.wait_for_timeout(300)
            q = pg.evaluate("(() => { const h = window.WAVER.hit.find(x => x[0].id === 'a'); return h ? h[1] : null; })()")
            pg.mouse.move(q[0] + q[2] + 4, q[1] + q[3] + 4)
            pg.wait_for_timeout(300)
            res = pg.evaluate("""() => {
                const S = window.WAVER, Pj = S.D.Pj, cv = document.getElementById('mapa'), g = cv.getContext('2d'), d = window.devicePixelRatio || 1;
                const out = [];
                for (const w of S.D.ws) {
                    if (w.id === 'd') continue;
                    for (const fx of [0.08, 0.3, 0.7, 0.92]) for (const fy of [0.1, 0.35, 0.65, 0.9]) {
                        const p = Pj.pt(w.r[0] + w.r[2] * fx, w.r[1] + w.r[3] * fy);
                        const c = g.getImageData(Math.floor(p[0] * d), Math.floor(p[1] * d), 1, 1).data;
                        out.push([w.id, fx, fy, [c[0], c[1], c[2]]]);
                    }
                }
                return [!!Pj.lado, out];
            }""")
            ok(res[0], 'la pagina tiene su lupa (deforma)')
            malos = [x for x in res[1] if not parecido(x[3], cuadrante_de(x[1], x[2]))]
            ok(len(res[1]) >= 40 and not malos, 'y la imagen de cada widget sigue su malla (%d puntos; mal: %s)' % (len(res[1]), malos[:4]))
            ok(not errores, 'sin errores de JavaScript (%s)' % errores[:2])
            b.close()
    finally:
        srv.terminate()
print('FIN OK')
