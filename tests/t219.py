# t219.py
# [PACK219] widgets animados: hoja PNG con su descripcion, actitudes, vista en vivo, miniaturas, efectos, zona que agarra
import sys, json, os, copy, tempfile, shutil
D = sys.argv[1]
exec(open(D + '/head.py').read())
import faulthandler; faulthandler.dump_traceback_later(150, exit=True)
from PySide6.QtGui import QImage, QPainter, QColor, QImageReader
from PySide6.QtCore import QSize, Qt, QRect
from PySide6.QtGui import QRegion
mgr = wa.WidgetManager(app, None)
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
settle()
osd = []
mgr._osd = lambda t, *a, **k: osd.append(t)

# ---- fotogramas de prueba: una bola que se mueve; "andar" con fotogramas de otro tamano (para el apoyo abajo)
src = tempfile.mkdtemp(prefix='anim_src_')
def frame(w, h, x, color):
    im = QImage(w, h, QImage.Format_ARGB32)
    im.fill(Qt.transparent)
    p = QPainter(im); p.setRenderHint(QPainter.Antialiasing, False)
    p.fillRect(QRect(x, h - 20, 16, 20), QColor(*color))
    p.end()
    return im
os.makedirs(src + '/quieto'); os.makedirs(src + '/andar'); os.makedirs(src + '/saltar')
for i in range(2):
    frame(64, 64, 10 + i * 4, (200, 30, 30, 255)).save(src + '/quieto/q_%d.png' % (i + 1))
for i in range(4):                                              # 10 antes que 2: orden natural
    frame(80, 48, i * 16, (30, 160, 30, 255)).save(src + '/andar/a_%d.png' % [1, 2, 3, 10][i])
for i in range(3):
    frame(64, 64, 20, (30, 30, 200, 255)).save(src + '/saltar/s%d.png' % i)
json.dump({'fps': 10, 'inicial': 'quieto', 'actitudes': {'andar': {'fps': 8}, 'saltar': {'repetir': False, 'luego': 'quieto'},
                                                        'andar_izq': {'espejo_de': 'andar'}}}, open(src + '/anim.json', 'w'))

specs, dflt = wa.anim_scan_folder(src)
ok([s['name'] for s in specs] == ['andar', 'quieto', 'saltar', 'andar_izq'] and dflt == 'quieto', 'carpeta: una actitud por subcarpeta y el espejo del anim.json (%s)' % [s['name'] for s in specs])
ok([os.path.basename(f) for f in specs[0]['files']] == ['a_1.png', 'a_2.png', 'a_3.png', 'a_10.png'], 'fotogramas en orden natural')
ok(specs[0]['fps'] == 8 and specs[1]['fps'] == 10 and specs[2]['loop'] is False and specs[2]['next'] == 'quieto', 'fps, repetir y luego del anim.json')

# ---- dialogo: carga, espejo, montaje
d = wa.AnimCreateDialog(mgr, None, None)
ok(d.load_folder(src), 'el dialogo carga la carpeta')
if hasattr(d, 'chk_pixel'):
    d.chk_pixel.setChecked(False)            # (desde el pack 222 estos dibujos de prueba cuentan como pixel art)
ok([a['name'] for a in d.atts] == ['andar', 'quieto', 'saltar', 'andar_izq'] and d.default['name'] == 'quieto', 'actitudes en el dialogo y la inicial')
ok(d.atts[3].get('src') is d.atts[0] and d.atts[2]['next'] is d.atts[1], 'espejo y "al terminar" enlazados')
ok('fotogramas' in d.info.text() and 'hoja' in d.info.text(), 'informe: %s' % d.info.text())
d.ed_file.setText('bola')
d._accept()
path = d.result_path
ok(path and path.endswith('bola.anim.png') and os.path.isfile(path), 'se guarda como .anim.png en images (%s)' % path)
meta = wa.anim_meta_of_file(path)
ok(meta is not None and meta['fw'] == 80 and meta['fh'] == 64 and meta['n'] == 9, 'la descripcion va dentro del PNG (celda 80x64, 9 fotogramas)')
ok(QImage(path).size() == QSize(meta['sw'], meta['sh']), 'es un PNG normal (%dx%d)' % (meta['sw'], meta['sh']))
izq = wa.anim_att(meta, 'andar_izq'); andar = wa.anim_att(meta, 'andar')
ok(izq['flip'] and izq['start'] == andar['start'] and izq['count'] == 4, 'el espejo usa los mismos fotogramas, volteados')
sheet = QImage(path)
cell = sheet.copy(wa.anim_frame_rect(meta, andar['start']))
ok(QColor.fromRgba(cell.pixel(5, 63)).alpha() == 255 and QColor.fromRgba(cell.pixel(5, 10)).alpha() == 0, 'fotograma mas bajo que la celda: apoyado abajo')
ok(QColor.fromRgba(cell.pixel(5, 63)).green() == 160, 'sin reescalar: los pixeles tal cual')

# ---- widget nuevo
wid = mgr.anim_dialog_done(None, d)
settle(10)
win = mgr.widgets[wid]
td = mgr.global_state[wid]['template_data']
ok(td['layer2']['type'] == 'png' and td['layer2']['content'].endswith('bola.anim.png') and td['layer2']['anim']['att'] == 'quieto', 'widget nuevo con la animacion en la capa 2')
ok(win._l2_anim is not None and win._anim_ok() and win._l2_anim_att == 'quieto', 'el widget la reconoce y empieza quieto')
ok(win.layer2_base_pixmap.size() == QSize(80, 64), 'la "imagen" de la capa es un fotograma, no la hoja (para cables, corona, papel)')
ok(win.layer2_label.pixmap().size() == QSize(80, 64), 'se ve un fotograma del tamano de la capa')
t = win._l2_anim_timer
ok(t.isActive() and t.interval() == 100, 'el reloj va a 10 fotogramas/s (%d ms)' % t.interval())
win._l2_anim_timer.stop(); win._l2_anim_idx = 0; win._anim_show(); win._update_window_mask_now()       # pasos a mano (sin el reloj)
k0 = win.layer2_label.pixmap().cacheKey()
h0 = QRegion(win._hit_win) if win._hit_win is not None else None
win._anim_tick()
ok(win._l2_anim_idx == 1 and win.layer2_label.pixmap().cacheKey() != k0, 'cada paso cambia el fotograma')
win._update_window_mask_now()
ok(h0 is not None and win._hit_win is not None and win._hit_win != h0, 'la zona que agarra sigue al fotograma')
win._anim_tick()
ok(win._l2_anim_idx == 0, 'repite')
# actitud
mgr.anim_set(wid, att='andar', restart=True)
ok(win._l2_anim_att == 'andar' and win._l2_anim_idx == 0 and win._l2_anim_timer.interval() == 125, 'actitud andar (8 fps)')
ok(mgr.global_state[wid]['template_data']['layer2']['anim']['att'] == 'andar', 'la actitud se guarda')
win._l2_anim_timer.stop(); win._l2_anim_idx = 0; win._anim_show()
img_r = win.layer2_label.pixmap().toImage()
mgr.anim_set(wid, att='andar_izq', restart=True)
img_l = win.layer2_label.pixmap().toImage()
ok(img_l == img_r.transformed(wa.QTransform().scale(-1, 1)), 'andar_izq es andar en espejo')
win._l2_anim_idx = 0; mgr.anim_set(wid, flip=True)
ok(win.layer2_label.pixmap().toImage() == img_r, 'espejo del widget sobre un espejo: vuelve a mirar a la derecha')
mgr.anim_set(wid, flip=False)
# una vez y luego
mgr.anim_set(wid, att='saltar', restart=True)
win._l2_anim_timer.stop()
for _ in range(3):
    win._anim_tick()
ok(win._l2_anim_att == 'quieto' and win._l2_anim_idx == 0, 'saltar (una vez) termina y pasa a quieto')
ok(mgr.global_state[wid]['template_data']['layer2']['anim']['att'] == 'saltar', '(lo guardado sigue siendo lo elegido)')
# pausa, velocidad, ocultar
mgr.anim_set(wid, att='quieto', paused=True); settle(2)
ok(not win._l2_anim_timer.isActive(), 'pausa: el reloj se para')
mgr.anim_set(wid, paused=False, speed=2.0); settle(2)
ok(win._l2_anim_timer.isActive() and win._l2_anim_timer.interval() == 50, 'velocidad x2 (50 ms)')
win.hide(); settle(2)
ok(not win._l2_anim_timer.isActive(), 'oculto: no gasta')
win.show(); settle(5)
ok(win._l2_anim_timer.isActive(), 'visible otra vez: sigue')
mgr.set_anims_paused_all(True); settle(2)
ok(not win._l2_anim_timer.isActive(), 'pausar todas las animaciones')
mgr.set_anims_paused_all(False); settle(2)
ok(win._l2_anim_timer.isActive(), 'y reanudarlas')
# recarga: conserva el estado guardado
win.load_template_data(mgr.global_state[wid]['template_data']); settle(5)
ok(win._l2_anim_att == 'quieto' and abs(win._l2_anim_speed - 2.0) < 1e-6 and win._l2_anim_timer.isActive(), 'al recargar conserva actitud y velocidad')
# giro de la capa: el fotograma sale girado y del tamano girado
win.layer2_label.setProperty('rotation', 90.0); win._on_layer2_rotation_changed(90.0); settle(2)
ok(win.layer2_label.pixmap().size() == QSize(64, 80), 'girada 90: el fotograma girado (%s)' % win.layer2_label.pixmap().size())
win._anim_tick()
ok(win.layer2_label.pixmap().size() == QSize(64, 80), 'y al animar sigue girado')
win.layer2_label.setProperty('rotation', 0.0); win._on_layer2_rotation_changed(0.0); settle(2)
# efectos de imagen: se aplican a la hoja entera una vez
l2 = mgr.global_state[wid]['template_data']['layer2']
l2['image_effects'] = {'hue': 120, 'saturation': 0, 'brightness': 0, 'contrast': 0, 'colorize': False}
ck_before = win._l2_sheet.cacheKey()
win.load_template_data(mgr.global_state[wid]['template_data'])
for _ in range(100):
    settle(2)
    if win._l2_sheet is not None and win._l2_sheet.cacheKey() != ck_before:
        break
ok(win._l2_sheet.cacheKey() != ck_before and win._anim_ok(), 'con un efecto de tono, la hoja con efectos sustituye a la original')
c = QColor.fromRgba(win._anim_crop('quieto', 0).toImage().pixel(25, 60))
ok(c.alpha() == 255 and c.getRgb()[:3] != (200, 30, 30), 'y los fotogramas salen con el tono cambiado (%s)' % (c.getRgb(),))
l2.pop('image_effects', None)
win.load_template_data(mgr.global_state[wid]['template_data']); settle(5)
# miniatura de modelos: un fotograma, no la hoja
pm = wa._tpl_layer_pixmap(l2, 2, QSize(80, 64))
ok(pm is not None and pm.size() == QSize(80, 64), 'miniatura: el primer fotograma (%s)' % (pm.size() if pm else None))
ok(QColor.fromRgba(pm.toImage().pixel(25, 60)).red() == 200, 'del quieto (rojo)')
# viaja como cualquier imagen (los bytes tal cual: con su descripcion)
notes = {'x': {'template_data': copy.deepcopy(mgr.global_state[wid]['template_data'])}}
imgs, skipped = wa.tree_collect_images(notes)
k = [k for k in imgs if k.endswith('.anim.png')]
ok(k and not skipped, 'exportar el widget lleva la hoja (%s)' % k)
tmpf = os.path.join(tempfile.mkdtemp(), 'x.png'); open(tmpf, 'wb').write(imgs[k[0]])
ok(QImageReader(tmpf).text(wa.ANIM_KEY) != '', 'con su descripcion dentro')

# ---- widget que ya existe: vista en vivo y Cancelar
w2 = mgr.add_new_widget(); settle(8)
orig = copy.deepcopy(mgr.global_state[w2]['template_data'])
win2 = mgr.widgets[w2]
d2 = wa.AnimCreateDialog(mgr, w2, None, live=lambda dd: mgr._anim_live(w2, dd))
d2.load_folder(src); settle(5)
ok(win2._l2_anim is not None and '_vivo' in win2.current_template_data['layer2']['content'], 'vista en vivo: el widget ya se ve animado')
ok(mgr.global_state[w2]['template_data'] == orig, 'sin tocar lo guardado')
ok(mgr._live_wid == w2, 'marcado como vista en vivo (guardar no la toma)')
d2.lst.setCurrentRow(0); settle(2)
ok(win2._l2_anim_att == 'andar', 'elegir una actitud en el dialogo la muestra en el widget')
sh_ck = win2._l2_sheet.cacheKey()
d2.sp_fps.setValue(20.0); settle(2)
ok(win2._l2_anim_timer.interval() == 50 and win2._l2_sheet.cacheKey() == sh_ck, 'cambiar la velocidad se ve en el momento, sin rehacer la hoja')
d2._on_name('caminar'); settle(2)
ok('caminar' in win2.anim_attitudes() and d2.ed_name.text() == 'andar', 'renombrar: al momento (y no toca lo que se escribe)')
mgr.anim_dialog_done(w2, None, True); settle(5)
ok(win2._l2_anim is None and mgr.global_state[w2]['template_data'] == orig and mgr._live_wid is None, 'Cancelar: el widget vuelve a como estaba')
ok(not os.path.isdir(os.path.join(wa.STICKY_DIR, '_vivo')), 'y se borran los archivos de la vista en vivo')
# Aceptar en un widget existente
d3 = wa.AnimCreateDialog(mgr, w2, None, live=lambda dd: mgr._anim_live(w2, dd))
d3.load_folder(src); settle(3)
d3._accept()
mgr.anim_dialog_done(w2, d3, True); settle(5)
td2 = mgr.global_state[w2]['template_data']
ok(td2['layer2']['content'].endswith('.anim.png') and '_vivo' not in td2['layer2']['content'] and 'base_note' not in td2, 'Aceptar: queda la animacion (y deja de ser una forma de papel)')
ok(td2['layer2']['geometry'] == orig['layer2']['geometry'] and td2['layer2']['scaled_contents'] is False, 'conserva el recuadro de la capa, sin deformar')
ok(win2._l2_anim is not None and win2._l2_anim_timer.isActive(), 'y se anima')

# ---- GIF animado
try:
    from PIL import Image as _PI
    fr = []
    for i in range(5):
        im = _PI.new('RGBA', (40, 30), (0, 0, 0, 0)); im.paste((255, 0, 0, 255), (i * 6, 10, i * 6 + 8, 20)); fr.append(im)
    gp = os.path.join(src, 'g.gif'); fr[0].save(gp, save_all=True, append_images=fr[1:], duration=50, loop=0, disposal=2, transparency=0)
    d4 = wa.AnimCreateDialog(mgr, None, None)
    d4.load_files([gp])
    ok(len(d4.atts) == 1 and len(d4.atts[0]['frames']) == 5 and abs(d4.atts[0]['fps'] - 20) < 0.01, 'un GIF animado: sus fotogramas y su velocidad (20 fps)')
except ImportError:
    print('(sin PIL: no se prueba el GIF)')

# ---- menu del widget: Contenido > Animacion
def _walk(m, path=()):
    out = []
    for a in m.actions():
        t = a.text().replace('&', '')
        if a.menu() is not None:
            out += _walk(a.menu(), path + (t,))
        else:
            out.append((path + (t,), a))
    return out
menu = mgr.build_widget_context_menu(wid)
items = _walk(menu)
anim = [p for p, a in items if 'Animaci\u00f3n' in p]
ok(anim and any(p[-1].startswith('quieto') for p in anim) and any(p[-1] == 'Pausar' for p in anim), 'menu: Contenido > Animacion con actitudes y Pausar (%s)' % (anim[0][:-1] if anim else None,))
ok(any(p[-1] == 'Cambiar la animaci\u00f3n...' for p, a in items), 'menu: Cambiar la animacion...')
act = next(a for p, a in items if 'Actitud' in p and p[-1].startswith('andar '))
act.trigger(); settle(2)
ok(win._l2_anim_att == 'andar', 'elegir la actitud desde el menu')
menu2 = mgr.build_widget_context_menu(w2 if False else mgr.add_new_widget())
ok(any(p[-1] == 'Poner una animaci\u00f3n...' for p, a in _walk(menu2)), 'en un widget normal: Poner una animacion...')
# un PNG normal no es una animacion
plain = os.path.join(src, 'quieto', 'q_1.png')
ok(wa.anim_meta_of_file(plain) is None, 'un PNG normal no es una animacion')
shutil.rmtree(src, ignore_errors=True)
print('FIN OK')
