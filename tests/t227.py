# t227.py
# [PACK227] Doble clic en un widget animado: reacciona, no se oculta. Bandeja: Canjear dentro de la Tienda. Primer arranque desde la
# tienda: set 1 vacio con lo comprado, la demo en el set 2, modo sencillo sin preguntar y el estudio del equipo solo.
import sys, os, tempfile, shutil, json, time
D = sys.argv[1]
exec(open(D + '/head.py').read())
from PySide6.QtCore import Qt, QPoint, QRect
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtWidgets import QMessageBox, QMenu
def settle(n=15):
    for _ in range(n): app.processEvents(); QTest.qWait(10)
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)

# ---- 3. primer arranque desde la tienda (antes de crear el programa, como en main)
os.makedirs(wa.PROFILES_DIR, exist_ok=True)
def nota(i):
    return {'template_data': {'geometry': {'x': 100 + 40 * i, 'y': 100}, 'layer1': {'type': 'text', 'content': 'demo %d' % i}}, 'enabled': True}
demo = {'w_demo_1': nota(1), 'w_demo_2': nota(2), 'current_profile': 'Bienvenida'}
json.dump(demo, open(wa.GLOBAL_STATE_FILE, 'w'))
json.dump(demo, open(os.path.join(wa.PROFILES_DIR, 'Bienvenida.json'), 'w'))
json.dump(dict(demo, current_profile='Ejemplo'), open(os.path.join(wa.PROFILES_DIR, 'Ejemplo - semana.json'), 'w'))
for f in (wa.FONTS_CFG,):
    if os.path.exists(f): os.remove(f)
wa._FONT_CFG = {}
wa.FIRST_RUN = False
ok(wa.tienda_primer_arranque(['TIM-AAAA']) is False and json.load(open(wa.GLOBAL_STATE_FILE)) == demo, 'si Widget Arena ya estaba instalado, no se toca nada')
wa.FIRST_RUN = True
ok(wa.tienda_primer_arranque([]) is False, 'primer arranque sin codigo (instalador normal): como siempre')
ok(wa.tienda_primer_arranque(['TIM-AAAA']) is True and wa.TIENDA_PRIMER_ARRANQUE, 'primer arranque con codigo: se prepara')
st = json.load(open(wa.GLOBAL_STATE_FILE))
ok(st['current_profile'] == 'Valivan' and not any(isinstance(v, dict) and 'template_data' in v for v in st.values()), 'el set activo es "Valivan", vacio')
ok(json.loads(st['profile_slots']) == {'1': 'Valivan', '2': 'Bienvenida'}, 'ranura 1: Valivan; ranura 2: la demo')
ok(wa.font_cfg().get('asked') and wa.perf_cfg_load().get('asked') and not wa.perf_cfg_load().get('pendiente'), 'no se pregunta la fuente ni se ofrece el estudio')
mgr = wa.WidgetManager(app, None)
settle(); mgr._osd = lambda *a, **k: None
ok(mgr.current_profile_name == 'Valivan' and not mgr.widgets, 'al arrancar: set Valivan sin widgets (la demo no se ve)')
ok(mgr.ui_simple() and mgr.global_state.get('ui_mode_asked'), 'modo sencillo sin preguntar')
asked = []
_orig_exec = QMessageBox.exec
QMessageBox.exec = lambda self: asked.append(self.text()) or 0
os.environ.pop('WA_NO_FONT_PROMPT', None)
mgr.mode_first_run_prompt(); mgr.perf_first_run_prompt(); mgr.font_first_run_prompt(); settle(5)
os.environ['WA_NO_FONT_PROMPT'] = '1'
ok(not asked and getattr(mgr, 'perf_dialog', None) is None and getattr(mgr, 'font_dialog', None) is None, 'ni modo, ni estudio, ni fuente: ninguna pregunta')
QMessageBox.exec = _orig_exec
mgr.hotkey_load_slot(2, alpha=True)
settle(10)
vis = [w for w, win in mgr.widgets.items() if win.isVisible()]
ok(mgr.current_profile_name == 'Bienvenida' and len(vis) == 2 and all(v.startswith('w_demo_') for v in vis), 'Ctrl+2: la demo (%s)' % vis)
mgr.hotkey_load_slot(1, alpha=True); settle(10)
vis = [w for w, win in mgr.widgets.items() if win.isVisible()]
ok(mgr.current_profile_name == 'Valivan' and not vis, 'Ctrl+1: vuelve al set de los personajes, vacio (%s)' % vis)
# estudio del equipo sin preguntar
mgr.global_state.pop('_cable_quality', None)
mgr.perf_auto()
t0 = time.time()
while getattr(mgr, '_perf_auto_gen', None) is not None and time.time() - t0 < 60:
    app.processEvents(); QTest.qWait(20)
cfg = wa.perf_cfg_load()
ok(cfg.get('applied') and cfg.get('auto') and 'rec' in cfg and mgr.global_state.get('_cable_quality') == cfg['rec']['quality'],
   'estudio del equipo hecho solo y aplicado (calidad %s)' % cfg.get('rec', {}).get('quality'))

# ---- 2. bandeja: Canjear dentro de la Tienda
def acts(m):
    return [a.text().replace('&', '') for a in m.actions() if a.text()]
def sub(m, start):
    for a in m.actions():
        if a.menu() is not None and a.text().replace('&', '').split('\t')[0].lstrip('\U0001f6cd ').startswith(start):
            return a.menu()
for modo in ('usuario', 'creativo'):
    mgr.set_ui_mode(modo); mgr.build_tray_menu(); settle(2)
    m = mgr.tray_icon.contextMenu()
    top = [t for t in acts(m)]
    ok(not any('Canjear' in t for t in top), 'modo %s: "Canjear" ya no va suelto en la bandeja' % modo)
    tm = None
    for a in m.actions():
        if a.menu() is not None and 'Tienda' in a.text():
            tm = a.menu()
    ok(tm is not None and acts(tm)[0].startswith('Canjear un código de compra'), 'modo %s: Tienda > Canjear un codigo de compra (%s)' % (modo, tm and acts(tm)))
mgr.set_ui_mode('usuario'); mgr.build_tray_menu()
d = wa.TiendaCanjearDialog('', None)
txt = ' '.join(l.text() for l in d.findChildren(wa.QLabel))
ok('por correo' not in txt and 'se descarga de la tienda' in txt, 'el dialogo de canjear: el widget de ese codigo se descarga (ya no habla del correo)')
d.deleteLater()

# ---- 1. doble clic en un widget animado
src = tempfile.mkdtemp(prefix='pet_src_')
def frame(color, mark=None):
    im = QImage(60, 60, QImage.Format_ARGB32); im.fill(Qt.transparent)
    p = QPainter(im); p.fillRect(QRect(10, 10, 40, 50), QColor(*color))
    if mark is not None:
        p.fillRect(QRect(12 + mark * 4, 12, 3, 3), QColor(0, 0, 0))
    p.end(); return im
for nm, n, col in (('quieto', 2, (200, 0, 0, 255)), ('saltar', 3, (200, 0, 200, 255)), ('girar', 4, (0, 200, 200, 255))):
    os.makedirs(os.path.join(src, nm))
    for i in range(n):
        frame(col, i).save(os.path.join(src, nm, '%02d.png' % i))
json.dump({'inicial': 'quieto', 'actitudes': {'saltar': {'repetir': False, 'luego': 'quieto'}, 'girar': {'repetir': False, 'luego': 'quieto'}}},
          open(os.path.join(src, 'anim.json'), 'w'))
ok(wa.anim_role_guess('doble clic') == 'doble' and wa.anim_role_guess('double-click') == 'doble', 'papel "doble" deducido del nombre')
def hacer(nombre, roles_extra=None):
    d = wa.AnimCreateDialog(mgr, None, None)
    d.load_folder(src)
    for nm, rl in (roles_extra or {}).items():
        d.lst.setCurrentRow([a['name'] for a in d.atts].index(nm))
        d.cb_role.setCurrentIndex(d.cb_role.findData(rl)); d._on_role(d.cb_role.currentIndex())
    d.ed_file.setText(nombre)
    d._accept()
    wid = mgr.anim_dialog_done(None, d)
    settle(10)
    return wid
ok(wa.AnimCreateDialog(mgr, None, None).cb_role.findData('doble') >= 0, 'el editor de animaciones ofrece el papel "Al hacer doble clic"')
wid = hacer('pet1')
win = mgr.widgets[wid]
ocultar = []
win._confirm_hide = lambda all_=False: ocultar.append(all_)
lab = win.layer2_label
pt = lab.mapTo(win, QPoint(lab.width() // 2, lab.height() // 2))
QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, pt); QTest.mouseDClick(win, Qt.LeftButton, Qt.NoModifier, pt); settle(5)
ok(not ocultar and win.isVisible() and mgr.global_state[wid].get('enabled', True), 'doble clic en un widget animado: no lo oculta')
ok(win._pet is not None and win._pet.state == 'click' and win._l2_anim_att == 'saltar', 'reacciona: la actitud del clic (%s)' % win._l2_anim_att)
win._l2_anim_timer.stop()
QTest.qWait(400)
QTest.mouseClick(win, Qt.LeftButton, Qt.ControlModifier, pt); QTest.mouseDClick(win, Qt.LeftButton, Qt.ControlModifier, pt); settle(5)
ok(ocultar == [True], 'Ctrl + doble clic: ocultar todos (con su pregunta), como siempre')
wid2 = hacer('pet2', {'girar': 'doble'})
win2 = mgr.widgets[wid2]
win2._confirm_hide = lambda all_=False: ocultar.append(all_)
QTest.qWait(400)
QTest.mouseClick(win2, Qt.LeftButton, Qt.NoModifier, pt); QTest.mouseDClick(win2, Qt.LeftButton, Qt.NoModifier, pt); settle(5)
ok(win2._l2_anim_att == 'girar' and ocultar == [True], 'con una actitud de papel "doble clic": hace esa (%s)' % win2._l2_anim_att)
# una nota normal: el doble clic la sigue ocultando (con pregunta)
w3 = mgr.add_new_widget(); settle(5)
win3 = mgr.widgets[w3]
win3._confirm_hide = lambda all_=False: ocultar.append(('nota', all_))
QTest.qWait(400)
c3 = QPoint(win3.width() // 2, win3.height() - 6)
QTest.mouseClick(win3, Qt.LeftButton, Qt.NoModifier, c3); QTest.mouseDClick(win3, Qt.LeftButton, Qt.NoModifier, c3); settle(8)
ok(('nota', False) in ocultar, 'una nota normal: el doble clic la sigue ocultando, con pregunta (%s)' % ocultar)
# menu del widget: lo que dice "Ocultar"
mgr.set_ui_mode('creativo')
def ocultar_txt(w):
    mm = mgr.build_widget_context_menu(w)
    out = []
    def walk(x):
        for a in x.actions():
            if a.menu() is not None:
                walk(a.menu())
            elif a.text().replace('&', '').startswith('Ocultar'):
                out.append(a.toolTip().replace('&', '').replace('\t', ' / '))        # (el texto del parentesis va a la columna de la derecha)
    walk(mm)
    return out
ok(ocultar_txt(wid) == ['Ocultar / Ctrl+doble click: todos'] and ocultar_txt(w3) == ['Ocultar / doble click \u00b7 Ctrl+doble click: todos'],
   'en su menu, "Ocultar" no promete el doble clic en los animados (%s / %s)' % (ocultar_txt(wid), ocultar_txt(w3)))
print("FIN OK")
