# t234.py
# [PACK234] Crear un personaje animado en Windows: la hoja se guardaba con el archivo aun abierto y el renombrado fallaba (WinError 32).
# Aqui se imita Windows: os.replace falla si el archivo de origen sigue abierto en este proceso.
import sys, os, tempfile, json
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtWidgets import QMessageBox
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QRect, Qt
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
mgr._osd = lambda t, *a, **k: None
avisos = []
QMessageBox.warning = staticmethod(lambda parent, title, text, *a, **k: avisos.append((title, text)) or QMessageBox.Ok)
tmp = tempfile.mkdtemp(prefix='t234_')

def png(p, color, i, w=90, h=80):
    im = QImage(w, h, QImage.Format_ARGB32)
    im.fill(Qt.transparent)
    pa = QPainter(im)
    pa.setBrush(QColor(*color)); pa.setPen(Qt.NoPen)
    pa.drawEllipse(QRect(5 + 4 * i, 10, 50, 60))
    pa.end()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p)

src = os.path.join(tmp, 'Rana')
for att, n in (('quieto', 4), ('saltar', 5)):
    for i in range(n):
        png(os.path.join(src, att, '%02d.png' % (i + 1)), (60, 160, 60, 255), i)
json.dump({'fps': 12, 'inicial': 'quieto', 'actitudes': {'quieto': {}, 'saltar': {'papel': 'clic', 'repetir': False, 'luego': 'quieto'}}},
          open(os.path.join(src, 'anim.json'), 'w'))

_real_replace = os.replace
llamadas = {'n': 0, 'fallar': 0}
def abierto(p):
    p = os.path.realpath(p)
    for fd in os.listdir('/proc/self/fd'):
        try:
            if os.path.realpath(os.readlink('/proc/self/fd/' + fd)) == p:
                return True
        except OSError:
            pass
    return False
def replace_windows(a, b):
    llamadas['n'] += 1
    if abierto(a):
        raise PermissionError(32, 'El proceso no tiene acceso al archivo porque esta siendo utilizado por otro proceso', a)
    if llamadas['fallar'] > 0:
        llamadas['fallar'] -= 1
        raise PermissionError(32, 'ocupado un momento (antivirus)', a)
    return _real_replace(a, b)
os.replace = replace_windows

def crear(nombre):
    d = wa.AnimCreateDialog(mgr, None, None)
    ok(d.load_folder(src), 'la carpeta se lee')
    d.ed_file.setText(nombre)
    d._accept()
    return d

def tmps():
    return [f for f in os.listdir(wa.IMAGES_DIR) if f.endswith('.tmp')]

# 1) como en Windows: se guarda (antes, aqui salia el aviso WinError 32)
d = crear('rana_a')
ok(not avisos, 'sin aviso al guardar (antes: "No se pudo guardar la animacion: [WinError 32]...") %s' % avisos)
ok(d.result_path and os.path.exists(d.result_path) and not tmps(), 'la hoja esta guardada y no queda ningun .tmp: %s' % os.path.basename(d.result_path or ''))
meta = wa.anim_meta_of_file(d.result_path)
ok(meta and [a['name'] for a in meta['att']] == ['quieto', 'saltar'], 'y se lee bien (sus actitudes)')
wid = mgr.anim_dialog_done(None, d)
settle(10)
ok(wid in mgr.widgets and mgr.widgets[wid]._l2_anim is not None, 'el widget sale, animado')

# 2) ocupado un momento (un antivirus): se reintenta y se guarda
llamadas['fallar'] = 3
d = crear('rana_b')
ok(not avisos and os.path.exists(d.result_path) and not tmps(), 'si el archivo esta ocupado un momento, se reintenta y se guarda')

# 3) ocupado del todo: avisa y no deja el .tmp
llamadas['fallar'] = 1000
d = crear('rana_c')
ok(len(avisos) == 1 and 'No se pudo guardar' in avisos[0][1] and not d.result_path, 'si no se puede, avisa como siempre: %s' % (avisos[-1][1][:80] if avisos else ''))
ok(not tmps(), 'y no deja el .tmp en la carpeta de imagenes')
os.replace = _real_replace
print('FIN OK')
