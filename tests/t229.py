# t229.py
# [PACK229] Los widgets de la tienda se actualizan (en todos los sets, en su sitio y con sus ajustes); pack_minimo; la hoja de una animacion
# se guarda al tamano en que se ve.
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
tmp = tempfile.mkdtemp(prefix='t229_')

def hacer_anim(nombre, color, n, w=200, h=210):
    """Un widget animado de prueba (n fotogramas quieto, celda w x h, la capa a la mitad) exportado a .wawidget."""
    src = os.path.join(tmp, nombre)
    os.makedirs(src + '/quieto')
    for i in range(n):
        im = QImage(w, h, QImage.Format_ARGB32)
        im.fill(Qt.transparent)
        pa = QPainter(im)
        pa.setRenderHint(QPainter.Antialiasing, True)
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
TIM5 = hacer_anim('bicho5', (40, 160, 40, 255), 2, w=300, h=150)     # otras proporciones

ok(wa.tienda_version_mayor('2', '1') and wa.tienda_version_mayor('1.10', '1.9') and not wa.tienda_version_mayor('1', '1')
   and not wa.tienda_version_mayor('1', '2') and wa.tienda_version_mayor('b', 'a'), 'comparar versiones')

# ---- una tienda falsa
seed = os.urandom(32)
wa.TIENDA_CLAVES['prueba'] = wa.ed25519_publica(seed).hex()
codes = [wa.tienda_codigo_nuevo() for _ in range(3)]
WEB = {}
def publicar(plain, version, extra=None):
    info = {'producto': 'tim', 'nombre': 'Tim', 'autor': 'Valivan', 'url': 'https://x', 'version': version, 'unico': True}
    blob = wa.tienda_empaquetar(open(plain, 'rb').read(), info, codes, seed, 'prueba')
    WEB['https://web/tim.wawidget'] = blob
    it = {'nombre': 'Tim', 'url': 'https://web/tim.wawidget', 'sha256': hashlib.sha256(blob).hexdigest(), 'version': version}
    it.update(extra or {})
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
w = tims()[0]
td = mgr.global_state[w]['template_data']
td['geometry']['x'], td['geometry']['y'] = 321, 222
mgr.widgets[w].move(321, 222)
mgr.anim_set(w, speed=1.5, flip=True)
c1 = td['layer2']['content']
# otro set con su Tim
mgr._sync_windows_to_state()
mgr.save_global_state()
first = mgr.current_profile_name
open(mgr._profile_path('Otro'), 'w').write(json.dumps({}))
mgr._load_profile('Otro'); settle(10)
r2 = mgr.tienda_canjear(wa.tienda_codigo_bonito('tim', codes[0]), auto=True); settle(15)
ok(len(tims()) == 1, 'y otro en el set "Otro"')
mgr._load_profile(first); settle(10)
ok(len(tims()) == 1 and mgr.current_profile_name == first, 'de vuelta al primero')

# ---- version 2 publicada
publicar(TIM2, '2', {'novedades': 'Los pies van hacia delante.'})
asked = []
def box_exec(self, answer='Actualizar'):
    asked.append(self.text() + ' | ' + self.informativeText())
    for b in self.buttons():
        if b.text() == box_exec.answer:
            self._clicked = b
    return 0
box_exec.answer = 'Actualizar'
mgr.tienda_revisar()
ok(getattr(mgr, '_tienda_rev', None) is None, 'sin conexion (WA_OFFLINE) no mira nada')
os.environ.pop('WA_OFFLINE', None)
QMessageBox.exec = box_exec
QMessageBox.clickedButton = lambda self: getattr(self, '_clicked', None)
mgr.tienda_revisar()
t0 = time.time()
while (getattr(mgr, '_tienda_rev', None) is not None or not asked) and time.time() - t0 < 30:
    app.processEvents(); QTest.qWait(50)
settle(20)
ok(asked and 'versión nueva de «Tim» (2)' in asked[0] and 'Los pies van hacia delante' in asked[0], 'lo ofrece, con sus novedades')
w = tims()[0]
td = mgr.global_state[w]['template_data']
ok(td['layer2']['content'] != c1 and wa.tienda_de(td)['version'] == '2', 'el Tim del set activo es el nuevo (%s)' % td['layer2']['content'])
ok(td['geometry']['x'] == 321 and td['geometry']['y'] == 222 and td['layer2']['anim'].get('speed') == 1.5 and td['layer2']['anim'].get('flip') is True,
   'en su sitio y con sus ajustes (velocidad, espejo)')
ok(mgr.widgets[w]._l2_anim is not None and wa.anim_att(mgr.widgets[w]._l2_anim, 'quieto')['count'] == 3, 'y se ve la animacion nueva (3 fotogramas)')
otro = json.load(open(mgr._profile_path('Otro')))
ot = [v['template_data'] for v in otro.values() if isinstance(v, dict) and wa.tienda_de(v.get('template_data'))]
ok(ot and wa.tienda_de(ot[0])['version'] == '2' and ot[0]['layer2']['content'] == td['layer2']['content'], 'y el del set "Otro" (guardado) tambien')
ok(wa.tienda_compras()['tim']['version'] == '2' and wa.tienda_compras()['tim']['codigo'] == codes[0], 'Mis compras: version 2, el mismo codigo')
ok(any('actualizado a la versión 2' in t for t in osd), 'lo dice')
# ---- version 3: "Ahora no" -> no vuelve a preguntar sola; buscando actualizaciones, si
publicar(TIM1, '3')
asked.clear(); box_exec.answer = 'Ahora no'
def revisar(manual):
    mgr.tienda_revisar(manual=manual)
    t0 = time.time()
    while getattr(mgr, '_tienda_rev', None) is not None and time.time() - t0 < 30:
        app.processEvents(); QTest.qWait(50)
    settle(10)
revisar(False)
ok(len(asked) == 1 and wa.tienda_compras()['tim'].get('saltar') == '3' and wa.tienda_de(mgr.global_state[tims()[0]]['template_data'])['version'] == '2',
   '"Ahora no": sigue el de antes')
revisar(False)
ok(len(asked) == 1, 'y no vuelve a preguntar solo por esa version')
revisar(True)
ok(len(asked) == 2, 'buscando actualizaciones, si')
# ---- una version que necesita un Widget Arena mas nuevo
publicar(TIM1, '4', {'pack_minimo': wa.APP_PACK + 1})
asked.clear()
revisar(True)
ok(not asked, 'una version para un Widget Arena mas nuevo: no se ofrece')
ups, newer = wa.tienda_actualizables(wa.tienda_catalogo(), True)
ok(not ups and newer and newer[0][0] == 'tim', 'queda apartada hasta actualizar Widget Arena')

# ---- memoria: la hoja al tamano en que se ve
win = mgr.widgets[tims()[0]]
a = win._l2_anim
sw0 = a.get('_sw0')
ok(a.get('_esc') == 0.6 and win._l2_sheet.width() == a['sw'] < sw0, 'la hoja se guarda reducida (%dx%d en vez de %dx%d, escala %s)' % (win._l2_sheet.width(), win._l2_sheet.height(), sw0, a['_sh0'], a.get('_esc')))
fr = win._anim_display(0)
ok(fr is not None and fr.width() == 100 and fr.height() == 105, 'y se ve igual de grande (%dx%d)' % (fr.width(), fr.height()))
for i in range(3):
    win._l2_anim_idx = i
    win._anim_display(0)
n_crops = sum(1 for l in win._anim_crops.values() for p in l if p is not None)
ok(len(win._anim_disp) >= 3 and n_crops <= 1, 'cada dibujo se guarda una vez, ya escalado (%d vistas, %d recortes guardados)' % (len(win._anim_disp), n_crops))
st = mgr.global_state[tims()[0]]
st['template_data']['layer2']['geometry'].update(w=200, h=210)
win.load_template_data(st['template_data']); settle(5)
win._anim_display(0); settle(10)
ok(not win._l2_anim.get('_esc') and win._l2_sheet.width() == sw0, 'agrandado a su tama\u00f1o original: la hoja entera (%dx%d)' % (win._l2_sheet.width(), win._l2_sheet.height()))
st['template_data']['layer2']['geometry'].update(w=100, h=105)
win.load_template_data(st['template_data']); settle(5)
ok(win._l2_anim.get('_esc') == 0.6, 'y al volver a su tama\u00f1o, otra vez reducida')

# ---- una version con otras proporciones (otro dibujo u otro formato): las del autor, a tu escala
publicar(TIM5, '5')
asked.clear(); box_exec.answer = 'Actualizar'
revisar(True)
td = mgr.global_state[tims()[0]]['template_data']
g2 = td['layer2']['geometry']
ok(len(asked) == 1 and wa.tienda_de(td)['version'] == '5' and g2['w'] == 100 and g2['h'] == 50,
   'otras proporciones: no se deforma (capa %dx%d: el ancho que le diste, el alto de las proporciones nuevas)' % (g2['w'], g2['h']))
ok(abs(td['geometry']['x'] - 321) <= 4 and abs(td['geometry']['y'] - 222) <= 4 and td['layer2']['anim'].get('speed') == 1.5 and td['layer2']['anim'].get('flip') is True,
   'y sigue en su sitio (%d, %d), con sus ajustes' % (td['geometry']['x'], td['geometry']['y']))
shutil.rmtree(tmp, ignore_errors=True)
print('FIN OK')
