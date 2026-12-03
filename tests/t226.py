# t226.py
# [PACK226] Canjear codigo: baja el widget de la tienda (catalogo en la web), lo abre y lo pone en el escritorio; --canjear al arrancar
import sys, os, tempfile, shutil, json, time, hashlib
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtWidgets import QMessageBox, QDialog
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle(); mgr._osd = lambda *a, **k: None
tmp = tempfile.mkdtemp()

# ---- leer el codigo
c = wa.tienda_codigo_nuevo()
ok(wa.tienda_partir('tim-' + c.lower()) == ('tim', c, ''), 'TIM-... -> producto tim y su codigo')
ok(wa.tienda_partir(c)[2] == 'sin_prefijo' and wa.tienda_partir('')[2] == 'vacio' and wa.tienda_partir('TIM-12')[2] == 'largo', 'sin prefijo, vacio o corto: lo dice')
ok(wa.wa_canjear_args(['x', '--canjear', 'TIM-1']) == ['TIM-1'] and wa.wa_canjear_args(['x', '--canjear=TIM-2', 'a.wawidget']) == ['TIM-2'], '--canjear CODIGO y --canjear=CODIGO')
_old = sys.argv
sys.argv = ['wa', '--canjear', 'TIM-1', '--algo', '--canjear=TIM-2']
ok(wa._restart_args() == ['--algo'], 'al reiniciar no se vuelve a canjear')
sys.argv = _old
ok('valivan.shop' not in wa.TIENDA_URL, 'la tienda de widgets ya no es valivan.shop')

# ---- una tienda falsa: catalogo + archivo firmado con una clave de prueba
seed = os.urandom(32)
wa.TIENDA_CLAVES['prueba'] = wa.ed25519_publica(seed).hex()
w0 = mgr.add_new_widget(); settle(5)
plain_p = os.path.join(tmp, 'normal.wawidget')
wa.wa_export_template(plain_p, mgr._sample_td(mgr.global_state[w0]['template_data']), 'widget', wa.WA_FILTER['widget'])
mgr.remove_widget(w0); settle(3)
lote1 = [wa.tienda_codigo_nuevo() for _ in range(4)]
info = {'producto': 'prueba', 'nombre': 'Prueba', 'autor': 'Valivan', 'url': 'https://valivan.shop/x'}
WEB = {}
def publicar(codes):
    blob = wa.tienda_empaquetar(open(plain_p, 'rb').read(), info, codes, seed, 'prueba')
    WEB['https://web/prueba.wawidget'] = blob
    WEB['cat'] = json.dumps({'v': 1, 'productos': {'prueba': {'nombre': 'Prueba', 'url': 'https://web/prueba.wawidget',
                                                               'sha256': hashlib.sha256(blob).hexdigest()}}}).encode()
publicar(lote1)
RED = {'on': True, 'n': 0}
def fake_get(url, limit):
    RED['n'] += 1
    if not RED['on']:
        raise OSError('sin red')
    if url.startswith(wa.TIENDA_CATALOGO_URL):
        return WEB['cat']
    if url in WEB:
        return WEB[url]
    raise OSError('404 ' + url)
wa._tienda_get = fake_get
if os.path.exists(wa.TIENDA_COMPRAS):
    os.remove(wa.TIENDA_COMPRAS)

def run_exec(self):
    self.show()
    t0 = time.time()
    while time.time() - t0 < 15:
        app.processEvents(); QTest.qWait(20)
        if self.resultado is not None or (self.result() == QDialog.Rejected and not self.isVisible() and t0 + 1 < time.time()):
            break
    self.hide()
    return QDialog.Accepted if self.resultado is not None else QDialog.Rejected
wa.TiendaCanjearDialog.exec = run_exec

n0 = len(mgr.global_state)
r = mgr.tienda_canjear(wa.tienda_codigo_bonito('prueba', lote1[0]), auto=True); settle(10)
ids = [k for k, v in mgr.global_state.items() if isinstance(v, dict) and (wa.tienda_de(v.get('template_data')) or {}).get('producto') == 'prueba']
ok(r and len(ids) == 1, 'con el codigo, el widget se baja y aparece en el escritorio')
ok(wa.tienda_compras().get('prueba', {}).get('codigo') == lote1[0], 'el codigo queda en Mis compras')
ok(os.path.exists(os.path.join(wa.TIENDA_DIR, 'prueba.wawidget')), 'el archivo queda guardado (para la proxima vez)')
r2 = mgr.tienda_canjear(wa.tienda_codigo_bonito('prueba', lote1[1]), auto=True); settle(5)
ids2 = [k for k, v in mgr.global_state.items() if isinstance(v, dict) and (wa.tienda_de(v.get('template_data')) or {}).get('producto') == 'prueba']
ok(len(ids2) == 1 and r2 == ids[0], 'si ya estaba en el escritorio no se pone otro')

# ---- errores en la ventana
def try_code(text):
    d = wa.TiendaCanjearDialog(text)
    d.show(); d._go()
    t0 = time.time()
    while (d._hilo is not None) and time.time() - t0 < 10:
        app.processEvents(); QTest.qWait(20)
    settle(3)
    m, res = d.msg.text(), d.resultado
    d.hide(); d.deleteLater()
    return m, res
m, res = try_code(wa.tienda_codigo_bonito('zzz', wa.tienda_codigo_nuevo()))
ok(res is None and 'ning' in m, 'un prefijo que no es de ningun widget: lo dice')
m, res = try_code(wa.tienda_codigo_bonito('prueba', wa.tienda_codigo_nuevo()))
ok(res is None and 'no es v' in m, 'un codigo bien escrito pero que no es de la lista: lo dice')
m, res = try_code('prueba-12')
ok(res is None and 'Faltan o sobran' in m, 'un codigo a medias: lo dice sin descargar nada')
RED['on'] = False
m, res = try_code(wa.tienda_codigo_bonito('prueba', lote1[2]))
ok(res is not None, 'sin conexion, con el archivo ya bajado: funciona')
shutil.rmtree(wa.TIENDA_DIR, ignore_errors=True)
m, res = try_code(wa.tienda_codigo_bonito('prueba', lote1[2]))
ok(res is None and 'conexi' in m, 'sin conexion y sin archivo: pide revisar la conexion')
RED['on'] = True

# ---- un lote nuevo de codigos: el archivo publicado cambia y se baja otra vez
lote2 = [wa.tienda_codigo_nuevo() for _ in range(2)]
m, res = try_code(wa.tienda_codigo_bonito('prueba', lote1[3]))
publicar(lote1 + lote2)
m, res = try_code(wa.tienda_codigo_bonito('prueba', lote2[0]))
ok(res is not None and wa.tienda_abrir(*wa.tienda_leer(res[0], wa.TIENDA_CLAVES), lote2[0]) is not None, 'un codigo de un lote nuevo funciona (baja el archivo nuevo)')

# ---- otro arranque le pasa el codigo al programa abierto
got = []
mgr.tienda_canjear = lambda c='', auto=False: got.append((c, auto))
class FakeSock:
    def __init__(self, data): self._data = data; self._buf = b''
    def readAll(self): d, self._data = self._data, b''; return d
    def write(self, b): pass
    def flush(self): pass
mgr._instance_read(FakeSock((json.dumps({'open': [], 'canjear': ['TIM-AAAA']}) + "\n").encode()))
settle(30)
ok(got == [('TIM-AAAA', True)], 'el programa abierto recibe el codigo y lo canjea')

# ---- menus
def texts(menu, out):
    for a in menu.actions():
        out.append(a.text())
        if a.menu():
            texts(a.menu(), out)
    return out
mgr.build_tray_menu(); settle(2)
tt = texts(mgr.tray_icon.contextMenu(), [])
ok(any('Canjear un c' in t for t in tt), 'bandeja: Canjear un codigo... ([PACK227] dentro de la Tienda)')
mgr.set_ui_mode('usuario'); settle(3)
ok(any('Canjear un c' in t for t in texts(mgr.tray_icon.contextMenu(), [])), 'tambien en el modo usuario')
mgr.set_ui_mode('creativo'); settle(3)
shutil.rmtree(tmp, ignore_errors=True)
print('FIN OK')
