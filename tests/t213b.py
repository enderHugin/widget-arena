import sys, os, json
D = sys.argv[1]
sys.argv = [D + '/widget_arena.py']
sys.path.insert(0, D)
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ['QTWEBENGINE_DISABLE_SANDBOX'] = '1'
os.environ.setdefault('WA_OFFLINE', '1')
os.environ.setdefault('WA_NO_FONT_PROMPT', '1')
for k in ('QT_ENABLE_HIGHDPI_SCALING', 'QT_SCALE_FACTOR', 'QT_SCREEN_SCALE_FACTORS', 'QT_FONT_DPI'):
    os.environ.pop(k, None)
import widget_arena as wa
def ok(c, msg):
    assert c, msg
    print('ok  ', msg)
# ---- 1. el modo por defecto, y como se guarda
try: os.remove(wa.SCREEN_SCALE_FILE)
except OSError: pass
ok(wa.screen_scale_mode() == 'igual', 'por defecto: el mismo tamano en todos los monitores')
ok(wa.set_screen_scale_mode('windows') and wa.screen_scale_mode() == 'windows', 'se guarda el modo "como Windows"')
ok(json.load(open(wa.SCREEN_SCALE_FILE)) == {'escala': 'windows'}, '(en pantallas.json, junto a los datos)')
# ---- 2. lo que se prepara antes de crear la aplicacion (simulando Windows)
real_plat = sys.platform
wa._win_min_scale = lambda: 1.25
class _P:
    pass
sys.platform = 'win32'
try:
    wa._screen_scale_setup()
    ok(not any(os.environ.get(k) for k in ('QT_ENABLE_HIGHDPI_SCALING', 'QT_SCALE_FACTOR', 'QT_FONT_DPI')), 'modo "como Windows": no se toca la escala de Qt')
    wa.set_screen_scale_mode('igual')
    wa._screen_scale_setup()
    ok(os.environ.get('QT_ENABLE_HIGHDPI_SCALING') == '0' and os.environ.get('QT_SCALE_FACTOR') == '1.25' and os.environ.get('QT_FONT_DPI') == '96',
       'modo "igual": Qt sin escala por monitor y una para todos, la del de menos (125 %%) (%s %s %s)' % (os.environ.get('QT_ENABLE_HIGHDPI_SCALING'), os.environ.get('QT_SCALE_FACTOR'), os.environ.get('QT_FONT_DPI')))
    wa.set_screen_scale_mode('windows')
    wa._screen_scale_setup()                                   # reiniciado tras elegir "como Windows": hereda las variables del anterior
    ok(not any(os.environ.get(k) for k in ('QT_ENABLE_HIGHDPI_SCALING', 'QT_SCALE_FACTOR', 'QT_FONT_DPI', 'WA_SCALE_SET')),
       'al reiniciarse tras cambiar a "como Windows", las variables heredadas del programa se quitan')
    wa.set_screen_scale_mode('igual')
    for k in ('QT_ENABLE_HIGHDPI_SCALING', 'QT_SCALE_FACTOR', 'QT_FONT_DPI', 'WA_SCALE_SET'): os.environ.pop(k, None)
    os.environ['QT_SCALE_FACTOR'] = '2'
    wa._screen_scale_setup()
    ok(os.environ.get('QT_ENABLE_HIGHDPI_SCALING') is None and os.environ['QT_SCALE_FACTOR'] == '2', 'si el usuario ha puesto a mano una variable de Qt, no se toca nada')
    os.environ.pop('QT_SCALE_FACTOR', None)
    wa._win_min_scale = lambda: 1.0
    wa._screen_scale_setup()
    ok(os.environ.get('QT_ENABLE_HIGHDPI_SCALING') == '0' and os.environ.get('QT_SCALE_FACTOR') is None, 'el de menos escala al 100 por ciento: sin factor (todo a su tamano)')
    for k in ('QT_ENABLE_HIGHDPI_SCALING', 'QT_SCALE_FACTOR', 'QT_FONT_DPI', 'WA_SCALE_SET'): os.environ.pop(k, None)
finally:
    sys.platform = real_plat
# ---- 3. el menu (simulando Windows) y el cambio pide reiniciar
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtTest import QTest
app = QApplication.instance() or QApplication([])
mgr = wa.WidgetManager(app, None)
sys.platform = 'win32'
try:
    mgr.ui_simple = lambda: False
    mgr.build_tray_menu()
    menu = mgr.tray_icon.contextMenu()
finally:
    sys.platform = real_plat
def find(m, txt, depth=0):
    for a in m.actions():
        if a.text().replace('&', '') == txt: return a
        if a.menu() is not None:
            r = find(a.menu(), txt, depth + 1)
            if r is not None: return r
    return None
def dump(mm, d=0):
    for a in mm.actions():
        if a.menu() is not None or 'scala' in a.text() or 'Apariencia' in a.text(): print('   ' * d, repr(a.text()))
        if a.menu() is not None and d < 2: dump(a.menu(), d + 1)

m = menu if menu is not None else getattr(mgr, 'tray_menu', None)
sub = find(m, "Monitores con distinta escala") if m is not None else None
ok(sub is not None and sub.menu() is not None and len(sub.menu().actions()) == 2, 'Ajustes > Apariencia > Monitores con distinta escala: dos opciones')
acts = sub.menu().actions()
ok(acts[0].isChecked() and not acts[1].isChecked(), 'marcada la que esta en uso ("%s")' % acts[0].text())
asked = []
QMessageBox.question = staticmethod(lambda *a, **k: (asked.append(a), QMessageBox.No)[1])
acts[1].trigger()
ok(wa.screen_scale_mode() == 'windows' and asked, 'al elegir la otra se guarda y pregunta si reiniciar ahora')
wa.set_screen_scale_mode('igual')
print('FIN OK')
