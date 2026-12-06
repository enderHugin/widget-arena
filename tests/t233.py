# t233.py
# [PACK233] Personajes animados: "no_cortar" (lo que se esta haciendo termina: el clic espera, y mirar/encima/pasear tambien) y "al_salir"
# (al irse el raton despues de 'encima', una actitud para despedirse). Sin esas opciones, todo igual que antes.
import sys, os, tempfile, json, zipfile, time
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
tmp = tempfile.mkdtemp(prefix='t233_')

def png(p, color, i, w=90, h=80):
    im = QImage(w, h, QImage.Format_ARGB32)
    im.fill(Qt.transparent)
    pa = QPainter(im)
    pa.setBrush(QColor(*color)); pa.setPen(Qt.NoPen)
    pa.drawEllipse(QRect(5 + 4 * i, 10, 50, 60))
    pa.end()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p)

def carpeta(nombre, cfg):
    src = os.path.join(tmp, nombre)
    for att, n, col in (('quieto', 4, (60, 160, 60, 255)), ('saltar', 6, (160, 60, 60, 255)), ('saludar', 3, (60, 60, 160, 255)),
                        ('saludando', 4, (60, 120, 160, 255)), ('despedir', 3, (120, 60, 160, 255)), ('alegria', 5, (160, 160, 60, 255))):
        for i in range(n):
            png(os.path.join(src, att, '%02d.png' % (i + 1)), col, i)
    json.dump(cfg, open(os.path.join(src, 'anim.json'), 'w'))
    z = os.path.join(tmp, nombre + '.zip')
    with zipfile.ZipFile(z, 'w') as zf:
        for r, _ds, fs in os.walk(src):
            for f in fs:
                zf.write(os.path.join(r, f), os.path.relpath(os.path.join(r, f), src).replace(os.sep, '/'))
    return z

ACT = {'quieto': {}, 'saltar': {'papel': 'clic', 'repetir': False, 'luego': 'quieto'},
       'saludar': {'papel': 'encima', 'repetir': False, 'luego': 'saludando'}, 'saludando': {},
       'despedir': {'repetir': False, 'luego': 'quieto'}, 'alegria': {'papel': 'doble', 'repetir': False, 'luego': 'quieto'}}
Z_NUEVA = carpeta('Rana', {'fps': 12, 'inicial': 'quieto', 'actitudes': ACT, 'al_salir': 'despedir',
                           'no_cortar': ['saltar', 'saludar', 'despedir', 'no_existe']})
Z_VIEJA = carpeta('Sapo', {'fps': 12, 'inicial': 'quieto', 'actitudes': ACT})

_exec = wa.AnimCreateDialog.exec
wa.AnimCreateDialog.exec = lambda self: (self._accept(), self.result())[1]
def cargar(z):
    antes = set(mgr.widgets)
    r = mgr.load_anything(z)
    settle(10)
    nv = [w for w in mgr.widgets if w not in antes]
    ok(r == 'anim' and len(nv) == 1, 'sale el widget de %s' % os.path.basename(z))
    return mgr.widgets[nv[0]]
w = cargar(Z_NUEVA)
meta = w._l2_anim
ok(meta.get('exit') == 'despedir' and meta.get('nocut') == ['saltar', 'saludar', 'despedir'],
   'el anim.json llega al widget: al salir "despedir"; no se cortan saltar, saludar y despedir (la que no existe, fuera): %s %s'
   % (meta.get('exit'), meta.get('nocut')))
real = w._l2_anim_real if hasattr(w, '_l2_anim_real') else None
f_meta = None
for k in ('_l2_anim_path', '_l2_anim_file'):
    p = getattr(w, k, None)
    if isinstance(p, str) and os.path.exists(p):
        f_meta = wa.anim_meta_of_file(p)
if f_meta is not None:
    ok(f_meta.get('exit') == 'despedir' and f_meta.get('nocut') == ['saltar', 'saludar', 'despedir'], 'y se guarda en la hoja (al leerla otra vez, igual)')
w.show()
settle(5)
pet = w._pet
ok(pet is not None, 'el widget tiene su comportamiento')
pet.t.stop()                                    # el sondeo lo hacemos a mano
over = {'v': False}
pet._cursor_over = lambda cur: over['v']
def poll():
    pet._poll()
    app.processEvents()
def en(att, idx):
    w._l2_anim_att, w._l2_anim_idx = att, idx

# 1) clic: salta; otro clic a medio salto no lo corta: espera, y al terminar salta otra vez
ok(pet.clicked('clic') and w._l2_anim_att == 'saltar' and w._l2_anim_idx == 0, 'clic: salta')
en('saltar', 2)
ok(pet.clicked('clic') and w._l2_anim_att == 'saltar' and w._l2_anim_idx == 2 and pet.pending == 'clic',
   'otro clic a medio salto: no lo corta (sigue en el fotograma 3) y queda apuntado')
pet.react_until = 0.0
poll()
ok(w._l2_anim_att == 'saltar' and w._l2_anim_idx == 2, 'mientras no termina, nada (ni vuelve a quieto)')
en('saltar', 5)
poll()
ok(w._l2_anim_att == 'saltar' and w._l2_anim_idx <= 1 and pet.pending is None and pet.state == 'click',
   'al llegar al ultimo fotograma: salta otra vez (el clic que esperaba) [%s %s %s %s]' % (w._l2_anim_att, w._l2_anim_idx, pet.pending, pet.state))
# doble clic justo despues de un clic: es el mismo gesto, cambia ya (se rie)
pet._click_role, pet._click_at = 'clic', time.monotonic()
en('saltar', 1)
ok(pet.double_clicked() and w._l2_anim_att == 'alegria' and w._l2_anim_idx == 0, 'doble clic justo despues del clic: se rie ya')
# un doble clic mas tarde, a medio salto: espera
pet.clicked('clic'); pet._click_at = time.monotonic() - 2.0
en('saltar', 3)
ok(pet.double_clicked() and w._l2_anim_att == 'saltar' and pet.pending == 'doble', 'doble clic a medio salto (mas tarde): espera')
en('saltar', 5); poll()
ok(w._l2_anim_att == 'alegria', 'y al acabar el salto, se rie')
en('alegria', 4); pet.react_until = 0.0; poll()
ok(pet.state == 'idle' and w._l2_anim_att == 'quieto', 'luego, a lo suyo (quieto)')

# 2) con el raton encima: saluda; si se va a medio saludo, termina el saludo y luego se despide
over['v'] = True
poll()
ok(pet.state == 'hover' and w._l2_anim_att == 'saludar' and w._l2_anim_idx == 0, 'raton encima: saludar')
en('saludar', 1)
over['v'] = False
poll()
ok(w._l2_anim_att == 'saludar' and w._l2_anim_idx == 1 and pet.state == 'hover', 'el raton se va a medio saludo: el saludo sigue')
en('saludando', 2)                              # (el saludo ha terminado y ha pasado a saludando, que se repite y se puede cortar)
poll()
ok(pet.state == 'click' and w._l2_anim_att == 'despedir' and w._l2_anim_idx == 0, 'ya saludado y el raton fuera: se despide')
over['v'] = True
en('despedir', 1)
poll()
ok(w._l2_anim_att == 'despedir' and w._l2_anim_idx == 1, 'si vuelve el raton mientras se despide, termina de despedirse')
en('despedir', 2); pet.react_until = 0.0
poll()
ok(pet.state == 'hover' and w._l2_anim_att == 'saludar', 'al terminar de despedirse, con el raton encima otra vez: saluda otra vez')
over['v'] = False
en('saludando', 3)                              # en el ultimo de la vuelta: se puede cortar
poll()
ok(w._l2_anim_att == 'despedir', 'el raton se va mientras agita la mano (saludando): se despide')
en('despedir', 2); pet.react_until = 0.0; poll()

# 3) una que no se corta y que se repite: espera al final de la vuelta (aqui, saludando)
meta['nocut'] = ['saludando']
pet.state = 'hover'; en('saludando', 1)
ok(pet._holding(), 'una que se repite y no se corta: a media vuelta, espera')
en('saludando', 3)
ok(not pet._holding(), 'en el ultimo fotograma de la vuelta, ya no')
meta['nocut'] = ['saltar', 'saludar', 'despedir']
pet.to_idle()

# 4) sin las opciones nuevas: como antes (el clic corta lo que haya; al irse el raton, a lo suyo de golpe)
w2 = cargar(Z_VIEJA)
w2.show(); settle(5)
p2 = w2._pet
p2.t.stop()
o2 = {'v': False}
p2._cursor_over = lambda cur: o2['v']
ok(not w2._l2_anim.get('exit') and not w2._l2_anim.get('nocut'), 'sin "al_salir" ni "no_cortar" en el anim.json, no hay')
p2.clicked('clic')
w2._l2_anim_att, w2._l2_anim_idx = 'saltar', 3
p2.clicked('clic')
ok(w2._l2_anim_att == 'saltar' and w2._l2_anim_idx == 0 and p2.pending is None, 'el clic a medio salto empieza el salto otra vez, como antes')
p2.react_until = 0.0
o2['v'] = True; p2._poll(); app.processEvents()
ok(p2.state == 'hover' and w2._l2_anim_att == 'saludar', 'encima: saludar')
w2._l2_anim_idx = 1
o2['v'] = False; p2._poll(); app.processEvents()
ok(p2.state == 'idle' and w2._l2_anim_att == 'quieto', 'el raton se va: a lo suyo, como antes')
wa.AnimCreateDialog.exec = _exec
ok(not avisos, 'sin avisos')
print('FIN OK')
