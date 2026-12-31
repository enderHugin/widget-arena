# widgets_web.py
"""Fotos y archivos de los widgets de la pagina (site/widgets/): el reloj LED y el calendario LED (mes y dia) que trae Widget Arena,
y los de tools/web_widgets/: un widget suelto o una pareja (dos que van juntos, como los deja «Exportar árbol»; las notas
transparentes van siempre en pareja). Sus textos son de ejemplo: los originales no se publican.

    xvfb-run -a -s "-screen 0 5120x2880x24" dbus-run-session -- bash -c 'xfwm4 --compositor=on & sleep 2; python3 tools/widgets_web.py'

Abre el programa de verdad con sus datos en una carpeta temporal (nunca toca los tuyos), pone cada widget sobre un fondo
negro y luego blanco, saca la transparencia de la diferencia (sombras y brillos incluidos) y guarda en site/widgets/:
<id>-grande.webp (la foto, recortada, al cuadruple), <id>.png (la miniatura, al doble) y <id>.wawidget o, las parejas, <id>.waset (el archivo para descargar), mas widgets.json con los tamanos.
Lo que se mueve entre dos fotos (los dos puntos del reloj) se da por opaco."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, 'site', 'widgets')

# una copia del programa en una carpeta temporal, con sus datos tambien alli
TMP = tempfile.mkdtemp(prefix='wa_web_')
for f in ('widget_arena.py', 'herramientas.py', 'pyi_update.py'):
    if os.path.exists(os.path.join(ROOT, f)):
        shutil.copy2(os.path.join(ROOT, f), TMP)
shutil.copytree(os.path.join(ROOT, 'defaults'), os.path.join(TMP, 'defaults'))
os.environ['WIDGET_ARENA_DATA'] = os.path.join(TMP, 'datos')
os.environ.setdefault('QT_QPA_PLATFORM', 'xcb')
os.environ.setdefault('QT_SCALE_FACTOR', '4')            # fotos al cuadruple: la grande (la lupa de la pagina) y, a la mitad, la miniatura
os.environ['QTWEBENGINE_DISABLE_SANDBOX'] = '1'
os.environ['WA_OFFLINE'] = '1'
os.environ['WA_NO_FONT_PROMPT'] = '1'
sys.argv = [os.path.join(TMP, 'widget_arena.py')]
sys.path.insert(0, TMP)

from PySide6.QtWidgets import QApplication          # noqa: E402
# Con PySide6 6.12, un filtro de eventos de Python puesto en la aplicacion tumba el programa cuando una pagina web (el reloj LED)
# recibe el foco en una pantalla de verdad (Xvfb). Para las fotos no hace falta ninguno: no se ponen.
QApplication.installEventFilter = lambda self, f: None
import numpy as np                                   # noqa: E402
from PIL import Image                                # noqa: E402
import widget_arena as wa                            # noqa: E402
os.environ['QTWEBENGINE_CHROMIUM_FLAGS'] = (os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS', '') + ' --disable-gpu').strip()          # sin GPU: con Xvfb se caia
from PySide6.QtWidgets import QWidget               # noqa: E402
from PySide6.QtGui import QCursor                    # noqa: E402
from PySide6.QtCore import Qt                        # noqa: E402

app = QApplication.instance() or QApplication([])
SW, SH = app.primaryScreen().geometry().width(), app.primaryScreen().geometry().height()          # (en puntos de Qt)
DPR = app.primaryScreen().devicePixelRatio()                                                         # pixeles de la foto por punto


def espera(s):
    t = time.monotonic()
    while time.monotonic() - t < s:
        app.processEvents()
        time.sleep(0.01)


fondo = QWidget()
fondo.setAttribute(Qt.WA_X11NetWmWindowTypeDesktop)
fondo.setWindowFlags(Qt.FramelessWindowHint)
fondo.setGeometry(0, 0, SW, SH)
fondo.setAutoFillBackground(True)
fondo.show()


def color_fondo(c):
    fondo.setStyleSheet('background:%s' % c)
    fondo.update()
    espera(0.5)


def pantalla():
    p = os.path.join(TMP, 'pantalla.png')
    subprocess.run(['import', '-window', 'root', p], check=True)
    return np.asarray(Image.open(p).convert('RGB'), dtype=np.float32)


def foto(caja=None):
    """Imagen RGBA de lo que hay en pantalla sobre el fondo (caja = x0, y0, x1, y1 donde buscar; None = todo)."""
    QCursor.setPos(SW - 2, SH - 2)
    color_fondo('#000000')
    n1 = pantalla()
    color_fondo('#ffffff')
    b = pantalla()
    color_fondo('#000000')
    n2 = pantalla()
    a = 1.0 - (b - n1).mean(axis=2) / 255.0
    quieto = np.abs(n1 - n2).max(axis=2) < 24          # lo que cambio entre las dos fotos negras se anima: opaco
    a = np.where(quieto, a, 1.0)
    a = np.clip(a, 0.0, 1.0)
    a[a < 0.012] = 0.0
    rgb = np.where(a[..., None] > 0, np.clip(n1 / np.maximum(a[..., None], 1e-3), 0, 255), 0)
    im = np.dstack([rgb, a * 255.0]).round().astype(np.uint8)
    if caja:
        x0, y0, x1, y1 = [int(v * DPR) for v in caja]
        im = im[max(0, y0):y1, max(0, x0):x1]
    ys, xs = np.nonzero(im[..., 3] > 3)
    if not len(xs):
        raise RuntimeError('no se ve nada en la foto')
    m = int(4 * DPR)
    im = im[max(0, ys.min() - m):ys.max() + m + 1, max(0, xs.min() - m):xs.max() + m + 1]
    return Image.fromarray(im, 'RGBA')


mgr = wa.WidgetManager(app, None)
mgr._osd = lambda *a, **k: None
espera(3)


def vaciar():
    for q in list(mgr.widgets):
        mgr.remove_widget(q)
    espera(0.6)


def guardar_foto(im, ident, ancho_max):
    """<id>-grande.webp, la foto tal cual (para la lupa de la pagina), y <id>.png, la miniatura al doble del tamano de verdad.
    Devuelve el tamano de la foto grande."""
    if im.width > ancho_max:
        im = im.resize((ancho_max, round(im.height * ancho_max / im.width)), Image.LANCZOS)
    im.save(os.path.join(OUT, ident + '-grande.webp'), quality=92, method=6)
    k = 2.0 / DPR
    im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS).save(os.path.join(OUT, ident + '.png'), optimize=True)
    return im.size


def widget(ident, td, nombre, espera_s=2.0, ancho_max=3000):
    """Pone un widget solo, lo fotografia y lo exporta como .wawidget."""
    vaciar()
    td = json.loads(json.dumps(td))
    antes = set(mgr.widgets)
    mgr.add_new_widget(state={'enabled': True, 'always_on_top': False, 'template_name': nombre + '.json', 'custom_name': '', 'template_data': td})
    q = [k for k in mgr.widgets if k not in antes][0]
    w = mgr.widgets[q]
    w.move(120, 80)
    espera(espera_s)
    mgr.hide_cables()                                          # sin cables ni corona de widget raiz
    espera(0.5)
    g = w.frameGeometry()
    im = foto((g.x(), g.y(), g.right() + 1, g.bottom() + 1))          # solo la ventana del widget (su sombra va dentro)
    tam = guardar_foto(im, ident, ancho_max)
    wa.wa_export_template(os.path.join(OUT, ident + '.wawidget'), td, 'widget')
    print('widget', ident, tam, flush=True)
    return {'id': ident, 'img': ident + '.png', 'file': ident + '.wawidget', 'w': round(tam[0] / DPR), 'h': round(tam[1] / DPR), 'escala': DPR}


def pareja(ident, ruta, ancho_max=3000):
    """Dos widgets que van juntos (padre e hija, con '__config__': {'arbol': ...}): una foto de los dos, como estan colocados, y un .waset.
    Las notas transparentes se ensenan asi, en pareja: una encima de la otra se ve que son de cristal."""
    vaciar()
    with open(ruta, encoding='utf-8') as f:
        datos = json.load(f)
    cfg = datos.pop('__config__', None)
    vivos = {}
    for k, st in datos.items():
        antes = set(mgr.widgets)
        mgr.add_new_widget(state=json.loads(json.dumps(st)))
        vivos[k] = [q for q in mgr.widgets if q not in antes][0]
    espera(2)
    for k, q in vivos.items():
        g = datos[k]['template_data']['geometry']
        mgr.widgets[q].move(g['x'], g['y'])
    for k in datos:                                  # la madre debajo, la hija encima (como en el escritorio)
        if not datos[k].get('parent_id'):
            mgr.widgets[vivos[k]].lower()
    espera(2)
    mgr.hide_cables()
    espera(0.5)
    gs = [mgr.widgets[q].frameGeometry() for q in vivos.values()]
    im = foto((min(g.x() for g in gs), min(g.y() for g in gs), max(g.right() for g in gs) + 1, max(g.bottom() for g in gs) + 1))
    tam = guardar_foto(im, ident, ancho_max)
    salida = {}
    for k, q in vivos.items():                       # con la imagen del papel que el programa acaba de dibujar (no viaja en tools/)
        st = json.loads(json.dumps(datos[k]))
        td = json.loads(json.dumps(mgr.widgets[q].current_template_data))
        td['geometry'] = st['template_data']['geometry']
        st['template_data'] = td
        salida[k] = st
    imgs, _sk = wa.tree_collect_images(salida, with_html=False)
    if cfg:
        salida['__config__'] = cfg
    wa.wa_file_write(os.path.join(OUT, ident + '.waset'), 'set', salida, imgs)
    print('pareja', ident, tam, len(imgs), 'imagenes', flush=True)
    return {'id': ident, 'img': ident + '.png', 'file': ident + '.waset', 'w': round(tam[0] / DPR), 'h': round(tam[1] / DPR), 'escala': DPR}


def modelo(nombre):
    with open(os.path.join(wa.TEMPLATES_DIR, nombre + '.json'), encoding='utf-8') as f:
        return json.load(f)


os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.endswith(('.png', '.webp', '.wawidget', '.waset')):
        os.remove(os.path.join(OUT, f))
lista = {'widgets': [], 'parejas': []}
lista['widgets'].append(widget('reloj-led', modelo('Reloj LED'), 'Reloj LED', 8))
lista['widgets'].append(widget('calendario-led-mes', modelo('Calendario LED (mes)'), 'Calendario LED (mes)', 8))
lista['widgets'].append(widget('calendario-led-dia', modelo('Calendario LED (d\u00eda)'), 'Calendario LED (d\u00eda)', 8))
lista['otros'] = []
for f in sorted(os.listdir(os.path.join(ROOT, 'tools', 'web_widgets'))):          # un widget suelto (.wawidget) o una pareja (.waset)
    if f.endswith('.json'):
        ruta = os.path.join(ROOT, 'tools', 'web_widgets', f)
        with open(ruta, encoding='utf-8') as fh:
            d = json.load(fh)
        if 'layer1' in d:
            lista['otros'].append(widget(f[:-5], d, f[:-5], 3))
        else:
            lista['parejas'].append(pareja(f[:-5], ruta))
with open(os.path.join(OUT, 'widgets.json'), 'w', encoding='utf-8') as f:
    json.dump(lista, f, ensure_ascii=False, indent=1)
# la pagina pide cada foto y cada archivo con su huella (?v=...): asi, al rehacerlos, nadie ve el de antes guardado en su navegador
PAGINA = os.path.join(ROOT, 'site', 'index.html')
if os.path.abspath(OUT) == os.path.join(ROOT, 'site', 'widgets') and os.path.isfile(PAGINA):
    import hashlib
    import re

    def _v(m):
        f = os.path.join(OUT, m.group(1))
        if not os.path.isfile(f):
            return m.group(0)
        with open(f, 'rb') as fh:
            return 'widgets/%s?v=%s' % (m.group(1), hashlib.sha1(fh.read()).hexdigest()[:10])
    with open(PAGINA, encoding='utf-8') as fh:
        html = fh.read()
    nuevo = re.sub(r'widgets/([\w\-]+\.(?:png|webp|wawidget|waset))(?:\?v=[0-9a-f]+)?', _v, html)
    if nuevo != html:
        with open(PAGINA, 'w', encoding='utf-8') as fh:
            fh.write(nuevo)
        print('pagina: huellas al dia', flush=True)
print('listo:', OUT, flush=True)
os._exit(0)
