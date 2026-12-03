# t225.py
# [PACK225] widgets de la tienda: firma, codigo de compra, contenido cifrado; no se exportan ni viajan en sets ni packs; menu de la tienda
import sys, os, tempfile, shutil, json, zipfile
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtWidgets import QMessageBox, QFileDialog, QDialog
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle(); mgr._osd = lambda *a, **k: None
tmp = tempfile.mkdtemp()

# ---- Ed25519 (RFC 8032, prueba 2) y codigos
sk = bytes.fromhex('4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb')
ok(wa.ed25519_publica(sk).hex() == '3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c', 'Ed25519: clave publica de RFC 8032')
sig = wa.ed25519_firmar(sk, b'\x72')
ok(sig.hex().startswith('92a009a9f0d4cab8720e820b5f642540') and wa.ed25519_verificar(wa.ed25519_publica(sk), b'\x72', sig), 'Ed25519: firma y comprobacion de RFC 8032')
ok(not wa.ed25519_verificar(wa.ed25519_publica(sk), b'\x73', sig), 'una firma no vale para otro mensaje')
c = wa.tienda_codigo_nuevo()
pretty = wa.tienda_codigo_bonito('tim', c)
ok(wa.tienda_forma(pretty, 'tim') == (c, '') and wa.tienda_forma(pretty.lower().replace('-', ' '), 'tim') == (c, ''), 'el codigo se acepta con o sin prefijo, guiones, minusculas')
ok(wa.tienda_forma(c.replace('0', 'O'))[0] in (c, None) and wa.tienda_forma(c[:-2])[1] == 'largo', 'si falta algo lo dice')
bad = c[:3] + ('A' if c[3] != 'A' else 'B') + c[4:]
ok(wa.tienda_forma(bad)[1] in ('control', ''), 'una letra cambiada casi siempre se detecta (control)')
ok(wa.tienda_forma('TIM-UUUU')[1] in ('largo',) and wa.tienda_forma('U' * 16)[1] == 'letra:U', 'una U no puede ir')

# ---- un widget normal y su version de la tienda (clave de prueba)
seed = os.urandom(32)
wa.TIENDA_CLAVES['prueba'] = wa.ed25519_publica(seed).hex()
w0 = mgr.add_new_widget(); settle(5)
td0 = mgr._sample_td(mgr.global_state[w0]['template_data'])
plain_p = os.path.join(tmp, 'normal.wawidget')
wa.wa_export_template(plain_p, td0, 'widget', wa.WA_FILTER['widget'])
mgr.remove_widget(w0); settle(3)
codes = [wa.tienda_codigo_nuevo() for _ in range(5)]
blob = wa.tienda_empaquetar(open(plain_p, 'rb').read(), {'producto': 'prueba', 'nombre': 'Prueba', 'autor': 'Valivan', 'url': 'https://valivan.shop/x',
                                                         'licencia': 'Todos los derechos reservados'}, codes, seed, 'prueba', {'layer1': {'type': 'text'}})
store = os.path.join(tmp, 'prueba.wawidget')
open(store, 'wb').write(blob)
ok(wa.tienda_es(store) and wa.wa_file_kind(store) == 'widget', 'se reconoce como widget (y de la tienda)')
with zipfile.ZipFile(store) as z:
    names = z.namelist()
    raw_all = b''.join(z.read(n) for n in names)
ok(set(names) == {'wa.json', 'data.json', 'tienda.json', 'tienda.sig', 'contenido.bin'}, 'contiene descripcion firmada, firma, contenido y aviso')
ok(not any(c.encode() in raw_all for c in codes), 'los codigos no van dentro (solo su huella)')
_cb = zipfile.ZipFile(store).read('contenido.bin')
ok(_cb[:2] != b'PK' and open(plain_p, 'rb').read()[30:200] not in _cb, 'el contenido va cifrado (no es el .wawidget de dentro)')
man, enc = wa.tienda_leer(store, wa.TIENDA_CLAVES)
ok(man['producto'] == 'prueba' and len(man['codigos']) == 5, 'firma buena: se lee la descripcion')
ok(wa.tienda_abrir(man, enc, codes[2]) == open(plain_p, 'rb').read(), 'un codigo bueno abre exactamente el widget de dentro')
ok(wa.tienda_abrir(man, enc, wa.tienda_codigo_nuevo()) is None, 'uno que no es de la lista no')

def rewrite(src, dst, name, fn):
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, 'w') as zo:
        for n in zi.namelist():
            b = zi.read(n)
            zo.writestr(n, fn(b) if n == name else b)
t1 = os.path.join(tmp, 't1.wawidget'); rewrite(store, t1, 'contenido.bin', lambda b: b[:-1] + bytes([b[-1] ^ 1]))
t2 = os.path.join(tmp, 't2.wawidget')
def add_code(b):
    m = json.loads(b.decode()); m['codigos'].append(['00' * 16, '00' * 32]); return json.dumps(m, ensure_ascii=False, indent=1).encode()
rewrite(store, t2, 'tienda.json', add_code)
t3 = os.path.join(tmp, 't3.wawidget'); rewrite(store, t3, 'tienda.json', lambda b: b.replace(b'"prueba"', b'"otra"', 1))
for p_, why in ((t1, 'contenido cambiado'), (t2, 'un codigo anadido a la lista'), (t3, 'otra clave')):
    try:
        wa.tienda_leer(p_, wa.TIENDA_CLAVES); r = False
    except wa.TiendaError as e:
        r = True
    ok(r, 'se rechaza un archivo manipulado: %s' % why)

# ---- abrirlo en el programa: pide el codigo una vez
if os.path.exists(wa.TIENDA_COMPRAS):
    os.remove(wa.TIENDA_COMPRAS)
seen = []
def fake_exec(self, text):
    seen.append(self)
    for t in text:
        self.ed.setText(t); self._try()
        if self.result() == QDialog.Accepted or self.plano:
            return QDialog.Accepted
        seen.append(self.msg.text())
    return QDialog.Rejected
orig_exec = wa.TiendaCodigoDialog.exec
wa.TiendaCodigoDialog.exec = lambda self: fake_exec(self, ['prueba-12', wa.tienda_codigo_bonito('prueba', wa.tienda_codigo_nuevo()), wa.tienda_codigo_bonito('prueba', codes[1]).lower()])
warns = []
QMessageBox.warning = staticmethod(lambda *a, **k: warns.append(a[2] if len(a) > 2 else '') or QMessageBox.Ok)
r = mgr.load_anything(store, place=True); settle(10)
ok(len(seen) == 3 and 'Faltan o sobran' in seen[1] and 'no es de' in seen[2], 'la ventana explica lo que falla (corto; de otro widget) y acepta el bueno')
ids = [k for k, v in mgr.global_state.items() if isinstance(v, dict) and wa.tienda_de(v.get('template_data'))]
ok(len(ids) == 1 and not warns, 'aparece el widget en el escritorio, marcado como de la tienda')
wid = ids[0]
ok(mgr.global_state[wid]['template_data']['tienda']['autor'] == 'Valivan', 'con su autor y su enlace')
comp = wa.tienda_compras()
ok(comp.get('prueba', {}).get('codigo') == codes[1], 'el codigo queda guardado en este equipo (Mis compras)')
wa.TiendaCodigoDialog.exec = lambda self: (_ for _ in ()).throw(AssertionError('no deberia pedir el codigo'))
k2, d2 = wa.wa_file_read(store)
ok(k2 == 'widget' and wa.tienda_de(d2), 'la segunda vez no lo pide')

# cerrar la ventana sin codigo: ni error ni widget
os.remove(wa.TIENDA_COMPRAS)
wa.TiendaCodigoDialog.exec = lambda self: QDialog.Rejected
n_before = len(mgr.global_state)
r = mgr.load_anything(store, place=True); settle(5)
ok(r is None and not warns and len(mgr.global_state) == n_before, 'si se cierra la ventana del codigo no pasa nada (ni error)')
try:
    wa.wa_file_read(store); r = False
except wa.TiendaCancelado:
    r = True
ok(r, 'leerlo sin codigo no da el widget')
wa.TiendaCodigoDialog.exec = orig_exec

# ---- no se exporta
avisos = []
mgr.tienda_aviso = lambda parent, td: avisos.append(wa.tienda_de(td))
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (os.path.join(tmp, 'x.wawidget'), ''))
mgr._export_widget_template(wid)
ok(avisos and avisos[0]['producto'] == 'prueba' and not os.path.exists(os.path.join(tmp, 'x.wawidget')), 'exportar el widget: lo explica y no escribe nada')
try:
    wa.wa_export_template(os.path.join(tmp, 'y.wawidget'), mgr.global_state[wid]['template_data'], 'widget'); r = False
except ValueError:
    r = True
ok(r and not os.path.exists(os.path.join(tmp, 'y.wawidget')), 'ni por debajo (wa_export_template)')
w1 = mgr.add_new_widget(); settle(5)
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (os.path.join(tmp, 'todo.waset'), ''))
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.No)
mgr.export_state(); settle(3)
with zipfile.ZipFile(os.path.join(tmp, 'todo.waset')) as z:
    data = json.loads(z.read('data.json'))
ok(w1 in data and wid not in data, 'exportar todos los widgets: va el normal y no el de la tienda')
r = wa.pack_build(os.path.join(tmp, 'p.wapack'), {'name': 'x'}, [('a', mgr.global_state[wid]['template_data']), ('b', mgr.global_state[w1]['template_data'])],
                  [('s', {wid: mgr.global_state[wid], w1: mgr.global_state[w1]})])
ok(r['tienda'] == 2 and r['styles'] == 1, 'un pack no se lleva los de la tienda (ni sueltos ni en un set)')

# ---- menu del widget y de la bandeja
m = mgr.build_widget_context_menu(wid)
def texts(menu, out):
    for a in menu.actions():
        out.append(a.text())
        if a.menu():
            texts(a.menu(), out)
    return out
ok(any('Ver en la tienda' in t for t in texts(m, [])), 'el widget de la tienda tiene "Ver en la tienda..."')
ok(not any('Ver en la tienda' in t for t in texts(mgr.build_widget_context_menu(w1), [])), 'uno normal no')
mgr.build_tray_menu(); settle(2)
tt = texts(mgr.tray_icon.contextMenu(), [])
ok(any('Tienda de widgets' in t for t in tt) and any('Mis compras' in t for t in tt), 'bandeja: Tienda de widgets (la web y Mis compras)')
mgr.set_ui_mode('usuario'); settle(3)
tt = texts(mgr.tray_icon.contextMenu(), [])
ok(any('Tienda de widgets' in t for t in tt), 'tambien en el modo usuario')
mgr.set_ui_mode('creativo'); settle(3)
shown = []
QDialog.exec = lambda self: shown.append(self.windowTitle()) or 0
mgr.show_tienda_compras()
ok(shown == ['Mis compras'], 'Mis compras se abre')

# ---- el bloque comun funciona sin Qt (es el que usa tools/tienda.py)
src = open(D + '/widget_arena.py', encoding='utf-8').read()
blk = src[src.index('# ==== [TIENDA-NUCLEO] inicio'):src.index('# ==== [TIENDA-NUCLEO] fin')]
ns = {}
exec(blk, ns)
ok('QtCore' not in blk and ns['tienda_abrir'](*ns['tienda_leer'](store, {'prueba': wa.TIENDA_CLAVES['prueba']}), codes[0]) is not None, 'el nucleo es independiente de Qt')
shutil.rmtree(tmp, ignore_errors=True)
print('FIN OK')
