# t232.py
# [PACK232] "Cargar un archivo" (y abrir desde el sistema) entiende una animacion comprimida: un .zip con la carpeta de los fotogramas, se llame
# .zip o .wawidget, abre la ventana de widget animado con ella cargada y, al aceptar, el widget sale. Lo que no reconoce lo dice con palabras.
import sys, os, tempfile, json, shutil, zipfile, copy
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
osd = []
mgr._osd = lambda t, *a, **k: osd.append(t)
avisos = []
QMessageBox.warning = staticmethod(lambda parent, title, text, *a, **k: avisos.append((title, text)) or QMessageBox.Ok)
tmp = tempfile.mkdtemp(prefix='t232_')

# las carpetas descomprimidas: que se borren
temps = []
_mk = tempfile.mkdtemp
def mk(*a, **k):
    d = _mk(*a, **k)
    if k.get('prefix') == 'wa_anim_':
        temps.append(d)
    return d
tempfile.mkdtemp = mk

def png(p, color, i, w=120, h=100):
    im = QImage(w, h, QImage.Format_ARGB32)
    im.fill(Qt.transparent)
    pa = QPainter(im)
    pa.setBrush(QColor(*color)); pa.setPen(Qt.NoPen)
    pa.drawEllipse(QRect(10 + 5 * i, 20, 60, 70))
    pa.end()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p)

# la carpeta de una animacion: quieto (3), mirar (5) y saludar (4), con su anim.json (como la de Leopoldo)
SRC = os.path.join(tmp, 'Rana')
for att, n, col in (('quieto', 3, (60, 160, 60, 255)), ('mirar', 5, (60, 60, 160, 255)), ('saludar', 4, (160, 60, 60, 255))):
    for i in range(n):
        png(os.path.join(SRC, att, '%02d.png' % (i + 1)), col, i)
json.dump({'fps': 12, 'inicial': 'quieto', 'escala': 0.5, 'mirar_centro': [0.5, 0.25],
           'actitudes': {'mirar': {'papel': 'mirar'}, 'saludar': {'fps': 14, 'papel': 'encima'}}}, open(os.path.join(SRC, 'anim.json'), 'w'))

def hacer_zip(dest, base=None, extra=(), sin=()):
    """La carpeta SRC en un zip: en la raiz (base=None) o dentro de la carpeta base."""
    with zipfile.ZipFile(dest, 'w') as z:
        for r, _ds, fs in os.walk(SRC):
            for f in fs:
                rel = os.path.relpath(os.path.join(r, f), SRC).replace(os.sep, '/')
                if any(rel.startswith(s) for s in sin):
                    continue
                z.write(os.path.join(r, f), (base + '/' + rel) if base else rel)
        for n, data in extra:
            z.writestr(n, data)
    return dest

# 1) donde esta la animacion dentro del zip
Z1 = hacer_zip(os.path.join(tmp, 'Rana.wawidget'))                           # lo que paso: la carpeta comprimida y llamada .wawidget
Z2 = hacer_zip(os.path.join(tmp, 'Rana (fotogramas).zip'), base='Rana', extra=[('__MACOSX/Rana/._anim.json', b'x'), ('Rana/.DS_Store', b'x')])
Z3 = hacer_zip(os.path.join(tmp, 'sin_json.zip'), base='Bicho', sin=('anim.json',))
Z4 = os.path.join(tmp, 'una.zip')
with zipfile.ZipFile(Z4, 'w') as z:
    for i in range(3):
        z.write(os.path.join(SRC, 'quieto', '%02d.png' % (i + 1)), 'Pez/quieto/%02d.png' % (i + 1))
ok(wa.anim_zip_root(Z1) == '', 'la carpeta comprimida tal cual (llamada .wawidget): la animacion esta en la raiz')
ok(wa.anim_zip_root(Z2) == 'Rana', 'comprimida con su carpeta (y basura de Mac): la animacion esta en "Rana"')
ok(wa.anim_zip_root(Z3) == 'Bicho', 'sin anim.json, solo imagenes en subcarpetas: tambien')
ok(wa.anim_zip_root(Z4) == 'Pez', 'una sola actitud en su subcarpeta: la carpeta de arriba (la actitud conserva su nombre)')
# lo que no es una animacion
NO = os.path.join(tmp, 'no')
os.makedirs(NO)
def zz(name, items):
    p = os.path.join(NO, name)
    with zipfile.ZipFile(p, 'w') as z:
        for n, data in items:
            z.writestr(n, data)
    return p
uno = open(os.path.join(SRC, 'quieto', '01.png'), 'rb').read()
ok(wa.anim_zip_root(zz('copia.zip', [('data/widget_set.json', b'{}'), ('images/a.png', uno)])) is None, 'una copia de seguridad no es una animacion')
ok(wa.anim_zip_root(zz('pack.zip', [('pack.json', b'{}'), ('a/01.png', uno)])) is None, 'un pack no es una animacion')
ok(wa.anim_zip_root(zz('raro.zip', [('a/01.png', uno), ('notas.txt', b'hola')])) is None, 'imagenes con otras cosas y sin anim.json: no se sabe lo que es')
ok(wa.anim_zip_root(zz('malo.zip', [('../fuera/01.png', uno), ('anim.json', b'{}')])) is None, 'rutas que salen de la carpeta: no')
ok(wa.anim_zip_root(zz('hondo.zip', [('a/b/c/01.png', uno), ('anim.json', b'{}')])) is None, 'imagenes demasiado abajo (no son de ninguna actitud): no')
ok(wa.anim_zip_root(os.path.join(SRC, 'anim.json')) is None, 'un archivo que no es zip: no')

# 2) sacarla: solo imagenes y anim.json, y nada fuera de la carpeta
ex = wa.anim_zip_extract(Z2, 'Rana', os.path.join(tmp, 'sacada'))
got = sorted(os.path.relpath(os.path.join(r, f), ex).replace(os.sep, '/') for r, _d, fs in os.walk(ex) for f in fs)
ok(len(got) == 13 and 'anim.json' in got and 'mirar/05.png' in got and not any('DS_Store' in g or 'MACOSX' in g for g in got),
   'descomprimida: 12 fotogramas y el anim.json, sin basura (%d)' % len(got))
old = wa.ANIM_ZIP_FILES
wa.ANIM_ZIP_FILES = 5
try:
    wa.anim_zip_extract(Z1, '', os.path.join(tmp, 'grande'))
    ok(False, 'demasiados archivos')
except ValueError as e:
    ok('demasiado grande' in str(e), 'una animacion demasiado grande se corta con un aviso')
wa.ANIM_ZIP_FILES = old

# 3) Cargar un archivo con la que paso (Rana.wawidget): ventana de widget animado ya cargada; aceptar -> el widget sale
vistos = []
_exec = wa.AnimCreateDialog.exec
def acepta(self):
    vistos.append({'atts': [(a['name'], len(a.get('frames') or []), a.get('role')) for a in self.atts], 'file': self.ed_file.text(),
                   'scale': self.sp_scale.value(), 'default': self.default['name'] if self.default else None})
    self._accept()
    return self.result()
wa.AnimCreateDialog.exec = acepta
antes = set(mgr.widgets)
r = mgr.load_anything(Z1)
settle(10)
nuevos = [w for w in mgr.widgets if w not in antes]
ok(r == 'anim' and len(nuevos) == 1, 'Cargar un archivo con la animacion comprimida (.wawidget): sale un widget (%s)' % r)
v = vistos[-1]
ok(sorted(v['atts']) == [('mirar', 5, 'mirar'), ('quieto', 3, None), ('saludar', 4, 'encima')],
   'la ventana sale con sus tres actitudes y sus papeles: %s' % v['atts'])
ok(v['file'] == 'Rana' and v['scale'] == 50 and v['default'] == 'quieto', 'con el nombre del archivo, su escala y su actitud inicial')
w = mgr.widgets[nuevos[0]]
meta = w._l2_anim
ok(sorted(a['name'] for a in meta['att']) == ['mirar', 'quieto', 'saludar'] and meta.get('look') == [0.5, 0.25] and meta.get('scale') == 0.5,
   'el widget: sus actitudes, desde donde mira y su escala')
ok(temps and not any(os.path.exists(t) for t in temps), 'la carpeta descomprimida se borra al terminar')
ok(not avisos, 'sin avisos')

# 4) abierto desde el sistema (doble clic), con su carpeta dentro y llamado .zip: igual
antes = set(mgr.widgets)
r = mgr.open_from_shell(Z2)
settle(10)
ok(r == 'anim' and len([w for w in mgr.widgets if w not in antes]) == 1 and vistos[-1]['file'] == 'Rana',
   'abierto con doble clic (.zip con su carpeta): igual, con el nombre de la carpeta')

# 5) cancelar: no sale nada, y se borra igual
wa.AnimCreateDialog.exec = lambda self: 0
antes = set(mgr.widgets)
n_t = len(temps)
r = mgr.load_anything(Z3)
settle(5)
ok(r is None and set(mgr.widgets) == antes and len(temps) == n_t + 1 and not os.path.exists(temps[-1]),
   'cancelar: no se crea nada y la carpeta descomprimida se borra')
wa.AnimCreateDialog.exec = _exec

# 6) lo que no reconoce: dicho con palabras normales (antes: "'utf-8' codec can't decode byte 0x94...")
basura = os.path.join(NO, 'Cosa.wawidget')
open(basura, 'wb').write(bytes([0x50, 0x4b, 0x94, 0xff, 0x00]) * 50)
del avisos[:]
ok(mgr.load_anything(basura) is None and avisos and 'codec' not in avisos[-1][1] and 'No reconozco' in avisos[-1][1]
   and 'Cosa.wawidget' in avisos[-1][1], 'un .wawidget que no es de Widget Arena: "No reconozco..." (%s)' % avisos[-1][1][:60])
zraro = zz('Otra cosa.wawidget', [('leeme.txt', b'hola')])
del avisos[:]
ok(mgr.load_anything(zraro) is None and 'comprimido' in avisos[-1][1] and 'no lo ha guardado Widget Arena' in avisos[-1][1],
   'un comprimido con otra cosa dentro: lo dice, y que no lo ha guardado Widget Arena aunque se llame .wawidget')
jmalo = os.path.join(NO, 'roto.json')
open(jmalo, 'w').write('{"a": ')
del avisos[:]
ok(mgr.load_anything(jmalo) is None and 'no es un JSON v' in avisos[-1][1], 'un .json roto: "no es un JSON valido"')

# 7) lo de siempre sigue igual: un .wawidget de verdad es un widget (va a Mis widgets) y una copia .zip abre la ventana de copias
td = copy.deepcopy(mgr.global_state[nuevos[0]]['template_data'])
real = os.path.join(tmp, 'de_verdad.wawidget')
wa.wa_export_template(real, mgr._sample_td(td), 'widget', wa.WA_FILTER['widget'])
ok(wa.anim_zip_root(real) is None, 'un .wawidget guardado por Widget Arena no se toma por una animacion')
mgr.show_template_chooser = lambda *a, **k: None
ok(mgr.load_anything(real) == 'template', 'y se carga como widget, como siempre')
abiertas = []
class FakeBackup:
    def __init__(self, *a): pass
    def add_backup(self, p): abiertas.append(p)
    def exec(self): return 0
wa.BackupRestoreDialog = FakeBackup
cz = zz('copia.zip', [('data/widget_set.json', b'{}')])
ok(mgr.load_anything(cz) == 'copia' and abiertas == [cz], 'una copia de seguridad .zip abre la ventana de copias, como siempre')

print('FIN OK')
