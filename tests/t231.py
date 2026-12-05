# t231.py
# [PACK231] La ventanita "Version nueva de un widget" mira todo antes de salir: nunca dos a la vez (ni con el vigilante ni buscando a mano),
# no repite lo ya contestado ni lo ya actualizado, espera si hay otra ventana o un menu abierto, y no pregunta por lo que no esta en ningun set.
import sys, os, tempfile, json, time, hashlib, shutil, copy
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtWidgets import QMessageBox, QDialog
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
osd = []
mgr._osd = lambda t, *a, **k: osd.append(t)
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QRect, Qt
tmp = tempfile.mkdtemp(prefix='t231_')

def hacer_anim(nombre, color, n, w=200, h=210):
    src = os.path.join(tmp, nombre)
    os.makedirs(src + '/quieto')
    for i in range(n):
        im = QImage(w, h, QImage.Format_ARGB32)
        im.fill(Qt.transparent)
        pa = QPainter(im)
        pa.setBrush(QColor(*color)); pa.setPen(Qt.NoPen)
        pa.drawEllipse(QRect(20 + i * 10, 40, 120, 150))
        pa.end()
        im.save(src + '/quieto/q_%d.png' % (i + 1))
    json.dump({'fps': 10, 'inicial': 'quieto'}, open(src + '/anim.json', 'w'))
    d = wa.AnimCreateDialog(mgr, None, None)
    assert d.load_folder(src)
    if hasattr(d, 'chk_pixel'):
        d.chk_pixel.setChecked(False)
    d.ed_file.setText(nombre)
    d._accept()
    wid = mgr.anim_dialog_done(None, d); settle(10)
    td = copy.deepcopy(mgr.global_state[wid]['template_data'])
    td['layer2']['geometry'].update(w=w // 2, h=h // 2)
    out = os.path.join(tmp, nombre + '.wawidget')
    wa.wa_export_template(out, mgr._sample_td(td), 'widget', wa.WA_FILTER['widget'])
    mgr.remove_widget(wid); settle(3)
    return out
TIM1 = hacer_anim('bicho1', (200, 40, 40, 255), 2)
TIM2 = hacer_anim('bicho2', (40, 40, 200, 255), 3)

seed = os.urandom(32)
wa.TIENDA_CLAVES['prueba'] = wa.ed25519_publica(seed).hex()
codes = [wa.tienda_codigo_nuevo() for _ in range(3)]
WEB = {}
def publicar(plain, version):
    info = {'producto': 'tim', 'nombre': 'Tim', 'autor': 'Valivan', 'url': 'https://x', 'version': version, 'unico': True}
    blob = wa.tienda_empaquetar(open(plain, 'rb').read(), info, codes, seed, 'prueba')
    WEB['https://web/tim.wawidget'] = blob
    it = {'nombre': 'Tim', 'url': 'https://web/tim.wawidget', 'sha256': hashlib.sha256(blob).hexdigest(), 'version': version}
    WEB['cat'] = json.dumps({'v': 1, 'productos': {'tim': it}}).encode()
def fake_get(url, limit):
    if url.startswith(wa.TIENDA_CATALOGO_URL):
        return WEB['cat']
    if url in WEB:
        return WEB[url]
    raise OSError('404 ' + url)
wa._tienda_get = fake_get
if os.path.exists(wa.TIENDA_COMPRAS):
    os.remove(wa.TIENDA_COMPRAS)
def run_exec(self):
    self.show(); t0 = time.time()
    while time.time() - t0 < 15:
        app.processEvents(); QTest.qWait(20)
        if self.resultado is not None:
            break
    self.hide()
    return QDialog.Accepted if self.resultado is not None else QDialog.Rejected
wa.TiendaCanjearDialog.exec = run_exec
publicar(TIM1, '1')
open(mgr._profile_path('Uno'), 'w').write(json.dumps({}))
mgr._load_profile('Uno'); settle(10)
r = mgr.tienda_canjear(wa.tienda_codigo_bonito('tim', codes[0]), auto=True); settle(20)
tims = lambda: [k for k, v in mgr.global_state.items() if isinstance(v, dict) and (wa.tienda_de(v.get('template_data')) or {}).get('producto') == 'tim']
ok(r and len(tims()) == 1 and wa.tienda_compras()['tim']['version'] == '1', 'Tim 1 canjeado')
os.environ.pop('WA_OFFLINE', None)

def esperar():
    t0 = time.time()
    while getattr(mgr, '_tienda_rev', None) is not None and time.time() - t0 < 30:
        app.processEvents(); QTest.qWait(30)
    settle(10)

# ---- la ventanita: mientras esta abierta, el vigilante vuelve a mirar (cada 10 minutos) y buscas a mano
asked = []
dentro = {'hacer': None}
def box_exec(self):
    asked.append(self.text())
    if dentro['hacer'] and len(asked) == 1:
        dentro['hacer']()
    for b in self.buttons():
        if b.text() == box_exec.answer:
            self._clicked = b
    return 0
box_exec.answer = 'Ahora no'
QMessageBox.exec = box_exec
QMessageBox.clickedButton = lambda self: getattr(self, '_clicked', None)
publicar(TIM2, '2')
def mientras():
    for manual in (False, False, True):
        mgr.tienda_revisar(manual=manual)
        esperar()
dentro['hacer'] = mientras
mgr.tienda_revisar()
esperar()
ok(len(asked) == 1, 'con una ventanita abierta, ni el vigilante ni buscar a mano ponen otra encima (%d)' % len(asked))
ok(wa.tienda_compras()['tim'].get('saltar') == '2', '"Ahora no" apuntado')
dentro['hacer'] = None

# ---- dos revisiones a la vez (la de antes aun sin contestar): la segunda ya no pregunta lo contestado
asked.clear()
mgr._tienda_rev = None
listos = []
cat = wa.tienda_catalogo()
path, man = wa.tienda_canjear_bajo('tim', wa.tienda_compras()['tim']['codigo'])
mgr._tienda_ofrecer_lista([('tim', cat['tim'], path, man)], False)
ok(not asked, 'ya contestada ("Ahora no"): el vigilante no la vuelve a sacar')
mgr._tienda_ofrecer_lista([('tim', cat['tim'], path, man)], True)
ok(len(asked) == 1, 'buscando a mano, si')
# ya actualizado (en otra ventanita): una ventanita que llega tarde no sale
asked.clear(); box_exec.answer = 'Actualizar'
mgr._tienda_ofrecer_lista([('tim', cat['tim'], path, man)], True)
ok(len(asked) == 1 and wa.tienda_compras()['tim']['version'] == '2' and wa.tienda_de(mgr.global_state[tims()[0]]['template_data'])['version'] == '2', 'actualizado a la 2')
mgr._tienda_ofrecer_lista([('tim', cat['tim'], path, man)], True)
ok(len(asked) == 1, 'ya en la 2: la ventanita que llega tarde no sale, ni buscando a mano')

# ---- otra ventana abierta (o un menu): espera y lo vuelve a intentar
publicar(TIM1, '3')
wa.TIENDA_REINTENTO_MS = 200
asked.clear(); box_exec.answer = 'Ahora no'
otra = QDialog(); otra.setModal(True); otra.show(); settle(5)
ok(QApplication.activeModalWidget() is otra and mgr._tienda_ocupado(), 'hay otra ventana abierta')
mgr.tienda_revisar(); esperar()
t0 = time.time()
while time.time() - t0 < 1.0:
    app.processEvents(); QTest.qWait(30)
ok(not asked, 'con otra ventana abierta, espera')
otra.close(); settle(5)
t0 = time.time()
while not asked and time.time() - t0 < 5:
    app.processEvents(); QTest.qWait(30)
ok(len(asked) == 1 and '(3)' in asked[0], 'al cerrarla, pregunta (%s)' % asked)
t0 = time.time()
while time.time() - t0 < 1.0:
    app.processEvents(); QTest.qWait(30)
ok(len(asked) == 1, 'y solo una vez')
# buscando a mano no espera
asked.clear()
otra = QDialog(); otra.setModal(True); otra.show(); settle(5)
mgr.tienda_revisar(manual=True); esperar()
ok(len(asked) == 1, 'buscando a mano no espera (lo has pedido tu)')
otra.close(); settle(5)

# ---- no esta en ningun set: no hay nada que cambiar
for k in tims():
    mgr.remove_widget(k)
settle(5)
mgr.save_global_state()
ok(not tims() and not mgr._tienda_en_sets('tim'), 'Tim quitado de todos los sets')
publicar(TIM2, '4')
asked.clear()
mgr.tienda_revisar(manual=True); esperar()
ok(not asked and wa.tienda_compras()['tim']['version'] == '4', 'sin Tim en ningun set no pregunta: se apunta la version 4')
ok(wa.tienda_compras()['tim']['codigo'] == codes[0] and not wa.tienda_compras()['tim'].get('saltar'), 'con su codigo de siempre')
# y en otro set (guardado), si cuenta
open(mgr._profile_path('Otro'), 'w').write(json.dumps({'w1': {'template_data': {'tienda': {'producto': 'tim', 'version': '4'}}}}))
ok(mgr._tienda_en_sets('tim'), 'un Tim en otro set (guardado) cuenta')
shutil.rmtree(tmp, ignore_errors=True)
print('FIN OK')
